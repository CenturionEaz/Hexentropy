"""
hexentropy.accounts
~~~~~~~~~~~~~~~~~~~
Local, offline-first user account and operative profile management.
Provides registration, salted password hashing, credential validation,
guest mode fallback, and per-profile persistence paths.
"""

from __future__ import annotations
import os
import time
import json
import hashlib
import secrets
from dataclasses import dataclass, field, asdict
from typing import Dict, Optional, Tuple, Any

ACCOUNTS_FILE = os.path.join(
    os.path.expanduser("~"), ".hexentropy", "accounts.json"
)


def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """Generate salted SHA-256 hash for password."""
    if salt is None:
        salt = secrets.token_hex(16)
    data = f"{salt}:{password}".encode("utf-8")
    hash_hex = hashlib.sha256(data).hexdigest()
    return hash_hex, salt


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    """Verify password matches stored hash using timing-safe comparison."""
    computed_hash, _ = hash_password(password, salt)
    return secrets.compare_digest(computed_hash, expected_hash)


@dataclass
class AccountProfile:
    username: str
    password_hash: str = ""
    salt: str = ""
    created_at: float = field(default_factory=time.time)
    last_login: float = field(default_factory=time.time)
    is_guest: bool = False
    highest_score: int = 0
    deepest_depth: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> AccountProfile:
        return cls(**data)


class AccountManager:
    """
    Manages user authentication, profile loading, and active operative state.
    """

    def __init__(self, filepath: str = ACCOUNTS_FILE):
        self.filepath = filepath
        self.accounts: Dict[str, AccountProfile] = {}
        self.active_profile: AccountProfile = AccountProfile(username="Guest", is_guest=True)
        self._load_accounts()

    def _load_accounts(self) -> None:
        """Load stored accounts from local JSON database."""
        if not os.path.isfile(self.filepath):
            return
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.accounts = {
                u: AccountProfile.from_dict(prof) for u, prof in data.items()
            }
        except Exception:
            self.accounts = {}

    def _save_accounts(self) -> None:
        """Save account database to disk."""
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.filepath)), exist_ok=True)
            data = {u: prof.to_dict() for u, prof in self.accounts.items()}
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def register(self, username: str, password: str) -> Tuple[bool, str]:
        """Register a new persistent operative profile."""
        clean_name = username.strip()
        if not clean_name:
            return False, "Operative identifier cannot be empty."
        if len(clean_name) < 3:
            return False, "Username must have at least 3 characters."
        if len(clean_name) > 16:
            return False, "Username must not exceed 16 characters."
        if clean_name.lower() in self.accounts or clean_name.lower() == "guest":
            return False, f"Operative identifier '{clean_name}' already exists."
        if len(password) < 4:
            return False, "Security passkey must have at least 4 characters."

        pwd_hash, salt = hash_password(password)
        profile = AccountProfile(
            username=clean_name,
            password_hash=pwd_hash,
            salt=salt,
            is_guest=False,
        )
        self.accounts[clean_name.lower()] = profile
        self._save_accounts()
        self.active_profile = profile
        return True, f"Operative profile '{clean_name}' established successfully."

    def login(self, username: str, password: str) -> Tuple[bool, str]:
        """Log into an existing operative account."""
        clean_name = username.strip().lower()
        if clean_name not in self.accounts:
            return False, f"Operative identifier '{username.strip()}' not found."

        profile = self.accounts[clean_name]
        if not verify_password(password, profile.salt, profile.password_hash):
            return False, "Invalid passkey authorization failed."

        profile.last_login = time.time()
        self._save_accounts()
        self.active_profile = profile
        return True, f"Welcome back, Operative {profile.username}."

    def logout_to_guest(self) -> None:
        """Switch active session back to default guest operative."""
        self.active_profile = AccountProfile(username="Guest", is_guest=True)

    def is_guest(self) -> bool:
        return self.active_profile.is_guest

    def get_username(self) -> str:
        return self.active_profile.username

    def get_profile_run_save_path(self) -> str:
        """Get per-user mid-game save path."""
        prefix = "guest" if self.is_guest() else self.get_username().lower()
        base_dir = os.path.dirname(os.path.abspath(self.filepath))
        return os.path.join(base_dir, f"{prefix}_run_save.json")

    def get_profile_stats_path(self) -> str:
        """Get per-user lifetime telemetry stats path."""
        prefix = "guest" if self.is_guest() else self.get_username().lower()
        base_dir = os.path.dirname(os.path.abspath(self.filepath))
        return os.path.join(base_dir, f"{prefix}_statistics.json")
