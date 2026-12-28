"""The local service. Maltego, the copilot window and the MCP server use it.

It listens only on 127.0.0.1. Each address holds a secret word, so that a web page
or another user of this computer cannot use the service.
"""
from __future__ import annotations

import hmac
import json
import logging
import os
import secrets
import sys
from pathlib import Path

from . import __version__, certificate, entities, icons, keystore

PORT = int(os.environ.get("MFS_PORT", "8377"))
HOST = "127.0.0.1"
STATE = Path(os.environ.get("MFS_STATE", "~/.local/share/maltego-for-space")).expanduser()


def token() -> str:
    """The secret word of this installation. Maltego stores the address, so the word stays the same."""
    f = STATE / "service-token"
    if not f.exists():
        STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as h:
            h.write(secrets.token_urlsafe(24))
    return f.read_text().strip()


def new_token() -> None:
    """A new secret word, after another person saw the old one. The address in Maltego must then change too."""
    (STATE / "service-token").unlink(missing_ok=True)
    token()


def base_url() -> str:
    return f"https://{HOST}:{PORT}/{token()}"


def seed_url() -> str:
    return base_url() + "/seed"


def _peer_uid(port: int, mine: int) -> int | None:
    """The user who owns the other end of a local connection (Linux). None if the system does not say."""
    try:
        want = f"0100007F:{port:04X}"
        for table in ("/proc/net/tcp", "/proc/net/tcp6"):
            for line in Path(table).read_text().splitlines()[1:]:
                c = line.split()
                if c[1].endswith(want) and c[2].endswith(f":{mine:04X}"):
                    return int(c[7])
    except OSError:
        pass
    return None


class Guard:
    """Refuses each request that does not come from this user with the secret word."""

    def __init__(self, app, word: str = "", port: int = 0, scheme: str = "https"):
        self.app, self.word, self.port = app, word or token(), port or PORT
        self.origins = [f"{scheme}://{h}:{self.port}" for h in (HOST, "localhost")]

    def reason(self, scope) -> str | None:
        h = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope["headers"]}
        client = scope.get("client") or ("", 0)
        if client[0] != HOST:
            return "not from this computer"
        if h.get("host", "") not in (f"{HOST}:{self.port}", f"localhost:{self.port}"):
            return "wrong host name"
        if h.get("origin", self.origins[0]) not in self.origins:
            return "from a web page"
        uid = _peer_uid(client[1], self.port)
        if uid is not None and hasattr(os, "getuid") and uid != os.getuid():
            return "from another user"
        first = scope["path"].lstrip("/").split("/", 1)[0]
        if not hmac.compare_digest(first.encode(), self.word.encode()):
            return "without the secret word"
        return None

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and (why := self.reason(scope)):
            logging.getLogger("mfs").warning("Refused a request %s", why)
            await send({"type": "http.response.start", "status": 403, "headers": [(b"content-type", b"text/plain")]})
            await send({"type": "http.response.body", "body": b"Refused"})
            return
        await self.app(scope, receive, send)


def _register() -> None:
    import maltego.server as kit
    from . import copilot_actions, function_actions, misp_actions, transforms  # noqa: F401  adds the transforms
    server = kit._server
    for c in entities.classes().values():
        server.register_entity(c)
    for s in entities.specs().values():
        server.paired_config.icons[s.icon] = {"category": entities.TAXONOMY_GROUP, "data": icons.render(s.icon)}


def app():
    import maltego.server as kit
    keystore.Redact.know(token())
    _register()
    settings = kit.MaltegoServerSettings(
        server_name="Maltego for Space", ns="meteorstorm", author="Ethically Hacking Space", version=__version__.replace(".dev", "-"),
        api_prefix=token(), http_settings=kit.ServerHTTPSettings(http_addr=HOST, http_port=PORT, protocol="https"))
    from . import copilot_page
    server = kit._server
    server.setup(settings)

    @server.app.get(f"/{token()}/mfs-state")
    async def status() -> dict:
        return {"product": "Maltego for Space", "version": __version__, "pid": os.getpid(), "entities": len(entities.specs()),
                "transforms": len(server._registration_queue), "window": copilot_page.url()}
    server.app.add_middleware(Guard)
    return server.app


def _stop_with_parent() -> None:
    """The service ends when the launcher ends, also after a crash of the launcher (Linux)."""
    if sys.platform == "linux":
        import ctypes
        import signal
        ctypes.CDLL(None).prctl(1, signal.SIGTERM)
        if os.getppid() == 1:
            sys.exit("The launcher has already ended.")


def run(with_parent: bool = False) -> None:
    import uvicorn
    if with_parent:
        _stop_with_parent()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    a = app()
    cert, key = certificate.files(STATE)
    config = uvicorn.Config(a, host=HOST, port=PORT, ssl_certfile=str(cert), ssl_keyfile=str(key), log_config=None, proxy_headers=False, server_header=False, timeout_graceful_shutdown=2)
    keystore.protect_logs()
    runner = kit_runner()
    from . import copilot_page
    copilot_page.run()
    runner.startup()          # the kit runs the transforms in its own threads
    try:
        uvicorn.Server(config).run()
    finally:
        logging.shutdown()
        os._exit(0)           # an action that waits for a window must not keep the service alive


def kit_runner():
    import maltego.server as kit
    return kit._server.runner


def status(timeout: float = 2.0) -> dict | None:
    """The state of a service that runs now, or None."""
    import urllib.request
    try:
        with urllib.request.urlopen(base_url() + "/mfs-state", timeout=timeout, context=certificate.client_context(STATE)) as r:
            return json.load(r)
    except (OSError, ValueError):
        return None
