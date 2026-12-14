(()=>{'use strict';const $=id=>document.getElementById(id);
const hash=location.hash.slice(1),[kind,token]=hash.split(':');
if(token)history.replaceState(null,'',location.pathname);
const confirm=!!token&&['verify','reset'].includes(kind),purpose=confirm?kind:(kind==='verify-request'?'verify':'reset');
$('title').textContent=purpose==='verify'?'Patvirtink el. paštą':'Atkurk slaptažodį';
$('info').textContent=confirm?(purpose==='verify'?'Patvirtink, kad šis el. paštas priklauso tavo paskyrai.':'Pasirink naują slaptažodį.'):(purpose==='verify'?'Atsiųsime nuorodą į tavo KARMA paskyros el. paštą.':'Įvesk patvirtintą paskyros el. paštą. Google paskyroms naudok Google prisijungimą.');
$('emailLabel').hidden=confirm||purpose==='verify';$('email').required=!$('emailLabel').hidden;
$('passwordLabel').hidden=$('repeatLabel').hidden=!(confirm&&purpose==='reset');$('password').required=$('repeat').required=!$('passwordLabel').hidden;
$('submit').textContent=confirm?'Patvirtinti':'Siųsti nuorodą';
$('form').addEventListener('submit',async e=>{e.preventDefault();if($('submit').disabled)return;
if(!$('passwordLabel').hidden&&$('password').value!==$('repeat').value){$('status').textContent='Slaptažodžiai nesutampa.';return;}
$('submit').disabled=true;$('status').textContent='Tikrinama…';
try{const r=await fetch('/api/accounts/email/'+(confirm?'confirm':'request'),{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json'},body:JSON.stringify({purpose,token:confirm?token:undefined,email:$('email').value,password:confirm&&purpose==='reset'?$('password').value:undefined})});
if(!r.ok)throw Error(r.status===401?'Pirmiausia prisijunk prie savo KARMA paskyros.':r.status===429?'Per daug bandymų.':'Veiksmas nepavyko arba nuoroda nebegalioja.');
$('form').hidden=true;$('status').textContent=confirm?(purpose==='verify'?'El. paštas patvirtintas.':'Slaptažodis pakeistas. Prisijunk iš naujo.'):'Jeigu paskyra tinkama, laiškas bus išsiųstas. Patikrink ir šlamšto aplanką.';
}catch(e){$('status').textContent=e.message;}finally{$('password').value=$('repeat').value='';$('submit').disabled=false;}});
})();