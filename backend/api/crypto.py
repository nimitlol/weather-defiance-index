"""
Token encryption at rest (Fernet / AES-128-CBC + HMAC).
=======================================================

OAuth tokens are the keys to a user's Garmin data, so they're encrypted before
hitting SQLite. The key comes from TOKEN_ENC_KEY (a urlsafe-base64 Fernet key).

Generate one for production:
    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

If TOKEN_ENC_KEY is unset (dev/mock), tokens are stored as plaintext and a
warning is logged once — fine for fake mock tokens, NOT for real Garmin tokens.
"""
from __future__ import annotations

import logging

from cryptography.fernet import Fernet, InvalidToken

from .config import settings

log = logging.getLogger("atfield.crypto")

_PREFIX = "enc::"  # marks an encrypted value so we can decrypt selectively
_fernet: Fernet | None = None
_warned = False


def _cipher() -> Fernet | None:
    global _fernet, _warned
    if settings.token_enc_key:
        if _fernet is None:
            _fernet = Fernet(settings.token_enc_key.encode())
        return _fernet
    if not _warned:
        log.warning("TOKEN_ENC_KEY not set — storing tokens in PLAINTEXT (dev only).")
        _warned = True
    return None


def encrypt(value: str) -> str:
    c = _cipher()
    if c is None or value is None:
        return value
    return _PREFIX + c.encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    if value is None or not value.startswith(_PREFIX):
        return value  # legacy/plaintext value
    c = _cipher()
    if c is None:
        raise RuntimeError("encrypted token found but TOKEN_ENC_KEY is not set")
    try:
        return c.decrypt(value[len(_PREFIX):].encode()).decode()
    except InvalidToken as e:
        raise RuntimeError("token decryption failed — wrong TOKEN_ENC_KEY?") from e
