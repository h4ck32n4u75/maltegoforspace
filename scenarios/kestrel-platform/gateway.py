"""The simulated remote access gateway of Kestrel Orbital, for practice-network.sh. Port 1194 answers, port 8443 has a page with a certificate."""
import http.server
import socket
import ssl
import subprocess
import sys
import threading

ADDRESS, NAME = "203.0.113.30", "vpn.kestrel-orbital.example"
PAGE = b"<title>Remote access gateway</title><h1>Remote access gateway, administration (simulated)</h1>"


class Page(http.server.BaseHTTPRequestHandler):
    server_version, sys_version = "Simulated gateway", ""

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *_):
        pass


class Server(http.server.ThreadingHTTPServer):
    def handle_error(self, *_):         # a scan opens connections and drops them
        pass


def main(folder: str) -> None:
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "30", "-keyout", f"{folder}/key", "-out", f"{folder}/certificate",
                    "-subj", f"/O=Kestrel Orbital (simulated)/CN={NAME}", "-addext", f"subjectAltName=DNS:{NAME}"], check=True, capture_output=True)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.maximum_version = ssl.TLSVersion.TLSv1_2        # in TLS 1.3 the certificate is encrypted, and Wireshark could not show it
    tls.load_cert_chain(f"{folder}/certificate", f"{folder}/key")
    page = Server((ADDRESS, 8443), Page)
    page.socket = tls.wrap_socket(page.socket, server_side=True, do_handshake_on_connect=False)
    threading.Thread(target=page.serve_forever, daemon=True).start()
    vpn = socket.create_server((ADDRESS, 1194))
    print("ready", flush=True)
    while True:
        vpn.accept()[0].close()


if __name__ == "__main__":
    main(sys.argv[1])
