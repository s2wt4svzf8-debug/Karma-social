(()=>{
 const back=document.querySelector('[data-guide-back]'),exit=document.querySelector('[data-guide-exit]');
 let lang='lt';
 try{lang=sessionStorage.getItem('karma.guide.lang')||lang}catch{}
 const words=({lt:['Atgal','Meniu','Uždaryti'],en:['Back','Menu','Close'],ru:['Назад','Меню','Закрыть']})[lang]||['Atgal','Meniu','Uždaryti'];
 back.lastElementChild.textContent=words[0];
 exit.title=words[1];
 exit.setAttribute('aria-label',words[2]+' · '+words[1]);
 if(document.referrer && new URL(document.referrer).origin===location.origin && history.length>1){
   back.addEventListener('click',e=>{
     if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
     e.preventDefault();
     history.back();
   });
 }
})();
