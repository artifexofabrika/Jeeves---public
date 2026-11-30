"""Authentication primitives for a single-user appliance.

One owner, one password, kept in a password manager. That removes
registration, reset flows and user tables, and leaves the parts that actually
matter: the password is never stored, guessing is slow and rate-limited, and
the session cannot be forged or silently reused.

No third-party dependency: scrypt is in the standard library.
"""
import hashlib
import hmac
import json
import os
import secrets
import time

AUTH_DIR = os.path.expanduser("~/.jeeves")
AUTH_FILE = os.path.join(AUTH_DIR, "auth.json")

# scrypt cost. n=2**14 with r=8,p=1 is ~16 MB and tens of milliseconds on the
# Jetson: enough to make offline guessing expensive, fast enough for a login.
_N, _R, _P = 2 ** 14, 8, 1
_DKLEN = 32

_MAX_FAILURES = 5
_LOCK_SECONDS = 15 * 60
_failures = {}  # ip -> [count, first_ts]


def _hash(password, salt):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt,
                          n=_N, r=_R, p=_P, dklen=_DKLEN).hex()


def has_password():
    return os.path.exists(AUTH_FILE)


def set_password(password, strict=True):
    """Store a verifier, never the password itself.

    strict applies to passwords chosen in the interface. Bootstrapping from an
    environment variable is the owner's explicit choice and is not length-gated,
    because refusing it leaves the appliance with no way in at all.
    """
    if not password:
        raise ValueError("no password supplied")
    if strict and len(password) < 8:
        raise ValueError("password must be at least 8 characters")
    os.makedirs(AUTH_DIR, exist_ok=True)
    salt = secrets.token_bytes(16)
    record = {"algo": "scrypt", "n": _N, "r": _R, "p": _P,
              "salt": salt.hex(), "hash": _hash(password, salt),
              "set_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    tmp = AUTH_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(record, f, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, AUTH_FILE)
    _failures.clear()


def verify(password):
    """True only for the set password. Constant-time comparison."""
    if not password:
        return False
    try:
        with open(AUTH_FILE) as f:
            record = json.load(f)
        salt = bytes.fromhex(record["salt"])
        return hmac.compare_digest(_hash(password, salt), record["hash"])
    except (OSError, ValueError, KeyError):
        return False


def session_secret():
    """Stable signing key, generated once at mode 600."""
    path = os.path.join(AUTH_DIR, "session.key")
    try:
        with open(path) as f:
            key = f.read().strip()
        if key:
            return key
    except OSError:
        pass
    os.makedirs(AUTH_DIR, exist_ok=True)
    key = secrets.token_hex(32)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(key)
    return key


def rotate_session_secret():
    """Sign every existing session out by replacing the signing key."""
    path = os.path.join(AUTH_DIR, "session.key")
    key = secrets.token_hex(32)
    os.makedirs(AUTH_DIR, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(key)
    return key


def is_locked(ip):
    entry = _failures.get(ip)
    if not entry:
        return False
    count, first = entry
    if time.time() - first > _LOCK_SECONDS:
        _failures.pop(ip, None)
        return False
    return count >= _MAX_FAILURES


def record_failure(ip):
    entry = _failures.get(ip)
    now = time.time()
    if not entry or now - entry[1] > _LOCK_SECONDS:
        _failures[ip] = [1, now]
    else:
        entry[0] += 1
    return _failures[ip][0]


def clear_failures(ip):
    _failures.pop(ip, None)


def lock_remaining(ip):
    entry = _failures.get(ip)
    if not entry:
        return 0
    return max(0, int(_LOCK_SECONDS - (time.time() - entry[1])))
