(() => {
  'use strict';
  const $ = (id) => document.getElementById(id),
    d = $('kxDialog'),
    body = $('kxBody'),
    status = $('kxStatus'),
    hosted = () => window.KARMA_ACCOUNTS_HOSTED === true,
    preview = () => !hosted() && window.KARMA_LOCAL_PREVIEW === true,
    active = () => window.KarmaAccounts?.active();
  let view = 'codes',
    state = {},
    step = 0,
    answers = [],
    busy = false,
    tutorialIntro = true;
  const lessons = [
    [
      'Ant stalo yra 7♠. Kurią kortą gali mesti?',
      '7♠',
      ['9♣', '5♥', '4♦'],
      0,
      'Gali mesti tokios pačios arba didesnės vertės kortą.',
    ],
    [
      'Ant stalo yra A♠. Kuri speciali korta leidžia iš naujo pradėti vertes?',
      'A♠',
      ['5♥', '2♣', '7♦'],
      1,
      '2 metama ant bet kurios kortos. Po jos vėl tinka bet kuri korta.',
    ],
    [
      'Kuri korta priverčia kitą žaidėją pasiimti krūvą ir praleisti ėjimą?',
      '8♠',
      ['9♣', '3♥', '5♦'],
      1,
      '3 perduoda esamą krūvą kitam žaidėjui ir praleidžia jo ėjimą.',
    ],
    [
      'Kuri korta užverčia krūvą?',
      '9♠',
      ['10♥', '5♣', '7♦'],
      0,
      '10 pašalina krūvą. Keturių vienodų kortų seka taip pat ją pašalina.',
    ],
    [
      'Neturi tinkamos rankos kortos. Ką gali daryti?',
      'K♠',
      ['Mesti 4', 'Praleisti savo noru', 'Pasiimti krūvą'],
      2,
      'Pasiėmęs krūvą tęsi žaidimą per kitą savo ėjimą.',
    ],
    [
      'Kaladė ir ranka tuščios. Ką žaidi toliau?',
      '♠',
      ['Užverstas iš karto', 'Atverstas po vieną', 'Pasiimi visas stalo kortas'],
      1,
      'Pirmiausia žaidi atverstas, paskui aklai po vieną užverstą kortą. Tikslas – atsikratyti kortų.',
    ],
  ];
  const E = (tag, text, cls) => {
      const e = document.createElement(tag);
      if (text != null) e.textContent = text;
      if (cls) e.className = cls;
      if (cls === 'kxCode') e.setAttribute('data-no-i18n', '');
      return e;
    },
    btn = (label, fn, primary = false) => {
      const b = E('button', label, 'kaBtn' + (primary ? ' primary' : ''));
      b.type = 'button';
      b.onclick = fn;
      return b;
    };
  const msg = (t) => (status.textContent = t);
  const append = (...e) => body.append(...e);
  function field(label, id, opts = {}) {
    const l = E('label', label),
      i = E('input');
    i.id = id;
    Object.assign(i, opts);
    l.append(i);
    return l;
  }
  function code(raw) {
    const c = String(raw || '')
      .trim()
      .toUpperCase();
    if (!/^[A-Z0-9_-]{4,20}$/.test(c)) throw Error('Kodas: 4–20 A–Z, 0–9, _ arba - simbolių.');
    return c;
  }
  const local = () => {
    try {
      return JSON.parse(localStorage.getItem('karma_codes_demo_v1')) || {};
    } catch (_) {
      return {};
    }
  };
  function save(s) {
    localStorage.setItem('karma_codes_demo_v1', JSON.stringify(s));
  }
  function localState() {
    const s = local();
    return {
      code: s.code || '',
      invited: s.invited || 0,
      rewarded: s.rewarded || 0,
      reward: 2500,
      limit: 10,
      admin: true,
      items: [
        ...window.TrojkeDemo.getStore().map((x) => ({ id: x.id, title: x.title })),
        { id: 'avatar:A09', title: 'Royal Joker · avataras' },
        { id: 'title:pass-legacy', title: 'LEGACY KEEPER · titulas' },
        { id: 'title:pass-royal', title: 'ROYAL JOKER · titulas' },
      ],
      promos: Object.entries(s.promos || {}).map(([code, p]) => ({
        code,
        used: p.used ? 1 : 0,
        maxUses: p.uses,
        expires: p.expires,
      })),
      tutorial: window.KarmaPlayerLocal.done(),
    };
  }
  async function request(op, data = {}) {
    if (active()) {
      const r = await fetch('/api/accounts/codes', {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json' },
        cache: 'no-store',
        body: JSON.stringify({ op, ...data }),
      });
      const j = await r.json();
      if (!r.ok) throw Error(j.error || 'Veiksmas nepavyko');
      window.KarmaAccounts.receive(j.account);
      return j.state;
    }
    if (!preview()) throw Error('Prisijunk prie paskyros.');
    const s = local();
    s.promos ||= {};
    if (op === 'create') {
      const c = code(data.code);
      if (s.code || c === 'KARMADEMO' || s.promos[c])
        throw Error('Kodas jau naudojamas arba jau turi savo kodą.');
      s.code = c;
    } else if (op === 'promo') {
      const c = code(data.code);
      if (c === s.code || c === 'KARMADEMO' || s.promos[c]) throw Error('Kodas jau naudojamas.');
      if (
        !Number.isInteger(data.bank) ||
        data.bank < 0 ||
        data.bank > 100000 ||
        !Number.isInteger(data.credits) ||
        data.credits < 0 ||
        data.credits > 100 ||
        !Number.isInteger(data.days) ||
        data.days < 1 ||
        data.days > 365 ||
        !Number.isInteger(data.uses) ||
        data.uses < 1 ||
        data.uses > 100000 ||
        (!data.bank && !data.credits && !data.skin)
      )
        throw Error('Neteisingi apdovanojimai arba limitai.');
      s.promos[c] = { ...data, expires: Math.floor(Date.now() / 1000) + data.days * 86400 };
    } else if (op === 'redeem') {
      const c = code(data.code);
      if (c === s.code) throw Error('Savo kodo naudoti negalima.');
      const p = c === 'KARMADEMO' ? { bank: 1000, credits: 1 } : s.promos[c];
      if (!p) throw Error('Kodas nerastas.');
      if (p.expires && p.expires <= Date.now() / 1000) throw Error('Kodas nebegalioja.');
      if (!window.KarmaPlayerLocal.grant('PROMO:' + c, p))
        throw Error('Kodas jau panaudotas arba balanso riba pasiekta.');
      if (s.promos[c]) s.promos[c].used = true;
    } else if (op === 'simulate') {
      if (!s.code || (s.invited || 0) >= 10) throw Error('Sukurk kodą arba pasiektas limitas.');
      s.invited = (s.invited || 0) + 1;
    } else if (op === 'qualify') {
      if ((s.rewarded || 0) >= (s.invited || 0)) throw Error('Nėra laukiančių pakvietimų.');
      if (!window.KarmaPlayerLocal.grant('REF:' + (s.rewarded || 0), { bank: 2500 }))
        throw Error('Atlygis jau atsiimtas.');
      s.rewarded = (s.rewarded || 0) + 1;
    } else if (op === 'tutorial') {
      if (!window.KarmaPlayerLocal.done() && !window.KarmaPlayerLocal.grant('TUTORIAL', { bank: 1000 }))
        throw Error('Atlygio gauti nepavyko.');
    }
    save(s);
    return localState();
  }
  async function perform(op, data, success) {
    if (busy) return;
    busy = true;
    msg('…');
    try {
      state = await request(op, data);
      if (view === 'codes') renderCodes();
      msg(success || 'Atlikta.');
      return true;
    } catch (e) {
      msg(e.message);
      return false;
    } finally {
      busy = false;
    }
  }
  function renderCodes() {
    body.replaceChildren();
    if (!active() && !preview()) {
      append(
        E('p', 'Prisijunk, kad galėtum panaudoti arba susikurti kodą.'),
        btn(
          'Prisijungti',
          () => {
            d.close();
            window.KarmaAccounts.open();
          },
          true,
        ),
      );
      return;
    }
    if (preview())
      append(
        E(
          'p',
          'WEB TESTAVIMAS · kodai ir pakvietimai saugomi tik šiame įrenginyje. Demo kodas: KARMADEMO.',
          'kxNote',
        ),
      );
    const redeem = E('section', null, 'kxBox kaForm');
    redeem.append(
      E('strong', 'REDEEM · Panaudoti kodą'),
      field('Dovanų arba pakvietimo kodas', 'kxCode', {
        maxLength: 20,
        autocomplete: 'off',
        placeholder: 'KARMADEMO',
      }),
      btn('Panaudoti', () => perform('redeem', { code: $('kxCode').value }, 'Kodas panaudotas.'), true),
    );
    append(redeem);
    const own = E('section', null, 'kxBox kaForm');
    own.append(
      E('strong', 'MANO KODAS'),
      E(
        'p',
        'Abiem po 2 500 ◆, kai naujokas užbaigia 5 tinkamas viešas arba automatinio Ranked žaidimo partijas su bent 3 skirtingais varžovais. Iki 10 pakviestų žaidėjų.',
      ),
    );
    if (state.code) {
      own.append(
        E('div', state.code, 'kxCode'),
        btn('Kopijuoti kodą', async () => {
          try {
            await navigator.clipboard.writeText(state.code);
            msg('Kodas nukopijuotas.');
          } catch (_) {
            msg('Pažymėk ir nukopijuok kodą rankiniu būdu.');
          }
        }),
      );
    } else
      own.append(
        field('Sukurk savo unikalų kodą', 'kxOwn', {
          maxLength: 20,
          autocomplete: 'off',
          placeholder: 'EDVINAS',
        }),
        btn(
          'Sukurti kodą',
          () => perform('create', { code: $('kxOwn').value }, 'Asmeninis kodas sukurtas.'),
          true,
        ),
      );
    const stats = E('div', null, 'kxStats');
    for (const [v, t] of [
      [state.invited || 0, 'Panaudojo'],
      [state.rewarded || 0, 'Įvykdė'],
      [(state.rewarded || 0) * 2500 + ' ◆', 'Uždirbta'],
    ]) {
      const card = E('div');
      card.append(E('b', v), E('small', t));
      stats.append(card);
    }
    own.append(stats, E('p', 'Savo kodo naudoti negalima. Vienas naujokas – vienas kvietėjas.'));
    if (state.registered)
      own.append(
        E(
          'p',
          state.paid
            ? 'Tavo pakvietimo dovana atsiimta.'
            : `Tavo progresas: ${Math.min(5, state.progress)}/5 partijų · ${Math.min(3, state.opponents)}/3 varžovų`,
        ),
      );
    if (preview() && state.code)
      own.append(
        btn('TEST · imituoti panaudojimą', () => perform('simulate', {}, 'Imituotas naujas žaidėjas.')),
        btn('TEST · imituoti 5 tinkamas partijas', () => perform('qualify', {}, 'Pridėta 2 500 ◆.')),
      );
    append(own);
    if (state.admin) {
      const admin = E('details', null, 'kxBox kaForm');
      admin.append(
        E('summary', 'ADMIN · kurti dovanų kodą'),
        field('Kodas', 'kxPromo', { maxLength: 20 }),
        field('Žetonai', 'kxBank', { type: 'number', value: '1000', min: 0, max: 100000 }),
        field('Kreditai', 'kxCredits', { type: 'number', value: '0', min: 0, max: 100 }),
        field('Galiojimas (dienomis)', 'kxDays', { type: 'number', value: '7', min: 1, max: 365 }),
        field('Panaudojimų limitas', 'kxUses', { type: 'number', value: '100', min: 1, max: 100000 }),
      );
      const select = E('select');
      select.id = 'kxSkin';
      select.append(new Option('Be skino', ''), ...(state.items || []).map((x) => new Option(x.title, x.id)));
      const l = E('label', 'Kosmetika / avataras / titulas');
      l.append(select);
      admin.append(
        l,
        btn(
          'Sukurti dovanų kodą',
          () =>
            perform(
              'promo',
              {
                code: $('kxPromo').value,
                bank: Number($('kxBank').value),
                credits: Number($('kxCredits').value),
                days: Number($('kxDays').value),
                uses: Number($('kxUses').value),
                skin: select.value,
              },
              'Dovanų kodas sukurtas.',
            ),
          true,
        ),
      );
      for (const p of state.promos || [])
        admin.append(
          E('p', `${p.code} · ${p.used}/${p.maxUses} · ${new Date(p.expires * 1000).toLocaleDateString()}`),
        );
      append(admin);
    }
  }
  function renderTutorialIntro() {
    body.replaceChildren();
    append(E('p', 'Trumpai sužinok, kaip veikia KARMA, o tada galėsi viską išbandyti pats.', 'introLead'));
    const wrap = E('div', null, 'karmaTutorialIntro');
    const pts = E('div', null, 'karmaTutorialPoints');
    [
      ['TIKSLAS', 'Atsikratyk visų savo kortų greičiau už kitus žaidėjus.'],
      [
        'KAIP MESTI KORTĄ',
        'Pasirink kortą savo rankoje ir spausk „Mesti kortą“. Gali mesti tokios pačios arba didesnės vertės kortą.',
      ],
      [
        'SVARBIAUSIOS SPECIALIOS KORTOS',
        '2 – pradeda vertes iš naujo. 3 – kitas žaidėjas pasiima krūvą ir praleidžia ėjimą. 10 – sudegina visą krūvą.',
      ],
      ['JEI NETURI ĖJIMO', 'Jeigu neturi tinkamos kortos, pasiimk visą krūvą.'],
      [
        'ŽAIDIMO PABAIGA',
        'Kai baigiasi rankos ir kaladės kortos, žaidi stalo kortomis: pirmiausia atverstomis, paskui po vieną užversta aklai.',
      ],
    ].forEach(([h, t]) => {
      const c = E('div', null, 'karmaTutorialPoint');
      c.append(E('b', h), E('span', t));
      pts.append(c);
    });
    wrap.append(pts);
    const start = E('div', null, 'karmaTutorialStart');
    start.append(
      btn(
        'Pradėti mokymą',
        () => {
          tutorialIntro = false;
          step = 0;
          msg('');
          renderLesson();
        },
        true,
      ),
    );
    wrap.append(start);
    append(wrap);
  }
  function renderLesson() {
    body.replaceChildren();
    if (tutorialIntro) {
      renderTutorialIntro();
      return;
    }
    if (step >= lessons.length) {
      append(
        E('div', '♛', 'kxFinish'),
        E('strong', 'Apmokymas baigtas!'),
        E('p', 'Dabar esi pasiruošęs žaisti. Už pirmą užbaigimą – 1 000 ◆.'),
        btn(
          'Užbaigti apmokymą',
          async () => {
            if (hosted() && !active()) {
              body.replaceChildren(
                E('strong', 'Apmokymas užbaigtas'),
                E('p', 'Prisijunk ir pakartok apmokymą, kad gautum paskyros apdovanojimą.'),
                btn(
                  'Grįžti į meniu',
                  () => {
                    d.close();
                    document.getElementById('modal')?.classList.remove('visible');
                  },
                  true,
                ),
              );
              return;
            }
            if (await perform('tutorial', { answers }, 'Apmokymas užbaigtas. Dovana suteikiama tik kartą.')) {
              body.replaceChildren(
                E('strong', 'Apmokymas užbaigtas'),
                E('p', 'Ačiū, kad žaidi KARMA!'),
                btn(
                  'Grįžti į meniu',
                  () => {
                    d.close();
                    document.getElementById('modal')?.classList.remove('visible');
                  },
                  true,
                ),
              );
            }
          },
          true,
        ),
      );
      return;
    }
    const [q, pile, opts, correct, explain] = lessons[step];
    append(
      E('p', `${step + 1} / ${lessons.length} · MOKOMOJI UŽDUOTIS`, 'kxNote'),
      E('div', pile, 'kxCard'),
      E('strong', q),
    );
    const row = E('div', null, 'kxChoices');
    opts.forEach((v, i) => {
      const b = btn(v, () => {
        if (i !== correct) {
          msg('Bandyk dar kartą. ' + explain);
          return;
        }
        answers.push(i);
        row.querySelectorAll('button').forEach((x) => (x.disabled = true));
        b.classList.add('kxCorrect');
        msg(explain);
        append(
          btn(
            'Tęsti ›',
            () => {
              step++;
              msg('');
              renderLesson();
            },
            true,
          ),
        );
      });
      row.append(b);
    });
    append(row);
  }
  async function open(which) {
    if (busy) return;
    view = which;
    msg('');
    $('kxTitle').textContent = which === 'codes' ? 'Aktyvavimo kodai' : 'Kaip žaisti';
    if (!d.open) d.showModal();
    if (which === 'tutorial') {
      tutorialIntro = true;
      step = 0;
      answers = [];
      renderLesson();
      return;
    }
    body.replaceChildren(E('p', 'Įkeliama…'));
    busy = true;
    try {
      state = active() || preview() ? await request('state') : {};
      renderCodes();
    } catch (e) {
      body.replaceChildren();
      msg(e.message);
    } finally {
      busy = false;
    }
  }
  $('kxClose').onclick = () => d.close();
  d.addEventListener('karma-header-back', e => {
    if (busy) { e.preventDefault(); return; }
    if (view === 'tutorial' && !tutorialIntro) { e.preventDefault(); if (step > 0) step--; else tutorialIntro = true; answers = answers.slice(0, step); msg(''); renderLesson(); }
  });
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-kx-open]');
    if (!b) return;
    const parent = b.closest('dialog');
    // Keep the originating dialog mounted so the header back button can return to it.
    open(b.dataset.kxOpen);
  });
  window.KarmaPlayer = { open };
})();
