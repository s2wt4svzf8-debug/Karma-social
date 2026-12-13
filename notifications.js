/* Action inbox: authoritative social state, local read markers, isolated preview. */
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id),
    d = $('knDialog'),
    root = $('knList'),
    bell = $('knLaunch');
  const tr = (lt, en, ru) => ({ lt, en, ru })[window.KarmaI18n?.language] || lt;
  const E = (tag, text, cls) => {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  const active = () => !!window.KarmaAccounts?.active(),
    preview = () => window.KARMA_LOCAL_PREVIEW === true && !window.KARMA_ACCOUNTS_HOSTED && !active();
  const read = (key, fallback) => {
    try {
      return JSON.parse(localStorage.getItem(key)) ?? fallback;
    } catch (_) {
      return fallback;
    }
  };
  const write = (key, value) => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch (_) {}
  };
  const scope = () => (active() ? window.KarmaAccounts.get().id : 'guest');
  const seenKey = () => `karma_notice_seen_v1:${scope()}`;
  const demoKey = 'karma_notice_demo_v1';
  let social = null,
    socialUid = null,
    failed = false,
    filter = 'all',
    lastSignature = '',
    lastScope = '',
    memorySeen = [];
  const seen = () => {
    const key = seenKey();
    if (lastScope !== key) {
      lastScope = key;
      const raw = read(key, []);
      memorySeen = Array.isArray(raw) ? raw.filter((x) => typeof x === 'string') : [];
    }
    return new Set(memorySeen);
  };
  const saveSeen = (ids) => {
    memorySeen = [...ids].slice(-256);
    write(seenKey(), memorySeen);
  };
  function demo() {
    const a = read(demoKey, []);
    return Array.isArray(a)
      ? a
          .filter(
            (x) =>
              x &&
              ['request', 'invite'].includes(x.kind) &&
              typeof x.id === 'string' &&
              typeof x.name === 'string',
          )
          .slice(0, 12)
      : [];
  }
  const action = (fn) => {
    d.close();
    fn();
  };
  function items() {
    const a = [],
      add = (id, kind, title, desc, fn, sim = false) => a.push({ id, kind, title, desc, fn, sim });
    if (active() && socialUid === scope() && social) {
      for (const i of social.invites || [])
        add(
          'invite:' + i.id,
          'invite',
          tr('Kvietimas žaisti', 'Game invitation', 'Приглашение в игру'),
          i.sender?.name || 'KARMA',
          () => action(() => window.KarmaSocial.open('inbox')),
        );
      for (const p of social.incoming || [])
        add(
          'request:' + p.id,
          'request',
          tr('Draugystės užklausa', 'Friend request', 'Запрос в друзья'),
          p.name,
          () => action(() => window.KarmaSocial.open('inbox')),
        );
    }
    if (preview())
      for (const p of demo())
        add(
          'demo:' + p.id,
          p.kind,
          p.kind === 'request'
            ? tr('Draugystės užklausa', 'Friend request', 'Запрос в друзья')
            : tr('Kvietimas žaisti', 'Game invitation', 'Приглашение в игру'),
          p.name,
          () => resolveDemo({ id: 'demo:' + p.id, kind: p.kind, desc: p.name }, true),
          true,
        );
    const pass = window.KarmaPass?.get(),
      C = window.KarmaPassCatalog;
    if (pass && C && (!window.KARMA_ACCOUNTS_HOSTED || active())) {
      let n = 0;
      for (const row of C.rows)
        for (const track of ['free', 'premium'])
          if (
            pass.xp >= row.level * C.step &&
            (track === 'free' || pass.premium) &&
            !pass.claimed.includes(track + ':' + row.level)
          )
            n++;
      if (n)
        add(
          'pass:' + pass.season + ':' + Math.floor(pass.xp / C.step) + ':' + Number(pass.premium),
          'reward',
          tr('KARMA PASS apdovanojimai', 'KARMA PASS rewards', 'Награды KARMA PASS'),
          tr(`${n} laukia atsiėmimo`, `${n} ready to claim`, `Доступно: ${n}`),
          () => action(() => window.KarmaPass.open()),
        );
    }
    const daily = window.TrojkeDemo?.getDaily?.();
    if (daily && (!window.KARMA_ACCOUNTS_HOSTED || active())) {
      const limits = { matches: 2, special: 3, burns: 2, wins: 1 },
        ready = Object.keys(limits).filter(
          (k) => daily.progress?.[k] >= limits[k] && !daily.claimed?.includes(k),
        );
      if (ready.length)
        add(
          'daily:' + daily.day + ':' + ready.join(','),
          'reward',
          tr('Dienos užduotys', 'Daily missions', 'Ежедневные задания'),
          tr(`${ready.length} XP apdovanojimai`, `${ready.length} XP rewards`, `Награды XP: ${ready.length}`),
          () => action(() => window.TrojkeDemo.openDailyQuests()),
        );
    }
    const gift = active()
      ? socialUid === scope()
        ? social?.gift
        : null
      : window.KarmaRewards?.guestStatus?.();
    if (gift && !gift.claimed && gift.day === new Date().toISOString().slice(0, 10))
      add(
        'gift:' + gift.day,
        'reward',
        tr('Kasdienė dovana', 'Daily gift', 'Ежедневный подарок'),
        tr('Tavo dovana paruošta', 'Your gift is ready', 'Твой подарок готов'),
        () => action(() => window.KarmaRewards.open('daily')),
      );
    add(
      'news:1.0.29',
      'news',
      tr('KARMA naujienos', 'KARMA news', 'Новости KARMA'),
      tr(
        'Žaidimo nustatymai išlieka šiame įrenginyje. Prieš paliekant vykstančią internetinę partiją paprašysime patvirtinimo.',
        'This device remembers your game settings. You can now confirm before leaving a live match.',
        'Настройки игры сохраняются на этом устройстве. Перед выходом из сетевого матча появится запрос на подтверждение.',
      ),
      null,
    );
    return a;
  }
  function resolveDemo(p, accept) {
    write(
      demoKey,
      demo().filter((x) => 'demo:' + x.id !== p.id),
    );
    if (accept && p.kind === 'request') {
      const list = read('karma_notice_demo_friends_v1', []);
      write(
        'karma_notice_demo_friends_v1',
        [...new Set([...(Array.isArray(list) ? list : []), p.desc])].slice(-30),
      );
    }
    window.TrojkeDemo.notify(
      accept
        ? tr('Imitacija: priimta', 'Simulation: accepted', 'Имитация: принято')
        : tr('Imitacija: atmesta', 'Simulation: declined', 'Имитация: отклонено'),
    );
    update(true);
  }
  function button(label, fn, cls = 'kaBtn') {
    const b = E('button', label, cls);
    b.type = 'button';
    b.onclick = fn;
    return b;
  }
  function render(a, s) {
    $('knTitle').textContent = tr('Pranešimai', 'Notifications', 'Уведомления');
    $('knClose').setAttribute('aria-label', tr('Uždaryti', 'Close', 'Закрыть'));
    $('knAll').textContent = tr('Visi', 'All', 'Все');
    $('knUnread').textContent = tr('Neskaityti', 'Unread', 'Непрочитанные');
    $('knRead').textContent = tr('Pažymėti perskaitytais', 'Mark all read', 'Прочитать все');
    $('knAll').setAttribute('aria-pressed', String(filter === 'all'));
    $('knUnread').setAttribute('aria-pressed', String(filter === 'unread'));
    $('knRead').disabled = !a.some((i) => !s.has(i.id));
    $('knDemo').hidden = !preview();
    $('knDemoLabel').textContent = tr('Vietinis testavimas', 'Local preview', 'Локальный тест');
    $('knDemoAdd').textContent = tr(
      'Imituoti užklausą ir kvietimą',
      'Simulate request and invite',
      'Имитировать запрос и приглашение',
    );
    $('knDemoNote').textContent = tr(
      'Tik šiame įrenginyje. Tikriems žaidėjams niekas nesiunčiama.',
      'Device only. Nothing is sent to real players.',
      'Только на устройстве. Реальным игрокам ничего не отправляется.',
    );
    $('knStatus').textContent =
      active() && failed
        ? tr(
            'Nepavyko atnaujinti draugų. Rodomi paskutiniai gauti duomenys.',
            'Could not refresh friends. Last received data shown.',
            'Не удалось обновить друзей. Показаны последние данные.',
          )
        : !active()
          ? tr(
              'Tikriems kvietimams reikalinga KARMA paskyra.',
              'Real invitations require a KARMA account.',
              'Для реальных приглашений нужен аккаунт KARMA.',
            )
          : '';
    const friends = preview() ? read('karma_notice_demo_friends_v1', []) : [];
    $('knDemoFriends').textContent =
      Array.isArray(friends) && friends.length
        ? tr('Imituoti draugai: ', 'Simulated friends: ', 'Имитированные друзья: ') + friends.join(', ')
        : '';
    const show = a.filter((i) => filter === 'all' || !s.has(i.id));
    root.replaceChildren();
    if (!show.length)
      root.append(
        E('p', tr('Naujų pranešimų nėra.', 'No new notifications.', 'Нет новых уведомлений.'), 'knEmpty'),
      );
    for (const i of show) {
      const card = E('article', null, 'knCard' + (s.has(i.id) ? '' : ' unread')),
        line = E('div', null, 'knLine'),
        icon = E('span', { invite: '♠', request: '♟', reward: '◆', news: '✦' }[i.kind], 'knIcon'),
        info = E('div', null, 'knInfo');
      info.append(E('strong', i.title), E('small', i.desc));
      line.append(icon, info);
      if (!s.has(i.id)) line.append(E('span', null, 'knDot'));
      card.append(line);
      if (i.sim)
        card.append(
          E(
            'small',
            tr(
              'Imitacija · ne tikras žaidėjas',
              'Simulation · not a real player',
              'Имитация · не реальный игрок',
            ),
            'knSim',
          ),
        );
      const actions = E('div', null, 'knActions');
      if (i.fn)
        actions.append(
          button(
            i.sim ? tr('Priimti', 'Accept', 'Принять') : tr('Atidaryti', 'Open', 'Открыть'),
            () => {
              const x = seen();
              x.add(i.id);
              saveSeen(x);
              i.fn();
              update(true);
            },
            'kaBtn primary',
          ),
        );
      if (i.sim) actions.append(button(tr('Atmesti', 'Decline', 'Отклонить'), () => resolveDemo(i, false)));
      else if (!s.has(i.id))
        actions.append(
          button(tr('Perskaityta', 'Read', 'Прочитано'), () => {
            const x = seen();
            x.add(i.id);
            saveSeen(x);
            update(true);
          }),
        );
      card.append(actions);
      root.append(card);
    }
  }
  function update(force = false) {
    const a = items(),
      s = seen();
    if (active() && socialUid === scope() && social && !failed) {
      const pending = new Set(a.map((i) => i.id));
      let changed = false;
      for (const id of s)
        if ((id.startsWith('request:') || id.startsWith('invite:')) && !pending.has(id)) {
          s.delete(id);
          changed = true;
        }
      if (changed) saveSeen(s);
    }
    const n = a.filter((i) => !s.has(i.id)).length;
    const badge = $('knBadge');
    badge.hidden = !n;
    badge.textContent = n > 99 ? '99+' : String(n);
    bell.setAttribute('aria-label', tr('Pranešimai', 'Notifications', 'Уведомления') + ` (${n})`);
    const sig = JSON.stringify([
      scope(),
      a.map((i) => [i.id, i.desc, s.has(i.id)]),
      filter,
      failed,
      window.KarmaI18n?.language,
    ]);
    if (d.open && (force || sig !== lastSignature)) {
      lastSignature = sig;
      render(a, s);
    }
  }
  function open() {
    filter = 'all';
    if (!d.open) d.showModal();
    update(true);
    window.KarmaSocial?.refresh();
  }
  bell.onclick = open;
  $('knClose').onclick = () => d.close();
  $('knAll').onclick = () => {
    filter = 'all';
    update(true);
  };
  $('knUnread').onclick = () => {
    filter = 'unread';
    update(true);
  };
  $('knRead').onclick = () => {
    const s = seen();
    items().forEach((i) => s.add(i.id));
    saveSeen(s);
    update(true);
  };
  $('knDemoAdd').onclick = () => {
    if (!preview()) return;
    const id = Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
    write(
      demoKey,
      [
        ...demo(),
        { id: id + 'r', kind: 'request', name: 'RoyalFox' },
        { id: id + 'i', kind: 'invite', name: 'CardMaster' },
      ].slice(-12),
    );
    filter = 'all';
    update(true);
  };
  window.addEventListener('karma-social-state', (e) => {
    social = e.detail.state;
    socialUid = e.detail.uid;
    failed = false;
    update();
  });
  window.addEventListener('karma-social-error', () => {
    failed = true;
    update();
  });
  window.addEventListener('karma-reward-state', (e) => {
    if (active() && socialUid === scope() && social) {
      social = { ...social, gift: e.detail };
      update();
    }
  });
  window.addEventListener('karma-language-changed', () => update(true));
  window.addEventListener('storage', () => {
    lastScope = '';
    update();
  });
  window.addEventListener('focus', () => update());
  window.KarmaNotifications = { open, update };
  update();
  setInterval(update, 1000);
})();
