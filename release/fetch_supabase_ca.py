"""Fetch the public CA from the official Supabase Studio certificate URL."""
import ssl,urllib.request
from pathlib import Path
url="https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt"
with urllib.request.urlopen(url,timeout=20,context=ssl.create_default_context()) as r:
    if r.geturl()!=url:raise RuntimeError("Unexpected CA download redirect")
    data=r.read(16384)
pem=data.decode("ascii").strip()
assert pem.count("-----BEGIN CERTIFICATE-----")==1 and pem.endswith("-----END CERTIFICATE-----")
ssl.PEM_cert_to_DER_cert(pem)
Path(__file__).with_name("prod-ca-2021.crt").write_text(pem+"\n")
print("Official Supabase root certificate installed",flush=True)
