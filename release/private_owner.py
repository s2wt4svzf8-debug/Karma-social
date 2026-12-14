from pathlib import Path
import re, shutil, subprocess
# Deliver the actual owner controls only inside an authenticated owner response.
# They are not in public index.html (including the service worker cache).
p=Path("public/index.html");s=p.read_text()
a=s.index('<button id="kaOwnerSetup"');b=s.index('</section>',s.index('<section id="kaAdminPanel"',a))+len('</section>')
owner=s[s.index('<button id="kaAdmin"',a):b]
assert 'kaAdminGrant' in owner and 'kaAdminBank' in owner
Path("owner-panel.html").write_text(owner)
p.write_text(s[:a]+'<div id="kaPrivateActions" hidden></div>'+s[b:])
p=Path("accounts.py");s=p.read_text()
a=s.index("async def me(request):");b=s.index("\n\nasync def admin_grant",a)
s=s[:a]+'''async def me(request):
    guard(request)
    uid=identity(request)
    data={"account":user(uid),"providers":sorted(PROVIDERS)}
    if is_admin(uid):
        data.update(admin=True,
                    adminItems=[{"id":i,"title":CAT["store"][i].get("title",i)} for i in CAT["store"]],
                    privateActions=Path(__file__).with_name("owner-panel.html").read_text())
    return respond(data)
'''+s[b:]
p.write_text(s)
p=Path("public/accounts.js");s=p.read_text()
a=s.index("  $('kaOwnerSetup').addEventListener(");b=s.index("  $('kaAdmin').addEventListener(",a)
s=s[:a]+s[b:]
a=s.index("  $('kaAdmin').addEventListener(");b=s.index("  window.KarmaAccounts = ",a)
handlers=s[a:b]
s=s[:a]+'''  function bindPrivateActions(){
'''+handlers+'''  }
  function mountPrivateActions(markup){
    const host=$('kaPrivateActions');
    if(!adminAllowed||!markup){host.replaceChildren();host.hidden=true;return;}
    if(!$('kaAdmin')){host.innerHTML=markup;bindPrivateActions();}
    host.hidden=false;
  }
'''+s[b:]
a=s.index("    $('kaOwnerSetup').hidden = true;");b=s.index("\n  }\n  function setMode",a)
s=s[:a]+'''    if(!current||!adminAllowed)mountPrivateActions(null);
'''+s[b:]
s=s.replace("  let ownerSetup = false;\n","")
s=s.replace("      ownerSetup = data.ownerSetup === true;\n","")
anchor="      adminItems = Array.isArray(data.adminItems) ? data.adminItems : [];"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"\n      mountPrivateActions(data.privateActions);",1)
# The private button starts hidden in the old markup; show it only after
# server authorization. No owner setup UI remains anywhere in the public HTML.
s=s.replace("    host.hidden=false;","    host.hidden=false;$('kaAdmin').hidden=false;")
p.write_text(s)
assert 'id="kaAdmin"' not in Path("public/index.html").read_text()
assert 'kaOwnerSetup' not in s
assert 'privateActions=Path(__file__)' in Path("accounts.py").read_text()
if shutil.which("node"):subprocess.run(["node","--check","public/accounts.js"],check=True)
print("KARMA private owner panel: no public markup or activation controls",flush=True)
