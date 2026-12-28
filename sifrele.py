"""veri/*.xlsx dosyalarını GitHub'a konabilecek şifreli .enc dosyalarına çevirir: python sifrele.py

Anahtar .streamlit/secrets.toml içindeki veri_anahtari değeridir; GitHub'a konmaz.
"""
import tomllib
from pathlib import Path

from cryptography.fernet import Fernet

KOK = Path(__file__).parent
anahtar = tomllib.loads((KOK / ".streamlit/secrets.toml").read_text(encoding="utf-8"))["veri_anahtari"]
for p in sorted((KOK / "veri").glob("*.xlsx")):
    if not p.name.startswith("~$"):
        p.with_name(p.name + ".enc").write_bytes(Fernet(anahtar).encrypt(p.read_bytes()))
        print("Şifrelendi:", p.name + ".enc")
