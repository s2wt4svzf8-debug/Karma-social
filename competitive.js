(() => {
  'use strict';
  const $ = (id) => document.getElementById(id),
    d = $('kcDialog'),
    root = $('kcContent');
  const E = (tag, text, cls) => {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  const rankNames = {
    unranked: 'Nereitinguotas',
    bronze: 'Bronza',
    silver: 'Sidabras',
    gold: 'Auksas',
    emerald: 'Smaragdas',
    ruby: 'Rubinas',
    diamond: 'Deimantinis',
    legend: 'Legenda',
  };
  const fmt = (n) => Number(n).toLocaleString('lt-LT');
  let seq = 0,
    view = 'leaderboard',
    target = null,
    from = null,
    selectedSeason = null;
  function button(t, fn, cls = 'kaBtn') {
    const b = E('button', t, cls);
    b.type = 'button';
    b.onclick = fn;
    return b;
  }
  function title(t) {
    $('kcTitle').textContent = t;
  }
  async function api(op, id, season) {
    const r = await fetch('/api/social', {
      method: 'POST',
      credentials: 'same-origin',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ op, id, season }),
    });
    let a;
    try {
      a = await r.json();
    } catch (_) {
      throw Error('Reikia atnaujinto KARMA serverio.');
    }
    if (!r.ok) throw Error(a.error || 'Nepavyko gauti duomenų.');
    return a;
  }
  function avatar(p) {
    const a = E('span', null, 'kcAvatar');
    a.dataset.frame = p.frame || 'classic';
    if (window.KarmaAvatar) a.innerHTML = window.KarmaAvatar(p.avatar);
    else a.textContent = p.avatar || '🃏';
    return a;
  }
  function playerRow(p) {
    const row = button(
      '',
      () => open('profile', p.id, view === 'season' ? 'season' : 'leaderboard'),
      'kcPlayer',
    );
    row.setAttribute('aria-label', `${p.name} · ${fmt(p.rp)} RP`);
    row.append(E('span', '#' + p.position, 'kcPosition'), avatar(p));
    const info = E('span', null, 'kcInfo');
    info.append(E('strong', p.name), E('small', `${rankNames[p.rank]} · LEVEL ${p.level}`));
    row.append(info, E('b', fmt(p.rp) + ' RP', 'kcRP'));
    return row;
  }
  function renderBoard(data) {
    const me = data.me;
    root.append(E('p', `TOP 100 · ${fmt(data.total)} kvalifikaciją baigę žaidėjai`));
    if (me) {
      const self = E('div', null, 'kcSelf');
      self.append(
        E('small', 'TAVO POZICIJA'),
        E('strong', me.position ? '#' + fmt(me.position) : `${me.rankPlayed} / 5 kvalifikacinių partijų`),
        E('span', fmt(me.rp) + ' RP'),
      );
      root.append(self);
    }
    if (!data.items.length) {
      root.append(
        E('p', 'Reitingas dar tuščias. Sužaisk 5 Ranked partijas, kad patektum į lentelę.', 'kcEmpty'),
      );
      return;
    }
    const list = E('div', null, 'kcList');
    for (const p of data.items) list.append(playerRow(p));
    root.append(list);
  }
  function renderSeason(data) {
    const hero = E('div', null, 'kcSelf');
    hero.append(
      E('small', 'RANKED · SEZONAS'),
      E('strong', data.season),
      E(
        'span',
        data.season === data.current
          ? 'Iki ' + new Date(data.endAt).toLocaleString('lt-LT', { timeZone: 'UTC' }) + ' UTC'
          : 'Sezonas baigtas',
      ),
    );
    root.append(hero);
    const picker = E('select');
    picker.setAttribute('aria-label', 'Sezonas');
    for (const season of [data.current, ...data.past]) {
      const opt = E('option', season);
      opt.value = season;
      opt.selected = season === data.season;
      picker.append(opt);
    }
    picker.onchange = () => {
      selectedSeason = picker.value;
      load();
    };
    root.append(picker);
    const reward = E('div', null, 'kcSection');
    reward.append(
      E('h3', 'Sezono apdovanojimas'),
      E(
        'p',
        '5 000 žetonų + SEASON GOLD titulas. Reikia bent 5 Ranked partijų ir 400 sezono RP sezono pabaigoje.',
      ),
      E(
        'p',
        'Bendras RP ir pasiekimai nesikeičia. Kiekvieną UTC kalendorinį mėnesį sezono RP prasideda nuo 0.',
      ),
    );
    if (data.claimed) reward.append(E('strong', 'Atlygis atsiimtas'));
    else if (data.eligible) {
      const claim = button(
        'Atsiimti apdovanojimą',
        async () => {
          claim.disabled = true;
          try {
            const result = await api('season_claim', null, data.season);
            window.KarmaAccounts?.receive(result.account);
            load();
          } catch (e) {
            $('kcStatus').textContent = e.message;
            claim.disabled = false;
          }
        },
        'kaBtn primary',
      );
      reward.append(claim);
    }
    root.append(reward);
    renderBoard(data);
  }
  function renderProfile(data) {
    const p = data.player;
    const hero = E('div', null, 'kcHero');
    hero.append(
      avatar(p),
      E('strong', p.name),
      ...(p.title ? [E('small', p.title)] : []),
      E('span', `${rankNames[p.rank]} · ${fmt(p.rp)} RP`),
    );
    root.append(hero);
    const stats = E('div', null, 'kcStats');
    for (const [v, t] of [
      [p.level, 'LEVEL'],
      [p.winRate == null ? '—' : p.winRate + '%', 'Ranked pergalių %'],
      [p.rankPlayed, 'Ranked partijos'],
      [p.casualPlayed, 'Paprastos partijos'],
      [p.casualWins, 'Paprastos pergalės'],
      [p.achievements.length, 'Pasiekimai'],
    ]) {
      const e = E('div');
      e.append(E('b', v), E('small', t));
      stats.append(e);
    }
    root.append(stats);
    if (p.achievements.length) {
      const a = E('div', null, 'kcSection');
      a.append(E('h3', 'Pasiekimai'));
      const names = new Map((window.TrojkeDemo?.getAchievements?.() || []).map((x) => [x.id, x.title]));
      const tags = E('div', null, 'kcTags');
      for (const id of p.achievements) tags.append(E('span', names.get(id) || id));
      a.append(tags);
      root.append(a);
    }
    if (data.relationship !== 'self') {
      const h = E('div', null, 'kcSection');
      h.append(
        E('h3', 'Tarpusavio rezultatai'),
        E('p', 'Skaičiuojama, kas užėmė aukštesnę vietą. Duomenys kaupiami nuo v1.0.20.'),
      );
      for (const mode of ['casual', 'ranked']) {
        const r = data.head.find((x) => x.mode === mode) || { ahead: 0, behind: 0 };
        const line = E('div', null, 'kcVersus');
        line.append(
          E('span', mode === 'ranked' ? 'RANKED' : 'Paprastos'),
          E('strong', `${r.ahead} : ${r.behind}`),
          E('small', 'Tu : varžovas'),
        );
        h.append(line);
      }
      root.append(h);
    }
  }
  function renderRef(r) {
    const card = E('div', null, 'kcSelf');
    card.append(
      E('small', 'APDOVANOJIMAS ABIEM'),
      E('strong', fmt(r.reward) + ' ◆'),
      E('p', 'Draugui registruojantis el. paštu reikia įvesti tavo kodą.'),
    );
    root.append(card);
    const code = E('div', r.code, 'kcCode');
    root.append(
      code,
      button('Kopijuoti kodą', async () => {
        try {
          await navigator.clipboard.writeText(r.code);
          $('kcStatus').textContent = 'Kodas nukopijuotas.';
        } catch (_) {
          $('kcStatus').textContent = 'Pažymėk ir nukopijuok kodą rankiniu būdu.';
        }
      }),
    );
    root.append(E('p', `Pakviesta: ${r.invited}/${r.limit} · Apdovanota: ${r.rewarded}`));
    root.append(
      E(
        'p',
        'Reikia 5 užbaigtų viešų arba automatinių Ranked partijų su bent 3 skirtingais prisijungusiais varžovais. Partijos su kvietėju, botais arba pasitraukimais neskaičiuojamos. Vienam kvietėjui – iki 10 registracijų su jo kodu.',
      ),
    );
    if (r.registered)
      root.append(
        E(
          'p',
          r.paid
            ? 'Tavo pakvietimo dovana atsiimta.'
            : `Tavo progresas: ${Math.min(5, r.progress)}/5 partijų · ${Math.min(3, r.opponents)}/3 varžovų`,
        ),
      );
  }
  async function load() {
    const key = ++seq;
    root.replaceChildren();
    $('kcStatus').textContent = '';
    title(
      {
        leaderboard: 'Pasaulinis reitingas',
        profile: 'Žaidėjo profilis',
        referrals: 'Pakviesk draugą',
        season: 'Ranked sezonai',
      }[view],
    );
    $('kcBack').hidden = !from;
    if (!window.KarmaAccounts?.active()) {
      root.append(
        E('p', 'Prisijunk prie KARMA paskyros, kad matytum tikrus serverio duomenis.'),
        button(
          window.KarmaAccounts?.hosted ? 'Prisijungti' : 'Atidaryti KARMA serverį',
          () => {
            d.close();
            window.KarmaAccounts?.open();
          },
          'kaBtn primary',
        ),
      );
      return;
    }
    root.append(E('p', 'Įkeliama…'));
    try {
      const data = await api(view, target, selectedSeason);
      if (key !== seq || !d.open) return;
      root.replaceChildren();
      if (view === 'leaderboard') renderBoard(data);
      else if (view === 'profile') renderProfile(data);
      else if (view === 'season') renderSeason(data);
      else renderRef(data);
    } catch (e) {
      if (key === seq) {
        root.replaceChildren();
        $('kcStatus').textContent = e.message;
      }
    }
  }
  function open(v = 'leaderboard', id = null, back = null) {
    view = v;
    target = id;
    from = back;
    if (!d.open) d.showModal();
    load();
  }
  $('kcClose').onclick = () => d.close();
  $('kcRefresh').onclick = load;
  $('kcBack').onclick = () => open(from || 'leaderboard');
  d.addEventListener('close', () => seq++);
  $('kcRankOpen').onclick = () => open();
  $('kcSeasonOpen').onclick = () => {
    selectedSeason = null;
    open('season');
  };
  window.KarmaCompetitive = {
    open,
    profile: (id) => open('profile', id),
    referrals: () => open('referrals'),
  };
})();
