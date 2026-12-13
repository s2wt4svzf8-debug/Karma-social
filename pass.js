(() => {
  'use strict';
  const C = window.KarmaPassCatalog,
    L = window.KarmaPassLocal,
    $ = (id) => document.getElementById(id),
    dialog = $('kpDialog'),
    body = $('kpBody');
  const ms = C.duration * 86400000,
    max = C.rows.length * C.step;
  const season = () => Math.max(0, Math.floor((Date.now() - C.epoch) / ms));
  const normalize = (raw) =>
    raw?.season === season()
      ? {
          season: season(),
          xp: Math.max(0, Math.min(max, Number(raw.xp) || 0)),
          premium: raw.premium === true,
          claimed: Array.isArray(raw.claimed) ? raw.claimed.filter((x) => typeof x === 'string') : [],
        }
      : { season: season(), xp: 0, premium: false, claimed: [] };
  const hosted = () => window.KARMA_ACCOUNTS_HOSTED === true,
    signed = () => window.KarmaAccounts?.active(),
    preview = () => window.KARMA_LOCAL_PREVIEW === true && !hosted() && !signed();
  const get = () => normalize(signed() ? window.KarmaAccounts.get()?.profile?.pass : L.get());
  const lang = () => window.KarmaI18n?.language || 'lt';
  const tr = (lt, en, ru) => ({ lt, en, ru })[lang()] || lt;
  const esc = (s) =>
    String(s).replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
  const label = (r) =>
    r.type === 'bank'
      ? `${r.value.toLocaleString('lt-LT')} ◆`
      : r.type === 'credits'
        ? `${r.value} ◈`
        : r.type === 'skin'
          ? C.items.find((x) => x.id === r.value)?.title
          : r.type === 'avatar'
            ? 'ROYAL JOKER'
            : C.titles[r.value]?.title;
  const art = (r) =>
    r.type === 'skin' && r.value === 'pass-back-legacy'
      ? '<img src="./assets/cards/legacy.svg" alt="">'
      : r.type === 'avatar'
        ? '<img class="kpAvatar" src="./assets/avatars/legacy-joker.svg" alt="">'
        : `<span class="kpIcon">${r.type === 'bank' ? '◆' : r.type === 'credits' ? '◈' : r.type === 'title' ? '♛' : r.value.includes('table') ? '▦' : '◇'}</span>`;
  function paint() {
    const p = get();
    $('kpMini').textContent = `${Math.floor(p.xp / C.step)} / 30`;
  }
  function render(keep = false) {
    const pos = keep ? body.scrollTop : 0,
      p = get(),
      lvl = Math.floor(p.xp / C.step),
      next = Math.max(0, Math.ceil((C.epoch + (p.season + 1) * ms - Date.now()) / 86400000));
    const reward = (row, track) => {
      const r = row[track],
        key = track + ':' + row.level,
        claimed = p.claimed.includes(key),
        allowed = lvl >= row.level && (track === 'free' || p.premium) && (!hosted() || signed());
      return `<div class="kpReward ${track}">${art(r)}<b>${esc(label(r))}</b><button type="button" class="kaBtn ${allowed && !claimed ? 'primary' : ''}" data-kp-claim="${key}" ${!allowed || claimed ? 'disabled' : ''}>${claimed ? '✓ ' + tr('Atsiimta', 'Claimed', 'Получено') : allowed ? tr('Atsiimti', 'Claim', 'Получить') : '🔒 ' + tr('Užrakinta', 'Locked', 'Закрыто')}</button></div>`;
    };
    const options = preview()
      ? window.TrojkeDemo.getStore()
          .map((x) => `<option value="${esc(x.id)}">${esc(x.title)}</option>`)
          .join('')
      : '';
    body.innerHTML = `<div class="kpHero"><small>SEASON ${String(p.season + 1).padStart(2, '0')} · ${next} ${tr('d. liko', 'days left', 'дн. осталось')}</small><strong>THE JOKER’S LEGACY</strong><small>${lvl} / 30 · ${p.xp} / ${max} PASS XP</small><div class="kpBar"><span style="width:${(100 * p.xp) / max}%"></span></div><small>${lvl === 30 ? tr('Visi etapai atrakinti', 'All tiers unlocked', 'Все этапы открыты') : `${p.xp % C.step} / ${C.step} XP`}</small></div><button class="kaBtn primary" id="kpPremium" type="button" ${p.premium || (!preview() && !window.KarmaAccounts?.isAdmin?.()) ? 'disabled' : ''}>${p.premium ? '✓ PREMIUM ACTIVE' : 'PREMIUM · 2,99 €' + (preview() ? ' · ' + tr('Išbandyti nemokamai', 'Try free', 'Попробовать бесплатно') : window.KarmaAccounts?.isAdmin?.() ? ' · ADMIN' : '')}</button><p class="kpNote">${tr('Pergalė +100 XP, kita vieta +60 XP. Ranked: +120 / +80 XP.', 'Win +100 XP, other place +60 XP. Ranked: +120 / +80 XP.', 'Победа +100 XP, другое место +60 XP. Ranked: +120 / +80 XP.')}${!p.premium && !preview() ? ' · ' + tr('Mokėjimai dar neįjungti.', 'Payments not enabled.', 'Платежи не включены.') : ''}</p>${hosted() && !signed() ? `<p class="kpNote">${tr('Prisijunk, kad kauptum progresą.', 'Sign in to earn progress.', 'Войдите для прогресса.')}</p>` : ''}${preview() ? `<details class="kpAdmin"><summary>ADMIN · ${tr('Vietinis testavimas', 'Local preview', 'Локальный тест')}</summary><p class="kpNote">${tr('Tik ši naršyklė. Nieko neperduodama paskyrai.', 'This browser only. Not transferred to accounts.', 'Только этот браузер. Не переносится в аккаунт.')}</p><button class="kaBtn" id="kpAddXP" type="button">+ 500 PASS XP</button><button class="kaBtn" id="kpMax" type="button">30 / 30</button><label>◆ <input id="kpBank" type="number" min="0" max="1000000" value="0"></label><label>◈ <input id="kpCredits" type="number" min="0" max="10000" value="0"></label><select id="kpSkin"><option value="">${tr('Nepridėti skino', 'No skin', 'Без скина')}</option><option value="all">${tr('Visi parduotuvės skinai', 'All shop skins', 'Все скины')}</option>${options}</select><button class="kaBtn" id="kpGrant" type="button">${tr('Pridėti nemokamai', 'Grant free', 'Добавить бесплатно')}</button></details>` : ''}<div class="kpCols"><span>FREE</span><span>LVL</span><span>PREMIUM</span></div>${C.rows.map((row) => `<div class="kpRow">${reward(row, 'free')}<span class="kpLevel">${row.level}</span>${reward(row, 'premium')}</div>`).join('')}<p class="kpNote">${tr('Sezonui pasibaigus neatsiimti prizai nebegalios. Jau atsiimti lieka kolekcijoje.', 'Unclaimed rewards expire at season end. Claimed rewards remain.', 'Неполученные награды сгорают; полученные остаются.')}</p>`;
    body.dataset.season = String(p.season);
    body.scrollTop = pos;
    paint();
  }
  let pending = false;
  async function act(e) {
    const btn = e.target.closest('button');
    if (!btn || pending) return;
    const p = get();
    if (btn.dataset.kpClaim) {
      const [track, raw] = btn.dataset.kpClaim.split(':'),
        level = Number(raw),
        row = C.rows[level - 1];
      if (
        !row ||
        !['free', 'premium'].includes(track) ||
        p.claimed.includes(btn.dataset.kpClaim) ||
        p.xp < level * C.step ||
        (track === 'premium' && !p.premium)
      )
        return;
      if (signed()) {
        pending = true;
        try {
          await window.KarmaAccounts.change('pass_claim', { season: p.season, track, level }, () =>
            render(true),
          );
        } finally {
          pending = false;
        }
      } else if (preview()) {
        p.claimed.push(btn.dataset.kpClaim);
        if (L.reward(p, row[track])) render(true);
      }
      return;
    }
    if (btn.id === 'kpPremium') {
      if (preview()) {
        p.premium = true;
        L.put(p);
        render(true);
      } else if (signed() && window.KarmaAccounts?.isAdmin?.()) {
        pending = true;
        try {
          await window.KarmaAccounts.change('pass_admin', { season: p.season }, () => render(true));
        } finally {
          pending = false;
        }
      }
      return;
    }
    if (!preview()) return;
    if (btn.id === 'kpAddXP' || btn.id === 'kpMax') {
      p.xp = btn.id === 'kpMax' ? max : Math.min(max, p.xp + 500);
      L.put(p);
      render(true);
      body.querySelector('details').open = true;
    }
    if (btn.id === 'kpGrant') {
      if (L.admin(Number($('kpBank').value), Number($('kpCredits').value), $('kpSkin').value)) {
        window.TrojkeDemo.notify(tr('Pridėta', 'Granted', 'Добавлено'));
        render(true);
        body.querySelector('details').open = true;
      } else window.TrojkeDemo.notify(tr('Neteisingas kiekis', 'Invalid amount', 'Неверное количество'));
    }
  }
  function earned(place, ranked) {
    if (!preview() || !Number.isInteger(place) || place < 1 || place > 4) return;
    const p = get();
    p.xp = Math.min(max, p.xp + (ranked ? (place === 1 ? 120 : 80) : place === 1 ? 100 : 60));
    L.put(p);
    paint();
  }
  function open() {
    render();
    if (!dialog.open) dialog.showModal();
  }
  $('kpLaunch').addEventListener('click', open);
  $('kpClose').addEventListener('click', () => dialog.close());
  body.addEventListener('click', act);
  window.addEventListener('karma-language-changed', () => {
    if (dialog.open) render(true);
    paint();
  });
  window.KarmaPass = { earned, open, paint, get };
  paint();
  setInterval(() => {
    paint();
    if (dialog.open && get().season !== Number(body.dataset.season)) {
      body.dataset.season = get().season;
      render(true);
    }
  }, 1000);
})();
