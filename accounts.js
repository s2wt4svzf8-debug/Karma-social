/* KARMA accounts: HttpOnly first-party session, no account data written to localStorage. */
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  let adminAllowed = false,
    adminItems = [],
    current = null,
    providers = [],
    ready = false,
    busy = false,
    mode = 'login',
    error = '',
    available = false;
  const hosted = window.KARMA_ACCOUNTS_HOSTED === true;
  const dialog = $('karmaAccountDialog'),
    bar = $('miniAccountStatus');
  const text = (id, value) => {
    $(id).textContent = value;
  };
  const msg = (e) => (e instanceof Error ? e.message : String(e));
  async function api(route, body = {}) {
    const r = await fetch('/api/accounts/' + route, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      cache: 'no-store',
      body: JSON.stringify(body),
    });
    let data;
    try {
      data = await r.json();
    } catch (_) {
      throw Error('Paskyrų serveris nepasiekiamas.');
    }
    if (!r.ok) throw Error(data.error || 'Paskyrų veiksmas nepavyko.');
    return data;
  }
  function paint() {
    const lang = window.KarmaI18n?.language || document.documentElement.lang || 'lt';
    const labels = {
      lt: ['Svečias · Prisijungti', 'Paskyra prijungta', 'Tikrinama paskyra…', 'Ryšys nepasiekiamas'],
      en: ['Guest · Sign in', 'Account connected', 'Checking account…', 'Account unavailable'],
      ru: ['Гость · Войти', 'Аккаунт подключён', 'Проверка аккаунта…', 'Нет связи с аккаунтом'],
    }[lang] || ['Svečias · Prisijungti', 'Paskyra prijungta', 'Tikrinama paskyra…', 'Ryšys nepasiekiamas'];
    bar.dataset.connected = String(!!current);
    text(
      'kaBarTitle',
      current ? labels[1] : !ready && hosted ? labels[2] : hosted && !available ? labels[3] : labels[0],
    );
    if (current) {
      text('kaUserName', current.profile.name);
      text('kaUserId', '#' + current.id.toUpperCase());
      text(
        'kaUserMethod',
        current.method === 'email' ? current.email || 'El. paštas' : 'Apple / Google paskyra',
      );
      text('kaUserWallet', `${current.wallet.bank.toLocaleString('lt-LT')} ◆ · ${current.wallet.credits} ◈`);
    }
    $('kaSignedIn').hidden = !current;
    $('kaGuestForm').hidden = !!current || !hosted || !available;
    $('kaExternal').hidden = hosted && available;
    $('kaHostedLink').hidden = hosted;
    $('kaProviderGoogle').disabled = !providers.includes('google') || busy;
    $('kaProviderApple').disabled = !providers.includes('apple') || busy;
    $('kaProviderNote').hidden = providers.length === 2;
    text('kaMessage', error);
    $('kaAdmin').hidden = !current || !adminAllowed;
    if (!current || !adminAllowed) {
      $('kaAdminPanel').hidden = true;
      $('kaAdmin').setAttribute('aria-expanded', 'false');
    }
  }
  function setMode(m) {
    mode = m;
    $('kaLoginTab').setAttribute('aria-pressed', String(m === 'login'));
    $('kaRegisterTab').setAttribute('aria-pressed', String(m === 'register'));
    $('kaNameLabel').hidden = m !== 'register';
    $('kaReferralLabel').hidden = m !== 'register';
    $('kaName').required = m === 'register';
    $('kaPassword').autocomplete = m === 'register' ? 'new-password' : 'current-password';
    text('kaSubmit', m === 'register' ? 'Sukurti KARMA paskyrą' : 'Prisijungti');
    error = '';
    paint();
  }
  function receive(a) {
    if (!a) return;
    if (current && current.id !== a.id) return;
    revision++;
    current = { ...current, ...a };
    window.TrojkeDemo?.applyAccount?.(current);
    window.KarmaPass?.paint?.();
    paint();
  }
  let revision = 0;
  async function refresh() {
    if (!hosted) return;
    const key = ++revision;
    try {
      const data = await api('me');
      if (revision !== key) return;
      if (current && current.id !== data.account?.id) {
        reloadAfterAuth();
        return;
      }
      providers = data.providers || [];
      adminAllowed = data.admin === true;
      adminItems = Array.isArray(data.adminItems) ? data.adminItems : [];
      available = true;
      if (data.account) receive(data.account);
      ready = true;
      error = '';
      paint();
    } catch (e) {
      if (key !== revision) return;
      ready = true;
      available = false;
      adminAllowed = false;
      paint();
      error = msg(e);
      paint();
    }
  }
  function open() {
    if (!dialog.open) {
      error = '';
      paint();
      dialog.showModal();
    }
    if (hosted && !busy) refresh();
  }
  async function change(op, data = {}, done) {
    if (!current || busy) return false;
    busy = true;
    try {
      const r = await api('change', { op, ...data });
      receive(r.account);
      done?.(r);
      return true;
    } catch (e) {
      window.TrojkeDemo?.notify?.(msg(e));
      return false;
    } finally {
      busy = false;
      paint();
    }
  }
  function reloadAfterAuth() {
    try {
      localStorage.removeItem('trojke_online_session_v021');
    } catch (_) {}
    location.replace(location.pathname);
  }
  window.addEventListener('karma-language-changed', () => queueMicrotask(paint));
  $('kaClose').addEventListener('click', () => dialog.close());
  $('kaContinue').addEventListener('click', () => dialog.close());
  $('kaLoginTab').addEventListener('click', () => setMode('login'));
  $('kaRegisterTab').addEventListener('click', () => setMode('register'));
  $('kaHostedLink').href = (window.KARMA_SERVER_URL || '').replace(/\/$/, '') + '/?accounts=1';
  $('kaProviderGoogle').addEventListener('click', () => {
    if (providers.includes('google')) location.assign('/api/accounts/oauth/google');
  });
  $('kaProviderApple').addEventListener('click', () => {
    if (providers.includes('apple')) location.assign('/api/accounts/oauth/apple');
  });
  $('kaForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (busy) return;
    busy = true;
    $('kaSubmit').disabled = true;
    error = '';
    paint();
    try {
      await api(mode, {
        email: $('kaEmail').value,
        password: $('kaPassword').value,
        name: $('kaName').value,
        referral: mode === 'register' ? $('kaReferral').value : '',
      });
      $('kaPassword').value = '';
      reloadAfterAuth();
    } catch (e) {
      error = msg(e);
      paint();
    } finally {
      busy = false;
      $('kaSubmit').disabled = false;
      paint();
    }
  });
  $('kaLogout').addEventListener('click', async () => {
    if (busy) return;
    busy = true;
    $('kaLogout').disabled = true;
    try {
      await api('logout');
      reloadAfterAuth();
    } catch (e) {
      error = msg(e);
      paint();
    } finally {
      busy = false;
      $('kaLogout').disabled = false;
    }
  });
  $('kaAdmin').addEventListener('click', () => {
    if (!current || !adminAllowed) return;
    const p = $('kaAdminPanel');
    p.hidden = !p.hidden;
    $('kaAdmin').setAttribute('aria-expanded', String(!p.hidden));
    if (!p.hidden) {
      const select = $('kaAdminSkin');
      select.replaceChildren(
        new Option('Nepridėti', ''),
        new Option('Visi parduotuvės daiktai', 'all'),
        ...adminItems.map((i) => new Option(i.title, i.id)),
      );
      $('kaAdminStatus').textContent = '';
    }
  });
  $('kaAdminGrant').addEventListener('click', async () => {
    if (!current || !adminAllowed || busy) return;
    const bank = Number($('kaAdminBank').value),
      credits = Number($('kaAdminCredits').value),
      skin = $('kaAdminSkin').value;
    if (
      !Number.isInteger(bank) ||
      bank < 0 ||
      bank > 1000000 ||
      !Number.isInteger(credits) ||
      credits < 0 ||
      credits > 10000 ||
      (!bank && !credits && !skin)
    ) {
      $('kaAdminStatus').textContent = 'Pasirink kiekį arba daiktą.';
      return;
    }
    busy = true;
    $('kaAdminGrant').disabled = true;
    try {
      const r = await api('admin-grant', { bank, credits, skin });
      receive(r.account);
      $('kaAdminBank').value = '0';
      $('kaAdminCredits').value = '0';
      $('kaAdminSkin').value = '';
      $('kaAdminStatus').textContent = 'Pridėta prie tavo paskyros.';
    } catch (e) {
      $('kaAdminStatus').textContent = msg(e);
    } finally {
      busy = false;
      $('kaAdminGrant').disabled = false;
    }
  });
  window.KarmaAccounts = {
    open,
    refresh,
    receive,
    change,
    get: () => current,
    active: () => !!current,
    ready: () => ready,
    hosted,
    isAdmin: () => adminAllowed,
    notify: () => error,
  };
  // Don't play with guest data while checking an existing session.
  document.addEventListener(
    'click',
    (e) => {
      if (
        hosted &&
        !ready &&
        e.target.closest('#quick,#multiplayer,#openProfile,#bankPlus,#creditsPlus,#karmaShop,#dailyQuests')
      ) {
        e.preventDefault();
        e.stopImmediatePropagation();
        open();
      }
    },
    true,
  );
  window.addEventListener('focus', () => {
    if (hosted && !busy && $('menu').classList.contains('on')) refresh();
  });
  const params = new URLSearchParams(location.search);
  setMode('login');
  if (!hosted) {
    ready = true;
    paint();
  } else
    refresh().then(() => {
      if (params.has('account_error')) {
        open();
        error = 'Prisijungimas nepavyko. Patikrink teikėjo nustatymus arba bandyk dar kartą.';
        paint();
      } else if (params.has('accounts') || params.has('account_ok')) open();
    });
})();
