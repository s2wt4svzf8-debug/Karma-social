(() => {
  'use strict';
  const $ = (id) => document.getElementById(id),
    d = $('karmaRewardsDialog'),
    KEY = 'karma_guest_daily_rewards_v1';
  const SCHEDULE = [
      { bank: 500, credits: 0 },
      { bank: 750, credits: 0 },
      { bank: 1000, credits: 0 },
      { bank: 0, credits: 1 },
      { bank: 1500, credits: 0 },
      { bank: 2000, credits: 0 },
      { bank: 0, credits: 3 },
    ],
    LIMITS = { bank: 3, credits: 2, double: 1 };
  const T = {
    lt: {
      title: 'Dienos premija',
      houseNote: "Bandomoji vidinė reklama. Tikrų reklamos pajamų nėra; atlygiai saugomi tik svečio įrenginyje.",
      houseBrand: "JUOKINGOJI ŠAIKA",
      houseTag: "Humoras, kuris praskaidrina dieną",
      houseBody: "Linksmi vaizdo įrašai ir kasdienė geros nuotaikos dozė.",
      houseSponsor: "KARMA · TESTINĖ REKLAMA",
      houseWait: "Iki atlygio",
      houseAuto: "Atlygis bus pridėtas automatiškai.",
      houseAdded: "Pridėta prie balanso",
      houseCloseHint: "Uždaryk reklamą paspaudęs ×.",
      houseVisit: "Atidaryti Facebook puslapį",
      houseReady: "Atlygis paruoštas",
      houseCloseClaim: "Uždaryti reklamą",
      houseOptional: "Facebook paspaudimai neprivalomi. Atlygis tik už šios reklamos peržiūrą.",

      shop: 'Atlygis už reklamą',
      sub: '7 dienų ciklas · atsiimk po vieną dovaną per UTC dieną. Praleista diena progreso nenulina.',
      day: 'Diena',
      claim: 'Atsiimti',
      claimed: 'Šiandien atsiimta',
      double: 'Dvigubinti dienos dovaną',
      bank: '500 žetonų',
      credits: '1 kreditas',
      ad: 'Žiūrėti reklamą',
      demo: 'Testinė reklama',
      testNote: 'Imitacija, tikri reklamos parodymai ir pajamos nevyksta.',
      googleNote: 'GOOGLE TEST · tik bandomoji reklama; pajamų nėra.',
      off: 'Tikros reklamos dar neįjungtos.',
      guest: 'Svečio dovanos saugomos tik šiame įrenginyje.',
      signin: 'Prisijungti prie paskyros',
      remaining: 'Reklamų šiandien',
      later: 'Atsisakyti',
      watch: 'Žiūrėti',
      loading: 'Įkeliama…',
      error: 'Nepavyko. Atnaujink ir bandyk dar kartą.',
      saved: 'Apdovanojimas atsiimtas!',
      noReward: 'Reklama nebaigta arba nepasiekiama. Atlygis nepridėtas.',
      demoRunning: 'Testinė reklama · palauk 3 s',
      demoDone: 'Baigti testinę reklamą',
      close: 'Uždaryti',
      refresh: 'Atnaujinti',
      token: 'Žetonai',
      credit: 'Kreditai',
      prompt: 'Savanoriška reklama. Atlygį gausi tik ją užbaigęs.',
      wallet: 'Tavo balansas',
      today: 'Šiandien',
      done: '✓ Atsiimta',
      locked: 'Vėliau',
      unavailable: 'Dabar nepasiekiama',
      menu: 'Dienos premija',
      start: 'Atidaryti',
      notReady: 'Paskyra dar tikrinama.',
    },
    en: {
      title: 'Daily bonus',
      houseNote: "In-house test ad. No real ad revenue; rewards are saved on this guest device only.",
      houseBrand: "JUOKINGOJI ŠAIKA",
      houseTag: "Humor to brighten your day",
      houseBody: "Funny videos and a daily dose of good vibes.",
      houseSponsor: "KARMA · TEST AD",
      houseWait: "Time to reward",
      houseAuto: "Your reward will be added automatically.",
      houseAdded: "Added to your balance",
      houseCloseHint: "Tap × to close the ad.",
      houseVisit: "Open Facebook page",
      houseReady: "Reward ready",
      houseCloseClaim: "Close ad",
      houseOptional: "Facebook clicks are optional. Reward is for viewing this ad only.",

      shop: 'Ad rewards',
      sub: '7-day cycle · claim one gift per UTC day. Missing a day does not reset progress.',
      day: 'Day',
      claim: 'Claim',
      claimed: 'Claimed today',
      double: 'Double today’s gift',
      bank: '500 tokens',
      credits: '1 credit',
      ad: 'Watch ad',
      demo: 'Test ad',
      testNote: 'Simulation only; no real ad impressions or revenue.',
      googleNote: 'GOOGLE TEST · mock ads only; no revenue.',
      off: 'Live ads are not enabled yet.',
      guest: 'Guest gifts are saved only on this device.',
      signin: 'Sign in to account',
      remaining: 'Ads today',
      later: 'Cancel',
      watch: 'Watch',
      loading: 'Loading…',
      error: 'Could not complete. Refresh and retry.',
      saved: 'Reward claimed!',
      noReward: 'Ad incomplete or unavailable. No reward granted.',
      demoRunning: 'Test ad · wait 3 s',
      demoDone: 'Finish test ad',
      close: 'Close',
      refresh: 'Refresh',
      token: 'Tokens',
      credit: 'Credits',
      prompt: 'Optional ad. Complete it to receive the reward.',
      wallet: 'Your balance',
      today: 'Today',
      done: '✓ Claimed',
      locked: 'Later',
      unavailable: 'Unavailable now',
      menu: 'Daily bonus',
      start: 'Open',
      notReady: 'Checking account.',
    },
    ru: {
      title: 'Ежедневный бонус',
      houseNote: "Внутренняя тестовая реклама. Дохода нет; награды только на устройстве гостя.",
      houseBrand: "JUOKINGOJI ŠAIKA",
      houseTag: "Юмор для хорошего настроения",
      houseBody: "Весёлые видео и ежедневная порция позитива.",
      houseSponsor: "KARMA · ТЕСТОВАЯ РЕКЛАМА",
      houseWait: "До награды",
      houseAuto: "Награда будет начислена автоматически.",
      houseAdded: "Зачислено на баланс",
      houseCloseHint: "Нажмите ×, чтобы закрыть рекламу.",
      houseVisit: "Открыть страницу Facebook",
      houseReady: "Награда готова",
      houseCloseClaim: "Закрыть рекламу",
      houseOptional: "Переход в Facebook необязателен. Награда только за просмотр этой рекламы.",

      shop: 'Награды за рекламу',
      sub: 'Цикл из 7 дней · один подарок в день по UTC. Пропуск дня не сбрасывает прогресс.',
      day: 'День',
      claim: 'Получить',
      claimed: 'Сегодня получено',
      double: 'Удвоить подарок',
      bank: '500 жетонов',
      credits: '1 кредит',
      ad: 'Смотреть рекламу',
      demo: 'Тестовая реклама',
      testNote: 'Имитация; нет реальных показов и дохода.',
      googleNote: 'ТЕСТ GOOGLE · тестовые показы без дохода.',
      off: 'Реклама пока не включена.',
      guest: 'Подарки гостя хранятся только на устройстве.',
      signin: 'Войти в аккаунт',
      remaining: 'Реклама сегодня',
      later: 'Отмена',
      watch: 'Смотреть',
      loading: 'Загрузка…',
      error: 'Не удалось. Обнови и попробуй снова.',
      saved: 'Награда получена!',
      noReward: 'Реклама не завершена или недоступна. Нет награды.',
      demoRunning: 'Тестовая реклама · 3 с',
      demoDone: 'Завершить тест',
      close: 'Закрыть',
      refresh: 'Обновить',
      token: 'Жетоны',
      credit: 'Кредиты',
      prompt: 'Реклама добровольная. Досмотри её, чтобы получить награду.',
      wallet: 'Баланс',
      today: 'Сегодня',
      done: '✓ Получено',
      locked: 'Позже',
      unavailable: 'Недоступно',
      menu: 'Ежедневный бонус',
      start: 'Открыть',
      notReady: 'Проверка аккаунта.',
    },
  };
  const tr = (k) => (T[window.KarmaI18n?.language || document.documentElement.lang] || T.lt)[k] || k;
  let state = null,
    tab = 'daily',
    busy = false,
    adCancel = null,
    returnTo = null,
    requestId = 0;
  const active = () => !!window.KarmaAccounts?.active(),
    menu = () => $('menu').classList.contains('on') && !window.TrojkeOnline?.getRoom?.();
  const utc = () => new Date().toISOString().slice(0, 10),
    amount = (r) => (r.bank ? `${r.bank.toLocaleString('lt-LT')} ◆` : `${r.credits} ◈`);
  const E = (tag, text, cls) => {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  const btn = (text, fn, disabled = false, primary = false) => {
    const b = E('button', text, 'kaBtn' + (primary ? ' primary' : ''));
    b.type = 'button';
    b.disabled = disabled;
    b.onclick = fn;
    return b;
  };
  function guestRaw() {
    try {
      const r = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (
        r &&
        Number.isInteger(r.next) &&
        r.next >= 0 &&
        r.next <= 6 &&
        typeof r.last === 'string' &&
        typeof r.adDay === 'string' &&
        r.counts &&
        Object.keys(LIMITS).every(
          (k) => Number.isInteger(r.counts[k]) && r.counts[k] >= 0 && r.counts[k] <= LIMITS[k],
        )
      )
        return r;
    } catch (_) {}
    return { last: '', next: 0, adDay: '', counts: { bank: 0, credits: 0, double: 0 } };
  }
  const localAdEnabled = () => window.KARMA_LOCAL_PREVIEW === true && !window.KARMA_ACCOUNTS_HOSTED && !active();
  const rewardMode = () => localAdEnabled() ? 'demo' : 'off';
  function guestState() {
    const r = guestRaw(),
      day = utc(),
      claimed = r.last === day;
    return {
      day,
      claimed,
      index: claimed ? (r.next + 6) % 7 : r.next,
      schedule: SCHEDULE,
      counts: r.adDay === day ? r.counts : { bank: 0, credits: 0, double: 0 },
      limits: LIMITS,
      totalLimit: 5,
      mode: rewardMode(),
      guest: true,
    };
  }
  function eligible(s, k) {
    return (
      s &&
      s.mode !== 'off' &&
      s.counts[k] < s.limits[k] &&
      Object.values(s.counts).reduce((a, b) => a + b, 0) < s.totalLimit &&
      (k !== 'double' || s.claimed)
    );
  }
  function guestGrant(kind) {
    if (active() || !menu()) throw Error(tr('unavailable'));
    const s = guestState(),
      r = guestRaw();
    let reward;
    if (kind === 'daily') {
      if (s.claimed) throw Error(tr('claimed'));
      reward = s.schedule[s.index];
      r.last = s.day;
      r.next = (s.index + 1) % 7;
    } else {
      if (!eligible(s, kind)) throw Error(tr('unavailable'));
      reward =
        kind === 'bank'
          ? { bank: 500, credits: 0 }
          : kind === 'credits'
            ? { bank: 0, credits: 1 }
            : s.schedule[s.index];
      r.adDay = s.day;
      r.counts = { ...s.counts, [kind]: s.counts[kind] + 1 };
    }
    // Guest demo data is local, never imported into a server account.
    localStorage.setItem(KEY, JSON.stringify(r));
    if (!window.TrojkeDemo.grantGuestReward(reward)) throw Error(tr('error'));
    return guestState();
  }
  async function api(op, b = {}) {
    const r = await fetch('/api/rewards', {
      method: 'POST',
      credentials: 'same-origin',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ op, ...b }),
    });
    let a;
    try {
      a = await r.json();
    } catch (_) {
      throw Error(tr('error'));
    }
    if (!r.ok) throw Error(a.error || tr('error'));
    if (a.account) window.KarmaAccounts.receive(a.account);
    if (a.state)
      window.dispatchEvent(
        new CustomEvent('karma-reward-state', { detail: { day: a.state.day, claimed: a.state.claimed } }),
      );
    return a;
  }
  function message(t, retry = false) {
    $('krMessage').textContent = t || '';
    $('krMessage').hidden = !t;
    $('krRefresh').hidden = !retry;
  }
  function draw() {
    if (!d.open) return;
    $('krTitle').textContent = tr(tab === 'daily' ? 'title' : 'shop');
    $('krClose').setAttribute('aria-label', tr('close'));
    $('krDailyTab').textContent = tr('title');
    $('krAdsTab').textContent = tr('shop');
    $('krDailyTab').setAttribute('aria-pressed', String(tab === 'daily'));
    $('krAdsTab').setAttribute('aria-pressed', String(tab === 'ads'));
    $('krDailyTab').disabled = busy;
    $('krAdsTab').disabled = busy;
    $('krClose').disabled = busy;
    $('krRefresh').textContent = tr('refresh');
    $('krRefresh').disabled = busy;
    const root = $('krContent');
    root.replaceChildren();
    if (!state) {
      root.append(E('p', tr('loading')));
      return;
    }
    const s = state,
      w = window.TrojkeDemo.getWallet();
    const balance = E('div', undefined, 'krBalance');
    balance.append(
      E('small', tr('wallet')),
      E('strong', `${w.bank.toLocaleString('lt-LT')} ◆  ·  ${w.credits} ◈`),
    );
    root.append(balance);
    if (s.guest) {
      const notice = E('div', undefined, 'krGuestNotice');
      const sign = btn(tr('signin'), () => {
        close();
        window.KarmaAccounts?.open();
      });
      sign.className = 'krSign';
      notice.append(E('p', tr('guest')), sign);
      root.append(notice);
    }
    if (tab === 'daily') {
      root.append(E('p', tr('sub')));
      const grid = E('div', undefined, 'krGrid');
      s.schedule.forEach((r, i) => {
        const cell = E(
          'div',
          undefined,
          'krDay' +
            (i === s.index ? ' current' : '') +
            (i < s.index || (i === s.index && s.claimed) ? ' claimed' : ''),
        );
        cell.append(
          E('small', `${tr('day')} ${i + 1}`),
          E('span', r.bank ? '◆' : '◈', 'krSymbol'),
          E('b', amount(r)),
          E(
            'small',
            i === s.index ? (s.claimed ? tr('done') : tr('today')) : i < s.index ? '✓' : tr('locked'),
          ),
        );
        grid.append(cell);
      });
      root.append(
        grid,
        btn(
          s.claimed ? tr('claimed') : `${tr('claim')} ${amount(s.schedule[s.index])}`,
          claim,
          busy || s.claimed,
          true,
        ),
      );
      if (s.mode !== 'off')
        root.append(
          btn(
            `${tr('double')} · +${amount(s.schedule[s.index])}`,
            () => ad('double'),
            busy || !eligible(s, 'double'),
          ),
        );
      else root.append(E('p', tr('off')));
    } else if (s.mode !== 'off') {
      root.append(
        E('p', tr('prompt')),
        E('p', `${tr('remaining')}: ${Object.values(s.counts).reduce((a, b) => a + b, 0)} / ${s.totalLimit}`),
      );
      for (const kind of ['bank', 'credits']) {
        const card = E('div', undefined, 'krAd');
        const line = E('div', undefined, 'krAdLine');
        line.append(E('b', `+${tr(kind)}`), E('small', `${s.counts[kind]} / ${s.limits[kind]}`));
        card.append(
          line,
          btn(s.mode === 'demo' ? tr('demo') : tr('ad'), () => ad(kind), busy || !eligible(s, kind), true),
        );
        root.append(card);
      }
    }
    if (tab === 'ads') root.append(E('p', s.mode === 'demo' ? tr('houseNote') : tr('off'), 'krNote'));
  }
  async function refresh() {
    if (busy) return;
    const id = ++requestId;
    state = null;
    message('');
    draw();
    try {
      if (window.KarmaAccounts?.hosted && !window.KarmaAccounts.ready()) await window.KarmaAccounts.refresh();
      if (window.KarmaAccounts?.hosted && !window.KarmaAccounts.ready()) throw Error(tr('notReady'));
      const value = active() ? (await api('state')).state : guestState();
      if (id !== requestId || !d.open) return;
      state = { ...value, mode: value.guest ? rewardMode() : 'off' };
      draw();
    } catch (e) {
      if (id === requestId) {
        message(e.message, true);
      }
    }
  }
  function updateParent() {
    if (returnTo === 'rewards') window.TrojkeDemo.openProfile('rewards');
    else if (returnTo === 'daily') window.TrojkeDemo.openDailyQuests();
    // Shop and wallet chooser remain mounted below this native dialog.
  }
  function close() {
    if (busy) return;
    requestId++;
    d.close();
    updateParent();
  }
  function open(t = 'daily', parent = t === 'daily' ? 'daily' : 'shop') {
    if (!menu() || busy) return;
    returnTo = parent;
    tab = t;
    state = null;
    if (!d.open) d.showModal();
    refresh();
  }
  async function claim() {
    if (busy || !state || state.claimed) return;
    busy = true;
    message('');
    draw();
    try {
      state = { ...(active() ? (await api('daily')).state : guestGrant('daily')), mode: rewardMode() };
      message(tr('saved'));
    } catch (e) {
      message(e.message, true);
    } finally {
      busy = false;
      draw();
    }
  }
  function demo(grant) {
    return new Promise((resolve) => {
      const box = $('krAdPrompt');
      box.hidden = false;
      d.classList.add('krAdViewing');
      const ad = E('div', undefined, 'krHouseAd');
      const head = E('div', undefined, 'krHouseHeader');
      const ring = E('button', undefined, 'krHouseRing');
      ring.type = 'button'; ring.disabled = true;
      ring.innerHTML = '<svg viewBox="0 0 48 48" aria-hidden="true"><circle class="krRingTrack" cx="24" cy="24" r="20"/><circle class="krRingProgress" cx="24" cy="24" r="20" pathLength="100"/></svg><span class="krRingNumber">8</span>';
      const progress = ring.querySelector('.krRingProgress'), number = ring.querySelector('.krRingNumber');
      head.append(E('small', tr('houseSponsor'), 'krHouseEyebrow'), ring); ad.append(head);
      const mark = E('img', undefined, 'krHouseMark');
      mark.src = './assets/ads/juokingoji-saika.jpg'; mark.alt = 'Juokingoji šaika'; mark.width = 92; mark.height = 92;
      ad.append(mark);
      ad.append(E('strong', tr('houseBrand'), 'krHouseBrand'), E('b', tr('houseTag')), E('p', tr('houseBody')));
      const link = E('a', tr('houseVisit'), 'krHouseLink');
      const exact = window.KARMA_HOUSE_AD_FACEBOOK_URL;
      link.href = typeof exact === 'string' && /^https:\/\/(www\.)?facebook\.com\//i.test(exact) ? exact : 'https://www.facebook.com/search/pages/?q=' + encodeURIComponent('Juokingoji šaika');
      link.target = '_blank'; link.rel = 'noopener noreferrer';
      ad.append(link, E('small', tr('houseOptional'), 'krHouseDisclaimer'));
      const status = E('div', undefined, 'krHouseReceipt');
      status.setAttribute('role', 'status');
      status.setAttribute('aria-live', 'polite');
      status.append(E('small', tr('houseAuto')));
      let done = false, settled = false, result = false, elapsed = 0, last = performance.now(), timer;
      const duration = 8000;
      const end = () => {
        if (done) return;
        done = true; clearInterval(timer);
        document.removeEventListener('visibilitychange', visibility);
        box.hidden = true; box.replaceChildren(); d.classList.remove('krAdViewing'); d.scrollTop = 0; adCancel = null; resolve(result);
      };
      const cancel = btn(tr('later'), end);
      ring.onclick = () => { if (settled) end(); };
      const visibility = () => { last = performance.now(); };
      function tick() {
        if (done || settled) return;
        if (!d.open || !localAdEnabled() || !menu()) { end(); return; }
        const now = performance.now();
        if (!document.hidden) elapsed = Math.min(duration, elapsed + Math.min(now - last, 250));
        last = now;
        const remaining = Math.max(0, duration - elapsed), seconds = Math.ceil(remaining / 1000), ready = remaining === 0;
        progress.style.strokeDashoffset = String(100 * elapsed / duration);
        ring.dataset.phase = ready ? 'ready' : seconds <= 2 ? 'critical' : seconds <= 5 ? 'warning' : 'normal';
        number.textContent = ready ? '×' : String(seconds);
        ring.setAttribute('aria-label', ready ? tr('houseCloseClaim') : `${tr('houseWait')} · ${seconds} s`);
        if (!ready) return;
        // Complete once, before the close button becomes available. Closing never grants currency.
        settled = true;
        clearInterval(timer);
        document.removeEventListener('visibilitychange', visibility);
        cancel.hidden = true;
        try {
          const reward = grant();
          result = true;
          status.classList.add('krHouseReceiptSuccess');
          status.replaceChildren(E('strong', `✓  +${amount(reward)}`), E('b', tr('houseAdded')), E('small', tr('houseCloseHint')));
        } catch (e) {
          status.classList.add('krHouseReceiptError');
          status.replaceChildren(E('b', tr('noReward')), E('small', e.message || tr('error')), E('small', tr('houseCloseHint')));
        }
        ring.disabled = false;
      }
      adCancel = end;
      box.replaceChildren(ad, status, cancel);
      document.addEventListener('visibilitychange', visibility);
      timer = setInterval(tick, 100); tick();
      box.scrollIntoView({ block: 'nearest' });
    });
  }
  function googlePrompt(show, cancel) {
    const box = $('krAdPrompt');
    box.hidden = false;
    box.replaceChildren(
      E('p', tr('prompt')),
      btn(
        tr('watch'),
        () => {
          box.hidden = true;
          d.close();
          show();
        },
        false,
        true,
      ),
      btn(tr('later'), () => {
        box.hidden = true;
        cancel();
      }),
    );
    box.scrollIntoView({ block: 'nearest' });
  }
  async function ad(kind) {
    if (busy || !eligible(state, kind) || !menu()) return;
    busy = true;
    message('');
    draw();
    const account = window.KarmaAccounts.get()?.id,
      mode = state.mode,
      adDay = state.day;
    let token = null,
      completed = false;
    try {
      if (account) {
        const r = await api('start', { kind });
        token = r.token;
      }
      let viewed = false;
      if (mode === 'demo') {
        // The guest preview grants at the end of the visible countdown, not on dismissal.
        completed = await demo(() => {
          if (!localAdEnabled() || !menu() || account !== window.KarmaAccounts.get()?.id || utc() !== adDay)
            throw Error(tr('unavailable'));
          const before = window.TrojkeDemo.getWallet();
          state = guestGrant(kind);
          const after = window.TrojkeDemo.getWallet();
          return { bank: after.bank - before.bank, credits: after.credits - before.credits };
        });
        message(tr(completed ? 'saved' : 'noReward'));
        return;
      } else if (mode === 'google-test')
        viewed = await window.KarmaRewardAds.show(state.publisher, kind, googlePrompt);
      if (viewed && menu() && account === window.KarmaAccounts.get()?.id && utc() === adDay) {
        state = account ? (await api('finish', { token })).state : guestGrant(kind);
        completed = true;
        message(tr('saved'));
      } else message(tr('noReward'));
    } catch (e) {
      message(e.message, true);
    } finally {
      if (token && !completed) {
        try {
          await api('cancel', { token });
        } catch (_) {}
      }
      adCancel = null;
      $('krAdPrompt').hidden = true;
      if (!d.open) d.showModal();
      busy = false;
      draw();
    }
  }
  $('krClose').onclick = close;
  $('krDailyTab').onclick = () => {
    tab = 'daily';
    draw();
  };
  $('krAdsTab').onclick = () => {
    tab = 'ads';
    draw();
  };
  $('krRefresh').onclick = refresh;
  d.addEventListener('cancel', (e) => {
    e.preventDefault();
    if (adCancel) adCancel();
    else close();
  });
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-kr-open]');
    if (!b) return;
    e.preventDefault();
    open(b.dataset.krOpen, b.dataset.krParent || undefined);
  });
  window.addEventListener('karma-language-changed', () => {
    if (d.open) draw();
  });
  window.KarmaRewards = { open, guestStatus: guestState };
})();
