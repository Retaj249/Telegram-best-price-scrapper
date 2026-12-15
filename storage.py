"""Local secret storage. Preserve existing Windows DPAPI files."""
import os
import hashlib
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path

WINDOWS = os.name == 'nt'
if WINDOWS:
    import win32crypt
    home = Path(os.environ['LOCALAPPDATA']) / 'AccuUp'
else:
    from cryptography.fernet import Fernet
    os.umask(0o077)
    home = Path(os.getenv('ACCUUP_HOME', '/data'))

home.mkdir(mode=0o700, parents=True, exist_ok=True)


def _cipher():
    path = Path(os.getenv('ACCUUP_KEYS','/keys')) / 'vault.key'
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.exists():
        if any((home / f).exists() for f in ('account.bin','luna.bin')):
            raise RuntimeError('Missing encryption key. Restore the matching keys volume.')
        with path.open('xb') as f:
            f.write(Fernet.generate_key())
    return Fernet(path.read_bytes())


def protect(data, description='AccuUp'):
    if WINDOWS:
        return win32crypt.CryptProtectData(data,description,None,None,None,1)
    return _cipher().encrypt(data)


def reveal(blob):
    if WINDOWS:
        return win32crypt.CryptUnprotectData(blob,None,None,None,1)[1]
    return _cipher().decrypt(blob)


def cache(kind, identity, value=None, ttl=86400):
    """Opaque keys and encrypted values. Never depend on a cache hit."""
    try:
        key=hashlib.sha256(json.dumps([kind,identity],sort_keys=True).encode()).digest()
        with closing(sqlite3.connect(home/'finder.sqlite3',timeout=.15)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS entries (key BLOB PRIMARY KEY, expires INTEGER, data BLOB)")
            now=int(time.time())
            if value is None:
                row=db.execute("SELECT data FROM entries WHERE key=? AND expires>?",(key,now)).fetchone()
                return json.loads(reveal(row[0])) if row else None
            db.execute("DELETE FROM entries WHERE expires<=?",(now,))
            db.execute("INSERT OR REPLACE INTO entries VALUES (?,?,?)",
                       (key,now+ttl,protect(json.dumps(value).encode())))
    except Exception:
        # Locked database, missing key or incompatible entry: fall back to live processing.
        return None
