"""Verify the user-supplied public Supabase root certificate, offline."""
import hashlib,ssl
from pathlib import Path
p=Path(__file__).with_name("prod-ca-2021.crt")
der=ssl.PEM_cert_to_DER_cert(p.read_text())
assert hashlib.sha256(der).hexdigest()=="807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa"
print("Uploaded Supabase CA fingerprint verified",flush=True)
