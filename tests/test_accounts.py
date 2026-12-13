"""
Unit tests for Hex Entropy local account management, password hashing,
authentication verification, and guest fallback.
"""

import os
import tempfile
import pytest
from hexentropy.accounts import (
    AccountManager,
    hash_password,
    verify_password,
)


def test_password_hashing_and_verification():
    """Verify salted hashing produces unpredictable hashes and verifies correctly."""
    pwd = "super_secret_passkey_123"
    hash1, salt1 = hash_password(pwd)
    hash2, salt2 = hash_password(pwd)

    # Different salts must yield different hashes
    assert salt1 != salt2
    assert hash1 != hash2

    # Verification must succeed with correct password
    assert verify_password(pwd, salt1, hash1) is True
    assert verify_password(pwd, salt2, hash2) is True

    # Verification must fail with wrong password
    assert verify_password("wrong_password", salt1, hash1) is False


def test_account_registration_and_login():
    """Verify operative registration, login validation, and duplicate rejection."""
    with tempfile.TemporaryDirectory() as tmpdir:
        acc_file = os.path.join(tmpdir, "test_accounts.json")
        mgr = AccountManager(filepath=acc_file)

        # Initial state is Guest
        assert mgr.is_guest() is True
        assert mgr.get_username() == "Guest"

        # Registration with invalid length
        ok, msg = mgr.register("ab", "pass123")
        assert ok is False

        # Registration with short password
        ok, msg = mgr.register("CipherAgent", "12")
        assert ok is False

        # Valid registration
        ok, msg = mgr.register("CipherAgent", "ValidPass2026")
        assert ok is True
        assert mgr.is_guest() is False
        assert mgr.get_username() == "CipherAgent"

        # Duplicate username rejection
        ok, msg = mgr.register("cipheragent", "AnotherPass")
        assert ok is False

        # Logout back to Guest
        mgr.logout_to_guest()
        assert mgr.is_guest() is True
        assert mgr.get_username() == "Guest"

        # Login with wrong password
        ok, msg = mgr.login("CipherAgent", "WrongPass")
        assert ok is False
        assert mgr.is_guest() is True

        # Login with correct password
        ok, msg = mgr.login("CipherAgent", "ValidPass2026")
        assert ok is True
        assert mgr.is_guest() is False
        assert mgr.get_username() == "CipherAgent"


def test_profile_persistence_and_paths():
    """Verify per-profile paths for runs and stats."""
    with tempfile.TemporaryDirectory() as tmpdir:
        acc_file = os.path.join(tmpdir, "accounts.json")
        mgr = AccountManager(filepath=acc_file)

        guest_run = mgr.get_profile_run_save_path()
        guest_stats = mgr.get_profile_stats_path()
        assert "guest_run_save.json" in guest_run
        assert "guest_statistics.json" in guest_stats

        mgr.register("Kaelen", "KaelenPass")
        kaelen_run = mgr.get_profile_run_save_path()
        kaelen_stats = mgr.get_profile_stats_path()
        assert "kaelen_run_save.json" in kaelen_run
        assert "kaelen_statistics.json" in kaelen_stats

        # Re-instantiate manager to verify disk persistence
        mgr2 = AccountManager(filepath=acc_file)
        ok, _ = mgr2.login("Kaelen", "KaelenPass")
        assert ok is True
        assert mgr2.get_username() == "Kaelen"
