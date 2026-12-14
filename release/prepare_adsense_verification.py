from pathlib import Path
p=Path("public/index.html")
s=p.read_text()
tag='<meta name="google-adsense-account" content="ca-pub-4055430116277748">'
assert s.count("<head>")==1 and 'google-adsense-account' not in s
p.write_text(s.replace("<head>","<head>\n"+tag,1))
assert tag in p.read_text().split("</head>",1)[0]
print("AdSense ownership metadata installed; no ad scripts enabled",flush=True)
