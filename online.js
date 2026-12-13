/* KARMA online play. The server owns match state and account balances. */
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const quote = (v) =>
    String(v ?? '').replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
  const SERVER_KEY = 'trojke_online_server_v021',
    SESSION_KEY = 'trojke_online_session_v021';
  // The hosted and guest builds set their endpoint in karma-config.js.
  const KARMA_SERVER_URL = window.KARMA_SERVER_URL || 'https://karma-social.onrender.com';
  // Server protocol compatibility, not the WEB build number. Update only with the server.
  const CLIENT_VERSION = '1.1.0-rc2';
  let serverVersion = null,
    movePending = null;
  const RANK_KEY = 'karma_rank_account_key_v107',
    DIVISIONS = [
      { min: 0, name: 'Bronza', css: 'bronze' },
      { min: 200, name: 'Sidabras', css: 'silver' },
      { min: 400, name: 'Auksas', css: 'gold' },
      { min: 600, name: 'Smaragdas', css: 'emerald' },
      { min: 800, name: 'Rubinas', css: 'ruby' },
      { min: 1000, name: 'Deimantinis', css: 'diamond' },
      { min: 1200, name: 'Legenda', css: 'legend' },
    ];
  let onlineMode = 'casual';
  let rankInfo = null,
    rankSupported = null,
    rankQueueSupported = null,
    rankMatchSizes = [2],
    rankProbe = false,
    pendingRankedCreate = false,
    pendingRankQueue = false,
    queued = false,
    rankReplayPending = false;
  // Ranked stats are confirmed by the server. Never substitute offline XP statistics.
  let profileRankState = { status: 'idle', info: null },
    profileRankSocket = null,
    profileRankTimeout = null;
  function announceProfileRank(status, info = null) {
    profileRankState = {
      status,
      info: info
        ? {
            points: Math.max(0, Number(info.points) || 0),
            played: Math.max(0, Number(info.played) || 0),
            wins: Math.max(0, Number(info.wins) || 0),
          }
        : null,
    };
    window.dispatchEvent(new CustomEvent('karma-ranked-profile-updated', { detail: profileRankState }));
  }
  function dismissProfileRankSocket() {
    if (profileRankTimeout) {
      clearTimeout(profileRankTimeout);
      profileRankTimeout = null;
    }
    const prev = profileRankSocket;
    profileRankSocket = null;
    if (prev) {
      prev.onopen = prev.onmessage = prev.onerror = prev.onclose = null;
      try {
        prev.close();
      } catch (_) {}
    }
  }
  function refreshProfileRank() {
    const key = accountKey();
    dismissProfileRankSocket();
    if (!key) {
      announceProfileRank('unavailable');
      return;
    }
    announceProfileRank('loading');
    if (sock?.readyState === WebSocket.OPEN) {
      if (!requestRank()) announceProfileRank('unavailable');
      return;
    }
    // Respect a configured Render URL even when the user opens Ranked from the profile first.

    let url;
    try {
      url = endpoint();
    } catch (_) {
      announceProfileRank('unavailable');
      return;
    }
    let ws;
    try {
      ws = new WebSocket(url);
    } catch (_) {
      announceProfileRank('unavailable');
      return;
    }
    profileRankSocket = ws;
    const fail = () => {
      if (profileRankSocket !== ws) return;
      dismissProfileRankSocket();
      announceProfileRank('unavailable');
    };
    profileRankTimeout = setTimeout(fail, 8500);
    ws.onopen = () => {
      if (profileRankSocket === ws)
        ws.send(
          JSON.stringify({
            op: 'rank_info',
            accountKey: key,
            accountRequired: !!window.KarmaAccounts?.active(),
          }),
        );
    };
    ws.onmessage = (evt) => {
      if (profileRankSocket !== ws) return;
      let data;
      try {
        data = JSON.parse(evt.data);
      } catch (_) {
        fail();
        return;
      }
      if (data.type !== 'rank_info') {
        if (data.type === 'error') fail();
        return;
      }
      dismissProfileRankSocket();
      const ok = data.supported === true && data.authorized === true;
      rankSupported = ok;
      rankQueueSupported = ok && data.matchmaking === true;
      rankInfo = ok ? data : null;
      renderRank();
      announceProfileRank(ok ? 'ready' : 'unavailable', ok ? data : null);
    };
    ws.onerror = fail;
    ws.onclose = fail;
  }
  function openRankedFromProfile() {
    setOnlineMode('ranked');
    open();
    renderRank();
    const view = document.querySelector('#onlineHub .onlineScroll');
    if (view) view.scrollTop = 0;
  }

  function accountKey() {
    let key = '';
    try {
      key = localStorage.getItem(RANK_KEY) || '';
    } catch (_) {
      return '';
    }
    if (/^[A-Za-z0-9_-]{40,96}$/.test(key)) return key;
    if (!globalThis.crypto?.getRandomValues) return '';
    const data = new Uint8Array(32);
    crypto.getRandomValues(data);
    key = Array.from(data, (b) => b.toString(16).padStart(2, '0')).join('');
    try {
      localStorage.setItem(RANK_KEY, key);
    } catch (_) {
      return '';
    }
    return key;
  }
  const translated = {
    lt: {
      none: 'Nereitinguotas',
      qual: 'kvalifikacinių partijų',
      qualification: 'KVALIFIKACIJA',
      games: 'PARTIJOS',
      points: 'RANK TAŠKŲ',
      next: 'KITAS RANGAS',
      done: 'AUKŠČIAUSIAS RANGAS',
      connect: 'Reitingo duomenys bus įkelti prisijungus prie serverio.',
      ready: 'Reitinginės partijos aktyvios',
      offline: 'RANKED reikalingas atnaujintas online serveris.',
      ranked: '＋ Sukurti RANKED kambarį',
      casual: '＋ Sukurti kambarį',
      locked: 'Atsiųsk naują serverio versiją į Render, kad aktyvuotum RANKED.',
      queueOffline: 'Automatinei RANKED paieškai reikalingas atnaujintas Render serveris.',
      queueReady: 'RANKED paieška veikia – pasirink 2, 3 arba 4 žaidėjus.',
    },
    en: {
      none: 'Unranked',
      qual: 'placement matches',
      qualification: 'PLACEMENTS',
      games: 'MATCHES',
      points: 'RATING POINTS',
      next: 'NEXT RANK',
      done: 'TOP RANK',
      connect: 'Rating data loads when connected to the server.',
      ready: 'Ranked matches available',
      offline: 'RANKED requires the updated online server.',
      ranked: '＋ Create RANKED room',
      casual: '＋ Create room',
      locked: 'Update your Render server to enable RANKED.',
      queueOffline: 'Automatic RANKED matchmaking requires the updated Render server.',
      queueReady: 'RANKED matchmaking available — choose 2, 3 or 4 players.',
    },
    ru: {
      none: 'Без ранга',
      qual: 'отборочных матчей',
      qualification: 'КАЛИБРОВКА',
      games: 'МАТЧЕЙ',
      points: 'ОЧКИ РЕЙТИНГА',
      next: 'СЛЕДУЮЩИЙ РАНГ',
      done: 'ВЫСШИЙ РАНГ',
      connect: 'Рейтинг появится после подключения к серверу.',
      ready: 'Рейтинговые матчи доступны',
      offline: 'Для RANKED требуется обновлённый сервер.',
      ranked: '＋ Создать RANKED-комнату',
      casual: '＋ Создать комнату',
      locked: 'Обновите сервер Render, чтобы включить RANKED.',
      queueOffline: 'Для поиска игроков нужен обновлённый сервер Render.',
      queueReady: 'Поиск RANKED работает — выбери 2, 3 или 4 игроков.',
    },
  };
  const rankTitles = {
    en: ['Bronze', 'Silver', 'Gold', 'Emerald', 'Ruby', 'Diamond', 'Legend'],
    ru: ['Бронза', 'Серебро', 'Золото', 'Изумруд', 'Рубин', 'Алмазный', 'Легенда'],
  };
  function setOnlineMode(mode) {
    if (mode !== 'casual' && mode !== 'ranked') return;
    if (mode === 'casual' && queued) return; // Cancel active matchmaking before switching.
    if (mode === 'casual') pendingRankQueue = false;
    onlineMode = mode;
    renderOnlineMode();
  }
  function renderOnlineMode() {
    const ranked = onlineMode === 'ranked';
    $('onlineRankedPanel').hidden = !ranked;
    $('onlineCasualPanel').hidden = ranked;
    for (const [id, active] of [
      ['onlineCasualMode', !ranked],
      ['onlineRankedMode', ranked],
    ]) {
      const b = $(id);
      b.classList.toggle('selected', active);
      b.setAttribute('aria-pressed', String(active));
    }
    $('onlineCasualMode').disabled = queued;
  }
  function renderRank() {
    renderOnlineMode();
    const lang = window.KarmaI18n?.language || 'lt',
      t = translated[lang] || translated.lt;
    const info = rankInfo || { points: 0, played: 0, placements: 5 };
    const pts = Math.max(0, Number(info.points) || 0),
      played = Math.max(0, Number(info.played) || 0);
    const placed = played >= 5,
      idx = DIVISIONS.reduce((n, d, i) => (pts >= d.min ? i : n), 0),
      tier = DIVISIONS[idx],
      next = DIVISIONS[idx + 1];
    const label = placed ? rankTitles[lang]?.[idx] || tier.name : t.none;
    const gem = $('karmaRankGem');
    if (!gem) return;
    gem.className = 'rankedBigGem' + (placed ? ' gem-' + tier.css : '');
    gem.hidden = !placed; // Rombas priklauso tik suteiktam RANKED rangui, ne LEVEL / XP ir ne kvalifikacijai.
    document.querySelectorAll('.rankedTierItem').forEach((item, i) => {
      const rankLabel = rankTitles[lang]?.[i] || DIVISIONS[i].name;
      item.title = rankLabel;
      item.setAttribute('aria-label', rankLabel);
      const caption = item.querySelector('.rankedTierName');
      if (caption) caption.textContent = rankLabel;
      item.classList.toggle('current', placed && i === idx);
    });
    $('karmaRankName').textContent = label;
    $('karmaRankPoints').textContent = placed ? `${pts} ${t.points}` : `${Math.min(played, 5)} / 5 ${t.qual}`;
    $('karmaRankFrom').textContent = placed ? label.toUpperCase() : t.qualification;
    $('karmaRankTo').textContent = placed
      ? next
        ? (rankTitles[lang]?.[idx + 1] || next.name).toUpperCase()
        : t.done
      : `5 ${t.games}`;
    let progress = placed ? (next ? (100 * (pts - tier.min)) / (next.min - tier.min) : 100) : played * 20;
    $('karmaRankFill').style.width = Math.min(100, Math.max(0, progress)) + '%';
    $('karmaRankFill').style.background = placed
      ? `linear-gradient(90deg,var(--small1, #92b0c0), #e8cc8f)`
      : '';
    const status = $('karmaRankAvailability');
    status.className =
      'rankedAvailability' + (rankSupported === true ? ' ready' : rankSupported === false ? ' warning' : '');
    status.textContent =
      rankSupported === true
        ? rankQueueSupported
          ? t.queueReady
          : t.queueOffline
        : rankSupported === false
          ? t.offline
          : t.connect;
    $('onlineCreateRoom').textContent = t.casual;
    // Matchmaking is always inside the RANKED card. Casual rooms remain independent.
    const qp = $('rankedQueuePanel');
    if (qp) qp.hidden = false;
    const sizeSelect = $('rankedPlayerCount');
    if (sizeSelect) sizeSelect.disabled = queued;
    const find = $('rankedFindMatch');
    if (find) {
      find.disabled = queued || rankQueueSupported === false;
      find.hidden = queued;
    }
    const cancel = $('rankedCancelMatch');
    if (cancel) cancel.hidden = !queued;
    const qStatus = $('rankedQueueStatus');
    if (qStatus && !queued)
      qStatus.textContent = rankQueueSupported === false ? t.queueOffline : 'Pasiruošęs ieškoti varžovų.';
  }
  function requestRank() {
    const key = accountKey();
    if (!key) {
      rankSupported = false;
      renderRank();
      return false;
    }
    rankProbe = true;
    return send('rank_info', { accountKey: key });
  }

  let sock = null,
    room = null,
    session = null,
    joinPending = false,
    selected = new Set(),
    timer = null,
    toastTimer = null,
    offset = 0,
    preview = false,
    peekChoice = false,
    peekTimer = null,
    receivedResultKey = '',
    pileModal = false,
    matchRewards = new Map();
  const defaultEndpoint = () => {
    const u = new URL(location.href);
    return u.protocol === 'https:' ? 'wss://' + u.host + '/ws' : 'ws://' + u.host + '/ws';
  };
  function endpoint() {
    let value = KARMA_SERVER_URL.trim();
    if (!value) return defaultEndpoint();
    const parsed = new URL(value.includes('://') ? value : 'https://' + value);
    if (!['https:', 'http:', 'ws:', 'wss:'].includes(parsed.protocol))
      throw Error('Neteisingas serverio protokolas');
    if (location.protocol === 'https:' && ['http:', 'ws:'].includes(parsed.protocol))
      throw Error('HTTPS puslapiui būtinas saugus WSS serveris');
    const p = parsed.pathname.replace(/\/$/, '');
    return (
      (parsed.protocol === 'https:' ? 'wss:' : parsed.protocol === 'http:' ? 'ws:' : parsed.protocol) +
      '//' +
      parsed.host +
      (p && p !== '/ws' ? p + '/ws' : '/ws')
    );
  }
  function savedSession() {
    try {
      return JSON.parse(localStorage.getItem(SESSION_KEY) || 'null');
    } catch {
      return null;
    }
  }
  function storageSet(key, value) {
    try {
      localStorage.setItem(key, typeof value === 'string' ? value : JSON.stringify(value));
    } catch {}
  }
  let readyAction = null,
    peekPending = false,
    peekNumber = 0;
  let reconnectJob = null,
    reconnectTimer = null;
  function cancelReconnect(abort = false) {
    const pending = !!reconnectJob;
    clearTimeout(reconnectTimer);
    reconnectTimer = null;
    reconnectJob = null;
    if (abort && pending && sock) {
      const old = sock;
      sock = null;
      old.close();
    }
  }
  function cleanSession() {
    cancelReconnect();
    session = null;
    try {
      localStorage.removeItem(SESSION_KEY);
    } catch {}
  }
  function toast(message) {
    const n = $('onlineToast');
    n.textContent = message;
    n.classList.add('visible');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => n.classList.remove('visible'), 2900);
  }
  function show(which) {
    if (which !== 'onlineGame') window.KarmaCards?.cancel($('onlineGame'));
    if (which !== 'onlineGame' && $('onlineGame')?.classList.contains('on'))
      window.KarmaExperience?.silence();
    ['menu', 'game', 'onlineHub', 'onlineGame'].forEach((id) => $(id)?.classList.toggle('on', id === which));
  }
  const ava = (value) => window.KarmaAvatar?.(value) || quote(value);
  function profile() {
    const p = window.TrojkeDemo?.getProfile?.() || {};
    return { name: (p.name || 'Žaidėjas').slice(0, 16), avatar: (p.avatar || '🃏').slice(0, 4) };
  }
  function send(op, other = {}) {
    if (!sock || sock.readyState !== WebSocket.OPEN) {
      toast('Nėra ryšio su serveriu');
      return false;
    }
    sock.send(JSON.stringify({ op, ...other, accountRequired: !!window.KarmaAccounts?.active() }));
    return true;
  }
  function serverStatus(v) {
    $('onlineNetStatus').textContent = v;
  }
  function requestPublicRooms() {
    if (sock?.readyState === WebSocket.OPEN && !room) return send('rooms_list');
    return false;
  }
  let publicRoomCache = [];
  function renderPublicRooms(list) {
    const holder = $('publicRoomsList');
    if (!holder) return;
    if (!Array.isArray(list)) {
      holder.textContent = 'Viešų kambarių sąrašas šiuo metu nepasiekiamas.';
      $('publicRoomCount').textContent = '—';
      $('publicRoomsCounter').textContent = 'Sąrašas nepasiekiamas';
      return;
    }
    publicRoomCache = list;
    $('publicRoomCount').textContent = String(list.length) + (list.length >= 100 ? '+' : '');
    $('publicRoomsCounter').textContent = list.length
      ? `${list.length}${list.length >= 100 ? '+' : ''} atvirų kambarių`
      : '0 atvirų kambarių';
    if (!list.length) {
      holder.innerHTML = '<p class="onlineMuted">Šiuo metu atvirų kambarių nėra. Gali sukurti pirmąjį!</p>';
      return;
    }
    holder.innerHTML = list
      .slice(0, 100)
      .map(
        (r) =>
          `<div class="publicRoomItem"><div class="publicRoomInfo"><strong>${quote(r.host || 'Žaidėjas')}</strong><small>${Number(r.players) || 0}/${Number(r.max) || 4} žaidėjų · ${Number(r.timer) || 10} s ėjimui</small></div><button type="button" class="publicRoomJoin" data-online="joinPublic" data-room-code="${quote(r.code)}">Prisijungti</button></div>`,
      )
      .join('');
  }
  function closePublicRooms() {
    const modal = $('publicRoomsModal');
    if (!modal) return;
    modal.hidden = true;
    $('publicRoomsPanel')?.focus();
  }
  function openPublicRooms() {
    const modal = $('publicRoomsModal');
    if (!modal) return;
    modal.hidden = false;
    modal.querySelector('.publicRoomsClose')?.focus();
    if (!publicRoomCache.length) $('publicRoomsList').textContent = 'Ieškoma kambarių…';
    if (!requestPublicRooms()) connect(() => requestPublicRooms());
  }

  function showHub() {
    if ($('publicRoomsModal')) $('publicRoomsModal').hidden = true;
    renderRank();
    show('onlineHub');
    const sc = document.querySelector('#onlineHub .onlineScroll');
    if (sc) sc.scrollTop = 0;
    $('onlineMainForm').hidden = !!room;
    $('onlineRoom').hidden = !room;
    let stored = savedSession();
    $('onlineResume').hidden = !!room || !stored;
    if (stored) $('onlineResumeText').textContent = `Kambarys ${stored.code} · atkurti paskutinę sesiją`;
    if (!room && sock?.readyState === WebSocket.OPEN) requestPublicRooms();
  }
  function open() {
    try {
      if (sock && sock.readyState === WebSocket.OPEN) {
        showHub();
        return;
      }
      if (sock && sock.readyState === WebSocket.CONNECTING) {
        showHub();
        return;
      }
      showHub();
      serverStatus('Laukia prisijungimo');
      connect(() => requestRank());
    } catch (e) {
      toast(e.message);
    }
  }
  function reconnectTry() {
    if (!reconnectJob) return;
    clearTimeout(reconnectTimer);
    if (Date.now() > reconnectJob.until || reconnectJob.attempts >= 7) {
      cancelReconnect();
      showHub();
      toast('Automatiškai atkurti nepavyko. Bandyk prisijungti iš naujo.');
      return;
    }
    const job = reconnectJob;
    reconnectTimer = setTimeout(
      () => {
        if (reconnectJob !== job) return;
        if (sock?.readyState === WebSocket.CONNECTING) {
          reconnectTry();
          return;
        }
        job.attempts++;
        join(job.session.code, job.session.token, job);
        reconnectTimer = setTimeout(() => {
          if (reconnectJob === job) {
            if (sock) {
              const old = sock;
              sock = null;
              old.close();
            }
            reconnectTry();
          }
        }, 8500);
      },
      Math.min(700 * 2 ** job.attempts, 6500),
    );
  }
  function connect(first) {
    if (sock?.readyState === WebSocket.OPEN) {
      first();
      return;
    }
    if (sock?.readyState === WebSocket.CONNECTING) {
      // A tap while the lobby connection is opening should not be lost.
      if (!readyAction) readyAction = first;
      return;
    }
    readyAction = null;
    let url;
    try {
      url = endpoint();
    } catch (e) {
      toast(e.message);
      return;
    }
    storageSet(SERVER_KEY, $('onlineServerUrl').value.trim());
    serverStatus('Jungiamasi…');
    joinPending = true;
    try {
      sock = new WebSocket(url);
    } catch (e) {
      toast('Nepavyko atidaryti ryšio');
      serverStatus('Nepasiekiamas');
      joinPending = false;
      return;
    }
    const ws = sock;
    ws.addEventListener('open', () => {
      if (sock !== ws) return;
      joinPending = false;
      serverStatus('Prisijungta');
      const after = readyAction;
      readyAction = null;
      first();
      after?.();
      requestPublicRooms();
    });
    ws.addEventListener('message', (event) => {
      if (sock !== ws) return;
      try {
        onMessage(JSON.parse(event.data));
      } catch (e) {
        console.error('online message', e);
      }
    });
    ws.addEventListener('error', () => {
      if (sock === ws) serverStatus('Ryšio klaida');
    });
    ws.addEventListener('close', () => {
      if (sock !== ws) return;
      joinPending = false;
      serverStatus('Atsijungta');
      sock = null;
      queued = false;
      readyAction = null;
      pendingRankQueue = false;
      rankReplayPending = false;
      soloReplay = null;
      movePending = null;
      peekPending = false;
      serverVersion = null;
      renderRank();
      if (room) {
        const recover = room.phase === 'playing' && (session || savedSession());
        if (room.phase === 'lobby') cleanSession();
        room = null;
        selected.clear();
        closeOverlays();
        showHub();
        if (recover) {
          reconnectJob = { session: recover, attempts: 0, until: Date.now() + 65000 };
          toast('Ryšys nutrūko. Atkuriama partija…');
          reconnectTry();
        } else toast('Ryšys nutrūko. Bandyk „Prisijungti iš naujo“.');
      } else if (reconnectJob) reconnectTry();
    });
  }
  function solo(config) {
    cancelReconnect(true);
    if (!window.KarmaAccounts?.active()) {
      toast('Prisijunk prie KARMA paskyros');
      return;
    }
    showHub();
    connect(() => send('solo', config));
  }
  function create() {
    cancelReconnect(true);
    connect(() => {
      const submit = () => {
        preview = false;
        send('create', {
          credits: window.TrojkeDemo?.getWallet?.()?.credits || 0,
          ...profile(),
          accountKey: accountKey(),
          ranked: false,
          max: Number($('onlineSeats').value),
          timer: Number($('onlineTimer').value),
          refill: $('onlineRefill').checked,
          equal: $('onlineEqual').checked,
          public: $('onlineRoomVisibility').value === 'public',
        });
      };
      submit();
    });
  }
  function queueJoin() {
    cancelReconnect(true);
    if (room) {
      toast('Pirmiausia išeik iš aktyvios partijos');
      return;
    }
    if (queued || onlineMode !== 'ranked') return;
    connect(() => {
      if (onlineMode !== 'ranked') return;
      if (rankQueueSupported === false) {
        toast('Automatinei paieškai atnaujink Render serverį.');
        return;
      }
      const matchSize = Number($('rankedPlayerCount').value);
      if (rankQueueSupported === null) {
        pendingRankQueue = true;
        requestRank();
        return;
      }
      if (!rankMatchSizes.includes(matchSize)) {
        toast('Šiam RANKED žaidėjų skaičiui reikia v1.0.12 Render serverio.');
        return;
      }
      if (!accountKey()) {
        toast('Nepavyko sukurti reitingo rakto');
        return;
      }
      queued = true;
      $('rankedQueueStatus').textContent = `Ieškoma ${matchSize} žaidėjų partijos…`;
      renderRank();
      send('queue_join', {
        accountKey: accountKey(),
        size: matchSize,
        ...profile(),
        credits: window.TrojkeDemo?.getWallet?.()?.credits || 0,
      });
    });
  }
  function queueCancel() {
    pendingRankQueue = false;
    if (queued) {
      send('queue_cancel');
      queued = false;
      renderRank();
    }
  }
  let resuming = false;
  function join(code, token, job = null) {
    const name = String(code || '')
      .replace(/[^A-Z2-9]/gi, '')
      .toUpperCase();
    if (name.length !== 6) {
      toast('Įvesk 6 simbolių kambario kodą');
      return;
    }
    connect(() => {
      if (job && reconnectJob !== job) return;
      resuming = !!token;
      preview = false;
      send('join', {
        credits: window.TrojkeDemo?.getWallet?.()?.credits || 0,
        ...profile(),
        accountKey: accountKey(),
        code: name,
        ...(token ? { token } : {}),
      });
    });
  }
  function lobbyState() {
    if (!room) return;
    show('onlineHub');
    const scroll = document.querySelector('#onlineHub .onlineScroll');
    if (scroll) scroll.scrollTop = 0;
    $('onlineRoom').hidden = false;
    $('onlineMainForm').hidden = true;
    $('onlineRoomCode').textContent = room.code;
    const rules = room.rules;
    $('onlineRoomVisibilityNote').textContent = rules.matchmaking
      ? 'Automatiškai parinkti RANKED žaidėjai.'
      : rules.public
        ? 'Viešas kambarys – kiti žaidėjai gali prisijungti iš sąrašo be kodo.'
        : 'Privatus kambarys – pakviesk draugus kambario kodu.';
    $('onlineRoomSummary').textContent =
      `${rules.ranked ? 'RANKED · ' : rules.public ? 'VIEŠAS · ' : 'PRIVATUS · '}${room.players.length}/${rules.max} žaidėjų · ${rules.timer} s ėjimui · ${rules.refill ? 'rankos papildymas' : 'be papildymo'} · ${rules.equal ? 'vienodos leidžiamos' : 'vienodos draudžiamos'}`;
    const isPublic = !!rules.public;
    $('onlineCodeCaption').textContent = isPublic
      ? 'VIEŠAS KAMBARYS · KODAS NEBŪTINAS'
      : 'PRIVATAUS KAMBARIO KODAS';
    $('onlineCopyCode').hidden = $('onlineRoomCode').hidden = isPublic || !!rules.matchmaking;
    if (rules.matchmaking) $('onlineCodeCaption').textContent = 'RANKED';
    const you = room.players[room.you];
    $('onlinePlayers').innerHTML =
      room.players
        .map(
          (p, i) =>
            `<div class="onlinePlayer ${room.you === i ? 'mine' : ''}"><div class="onlinePlayerAva">${ava(p.avatar)}</div><div class="onlinePlayerInfo"><strong>${quote(p.name)} ${i === room.you ? '(tu)' : ''}</strong><small>${p.host ? '👑 Šeimininkas' : p.ready ? '✓ Pasiruošęs' : 'Laukia pasiruošimo'}${!p.connected ? ' · atsijungęs' : ''}</small></div><span class="onlinePlayerFlag">${p.ready ? '✓' : '⋯'}</span></div>`,
        )
        .join('') +
      Array.from(
        { length: Math.max(0, rules.max - room.players.length) },
        () => '<div class="onlineSeatVacant">＋ Laisva vieta</div>',
      ).join('');
    const start = $('onlineStartBtn'),
      ready = $('onlineReadyBtn');
    start.hidden = !!rules.matchmaking || !you.host;
    ready.hidden = !!rules.matchmaking || !!you.host;
    start.disabled = room.players.length < 2 || !room.players.every((p) => p.ready && p.connected);
    ready.textContent = you.ready ? '✓ Pasiruošęs · atšaukti' : 'Pasiruošęs';
    $('onlineLobbyHint').textContent = rules.matchmaking
      ? 'Laukiama likusių RANKED žaidėjų…'
      : you.host
        ? 'Partiją gali pradėti tik šeimininkas, kai visi pasiruošę.'
        : 'Paspausk „Pasiruošęs“, kad šeimininkas galėtų pradėti.';
  }
  const suitRed = (s) => s === '♥' || s === '♦';
  function markup(c, attrs = '', extraClass = '') {
    if (!c) return '';
    return `<button type="button" class="playing ${suitRed(c.s) ? 'red' : ''} ${extraClass}" ${attrs}><span class="corner">${quote(c.r)}${quote(c.s)}</span><span class="centerSuit">${quote(c.s)}</span><span class="lowcorner">${quote(c.r)}${quote(c.s)}</span></button>`;
  }
  function card(c, cls = '', attrs = '', asButton = false) {
    if (!c) return `<div class="playing blank">·</div>`;
    const inner = `<span class="corner">${quote(c.r)}${quote(c.s)}</span><span class="centerSuit">${quote(c.s)}</span><span class="lowcorner">${quote(c.r)}${quote(c.s)}</span>`;
    return `<${asButton ? 'button' : 'div'} ${asButton ? 'type="button"' : ''} class="playing ${suitRed(c.s) ? 'red' : ''} ${cls}" ${attrs}>${inner}</${asButton ? 'button' : 'div'}>`;
  }
  function closeOverlays() {
    closeHand();
    closePeek();
    if ($('onlineQuitDialog')?.open) $('onlineQuitDialog').close('stay');
    $('privateReveal').classList.remove('visible');
    $('privateRevealCard').replaceChildren();
    if ($('ksReactionDialog')?.open) $('ksReactionDialog').close();
  }
  function closeHand() {
    $('onlineHandOverlay').classList.remove('visible');
  }
  function showHand() {
    $('onlineHandOverlay').classList.add('visible');
  }
  function closePeek() {
    peekChoice = false;
    clearTimeout(peekTimer);
    $('onlinePowerOverlay').classList.remove('visible');
    $('onlinePowerOverlay').setAttribute('aria-hidden', 'true');
    $('onlinePowerContent').innerHTML = '';
    $('onlinePowerBarTimer').hidden = true;
  }
  function peekDialog(title, intro, body, note = 'Rodomos tik rankos kortos, ne užverstos stalo kortos.') {
    const overlay = $('onlinePowerOverlay');
    overlay.classList.add('visible');
    overlay.setAttribute('aria-hidden', 'false');
    $('onlinePowerTitle').textContent = title;
    $('onlinePowerIntro').textContent = intro;
    $('onlinePowerContent').innerHTML = body;
    $('onlinePowerNote').textContent = note;
  }
  function targets() {
    return (
      room?.players?.map((p, i) => ({ ...p, index: i })).filter((p) => p.index !== room.you && !p.out) || []
    );
  }
  function requestPeek(which, index) {
    if (
      peekPending ||
      !room ||
      Date.now() - offset < (room.introUntil || 0) ||
      room.phase !== 'playing' ||
      room.rules?.ranked ||
      room.players[room.you]?.out
    )
      return;
    const cost = which === 'all' ? 3 : 1;
    if ((room.players[room.you].credits ?? 0) < cost) {
      toast('Nepakanka kreditų');
      return;
    }
    if (which === 'all' && targets().length < 2) {
      toast('Liko tik vienas priešininkas');
      return;
    }
    if (which === 'one' && index == null) {
      peekChoice = true;
      peekDialog(
        'Pasirink priešininką',
        'Už 1 kreditą matysi jo rankos kortas 4,5 sekundės.',
        `<div class="powerTargets">${targets()
          .map(
            (p) =>
              `<button type="button" class="powerTarget" data-online-target="${p.index}"><span class="powerAvatar">${ava(p.avatar)}</span><span><strong>${quote(p.name)}</strong><small>${p.handCount} rankoje</small></span></button>`,
          )
          .join('')}</div>`,
        'Jei pasirinktas žaidėjas rankoje kortų neturi, kreditai nebus nuskaičiuoti.',
      );
      return;
    }
    closePeek();
    const requestId = Date.now().toString(36) + '-' + (++peekNumber).toString(36);
    peekPending = send('peek', {
      kind: which,
      matchId: room.matchId,
      requestId,
      ...(index == null ? {} : { target: index }),
    });
    if (peekPending) {
      $('onlinePowerOne').disabled = true;
      $('onlinePowerAll').disabled = true;
    }
  }
  function renderPeek(packet) {
    closePeek();
    const parts = packet.targets || [];
    if (window.TrojkeDemo?.setCreditsFromOnline) window.TrojkeDemo.setCreditsFromOnline(packet.credits);
    if (!parts.length) {
      toast('Priešininkai kortų rankoje neturi – kreditai nenuskaičiuoti');
      return;
    }
    peekDialog(
      parts.length === 1 ? `${parts[0].name} · kortos` : 'Priešininkų kortos',
      `Panaudota kreditų: ${packet.cost}. Kortas matysi 4,5 sekundės.`,
      parts
        .map(
          (p) =>
            `<section class="powerOpponent"><div class="powerOpponentName"><span class="powerAvatarInline">${ava(p.avatar)}</span>${quote(p.name)} · ${p.hand.length} rankoje</div><div class="powerCards">${p.hand.length ? p.hand.map((c) => card(c)).join('') : '<span class="powerEmptyHand">Šiuo metu rankoje kortų nėra</span>'}</div></section>`,
        )
        .join(''),
    );
    const bar = $('onlinePowerBarTimer');
    bar.hidden = false;
    bar.replaceWith(bar.cloneNode(true));
    peekTimer = setTimeout(closePeek, 4500);
    if (room?.players?.[room.you]) {
      room.players[room.you].credits = packet.credits;
      $('onlinePowerCoins').textContent = packet.credits;
    }
  }
  function onlineFitHand(n) {
    const host = $('onlineHand'),
      vw = window.innerWidth,
      vh = window.innerHeight,
      compact = vh < 720;
    const available = Math.max(215, host.clientWidth - 14);
    const rows = n > 13 && vh >= 900 ? 2 : 1,
      countInRow = Math.max(1, Math.ceil(n / rows));
    const maximum = rows === 2 ? 64 : compact ? 57 : 66,
      minimum = rows === 2 ? 54 : compact ? 48 : 50,
      gap = 5;
    const fitted = Math.floor((available - gap * (countInRow - 1)) / countInRow);
    const w = Math.min(maximum, Math.max(minimum, fitted)),
      h = rows === 2 ? (vh < 820 ? 69 : 78) : compact ? (vh < 600 ? 59 : 72) : 92,
      padTop = rows === 2 ? 9 : 10;
    const total = rows * h + (rows - 1) * 4 + padTop + 4,
      size = rows === 2 ? Math.min(15, Math.round(w * 0.28)) : Math.min(17, Math.round(w * 0.29));
    const contentWidth = countInRow * w + Math.max(0, countInRow - 1) * gap,
      scrollable = contentWidth > available;
    const props = {
      '--hand-rows': String(rows),
      '--hand-cols': String(countInRow),
      '--hand-card-w': w + 'px',
      '--hand-card-h': h + 'px',
      '--hand-total-h': total + 'px',
      '--hand-gap': gap + 'px',
      '--hand-row-gap': '4px',
      '--hand-pad-top': padTop + 'px',
      '--hand-pad': (rows === 2 ? 3 : 4) + 'px',
      '--hand-corner': size + 'px',
      '--hand-suit': Math.round(Math.min(34, w * 0.52)) + 'px',
      '--hand-low': Math.round(size * 0.75) + 'px',
      '--hand-justify': scrollable ? 'start' : 'center',
    };
    for (const [key, v] of Object.entries(props)) host.style.setProperty(key, v);
    const scale = vh < 550 ? 0.57 : vh < 680 ? 0.66 : vh < 800 ? 0.83 : 1;
    const board = $('onlineGame');
    board.style.setProperty('--table-scale', String(scale));
    board.style.setProperty('--table-row-h', Math.ceil(108 * scale) + 'px');
    board.style.setProperty('--table-slot-w', Math.ceil(68 * scale) + 'px');
    host.classList.remove('dense');
    board.classList.toggle('manyCards', n > 16);
    host.dataset.rows = String(rows);
    host.dataset.visibleCards = String(n);
    host.dataset.scrollable = String(scrollable);
    host.classList.toggle('is-centered', !scrollable && n > 0);
    return scrollable;
  }
  function canPlaySelection(chosen) {
    return !!room && window.KarmaRules.group(chosen, (room.pile || []).at(-1), room.rules.equal);
  }
  function myTurn() {
    return (
      !!room &&
      !(room.introUntil && Date.now() - offset < room.introUntil) &&
      !window.KarmaCards?.isDealing($('onlineGame')) &&
      room.phase === 'playing' &&
      room.turn === room.you &&
      !room.players[room.you]?.out &&
      !movePending
    );
  }
  function submitMove(body) {
    if (!myTurn()) return false;
    const snapshot = { moves: room.moves, matchId: room.matchId };
    if (!send('move', { ...body, expectedMoves: snapshot.moves, matchId: snapshot.matchId })) return false;
    movePending = snapshot;
    $('onlinePlayBtn').disabled = true;
    $('onlineDrawerPlay').disabled = true;
    $('onlinePickupBtn').disabled = true;
    return true;
  }
  function onlineGesture(node) {
    if (!myTurn()) return null;
    const snapshot = room,
      id = node.dataset.onlineCard,
      zone = node.dataset.onlineTable,
      j = Number(node.dataset.slot);
    return () => {
      if (
        !myTurn() ||
        room.matchId !== snapshot.matchId ||
        room.moves !== snapshot.moves ||
        room.code !== snapshot.code
      )
        return false;
      if (id) {
        const hand = room.players[room.you].hand || [],
          ids = selected.has(id) ? [...selected] : [id],
          chosen = ids.map((i) => hand.find((c) => c.id === i));
        if (chosen.some((c) => !c) || !canPlaySelection(chosen)) {
          toast('Šių kortų mesti negalima');
          return false;
        }
        if (submitMove({ kind: 'play', zone: 'hand', ids })) {
          selected.clear();
          closeHand();
          return true;
        }
        return false;
      }
      return submitMove({ kind: 'play', zone, index: j });
    };
  }
  function checkServer(packet) {
    if (!['rooms_list', 'state', 'rank_info'].includes(packet.type)) return;
    const version = packet.version || 'senesnė';
    if (serverVersion !== version) {
      serverVersion = version;
      if (version !== CLIENT_VERSION) toast('Serverio versija neatitinka žaidimo. Atnaujink Render serverį.');
    }
    serverStatus(
      version === CLIENT_VERSION ? 'Prisijungta · ' + version : 'Serverį reikia atnaujinti (' + version + ')',
    );
  }
  function animationsOn() {
    return (
      window.TrojkeDemo?.settings?.animations !== false &&
      !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    );
  }
  let resizeFrame = 0;
  window.addEventListener('resize', () => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(() => {
      if (!room || !$('onlineGame').classList.contains('on') || window.KarmaCards?.isDealing($('onlineGame')))
        return;
      const n = room.players[room.you]?.hand?.length || 0;
      onlineFitHand(n);
      window.KarmaCards?.layout($('onlineHand'), n);
    });
  });
  function playView(incomingSource) {
    if (!room) return;
    show('onlineGame');
    if (window.KarmaCards?.isDealing($('onlineGame'))) return;
    const previousHand = window.KarmaCards?.snapshot($('onlineHand')),
      prevScroll = $('onlineHandGrid').scrollTop;
    const you = room.players[room.you],
      active = myTurn(),
      rankings = room.order || [];
    $('onlineGameRoom').textContent = room.rules?.solo
      ? 'PRIEŠ KOMPIUTERĮ · PASKYRA'
      : `KAMBARYS ${room.code}`;
    const opp = room.players.map((p, i) => ({ ...p, index: i })).filter((p) => p.index !== room.you);
    $('onlineOpponents').innerHTML = opp
      .map(
        (p) =>
          `<div class="opp ${room.turn === p.index ? 'current' : ''} ${p.out ? 'out' : ''}"><div class="portrait">${ava(p.avatar)}</div><div class="oppname">${quote(p.name)} ${p.out ? '✓' : ''}</div><div class="oppinfo">${p.handCount} rankoje ${!p.connected ? '· neprisijungęs' : ''}</div><div class="oppCards">${p.up.map((c, j) => `<div class="oppCardSlot">${p.down[j] ? '<div class="playing back oppCardBack"></div>' : ''}${c ? card(c, `oppCardFace ${p.down[j] ? '' : 'solo'}`) : !p.down[j] ? '<div class="mininone oppCardEmpty"></div>' : ''}</div>`).join('')}</div></div>`,
      )
      .join('');
    $('onlineDeck').innerHTML = room.deckCount
      ? '<div class="playing back"></div>'
      : '<div class="playing blank">×</div>';
    $('onlineDeckLabel').textContent = `Kaladė · ${room.deckCount}`;
    const pile = room.pile || [];
    $('onlinePile').classList.remove('specialShowing');
    $('onlinePile').innerHTML = pile.length
      ? pile
          .slice(-3)
          .map((c) => card(c))
          .join('')
      : '<div class="playing blank">+</div>';
    $('onlinePile').disabled = !pile.length;
    $('onlinePileLabel').textContent = `Krūva · ${pile.length}` + (pile.length ? ' · spausk peržiūrai' : '');
    $('onlineStatusLabel').textContent = active
      ? 'TAVO ĖJIMAS'
      : `ŽAIDŽIA ${room.players[room.turn]?.name?.toUpperCase() || 'PRIEŠININKAS'}`;
    $('onlineStatus').classList.toggle('mine', active);
    $('onlineLast').textContent = room.last || '';
    const hand = you.hand || [];
    selected = new Set([...selected].filter((id) => hand.some((c) => c.id === id)));
    const canUp = active && !hand.length && !room.deckCount,
      canDown = canUp && !you.up.some(Boolean);
    $('onlineOwnTable').innerHTML = you.down
      .map(
        (c, i) =>
          `<div class="cardslot">${c ? (canDown ? '<button type="button" class="playing back pickable" data-online-table="down" data-slot="' + i + '"></button>' : '<div class="playing back"></div>') : '<div class="playing blank">·</div>'}${you.up[i] ? card(you.up[i], `up ${canUp ? (window.KarmaRules.valid(you.up[i], pile.at(-1), room.rules.equal) ? 'pickable' : 'risk') : ''}`, canUp ? `data-online-table="up" data-slot="${i}"` : '', canUp) : ''}</div>`,
      )
      .join('');
    const handMarkup = hand.length
      ? hand
          .map((c) =>
            card(
              c,
              `${selected.has(c.id) ? 'selected ' : ''}${active && window.KarmaRules.valid(c, pile.at(-1), room.rules.equal) ? 'pickable' : ''}`,
              `data-online-card="${quote(c.id)}"`,
              true,
            ),
          )
          .join('')
      : '<span class="tip">Ranka tuščia – rinkis kortą ant stalo</span>';
    $('onlineHand').innerHTML = handMarkup;
    $('onlineHandGrid').innerHTML = handMarkup;
    $('onlineHandGrid').scrollTop = prevScroll;
    $('onlineHandCount').textContent = `${hand.length} kortų · pasirink paspausdamas`;
    $('onlineHandLabel').textContent = `TAVO RANKA · ${hand.length}`;
    $('onlineHandHint').style.visibility = hand.length > 6 ? 'visible' : 'hidden';
    $('onlineHandHint').textContent = 'Didesnės kortos – „Visos kortos“';
    $('onlineOpenHand').textContent = `▦ Visos kortos (${hand.length})`;
    onlineFitHand(hand.length);
    window.KarmaCards?.layout($('onlineHand'), hand.length);
    $('onlineHand').scrollLeft = 0;
    window.KarmaCards?.settle($('onlineHand'), previousHand, incomingSource);
    const valid = active && !movePending && canPlaySelection(hand.filter((c) => selected.has(c.id)));
    $('onlinePlayBtn').disabled = !valid;
    $('onlineDrawerPlay').disabled = !valid;
    $('onlinePlayBtn').textContent = selected.size ? `Mesti pasirinktas (${selected.size})` : 'Mesti kortą';
    $('onlineDrawerPlay').textContent = $('onlinePlayBtn').textContent;
    $('onlinePickupBtn').disabled = !active || !!movePending || !pile.length;
    $('onlineRemain').textContent =
      hand.length + you.up.filter(Boolean).length + you.down.filter(Boolean).length;
    $('onlineStep').textContent = `Ėjimas ${room.moves + 1}`;
    $('onlineGameMode').textContent = room.rules?.ranked
      ? 'ONLINE · RANKED'
      : room.rules?.solo
        ? 'KOMPIUTERIS · PASKYRA'
        : 'ONLINE · VIRTUALŪS';
    $('onlinePowerCoins').textContent = you.credits ?? window.TrojkeDemo?.getWallet?.()?.credits ?? 0;
    const canPeek =
      !peekPending &&
      room.phase === 'playing' &&
      !you.out &&
      !room.rules?.ranked &&
      !(room.introUntil && Date.now() - offset < room.introUntil);
    $('onlinePowerOne').disabled = !canPeek || !targets().length || (you.credits || 0) < 1;
    $('onlinePowerAll').disabled = !canPeek || targets().length < 2 || (you.credits || 0) < 3;
    $('onlinePowerOne').title = room.rules?.ranked
      ? 'RANKED partijose peržiūros galios neleidžiamos'
      : 'Pamatyti vieno priešininko ranką už 1 kreditą';
    $('onlinePowerAll').title = room.rules?.ranked
      ? 'RANKED partijose peržiūros galios neleidžiamos'
      : 'Pamatyti visų priešininkų rankas už 3 kreditus';
    $('onlineClockWrap').hidden = !!(room.introUntil && Date.now() - offset < room.introUntil);
    $('onlineEnd').hidden = true;
  }
  let finalRevealKey = null,
    finalRevealTimer = null,
    onlineWarnKey = null;
  function revealFinished(previous, packet, restoring) {
    const key = `${packet.code}:${packet.matchId}:${packet.moves}`;
    if (finalRevealKey === key && finalRevealTimer !== null) return;
    if (
      !restoring &&
      previous?.phase === 'playing' &&
      previous.matchId === packet.matchId &&
      packet.moves > previous.moves &&
      packet.lastCards?.length
    ) {
      clearTimeout(finalRevealTimer);
      finalRevealKey = key;
      playView();
      closeHand();
      $('onlineClockWrap').hidden = true;
      $('onlineStatusLabel').textContent = 'Žaidimas baigtas';
      $('onlinePile').innerHTML = packet.lastCards
        .slice(-3)
        .map((c) => card(c))
        .join('');
      $('onlinePile').disabled = true;
      if (animationsOn())
        $('onlinePile')
          .querySelector('.playing:last-child')
          ?.animate?.(
            [
              { transform: 'translateY(42px) rotate(-12deg)', opacity: 0.6 },
              { transform: 'translateY(0) rotate(0deg)', opacity: 1 },
            ],
            { duration: 340, easing: 'ease-out' },
          );
      finalRevealTimer = setTimeout(() => {
        finalRevealTimer = null;
        if (
          room?.phase === 'finished' &&
          `${room.code}:${room.matchId}:${room.moves}` === key &&
          $('onlineGame').classList.contains('on')
        )
          finished();
      }, 1300);
    } else finished();
  }
  function finished() {
    if (!room) return;
    playView();
    $('onlineClockWrap').hidden = true;
    $('onlineStatusLabel').textContent = 'Žaidimas baigtas';
    const place = (room.order || []).indexOf(room.you) + 1;
    const serial = `${room.code}:${room.matchId || 'old'}:${place}`;
    let reward = matchRewards.get(serial);
    if (!reward) {
      let recorded = false;
      try {
        recorded = localStorage.getItem('trojke_online_result_' + serial) === '1';
      } catch (_) {}
      if (place > 0 && receivedResultKey !== serial && !recorded) {
        reward = window.KarmaAccounts?.active()
          ? { gained: room.accountXP || 0 }
          : room.forfeited
            ? { gained: 0 }
            : window.TrojkeDemo?.recordOnlineMatch?.(
                place,
                room.players.length,
                room.code,
                !!room.rules?.ranked,
              ) || { gained: 0 };
        if (!window.KarmaAccounts?.active() && !room.rules?.solo && room.forfeited !== true)
          window.KarmaPass?.earned(place, !!room.rules?.ranked);
        receivedResultKey = serial;
        storageSet('trojke_online_result_' + serial, '1');
      } else {
        reward = { gained: 0 };
      }
      matchRewards.set(serial, reward);
    }
    if (window.KarmaAccounts?.active() && Number.isInteger(room.accountXP)) reward.gained = room.accountXP;
    if (matchRewards.size > 32) matchRewards.delete(matchRewards.keys().next().value);
    const gained = reward.gained || 0,
      ranked = !!room.rules?.ranked,
      rating = room.rankSelf,
      medals = ['🥇', '🥈', '🥉', '🏅'],
      xp = window.TrojkeDemo?.getProfile?.()?.xp || 0;
    const levelInfo = (total) => {
      let lvl = 1,
        n = total,
        need = 100;
      while (n >= need && lvl < 500) {
        n -= need;
        lvl++;
        need = 100 + (lvl - 1) * 40;
      }
      return { lvl, n, need };
    };
    const info = levelInfo(xp),
      percent = Math.min(100, Math.floor((100 * info.n) / info.need));
    $('onlineEnd').hidden = false;
    const rankDelta = rating ? (rating.delta >= 0 ? '+' : '') + rating.delta : '—';
    const endStats = ranked
      ? `<div class="resultV2Scores"><div class="resultV2Score"><small>RANK pokytis</small><strong>${rankDelta} RP</strong></div><div class="resultV2Score"><small>Reitingas</small><strong>${rating ? rating.points : '—'} RP</strong></div></div><p class="onlineMuted">${rating ? (rating.played < 5 ? `${rating.played}/5 kvalifikacinės partijos` : 'RANK rezultatas išsaugotas serveryje') : 'Laukiamas patvirtintas rezultatas iš serverio'}</p>`
      : `<div class="resultV2Scores"><div class="resultV2Score"><small>Žetonų pokytis</small><strong>${room.accountBankChange > 0 ? '+' : ''}${room.accountBankChange || 0} ◆</strong></div><div class="resultV2Score"><small>Gauta patirties</small><strong>+${gained} XP</strong></div></div><div class="resultV2XP"><div class="resultV2XPHead"><b>${info.lvl} LYGIS</b><strong>${info.n} / ${info.need}</strong></div><div class="resultV2Bar"><span style="--xp-to:${percent}%;--xp-from:0%"></span></div></div>`;
    $('onlineEnd').innerHTML =
      `<div class="resultV2"><div class="resultV2Icon">${medals[place - 1] || '🏆'}</div><div class="resultV2Title">${place} VIETA</div><div class="resultV2Sub">Partija su ${room.players.length} žaidėjais · ${ranked ? 'RANKED' : room.rules?.solo ? 'prieš kompiuterį' : 'online'}</div>${room.savingResult ? '<p role="status">Partijos rezultatas išsaugomas…</p>' : endStats}<div class="onlineEndActions">${room.rules?.matchmaking ? '<button class="onlineBtnPrimary" data-online="rankAgain">Ieškoti kitos RANKED partijos</button>' : room.rules?.solo ? '<button class="onlineBtnPrimary" data-online="soloAgain">Žaisti dar kartą</button>' : room.rules?.ranked ? (room.players[room.you]?.host ? '<button class="onlineBtnPrimary" data-online="again">Žaisti dar kartą</button>' : '<p>Lauk naujos partijos.</p>') : `<button class="onlineBtnPrimary" data-online="rematch" ${room.savingResult || room.rematchVoted || room.players.some((p) => !p.connected) ? 'disabled' : ''}>${room.rematchVoted ? 'Laukiama žaidėjų' : 'Siūlyti revanšą'} · ${room.rematchVotes || 0}/${room.players.length}</button>`}<button class="onlineBtnSecondary" data-online="leave">Meniu</button></div></div>`;
    if (ranked && rating) {
      rankInfo = {
        supported: true,
        authorized: true,
        points: rating.points,
        played: rating.played,
        wins: rating.wins,
        placements: rating.placements,
      };
      rankSupported = true;
      renderRank();
      announceProfileRank('ready', rankInfo);
    }
  }
  function onMessage(packet) {
    if (packet.type === 'reaction') {
      if (room?.code === packet.code) window.KarmaSocial?.reaction(packet);
      return;
    }
    checkServer(packet);

    if (packet.type === 'rank_info') {
      rankProbe = false;
      rankSupported = packet.supported === true && packet.authorized === true;
      rankInfo = rankSupported ? packet : null;
      rankQueueSupported = rankSupported && packet.matchmaking === true;
      rankMatchSizes = Array.isArray(packet.matchSizes)
        ? packet.matchSizes.filter((v) => [2, 3, 4].includes(v))
        : [2];
      renderRank();
      announceProfileRank(rankSupported ? 'ready' : 'unavailable', rankInfo);
      if (pendingRankedCreate) {
        pendingRankedCreate = false;
        if (rankSupported) create();
        else toast('RANKED reikia atnaujinto serverio.');
      }
      if (pendingRankQueue) {
        pendingRankQueue = false;
        if (rankQueueSupported) queueJoin();
        else toast('RANKED paieškai reikia naujos Render serverio versijos.');
      }
      return;
    }
    if (packet.type === 'rooms_list') {
      renderPublicRooms(packet.rooms);
      return;
    }
    if (packet.type === 'queue_status') {
      queued = packet.status === 'waiting';
      if (queued) onlineMode = 'ranked';
      renderRank();
      $('rankedQueueStatus').textContent = queued
        ? `Ieškoma ${packet.size || $('rankedPlayerCount').value} žaidėjų partijos…`
        : packet.status === 'cancelled'
          ? 'Paieška atšaukta.'
          : 'Paieška nepradėta.';
      return;
    }
    if (packet.type === 'match_cancelled') {
      queued = false;
      rankReplayPending = false;
      if (room?.phase === 'lobby' && room.rules?.matchmaking) {
        room = null;
        cleanSession();
        closeOverlays();
        showHub();
      }
      renderRank();
      $('rankedQueueStatus').textContent = packet.message || 'Partija atšaukta. Pradėk naują paiešką.';
      toast(packet.message || 'Partija atšaukta');
      return;
    }
    if (packet.type === 'match_found') {
      onlineMode = 'ranked';
      queued = false;
      renderRank();
      $('rankedQueueStatus').textContent = 'Žaidėjai rasti! Jungiamasi į partiją…';
      if (packet.code) join(packet.code);
      return;
    }
    if (packet.type === 'error') {
      if (!packet.op || packet.op === 'peek') peekPending = false;
      if (!packet.op || packet.op === 'move') movePending = null;
      if (
        packet.op === 'join' &&
        /Sesija nebegalioja|Kambarys nerastas/.test(packet.message || '') &&
        (reconnectJob || resuming)
      ) {
        cleanSession();
        resuming = false;
        showHub();
      }
      if (reconnectJob) {
        cancelReconnect();
        showHub();
        toast(packet.message || 'Nepavyko atkurti partijos');
        return;
      }
      resuming = false;
      if (room?.phase === 'playing') playView();
      if (rankProbe && /Nežinomas veiksmas|Unknown action/i.test(packet.message || '')) {
        rankProbe = false;
        rankSupported = false;
        renderRank();
        if (pendingRankedCreate) {
          pendingRankedCreate = false;
          toast('RANKED reikia atnaujinto serverio.');
        }
        return;
      }
      if (queued && (!packet.op || packet.op === 'queue_join')) {
        queued = false;
        renderRank();
      }
      toast(packet.message || 'Klaida');
      return;
    }
    if (packet.type === 'peek_result') {
      peekPending = false;
      if (room?.phase === 'playing' && $('onlineGame').classList.contains('on')) {
        if (packet.cost > 0) window.KarmaExperience?.play('flip');
        renderPeek(packet);
        playView();
      }
      return;
    }
    if (packet.type === 'session') {
      resuming = false;
      queued = false;
      session = { code: packet.code, token: packet.token, url: ($('onlineServerUrl').value || '').trim() };
      storageSet(SESSION_KEY, session);
      return;
    }
    if (packet.type === 'state') {
      if (
        room?.matchId &&
        packet.matchId === room.matchId &&
        (packet.moves < room.moves || (room.phase === 'finished' && packet.phase === 'playing'))
      )
        return;
      if (
        movePending &&
        (packet.moves !== movePending.moves ||
          packet.matchId !== movePending.matchId ||
          packet.phase !== 'playing')
      )
        movePending = null;
      if (packet.phase !== 'playing' || room?.matchId !== packet.matchId) {
        peekPending = false;
        selected.clear();
        closeOverlays();
      }
      if (packet.players[packet.you]?.out && $('onlineQuitDialog')?.open) $('onlineQuitDialog').close('stay');
      const restoring = !!reconnectJob;
      if (reconnectJob) {
        cancelReconnect();
        toast('Partija atkurta');
      }
      const previous = room,
        lastPhase = room?.phase;
      room = packet;
      if (
        previous?.matchId !== packet.matchId ||
        previous?.moves !== packet.moves ||
        packet.phase !== 'playing'
      )
        window.KarmaCards?.cancel($('onlineGame'));
      if (
        finalRevealTimer !== null &&
        (packet.phase !== 'finished' || finalRevealKey !== `${packet.code}:${packet.matchId}:${packet.moves}`)
      ) {
        clearTimeout(finalRevealTimer);
        finalRevealTimer = null;
      }
      window.KarmaExperience?.online(previous, packet, restoring);
      if (!packet.accountState && !window.KarmaAccounts?.active() && packet.phase === 'playing') {
        const remaining = packet.players[packet.you]?.credits;
        if (Number.isSafeInteger(remaining) && remaining < window.TrojkeDemo.getWallet().credits)
          window.TrojkeDemo.setCreditsFromOnline(remaining);
      }
      if (packet.accountState && window.KarmaAccounts?.active())
        window.KarmaAccounts.receive(packet.accountState);
      offset = Date.now() - (packet.now || Date.now());
      if (packet.phase === 'lobby') {
        selected.clear();
        lobbyState();
      } else if (packet.phase === 'playing') {
        if (previous?.matchId !== packet.matchId) $('onlineHand').replaceChildren();
        const incomingSource =
          previous?.matchId === packet.matchId &&
          packet.moves === previous.moves + 1 &&
          packet.players[packet.you]?.hand?.some(
            (c) => !previous.players[previous.you]?.hand?.some((x) => x.id === c.id),
          )
            ? $(packet.deckCount < previous.deckCount ? 'onlineDeck' : 'onlinePile').getBoundingClientRect()
            : null;
        playView(incomingSource);
        const fresh = !restoring && packet.moves === 0 && previous?.matchId !== packet.matchId;
        const introLeft = Math.max(0, (packet.introUntil || 0) - (Date.now() - offset));
        if (introLeft > 0) $('onlineStatusLabel').textContent = 'KORTOS DALINAMOS…';
        if (fresh && introLeft > 350 && window.KarmaCards && animationsOn()) {
          $('onlineClockWrap').hidden = true;
          $('onlineStatusLabel').textContent = 'KORTOS DALINAMOS…';
          window.KarmaCards.deal($('onlineGame'), {
            online: true,
            initialDeckCount: 52,
            finalDeckCount: packet.deckCount,
            duration: Math.min(3600, introLeft - 80),
            onDone: () => {
              if (room?.matchId === packet.matchId && room.phase === 'playing') {
                playView();
                setTimeout(
                  () => {
                    if (
                      room?.matchId === packet.matchId &&
                      room.phase === 'playing' &&
                      $('onlineGame').classList.contains('on')
                    )
                      playView();
                  },
                  Math.max(0, (packet.introUntil || 0) - (Date.now() - offset)) + 25,
                );
              }
            },
          });
        }
        if (previous?.phase === 'playing' && packet.moves > previous.moves && packet.lastCards?.length) {
          const currentMoves = packet.moves,
            newPile = packet.pile || [],
            oldPile = previous.pile || [];
          $('onlinePile').classList.remove('specialShowing');
          if (!newPile.length && (packet.lastCards[0]?.r === '3' || packet.last.includes('užvertė'))) {
            $('onlinePile').innerHTML = [...oldPile.slice(-3), ...packet.lastCards]
              .slice(-4)
              .map((c) => card(c))
              .join('');
            $('onlinePile').classList.add('specialShowing');
            setTimeout(() => {
              if (
                room?.matchId === packet.matchId &&
                room?.moves === currentMoves &&
                room?.phase === 'playing'
              ) {
                $('onlinePile').innerHTML = '<div class="playing blank">+</div>';
                $('onlinePile').classList.remove('specialShowing');
              }
            }, 370);
          } else if (newPile.length) {
            const latest = $('onlinePile').querySelector('.playing:last-child');
            if (packet.lastCards.some((c) => ['2', '3', '10'].includes(c.r))) {
              $('onlinePile').classList.add('specialShowing');
              setTimeout(() => {
                if (room?.matchId === packet.matchId && room?.moves === currentMoves)
                  $('onlinePile').classList.remove('specialShowing');
              }, 370);
            }
            if (animationsOn())
              latest?.animate?.(
                [
                  { transform: 'translateY(42px) rotate(-12deg)', opacity: 0.6 },
                  { transform: 'translateY(0) rotate(0deg)', opacity: 1 },
                ],
                { duration: 340, easing: 'ease-out' },
              );
          }
        }
      } else if (packet.phase === 'finished') {
        revealFinished(previous, packet, restoring);
      }
      if (lastPhase === 'lobby' && packet.phase === 'playing') toast('Partija prasidėjo!');
      return;
    }
    if (packet.type === 'left') {
      movePending = null;
      peekPending = false;
      closeOverlays();
      room = null;
      selected.clear();
      cleanSession();
      showHub();
      if (sock?.readyState === WebSocket.OPEN) requestRank();
      if (rankReplayPending) {
        rankReplayPending = false;
        renderRank();
        queueJoin();
      }
      if (soloReplay) {
        const config = soloReplay;
        soloReplay = null;
        solo(config);
      }
      return;
    }
    if (packet.type === 'private_card') {
      window.KarmaExperience?.play('flip');
      if (room?.phase === 'playing' && $('onlineGame').classList.contains('on')) {
        const overlay = $('privateReveal');
        $('privateRevealCard').innerHTML = card(packet.card);
        overlay.classList.add('visible');
        setTimeout(() => {
          if ($('onlineGame').classList.contains('on') || !$('game').classList.contains('on')) {
            overlay.classList.remove('visible');
            $('privateRevealCard').innerHTML = '';
          }
        }, 1800);
      }
      return;
    }
  }
  function play() {
    if (!room) return;
    const hand = room.players[room.you]?.hand || [];
    const chosen = hand.filter((c) => selected.has(c.id));
    if (!chosen.length) {
      toast('Pasirink bent vieną kortą');
      return;
    }
    if (!canPlaySelection(chosen)) {
      toast('Šių kortų mesti negalima');
      return;
    }
    const ranks = new Set(chosen.map((c) => c.r));
    if (ranks.size !== 1) {
      toast('Rinkis tik vienodos vertės kortas');
      return;
    }
    if (submitMove({ kind: 'play', zone: 'hand', ids: chosen.map((c) => c.id) })) {
      selected.clear();
      closeHand();
    }
  }
  let soloReplay = null;
  function onlineToastOrLeave(toMenu = false) {
    cancelReconnect(true);
    readyAction = null;
    resuming = false;
    peekPending = false;
    clearTimeout(finalRevealTimer);
    finalRevealTimer = null;
    movePending = null;
    rankReplayPending = false;
    soloReplay = null;
    queueCancel();
    closeOverlays();
    if (room && !preview) {
      if (window.KarmaAccounts?.active() && room.phase === 'playing' && sock) {
        // The departing socket does not receive the final state broadcast.
        sock.addEventListener(
          'close',
          () => {
            if (!room && $('menu').classList.contains('on')) window.KarmaAccounts.refresh();
          },
          { once: true },
        );
      }
      send('leave');
      cleanSession();
    }
    preview = false;
    room = null;
    selected.clear();
    if (sock) {
      const old = sock;
      sock = null;
      old.close();
    }
    serverStatus('Atsijungta');
    if (toMenu) show('menu');
    else showHub();
  }
  const quitDialog = $('onlineQuitDialog');
  let quitMatch = null;
  function leaveFromGame() {
    if (room?.phase === 'playing' && !room.players[room.you].out && quitDialog) {
      quitMatch = room.matchId;
      $('onlineQuitInfo').textContent = room.rules.ranked
        ? 'Pasitraukimas bus įskaitytas į RANKED rezultatą.'
        : room.rules.stake
          ? 'Išėjęs prarasi įnašą ir negausi XP.'
          : 'Išėjęs negausi šios partijos XP.';
      quitDialog.returnValue = 'stay';
      if (!quitDialog.open) quitDialog.showModal();
      return;
    }
    onlineToastOrLeave(true);
  }
  quitDialog?.addEventListener('close', () => {
    if (quitDialog.returnValue === 'leave' && room?.phase === 'playing' && room.matchId === quitMatch)
      onlineToastOrLeave(true);
    quitMatch = null;
  });
  function clickAction(action) {
    switch (action) {
      case 'modeCasual':
        setOnlineMode('casual');
        break;
      case 'modeRanked':
        setOnlineMode('ranked');
        break;
      case 'goBack':
        onlineToastOrLeave(true);
        break;
      case 'lobbyBack':
        leaveFromGame();
        break;
      case 'create':
        create();
        break;
      case 'queueJoin':
        queueJoin();
        break;
      case 'queueCancel':
        queueCancel();
        break;
      case 'openPublicRooms':
        openPublicRooms();
        break;
      case 'closePublicRooms':
        closePublicRooms();
        break;
      case 'refreshRooms':
        connect(() => requestPublicRooms());
        break;
      case 'join':
        join($('onlineJoinCode').value);
        break;
      case 'copy': {
        const code = room?.code || '';
        if (!code) return;
        navigator.clipboard
          ?.writeText(code)
          .then(() => toast('Kodas nukopijuotas'))
          .catch(() => toast(`Kambario kodas: ${code}`)) || toast(`Kambario kodas: ${code}`);
        break;
      }
      case 'toggleReady':
        send('ready', { value: !room.players[room.you].ready });
        break;
      case 'start':
        send('start');
        break;
      case 'leave':
        onlineToastOrLeave(room?.phase === 'finished');
        break;
      case 'play':
        play();
        break;
      case 'pickup':
        submitMove({ kind: 'take' });
        break;
      case 'showPile': {
        if (!room?.pile?.length) {
          toast('Krūva tuščia');
          break;
        }
        const rows = room.pile.map((c) => card(c)).join('');
        peekDialog(
          'Krūvos peržiūra',
          `Apačia → viršus · iš viso ${room.pile.length} kortų`,
          `<div class="pilePreview">${rows}</div>`,
          'Paskutinė korta – dabartinis krūvos viršus.',
        );
        break;
      }
      case 'peekOne':
        requestPeek('one');
        break;
      case 'peekAll':
        requestPeek('all');
        break;
      case 'closePeek':
        closePeek();
        break;
      case 'openHand':
        showHand();
        break;
      case 'closeHand':
        closeHand();
        break;
      case 'again':
        send('restart');
        break;
      case 'rematch':
        send('rematch', { matchId: room?.matchId });
        break;
      case 'soloAgain':
        if (room?.rules?.solo) {
          soloReplay = {
            max: room.rules.max,
            stake: room.rules.stake || 0,
            refill: room.rules.refill,
            equal: room.rules.equal,
          };
          send('leave');
        }
        break;
      case 'rankAgain':
        if (room) {
          rankReplayPending = true;
          send('leave');
        } else queueJoin();
        break;
      case 'resume': {
        cancelReconnect(true);
        const p = savedSession();
        if (p) {
          $('onlineServerUrl').value = p.url || '';
          join(p.code, p.token);
        }
        break;
      }
      case 'preview':
        previewRoom();
        break;
    }
  }
  function previewRoom() {
    if (sock && sock.readyState === WebSocket.OPEN) {
      toast('Išeik iš aktyvaus kambario prieš peržiūrą');
      return;
    }
    preview = true;
    const p = profile();
    room = {
      phase: 'lobby',
      code: 'DEMO21',
      you: 0,
      players: [{ name: p.name, avatar: p.avatar, ready: true, connected: true, host: true }],
      rules: {
        max: Number($('onlineSeats').value),
        timer: Number($('onlineTimer').value),
        refill: $('onlineRefill').checked,
        equal: $('onlineEqual').checked,
      },
      last: '',
      turn: 0,
    };
    lobbyState();
    $('onlineLobbyHint').textContent = 'Kambario peržiūra – dar neprisijungta prie serverio.';
    $('onlineStartBtn').disabled = true;
  }
  document.getElementById('publicRoomsModal')?.addEventListener('click', (e) => {
    if (e.target.id === 'publicRoomsModal') closePublicRooms();
  });
  window.addEventListener('karma-language-changed', renderRank);
  renderRank();
  document.addEventListener(
    'click',
    (event) => {
      const button = event.target.closest('button');
      if (!button) return;
      if (button.id === 'multiplayer') {
        if (window.KarmaAccounts?.hosted && !window.KarmaAccounts.ready()) return;
        event.stopImmediatePropagation();
        if (!queued && !room) setOnlineMode('casual');
        open();
        return;
      }
      const target = button.closest('[data-online-target]');
      if (target) {
        event.stopPropagation();
        requestPeek('one', Number(target.dataset.onlineTarget));
        return;
      }
      const act = button.dataset.online;
      if (act) {
        event.stopPropagation();
        if (act === 'joinPublic') {
          closePublicRooms();
          join(button.dataset.roomCode);
          return;
        }
        clickAction(act);
        return;
      }
      const handCard = button.closest('[data-online-card]');
      if (handCard) {
        if (!myTurn()) return;
        const id = handCard.dataset.onlineCard,
          hand = room.players[room.you].hand || [],
          c = hand.find((x) => x.id === id);
        if (!window.KarmaRules.valid(c, room.pile?.at(-1), room.rules.equal)) {
          toast('Šios kortos mesti negalima');
          return;
        }
        if (selected.has(id)) selected.delete(id);
        else {
          const first = hand.find((x) => selected.has(x.id));
          if (first && first.r !== c.r) selected.clear();
          selected.add(id);
        }
        playView();
        return;
      }
      const table = button.closest('[data-online-table]');
      if (table) {
        if (!room || room.phase !== 'playing' || room.turn !== room.you) return;
        submitMove({ kind: 'play', zone: table.dataset.onlineTable, index: Number(table.dataset.slot) });
        return;
      }
    },
    true,
  );
  $('rankedPlayerCount')?.addEventListener('change', () => {
    if (queued) {
      queueCancel();
      toast('Paieška atšaukta – pasirinktas kitas žaidėjų skaičius');
    }
  });
  $('onlineJoinCode')?.addEventListener('input', (e) => {
    e.target.value = e.target.value.replace(/[^A-Z2-9]/gi, '').toUpperCase();
  });
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !$('publicRoomsModal').hidden) {
      e.preventDefault();
      closePublicRooms();
      return;
    }
    if (e.key === 'Enter' && document.activeElement?.id === 'onlineJoinCode') {
      e.preventDefault();
      join($('onlineJoinCode').value);
    }
  });
  setInterval(() => {
    if (
      !room &&
      !$('publicRoomsModal').hidden &&
      $('onlineHub')?.classList.contains('on') &&
      !document.hidden
    )
      requestPublicRooms();
  }, 12000);
  timer = setInterval(() => {
    if (!room || room.phase !== 'playing' || !$('onlineGame').classList.contains('on')) return;
    if (
      window.KarmaCards?.isDealing($('onlineGame')) ||
      (room.introUntil && Date.now() - offset < room.introUntil)
    )
      return;
    if ($('onlineClockWrap').hidden) playView();
    const left = Math.max(0, Math.ceil((room.deadline - (Date.now() - offset)) / 1000));
    $('onlineClockSeconds').textContent = left;
    $('onlineClockWrap').classList.toggle('danger', left <= 3);
    $('onlineClockWrap').classList.toggle('warn', left <= 5 && left > 3);
    const key = `${room.code}:${room.matchId}:${room.moves}:${room.turn}`;
    if (
      myTurn() &&
      left > 0 &&
      left <= 5 &&
      onlineWarnKey !== key &&
      !document.hidden &&
      $('onlineGame').classList.contains('on')
    ) {
      onlineWarnKey = key;
      window.KarmaExperience?.play('timeWarning', true);
    }
  }, 200);
  const stored = savedSession();
  if (stored) {
    $('onlineResume').hidden = false;
    $('onlineResumeText').textContent = `Kambarys ${stored.code}`;
  }
  window.TrojkeOnline = {
    prepareGesture: onlineGesture,
    notify: toast,
    react: (reaction) => send('reaction', { reaction }),
    open,
    openRanked: openRankedFromProfile,
    endpoint,
    create,
    solo,
    join,
    getRoom: () => room,
    getSocket: () => sock,
    leave: onlineToastOrLeave,
  };
  window.KarmaRanked = {
    refreshProfile: refreshProfileRank,
    getSnapshot: () => ({
      status: profileRankState.status,
      info: profileRankState.info ? { ...profileRankState.info } : null,
    }),
  };
})();
