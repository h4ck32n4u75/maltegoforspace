"""The HTTPS certificate of the local service.

Maltego runs transforms only over HTTPS. Each installation makes its own certificate. It is valid
only for this computer (127.0.0.1 and localhost) and it cannot sign other certificates.
The private key does not leave the state folder.
"""
from __future__ import annotations

import datetime as dt
import ipaddress
import os
import ssl
from pathlib import Path

YEARS = 5


def files(state: Path) -> tuple[Path, Path]:
    """The certificate and its private key. They are made at the first use."""
    cert, key = state / "service-cert.pem", state / "service-key.pem"
    if not (cert.exists() and key.exists()):
        _make(state, cert, key)
    return cert, key


def _make(state: Path, cert: Path, key: Path) -> None:
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization as ser
    from cryptography.hazmat.primitives.asymmetric import ec
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    k = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Maltego for Space, this computer only")])
    now = dt.datetime.now(dt.timezone.utc)
    c = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key())
         .serial_number(x509.random_serial_number())
         .not_valid_before(now - dt.timedelta(days=1)).not_valid_after(now + dt.timedelta(days=365 * YEARS))
         .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1")), x509.DNSName("localhost")]), False)
         .add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
         .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]), False)
         .sign(k, hashes.SHA256()))
    data = k.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption())
    for f, content, mode in ((key, data, 0o600), (cert, c.public_bytes(ser.Encoding.PEM), 0o644)):
        tmp = f.with_suffix(".tmp")
        tmp.unlink(missing_ok=True)
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode), "wb") as h:
            h.write(content)
        tmp.replace(f)


def client_context(state: Path) -> ssl.SSLContext:
    """Our own programs accept only this one certificate."""
    c = ssl.create_default_context(cafile=str(files(state)[0]))
    c.verify_flags &= ~getattr(ssl, "VERIFY_X509_STRICT", 0)
    c.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    return c
