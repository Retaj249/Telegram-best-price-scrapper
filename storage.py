"""Local secret storage. Preserve existing Windows DPAPI files."""
import os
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
