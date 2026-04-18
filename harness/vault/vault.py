from __future__ import annotations
import getpass
import json
import os
from pathlib import Path

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64


class CredentialVault:
    """
    Fernet-encrypted credential store (AES-128-CBC + HMAC-SHA256).
    Key derived via PBKDF2HMAC from a user passphrase + random salt.

    Files:
        ~/.harness/vault.enc   — encrypted JSON blob
        ~/.harness/vault.salt  — 16-byte random salt (not secret, not committed)

    Passphrase source (in order): HARNESS_VAULT_PASS env var, interactive prompt.
    Decrypted values are never written to disk or logged.

    WARNING: deleting vault.salt makes vault.enc permanently inaccessible.
    """

    _DIR = Path.home() / ".harness"
    _VAULT = _DIR / "vault.enc"
    _SALT = _DIR / "vault.salt"
    _ITERATIONS = 480_000

    def __init__(self, passphrase: str | None = None) -> None:
        self._DIR.mkdir(mode=0o700, exist_ok=True)
        self._passphrase = (
            passphrase
            or os.environ.get("HARNESS_VAULT_PASS")
            or getpass.getpass("Vault passphrase: ")
        )
        self._fernet = self._build_fernet()

    # ── Public API ────────────────────────────────────────────────────────

    def set(self, key: str, value: str) -> None:
        data = self._load()
        data[key] = value
        self._save(data)

    def get(self, key: str) -> str:
        data = self._load()
        if key not in data:
            raise KeyError(f"No credential: {key!r}")
        return data[key]

    def delete(self, key: str) -> None:
        data = self._load()
        data.pop(key, None)
        self._save(data)

    def list_keys(self) -> list[str]:
        return sorted(self._load().keys())

    # ── Private ───────────────────────────────────────────────────────────

    def _build_fernet(self) -> Fernet:
        salt = self._get_or_create_salt()
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=self._ITERATIONS,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self._passphrase.encode()))
        return Fernet(key)

    def _get_or_create_salt(self) -> bytes:
        if self._SALT.exists():
            return self._SALT.read_bytes()
        salt = os.urandom(16)
        self._SALT.write_bytes(salt)
        self._SALT.chmod(0o600)
        return salt

    def _load(self) -> dict[str, str]:
        if not self._VAULT.exists():
            return {}
        try:
            return json.loads(self._fernet.decrypt(self._VAULT.read_bytes()))
        except Exception:
            raise ValueError("Vault decryption failed — wrong passphrase?")

    def _save(self, data: dict[str, str]) -> None:
        self._VAULT.write_bytes(self._fernet.encrypt(json.dumps(data).encode()))
        self._VAULT.chmod(0o600)
