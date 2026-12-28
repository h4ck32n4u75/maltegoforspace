"""Keys stay in the key store of the system. They are never in a graph, a file of this product or a log."""
from __future__ import annotations

import logging
import re

APP = "maltego-for-space"
KEYS = {"model-anthropic": "API key of Anthropic, for the copilot", "model-deepseek": "API key of DeepSeek, for the copilot",
        "model-gemini": "API key of Google Gemini, for the copilot", "model-mistral": "API key of Mistral, for the copilot", "model-openai": "API key of OpenAI, for the copilot",
        "model-qwen": "API key of Qwen (Alibaba Cloud Model Studio), for the copilot", "model-compatible": "API key of another service, for the copilot", "misp-read": "MISP key that can only read",
        "misp-write": "MISP key that can add events", "n2yo": "n2yo.com key, for satellite passes"}
OLD = {"model-anthropic": "anthropic"}      # names in an earlier version
_SAFE_BACKENDS = ("keyring.backends.SecretService", "keyring.backends.macOS", "keyring.backends.Windows")


class KeyStoreError(RuntimeError):
    pass


def _backend():
    """Only a real, encrypted system key store. A plain text store is refused."""
    import keyring
    from keyring.backends import chainer
    k = keyring.get_keyring()
    for b in (k.backends if isinstance(k, chainer.ChainerBackend) else [k]):
        if type(b).__module__.startswith(_SAFE_BACKENDS):
            return b
    raise KeyStoreError("No system key store was found. Sign in to the desktop, so that the key store opens.")


def _name(name: str) -> str:
    if name not in KEYS:
        raise KeyStoreError(f"'{name}' is not a key of this product. Use one of: {', '.join(KEYS)}")
    return name


def _call(f, *a):
    try:
        return f(*a)
    except KeyStoreError:
        raise
    except Exception as e:  # the text of the cause is left out, because it can hold the value
        raise KeyStoreError(f"The system key store did not answer ({type(e).__name__}).") from None


def put(name: str, value: str) -> None:
    value = value.strip()
    if not value:
        raise KeyStoreError("The key is empty. Nothing was stored.")
    Redact.know(value)
    _call(_backend().set_password, APP, _name(name), value)


def _no_store_yet(b) -> bool:
    """True if a new user has no key store yet. The library would make one and wait for a password: a read must not do that."""
    if not type(b).__module__.startswith("keyring.backends.SecretService") or hasattr(b, "preferred_collection"):
        return False
    import secretstorage
    bus = secretstorage.dbus_init()
    try:
        secretstorage.Collection(bus)
    except secretstorage.exceptions.ItemNotFoundException:
        return True
    finally:
        bus.close()
    return False


def get(name: str) -> str | None:
    _name(name)
    if _call(_no_store_yet, _backend()):
        return None
    v = _call(_backend().get_password, APP, _name(name)) or _move(name)
    if v:
        Redact.know(v)
    return v


def _move(name: str) -> str | None:
    """A key with an old name gets its new name. The old entry goes away only after the new one is read back."""
    old = OLD.get(name)
    v = _call(_backend().get_password, APP, old) if old else None
    if not v:
        return None
    Redact.know(v)
    _call(_backend().set_password, APP, name, v)
    if _call(_backend().get_password, APP, name) == v:
        _call(_backend().delete_password, APP, old)
    return v


def delete(name: str) -> bool:
    if get(name) is None:
        return False
    _call(_backend().delete_password, APP, _name(name))
    return True


class Redact(logging.Filter):
    """Removes keys from each log line: the values that were read, and all text that looks like a key."""
    MARK = "[removed]"
    _known: set[str] = set()
    _shapes = [
        (re.compile(r"(?i)\b(api[_-]?key|authkey|authorization|password|secret|token)(\"?'?\s*[=:]\s*\"?'?)(bearer\s+)?[^\s&\"',}]+"), r"\1\2" + MARK),
        (re.compile(r"\bsk-(?:ant-[\w-]+|[\w-]{16,})"), MARK),
    ]

    @classmethod
    def know(cls, value: str) -> None:
        if len(value) >= 6:
            cls._known.add(value)

    @classmethod
    def clean(cls, text: str) -> str:
        for v in sorted(cls._known, key=len, reverse=True):
            text = text.replace(v, cls.MARK)
        for shape, to in cls._shapes:
            text = shape.sub(to, text)
        return text

    def filter(self, r: logging.LogRecord) -> bool:
        r.msg, r.args = self.clean(r.getMessage()), ()
        if r.exc_info:
            r.exc_text = self.clean(logging.Formatter().formatException(r.exc_info))
            r.exc_info = None
        if r.exc_text:
            r.exc_text = self.clean(r.exc_text)
        return True


def protect_logs() -> None:
    """Puts the filter on each handler, so that a line from any library passes through it."""
    names = [None, *logging.root.manager.loggerDict]
    for h in {h for n in names for h in logging.getLogger(n).handlers}:
        if not any(isinstance(f, Redact) for f in h.filters):
            h.addFilter(Redact())
