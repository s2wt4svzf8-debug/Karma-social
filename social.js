(() => {
  'use strict';
  const $ = (id) => document.getElementById(id),
    d = $('karmaSocialDialog'),
    E = (tag, text, cls) => {
      const e = document.createElement(tag);
      if (text !== undefined) e.textContent = text;
      if (cls) e.className = cls;
      return e;
    };
  let state = null,
    tab = 'friends',
    results = [],
    busy = false;
  const active = () => window.KarmaAccounts?.active();
  const message = (t) => {
    $('ksMessage').textContent = t || '';
  };
  async function api(op, body = {}) {
    const r = await fetch('/api/social', {
      method: 'POST',
      credentials: 'same-origin',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ op, ...body }),
    });
    let a;
    try {
      a = await r.json();
    } catch (_) {
      throw Error('Social serveris nepasiekiamas.');
    }
    if (!r.ok) throw Error(a.error || 'Veiksmas nepavyko.');
    return a;
  }
  function button(label, fn, primary = false) {
    const b = E('button', label, 'kaBtn' + (primary ? ' primary' : ''));
    b.type = 'button';
    b.onclick = fn;
    return b;
  }
  const room = () => window.TrojkeOnline?.getRoom?.();
  const canInvite = () => {
    const r = room();
    return r?.phase === 'lobby' && !r.rules.ranked && !r.rules.solo && r.players.length < r.rules.max;
  };
  function row(p) {
    const e = E('div', undefined, 'ksRow'),
      info = E('div', undefined, 'ksInfo');
    const link = button(p.name, () => window.KarmaCompetitive?.profile(p.id));
    link.className = 'ksProfileLink';
    info.append(
      link,
      E('small', `LEVEL ${p.level} · ${p.rankPlayed >= 5 ? p.rp + ' RP' : 'Nereitinguotas'}`),
    );
    if (p.online !== undefined)
      info.append(E('small', p.online ? '● Prisijungęs' : '○ Neaktyvus', p.online ? 'ksOnline' : ''));
    e.append(info);
    return e;
  }
  function list(title, items, render) {
    const root = $('ksContent');
    root.append(E('h3', title));
    if (!items.length) root.append(E('p', 'Kol kas tuščia.', 'ksEmpty'));
    else items.forEach((item) => root.append(render(item)));
  }
  function paint() {
    if (!state) return;
    window.dispatchEvent(
      new CustomEvent('karma-social-state', { detail: { state, uid: window.KarmaAccounts.get()?.id } }),
    );
    const count = state.incoming.length + state.invites.length;
    const mini = $('friendMenuCount');
    if (mini) mini.textContent = `${state.friends.length} draugai${count ? ' · ' + count + ' nauji' : ''}`;
    const inbox = $('ksTabInbox');
    inbox.textContent = `Užklausos${count ? ' (' + count + ')' : ''}`;
    if (!d.open) return;
    const root = $('ksContent');
    root.replaceChildren();
    $('ksSearchForm').hidden = tab !== 'search';
    for (const b of d.querySelectorAll('[data-ks-tab]'))
      b.setAttribute('aria-pressed', String(b.dataset.ksTab === tab));
    if (tab === 'friends')
      list('Draugai', state.friends, (p) => {
        const e = row(p);
        if (canInvite())
          e.append(
            button(
              'Pakviesti',
              () => act('invite', { id: p.id, room: room().code }, 'Pakvietimas išsiųstas.'),
              true,
            ),
          );
        e.append(
          button('Pašalinti', () => {
            if (confirm('Pašalinti ' + p.name + ' iš draugų?')) act('remove', { id: p.id });
          }),
        );
        return e;
      });
    if (tab === 'search')
      list('Paieškos rezultatai', results, (p) => {
        const e = row(p);
        e.querySelector('.ksInfo').append(E('small', '#' + p.id.toUpperCase()));
        if (p.relationship === 'none')
          e.append(button('+ Pridėti', () => act('request', { id: p.id }, 'Užklausa išsiųsta.'), true));
        else
          e.append(
            E('small', { friend: 'Draugas', outgoing: 'Išsiųsta', incoming: 'Gauta' }[p.relationship]),
          );
        return e;
      });
    if (tab === 'inbox') {
      list('Pakvietimai į partiją', state.invites, (i) => {
        const e = row(i.sender);
        e.append(
          button('Žaisti', () => act('join_invite', { id: i.id }), true),
          button('Atmesti', () => act('decline_invite', { id: i.id })),
        );
        return e;
      });
      list('Gautos draugystės užklausos', state.incoming, (p) => {
        const e = row(p);
        e.append(
          button('Priimti', () => act('accept', { id: p.id }), true),
          button('Atmesti', () => act('remove', { id: p.id })),
        );
        return e;
      });
      list('Išsiųstos užklausos', state.outgoing, (p) => {
        const e = row(p);
        e.append(button('Atšaukti', () => act('remove', { id: p.id })));
        return e;
      });
    }
  }
  async function refresh() {
    if (!active() || busy || document.hidden) return;
    try {
      const uid = window.KarmaAccounts.get()?.id,
        r = await api('state', { visible: true });
      if (busy || uid !== window.KarmaAccounts.get()?.id) return;
      state = r;
      paint();
    } catch (e) {
      window.dispatchEvent(new Event('karma-social-error'));
      if (d.open) message(e.message);
    }
  }
  async function act(op, body, success) {
    if (busy) return;
    busy = true;
    message('');
    try {
      const r = await api(op, body);
      if (op === 'join_invite') {
        d.close();
        window.TrojkeOnline.join(r.room);
        return;
      }
      state = r;
      if (tab === 'search') {
        results = (await api('search', { q: $('ksSearch').value })).results;
      }
      paint();
      message(success || 'Atnaujinta.');
    } catch (e) {
      message(e.message);
    } finally {
      busy = false;
    }
  }
  function open(t = 'friends') {
    if (!active()) {
      window.KarmaAccounts?.open();
      return;
    }
    tab = t;
    message('');
    if (!d.open) d.showModal();
    paint();
    refresh();
  }
  $('ksClose').onclick = () => d.close();
  $('ksRefresh').onclick = refresh;
  for (const b of d.querySelectorAll('[data-ks-tab]'))
    b.onclick = () => {
      tab = b.dataset.ksTab;
      paint();
    };
  $('ksSearchForm').onsubmit = async (e) => {
    e.preventDefault();
    if (busy) return;
    busy = true;
    try {
      results = (await api('search', { q: $('ksSearch').value })).results;
      paint();
      message('');
    } catch (e) {
      message(e.message);
    } finally {
      busy = false;
    }
  };
  $('ksInviteFriends').onclick = () => open();
  const dialog = $('ksReactionDialog');
  const localPlaying = () => $('game').classList.contains('on') && !!window.TrojkeDemo?.getState() && !window.TrojkeDemo.getState().ended;
  const onlinePlaying = () => $('onlineGame').classList.contains('on') && room()?.phase === 'playing';
  const mode = () => localPlaying() ? 'local' : onlinePlaying() ? (room()?.rules?.solo ? 'solo' : 'online') : '';
  let openedMode = '', lastSend = 0, lastToast = 0, bubbleTimer;
  const reactions = Object.freeze({"laugh": {"lt": "Juokas", "en": "Laugh", "ru": "Смех"}, "cool": {"lt": "Kietas", "en": "Cool", "ru": "Круто"}, "move": {"lt": "Geras ėjimas!", "en": "Nice move!", "ru": "Отличный ход!"}, "nice": {"lt": "Puiku!", "en": "Great!", "ru": "Отлично!"}, "smug": {"lt": "Pasitikėjimas", "en": "Smug", "ru": "Самоуверенность"}, "clap": {"lt": "Plojimai", "en": "Applause", "ru": "Аплодисменты"}, "thanks": {"lt": "Ačiū!", "en": "Thanks!", "ru": "Спасибо!"}, "love": {"lt": "Meilė", "en": "Love", "ru": "Любовь"}, "kiss": {"lt": "Bučinys", "en": "Kiss", "ru": "Поцелуй"}, "gift": {"lt": "Dovana", "en": "Gift", "ru": "Подарок"}, "wow": {"lt": "Nuostaba", "en": "Surprised", "ru": "Удивление"}, "tearlaugh": {"lt": "Juokas iki ašarų", "en": "Tears of laughter", "ru": "Смех до слёз"}, "angry": {"lt": "Pyktis", "en": "Angry", "ru": "Злость"}, "sad": {"lt": "Liūdesys", "en": "Sad", "ru": "Грусть"}, "oops": {"lt": "Ups!", "en": "Oops!", "ru": "Упс!"}, "think": {"lt": "Mąstau", "en": "Thinking", "ru": "Думаю"}, "luck": {"lt": "Sėkmės!", "en": "Good luck!", "ru": "Удачи!"}, "gg": {"lt": "Gera partija!", "en": "Good game!", "ru": "Хорошая игра!"}, "special2": {"lt": "Specialioji korta 2", "en": "Special card 2", "ru": "Особая карта 2"}, "special3": {"lt": "Specialioji korta 3", "en": "Special card 3", "ru": "Особая карта 3"}, "special10": {"lt": "Specialioji korta 10", "en": "Special card 10", "ru": "Особая карта 10"}, "sleepy": {"lt": "Mieguistas", "en": "Sleepy", "ru": "Сонный"}, "nervous": {"lt": "Nerimas", "en": "Nervous", "ru": "Волнение"}, "cheer": {"lt": "Valio!", "en": "Hooray!", "ru": "Ура!"}, "fire": {"lt": "Liepsna", "en": "Fire", "ru": "Огонь"}});
  function reactionMeta(key) {
    if (!Object.hasOwn(reactions,key)) return null;
    const r = reactions[key];
    return { label: r[window.KarmaI18n?.language] || r.lt };
  }
  const emoteImages = new Map();
  const emoteURL = key => `./assets/emotes/${key}.webp?v=1.0.30.6`;
  // Reuse the original menu images; eagerly fetch and decode while the player is in the menu.
  for (const button of dialog.querySelectorAll('[data-reaction]')) {
    const img = button.querySelector('img');
    if (!img) continue;
    img.loading = 'eager';
    img.decoding = 'async';
    emoteImages.set(button.dataset.reaction, img);
    if (typeof img.decode === 'function') img.decode().catch(() => {});
  }
  function tokenEl(key, extraClass='') {
    const img = emoteImages.get(key)?.cloneNode(false) || E('img');
    img.className = `ksEmoteArt ${extraClass}`;
    if (!img.getAttribute('src')) img.src = emoteURL(key);
    img.loading = 'eager';
    img.alt = '';
    img.draggable = false;
    return img;
  }
  function decorate() {
    window.KarmaExperience?.refresh();
    for (const b of dialog.querySelectorAll('[data-reaction]')) {
      const key = b.dataset.reaction, r = reactionMeta(key);
      if (!r) continue;
      if (!b.querySelector('img')) b.replaceChildren(tokenEl(key, 'ksEmojiIcon'));
      b.setAttribute('aria-label', r.label);
      b.title = r.label;
    }
  }
  const waitMessage = (ms) => {
    const lang = window.KarmaI18n?.language || 'lt';
    const n = Math.ceil(ms / 1000);
    return ({lt:`Palauk ${n} s.`,en:`Wait ${n}s.`,ru:`Подожди ${n} с.`})[lang];
  };
  const status = $('ksReactionStatus');
  function cooldown(current) { return current === 'online' ? 4100 : 900; }
  let lastMode = '';
  function openReactions() {
    openedMode = mode();
    if (!openedMode || dialog.open) return;
    decorate();
    status.textContent = '';
    $('ksMute').hidden = openedMode !== 'online';
    dialog.showModal();
  }
  $('ksReactionOpen').onclick = openReactions;
  $('ksLocalReactionOpen').onclick = openReactions;
  $('ksReactionClose').onclick = () => dialog.close();
  $('ksMute').onclick = () => {
    const x = window.KarmaExperience;
    if (x) { x.set({ muted: !x.get().muted }); decorate(); }
  };
  let bubbleGeneration = 0;
  function showBubble(screen, key, player) {
    const heading = $(screen)?.querySelector('.handHeading');
    const r = reactionMeta(key);
    if (!heading || !r) return;
    document.querySelectorAll('.ksEmojiBubble').forEach(e => e.remove());
    clearTimeout(bubbleTimer);
    const bubble = E('div', undefined, `ksEmojiBubble`);
    bubble.setAttribute('role','status');
    const generation = ++bubbleGeneration;
    const art = tokenEl(key, 'ksBubbleIcon');
    bubble.append(art);
    const textWrap = E('div', undefined, 'ksBubbleText');
    if (player) textWrap.append(E('small',player));
    if (player) textWrap.append(E('span', r.label, 'ksBubbleLabel'));
    else bubble.setAttribute('aria-label', r.label);
    if (player) bubble.append(textWrap);
    const reveal = () => {
      if (generation !== bubbleGeneration || !mode() || !$(screen)?.classList.contains('on')) return;
      if (!art.naturalWidth) { art.remove(); bubble.append(E('span', r.label, 'ksBubbleLabel')); }
      heading.append(bubble);
      bubbleTimer = setTimeout(() => bubble.remove(), 2200);
    };
    // Do not start the display animation while the artwork is still downloading.
    if (art.complete && art.naturalWidth) reveal();
    else if (typeof art.decode === 'function') art.decode().then(reveal, reveal);
    else { art.addEventListener('load', reveal, {once:true}); art.addEventListener('error', reveal, {once:true}); }
  }
  for (const b of dialog.querySelectorAll('[data-reaction]'))
    b.onclick = () => {
      const current = mode(), key = b.dataset.reaction;
      if (!current || current !== openedMode) { dialog.close(); return; }
      const remaining = cooldown(current) - (Date.now() - lastSend);
      if (remaining > 0) { status.textContent = waitMessage(remaining); return; }
      if (current === 'local' || current === 'solo') {
        lastSend = Date.now();
        dialog.close();
        showBubble(current === 'local' ? 'game' : 'onlineGame',key);
      } else if (window.TrojkeOnline?.react(key)) {
        lastSend = Date.now();
        dialog.close();
        // The server echoes to the sender as well, so show the acknowledged emote once.
      }
    };
  function reaction(p) {
    const x = window.KarmaExperience;
    if (!onlinePlaying() || x?.get().muted || !reactionMeta(p.reaction) || Date.now() - lastToast < 1000) return;
    lastToast = Date.now();
    showBubble('onlineGame',p.reaction,String(p.player || ''));
  }
  function syncRoom() {
    const current = mode();
    if (current !== lastMode) { lastSend = 0; lastToast = 0; lastMode = current; bubbleGeneration++; clearTimeout(bubbleTimer); document.querySelectorAll('.ksEmojiBubble').forEach(e => e.remove()); }
    $('ksInviteFriends').hidden = !active() || !canInvite();
    $('ksLocalReactionOpen').hidden = current !== 'local';
    $('ksReactionOpen').hidden = current !== 'online' && current !== 'solo';
    $('ksLocalReactionOpen').disabled = false;
    $('ksReactionOpen').disabled = false;
    if (dialog.open && current !== openedMode) dialog.close();
    if (!current) document.querySelectorAll('.ksEmojiBubble').forEach(e => e.remove());
  }
  window.KarmaSocial = { open, refresh, reaction, syncRoom };
  setInterval(refresh, 20000);
  setInterval(syncRoom, 200);
  syncRoom();
  window.addEventListener('focus', refresh);
  document.addEventListener('visibilitychange', refresh);
  setTimeout(refresh, 1200);
})();
