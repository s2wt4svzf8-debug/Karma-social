/* KARMA 1.1.2 RC1: lift, scrub, drag; rules and move submission remain in game engines. */
(() => {
  'use strict';
  let drag = null, peek = null, suppress = null;
  const handSelector = '#hand button[data-zone="hand"],#onlineHand button[data-online-card]';
  const selector = handSelector + ',#myTable button[data-zone],#onlineOwnTable button[data-online-table]';
  const actionFor = (node, screen) => screen.id === 'game'
    ? window.TrojkeDemo?.prepareGesture(node) : window.TrojkeOnline?.prepareGesture(node);
  const ownHand = node => node?.matches(handSelector);
  const eligible = node => node?.isConnected && node.closest('.screen.on') && !node.closest('.karmaDealing') && !node.disabled;
  function clearPeek() {
    if (!peek) return;
    peek.observer.disconnect();
    peek.node.classList.remove('karmaPeekSource');
    peek.ghost.remove();
    peek = null;
  }
  function cloneCard(node) {
    const ghost = node.cloneNode(true), visual = getComputedStyle(node), r = node.getBoundingClientRect();
    ghost.removeAttribute('id');
    ghost.removeAttribute('data-zone');
    ghost.removeAttribute('data-index');
    ghost.removeAttribute('data-online-card');
    ghost.removeAttribute('data-online-table');
    ghost.removeAttribute('data-slot');
    ghost.classList.remove('karmaPeekSource','karmaDragSource');
    ghost.setAttribute('aria-hidden','true');
    ghost.setAttribute('tabindex','-1');
    ghost.style.width = node.offsetWidth + 'px';
    ghost.style.minWidth = node.offsetWidth + 'px';
    ghost.style.height = node.offsetHeight + 'px';
    ghost.style.minHeight = node.offsetHeight + 'px';
    for (const prop of ['background-image','background-color','background-size','background-repeat','background-position','border-color','border-width','border-style','border-radius','padding','color','box-shadow','outline','outline-offset','font-family']) {
      ghost.style.setProperty(prop,visual.getPropertyValue(prop),'important');
    }
    for (const sel of ['.corner','.centerSuit','.lowcorner']) {
      const orig=node.querySelector(sel), copy=ghost.querySelector(sel);
      if(!orig||!copy)continue;
      const style=getComputedStyle(orig);
      for(const prop of ['font-size','font-weight','letter-spacing','line-height','color','visibility','display','flex-direction','align-items']) copy.style.setProperty(prop,style.getPropertyValue(prop),'important');
    }
    ghost.style.left = (r.left + (r.width-node.offsetWidth)/2)+'px';
    ghost.style.top = (r.top + (r.height-node.offsetHeight)/2)+'px';
    return ghost;
  }
  function lift(node) {
    if (peek?.node === node || !eligible(node)) return;
    clearPeek();
    const ghost=cloneCard(node);
    const height=node.offsetHeight;
    ghost.classList.add('karmaPeekGhost');
    ghost.style.setProperty('--peek-rise', Math.round(Math.max(14,Math.min(26,height*.25)))+'px');
    document.body.append(ghost);
    node.classList.add('karmaPeekSource');
    const observer=new MutationObserver(() => {
      if (!node.isConnected || !node.closest('.screen.on')) {
        if(drag?.node === node) cleanup(); else clearPeek();
      }
    });
    observer.observe(node.parentElement,{childList:true});
    peek={node,ghost,observer};
  }
  function cleanup() {
    clearPeek();
    if (!drag) return;
    const d=drag; drag=null;
    d.ghost?.remove();
    d.node.classList.remove('karmaDragSource');
    d.center?.classList.remove('karmaDropReady');
  }
  function position(d,e) {
    d.ghost.style.left=e.clientX-d.ox+'px';
    d.ghost.style.top=e.clientY-d.oy+'px';
  }
  function setCard(d,node,e) {
    const r=node.getBoundingClientRect();
    d.node=node;d.action=actionFor(node,d.screen);d.x=e.clientX;d.y=e.clientY;
    d.ox=e.clientX-r.left-(r.width-node.offsetWidth)/2;
    d.oy=e.clientY-r.top-(r.height-node.offsetHeight)/2;
    lift(node);
  }
  document.addEventListener('pointerdown',e=>{
    if(!e.isPrimary||e.button!==0||drag)return;
    suppress=null;
    const node=e.target.closest(selector);
    if(!eligible(node)){clearPeek();return;}
    const screen=node.closest('.screen.on'), action=actionFor(node,screen), hand=ownHand(node);
    if(!action&&!hand)return;
    const r=node.getBoundingClientRect();
    drag={node,screen,center:screen.querySelector('.centerplay'),action,id:e.pointerId,x:e.clientX,y:e.clientY,
      startX:e.clientX,startY:e.clientY,ox:e.clientX-r.left-(r.width-node.offsetWidth)/2,oy:e.clientY-r.top-(r.height-node.offsetHeight)/2,ghost:null,hand,scrubbed:false};
    if(hand)lift(node);
  },true);
  document.addEventListener('pointermove',e=>{
    const d=drag;
    if(!d){
      if(e.pointerType==='mouse'&&e.buttons===0){
        const node=e.target.closest(handSelector);
        if(eligible(node))lift(node);else clearPeek();
      }
      return;
    }
    if(e.pointerId!==d.id)return;
    if(!d.node.isConnected||!d.screen.classList.contains('on')){cleanup();return;}
    let dx=e.clientX-d.x,dy=e.clientY-d.y;
    if(!d.ghost){
      if(d.hand && Math.abs(dx)>7 && Math.abs(dx)>Math.abs(dy)*1.15){
        const next=document.elementFromPoint(e.clientX,e.clientY)?.closest(handSelector);
        d.scrubbed=true;
        if(next&&next!==d.node&&next.closest('.screen.on')===d.screen&&eligible(next))setCard(d,next,e);
        if(e.cancelable)e.preventDefault();
        return;
      }
      if(!d.hand&&Math.abs(dx)>15&&Math.abs(dx)>Math.abs(dy)*1.25){cleanup();return;}
      if(dy>-12||Math.abs(dy)<Math.abs(dx)*.8)return;
      if(!d.action){d.scrubbed=true;return;}
      clearPeek();
      const ghost=cloneCard(d.node);
      ghost.classList.add('karmaDragGhost');
      document.body.append(ghost);d.ghost=ghost;
      d.node.classList.add('karmaDragSource');
      d.center?.classList.add('karmaDropReady');
      try{d.node.setPointerCapture(e.pointerId);}catch(_){}
    }
    if(e.cancelable)e.preventDefault();
    position(d,e);
  },{capture:true,passive:false});
  document.addEventListener('pointerup',e=>{
    const d=drag;
    if(!d||e.pointerId!==d.id)return;
    if(d.ghost){
      const r=d.center?.getBoundingClientRect(),app=d.screen.getBoundingClientRect(),
        dx=e.clientX-d.x,dy=e.clientY-d.y;
      const inside=e.clientX>=app.left&&e.clientX<=app.right&&e.clientY>=app.top&&e.clientY<=app.bottom;
      const onTable=r&&e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom;
      const flick=dy<=-78&&Math.abs(dy)>=Math.abs(dx)*.8;
      suppress={until:performance.now()+650,screen:d.screen};
      if(e.cancelable)e.preventDefault();
      cleanup();
      if(inside&&(onTable||flick))d.action?.();
    }else{
      if(d.scrubbed){suppress={until:performance.now()+650,screen:d.screen};if(e.cancelable)e.preventDefault();}
      cleanup();
    }
  },true);
  for(const type of ['pointercancel','lostpointercapture'])document.addEventListener(type,e=>{
    if(drag?.id===e.pointerId&&(type==='pointercancel'||e.target===drag.node))cleanup();
  },true);
  document.addEventListener('pointerout',e=>{if(!drag&&e.pointerType==='mouse'&&!e.relatedTarget?.closest?.(handSelector))clearPeek();},true);
  window.addEventListener('blur',cleanup);
  window.addEventListener('resize',cleanup);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)cleanup();});
  document.addEventListener('click',e=>{
    if(suppress&&performance.now()<suppress.until&&e.detail!==0&&e.target.closest(suppress.screen.id==='game'?'#game':'#onlineGame')){
      suppress=null;e.preventDefault();e.stopImmediatePropagation();
    }
  },true);
})();