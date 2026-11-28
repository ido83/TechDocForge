"""API key storage via the OS credential store.

Windows: Credential Manager. Linux: Secret Service (GNOME Keyring / KWallet).
Keys are never written to the settings file or logs. If no keychain backend is
available, keys are kept in memory for the current session only.
Environment variable TECHDOCFORGE_API_KEY overrides (useful for managed deployments).
"""

from __future__ import annotations

import logging
import os

import keyring
import keyring.errors

from . import APP_NAME

log = logging.getLogger(__name__)
ENV_VAR = "TECHDOCFORGE_API_KEY"
_session_keys: dict[str, str] = {}


def _account(base_url: str) -> str:
    return f"api-key:{base_url.rstrip('/')}"


def keyring_available() -> bool:
    try:
        kr = keyring.get_keyring()
    except Exception:  # noqa: BLE001 - any backend init failure means "unavailable"
        return False
    name = type(kr).__module__ + "." + type(kr).__name__
    if "fail" in name or "null" in name.lower():
        return False
    if hasattr(kr, "backends") and not getattr(kr, "backends"):
        return False
    return True


def get_api_key(base_url: str) -> str | None:
    env = os.environ.get(ENV_VAR)
    if env:
        return env.strip()
    return _get_secret(_account(base_url))


def _get_secret(acct: str) -> str | None:
    if acct in _session_keys:
        return _session_keys[acct]
    if not keyring_available():
        return None
    try:
        return keyring.get_password(APP_NAME, acct)
    except keyring.errors.KeyringError as e:
        log.warning("Keychain read failed: %s", type(e).__name__)
        return None


def set_api_key(base_url: str, key: str) -> bool:
    """Store key. Returns True if persisted to the OS keychain, False if session-only."""
    return _set_secret(_account(base_url), key)


def _set_secret(acct: str, key: str) -> bool:
    if keyring_available():
        try:
            keyring.set_password(APP_NAME, acct, key)
            _session_keys.pop(acct, None)
            return True
        except keyring.errors.KeyringError as e:
            log.warning("Keychain write failed: %s", type(e).__name__)
    _session_keys[acct] = key
    return False


def delete_api_key(base_url: str) -> None:
    _delete_secret(_account(base_url))


def _delete_secret(acct: str) -> bool:
    _session_keys.pop(acct, None)
    if keyring_available():
        try:
            keyring.delete_password(APP_NAME, acct)
        except keyring.errors.PasswordDeleteError:
            pass
        except keyring.errors.KeyringError as e:
            log.warning("Keychain delete failed: %s", type(e).__name__)
            return False
    return True


def get_confluence_token(endpoint: str, email: str) -> str | None:
    return _get_secret(f"confluence-token:{endpoint}:{email}")


def set_confluence_token(endpoint: str, email: str, token: str) -> bool:
    return _set_secret(f"confluence-token:{endpoint}:{email}", token)


def delete_confluence_token(endpoint: str, email: str) -> bool:
    return _delete_secret(f"confluence-token:{endpoint}:{email}")
