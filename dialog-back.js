(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const label = () => ({lt:'Atgal',en:'Back',ru:'Назад'}[window.KarmaI18n?.language || document.documentElement.lang] || 'Atgal');
  const pairs = [
    ['skinPreviewDialog','.skinPreviewHeader','skinPreviewClose'],
    ['karmaAccountDialog','.kaHeader','kaClose'],
    ['karmaSocialDialog','.kaHeader','ksClose'],
    ['ksReactionDialog','.kaHeader','ksReactionClose'],
    ['kcDialog','.kaHeader','kcClose'],
    ['karmaRewardsDialog','.kaHeader','krClose'],
    ['kpDialog','.kaHeader','kpClose'],
    ['knDialog','.kaHeader','knClose'],
    ['kxDialog','.kaHeader','kxClose'],
  ];
  function button(header, action, close) {
    if (!header || !close) return;
    const b = document.createElement('button');
    b.type='button'; b.className='karmaHeaderBack karmaNativeBack';
    b.setAttribute('data-no-i18n',''); b.innerHTML='<span aria-hidden="true">‹</span>';
    b.addEventListener('click', () => { if (!close.disabled) action(); });
    header.prepend(b);
    new MutationObserver(() => { b.disabled=close.disabled; }).observe(close,{attributes:true,attributeFilter:['disabled']});
    b.disabled=close.disabled;
  }
  for (const [id,selector,closeId] of pairs) {
    const d=$(id), close=$(closeId);
    if (!d || !close) continue;
    button(d.querySelector(selector), () => {
      if (id==='kcDialog' && !$('kcBack').hidden) { $('kcBack').click(); return; }
      if (!d.dispatchEvent(new Event('karma-header-back',{cancelable:true}))) return;
      close.click();
    }, close);
  }
  const publicClose=document.querySelector('[data-online="closePublicRooms"].publicRoomsClose');
  button($('publicRoomsModal')?.querySelector('.publicRoomsDialogHead'),()=>publicClose.click(),publicClose);
  // An explicit X dismisses the modal flow; Back only dismisses the current layer.
  // Wait for existing close handlers to complete, including their busy-state checks.
  document.addEventListener('click', e => {
    if (!e.isTrusted) return; // Back delegates to a synthetic click, not a full dismissal.
    const close=e.target.closest('button');
    if (!close || close.disabled) return;
    const match=pairs.find(([, ,closeId])=>close.id===closeId);
    const d=match?$(match[0]):close.matches('[data-case-action="close"]:not(.karmaHeaderBack)')?$('kcCasesDialog'):null;
    if (!d?.open) return;
    const parents=[...document.querySelectorAll('dialog[open]')].filter(x=>x!==d);
    setTimeout(() => {
      if (d.open) return;
      for (const parent of parents.reverse()) {
        const x=pairs.find(([id])=>id===parent.id);
        if(x && parent.open) $(x[2])?.click();
      }
      if ($('modal')?.classList.contains('visible')) $('modalCloseX')?.click();
    });
  },true);
  function translate() { for (const b of document.querySelectorAll('.karmaHeaderBack')) { b.setAttribute('aria-label',label()); b.title=label(); } }
  window.addEventListener('karma-language-changed',translate); translate();
})();
