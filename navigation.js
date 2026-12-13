(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const nav = $('karmaBottomNav'), app = nav?.closest('.app'), modal = $('modal');
  if (!nav || !app || !modal) return;
  const copy = {
    lt: {menu:'Meniu',ranked:'Ranked',play:'Žaisti',shop:'Parduotuvė',profile:'Profilis',navigation:'Pagrindinė navigacija',online:'Žaidimas online'},
    en: {menu:'Home',ranked:'Ranked',play:'Play',shop:'Shop',profile:'Profile',navigation:'Main navigation',online:'Play online'},
    ru: {menu:'Меню',ranked:'Рейтинг',play:'Играть',shop:'Магазин',profile:'Профиль',navigation:'Основная навигация',online:'Играть онлайн'}
  };
  const tr = () => copy[window.KarmaI18n?.language || document.documentElement.lang] || copy.lt;
  const on = id => !!$(id)?.classList.contains('on');
  const visible = () => modal.classList.contains('visible');
  const queueBusy = () => !!$('rankedCancelMatch') && !$('rankedCancelMatch').hidden;
  const lobby = () => !!$('onlineMainForm')?.hidden;
  const buttons = [...nav.querySelectorAll('button[data-destination]')];
  function sync() {
    const profile = visible() && modal.classList.contains('profileModal');
    const activeGame = on('game') || on('onlineGame');
    const hub = on('onlineHub');
    const allowed = !activeGame && (on('menu') || (hub && !lobby() && !queueBusy())) && (!visible() || profile) && (!hub || $('publicRoomsModal')?.hidden !== false);
    nav.hidden = !allowed;
    app.classList.toggle('karmaNavVisible', allowed);
    const current = profile ? (modal.classList.contains('collectionShopModal') ? 'shop' : 'profile') : hub ? ($('onlineRankedMode')?.getAttribute('aria-pressed') === 'true' ? 'ranked' : 'play') : 'menu';
    const labels = tr();
    nav.setAttribute('aria-label', labels.navigation);
    for (const b of buttons) {
      const dest = b.dataset.destination;
      b.querySelector('.navLabel').textContent = labels[dest];
      if (dest === current) b.setAttribute('aria-current','page'); else b.removeAttribute('aria-current');
    }
  }
  function closePanel() { if (visible()) $('modalCloseX')?.click(); }
  function home() {
    closePanel();
    if (on('onlineHub')) document.querySelector('#onlineHub [data-online="goBack"]')?.click();
  }
  function openPlay() {
    home();
    $('quick')?.click();

  }
  nav.addEventListener('click', e => {
    const b = e.target.closest('button[data-destination]');
    if (!b || nav.hidden || on('game') || on('onlineGame')) return;
    const dest = b.dataset.destination;
    if (dest === 'menu') home();
    if (dest === 'ranked') {
      closePanel();
      if (window.KarmaAccounts?.hosted && !window.KarmaAccounts.ready()) { $('multiplayer')?.click(); return; }
      window.TrojkeOnline?.openRanked();
    }
    if (dest === 'play') openPlay();
    if (dest === 'shop') { home(); $('karmaShop')?.click(); }
    if (dest === 'profile') { home(); $('openProfile')?.click(); }
    sync();
  });
  const observer = new MutationObserver(sync);
  for (const id of ['menu','game','onlineHub','onlineGame','modal','onlineMainForm','rankedCancelMatch','onlineRankedMode','publicRoomsModal']) {
    const n = $(id); if (n) observer.observe(n,{attributes:true,attributeFilter:['class','hidden','aria-pressed']});
  }
  window.addEventListener('karma-language-changed',sync);
  sync();
})();
