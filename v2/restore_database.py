"""Restore the repository's multipart compressed SQLite database."""
from pathlib import Path
import hashlib,lzma
p=Path(__file__).resolve().parent/'outputs'
parts=sorted(p.glob('cankaya_access_2024.sqlite.xz.part*'))
if not parts: raise SystemExit("No archive parts found; use complete project ZIP or rebuild.")
out=p/'cankaya_access_2024.sqlite'
raw=lzma.decompress(b''.join(x.read_bytes() for x in parts))
if hashlib.sha256(raw).hexdigest()!='92f65395cf1f5f30e609a455b7bd7c7a42d9da118857ddce7559c78bcecd4945': raise SystemExit("Database SHA256 mismatch")
out.write_bytes(raw)
print("Database restored and verified:",out)
