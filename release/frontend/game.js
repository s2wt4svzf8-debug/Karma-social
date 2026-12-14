(() => {
  'use strict';
  const el = (id) => document.getElementById(id);
  const ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A'];
  const suits = ['♠', '♥', '♦', '♣'];
  const value = (r) => (!isNaN(Number(r)) ? Number(r) : { J: 11, Q: 12, K: 13, A: 14 }[r]);
  const red = (s) => s === '♥' || s === '♦';
  let g = null,
    sel = [],
    gameEpoch = 0,
    turnTimeout = null,
    toastTimeout = null,
    revealTimeout = null,
    privateReveal = null,
    specialTimeout = null,
    pendingSpecial = null;
  // Client-side demonstration; never trust this storage for an online or paid system.
  const ECONOMY_KEY = 'trojke_v017_wallet',
    POWER_START_COINS = 10,
    POWER_VIEW_MS = 4500,
    POWER_CHOOSE_MS = 7000;
  const DEMO_BANK = 25000,
    STAKES = [100, 250, 500],
    MIN_STAKE = 10;
  const PAYOUTS = { 2: [200, 0], 3: [180, 120, 0], 4: [170, 120, 110, 0] }; // total = players * 100% of each stake
  function loadWallet() {
    // One-time starter allocation for the beta, applied only once on this device.
    // Existing larger balances are kept; later matches never silently top up the wallet.
    try {
      const stored = JSON.parse(localStorage.getItem(ECONOMY_KEY) || 'null');
      const valid =
        stored &&
        Number.isSafeInteger(stored.bank) &&
        stored.bank >= 0 &&
        Number.isSafeInteger(stored.credits) &&
        stored.credits >= 0;
      let result = valid
        ? { bank: stored.bank, credits: stored.credits }
        : { bank: DEMO_BANK, credits: POWER_START_COINS };
      if (!valid) localStorage.setItem(ECONOMY_KEY, JSON.stringify(result));
      return result;
    } catch (e) {
      return { bank: DEMO_BANK, credits: POWER_START_COINS };
    }
  }
  let wallet = loadWallet();
  // v1.0.16: no automatic test bonus for new players. Existing demo balances remain unchanged.
  function saveWallet() {
    if (window.KarmaAccounts?.active()) {
      paintWallet();
      return;
    }
    try {
      localStorage.setItem(ECONOMY_KEY, JSON.stringify(wallet));
    } catch (e) {}
    paintWallet();
  }
  function paintWallet() {
    if (el('menuBank')) el('menuBank').textContent = wallet.bank.toLocaleString('lt-LT');
    if (el('menuCredits')) el('menuCredits').textContent = String(wallet.credits);
    if (el('powerCoins')) el('powerCoins').textContent = String(wallet.credits);
  }

  // KARMA v0.18.0 — offline account progress. This is NOT an authenticated online profile.
  const PROFILE_KEY = 'trojke_v018_local_profile';
  const PROFILE_AVATARS = [
    { emoji: '🃏', slug: 'joker', name: 'Juokdarys', level: 1 },
    { emoji: '🦊', slug: 'fox', name: 'Lapinas', level: 1 },
    { emoji: '🌙', slug: 'moon', name: 'Mėnulio sargas', level: 1 },
    { emoji: '⚡', slug: 'thunder', name: 'Griausmas', level: 1 },
    { emoji: '😎', slug: 'shades', name: 'Lošėjas', level: 1 },
    { emoji: '🐺', slug: 'wolf', name: 'Vilkas', level: 3 },
    { emoji: '🐉', slug: 'dragon', name: 'Drakonas', level: 5 },
    { emoji: '👑', slug: 'crown', name: 'Karalius', level: 10 },
    { emoji: '🔥', slug: 'flame', name: 'Liepsna', level: 15 },
    { emoji: '💎', slug: 'gem', name: 'Brangakmenis', level: 20 },
    { emoji: '🦁', slug: 'lion', name: 'Liūtas', level: 25 },
    { emoji: '🏆', slug: 'champ', name: 'Čempionas', level: 30 },
    { emoji: '♠', slug: 'spade', name: 'Pikų tūzas', level: 1 },
    { emoji: '♦', slug: 'diamond', name: 'Būgnų tūzas', level: 1 },
    { emoji: '♣', slug: 'club', name: 'Kryžių tūzas', level: 5 },
    { emoji: '♥', slug: 'heart', name: 'Širdžių tūzas', level: 10 },
    { emoji: 'A01', slug: 'raven', name: 'Varnas', level: 1 },
    { emoji: 'A02', slug: 'cat', name: 'Katinas', level: 1 },
    { emoji: 'A03', slug: 'owl', name: 'Pelėda', level: 3 },
    { emoji: 'A04', slug: 'bear', name: 'Lokys', level: 5 },
    { emoji: 'A05', slug: 'pirate', name: 'Piratas', level: 12 },
    { emoji: 'A06', slug: 'knight', name: 'Riteris', level: 18 },
    { emoji: 'A07', slug: 'phantom', name: 'Šmėkla', level: 25 },
    { emoji: 'A08', slug: 'phoenix', name: 'Feniksas', level: 40 },
  ];
  // KARMA 1.0.15: Avatar art is embedded, NOT lazily downloaded or async-decoded.
  // Opening profile and switching sections must display illustrations in the first paint.
  // Existing avatar IDs and online protocol values are intentionally unchanged.
  const AVATAR_INLINE_ART = {
    bear: '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-bear-a" cx=".35" cy=".25" r=".95"><stop stop-color="#615039"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-bear-b" x2="1" y2="1"><stop stop-color="#dfae77" stop-opacity=".4"/><stop offset="1" stop-color="#dfae77" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-bear-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#dfae77" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-bear-b)"/><circle cx="81" cy="20" r="2.5" fill="#dfae77"/><circle cx="18" cy="76" r="2" fill="#dfae77"/><g><path d="M24 34Q15 8 32 17L40 29 58 29Q77 8 79 27L75 39" fill="#a87e56" stroke="#172331" stroke-width="3"/><path d="M19 42Q18 65 32 75Q48 86 66 74Q80 61 79 42Q65 31 50 36Q34 32 19 42Z" fill="#a87e56" stroke="#172331" stroke-width="3"/><path d="M26 57Q40 52 49 65Q56 52 73 56Q59 80 48 81Q33 78 26 57Z" fill="#f4e7d9"/><ellipse cx="35" cy="49" rx="4" ry="5" fill="#142333"/><ellipse cx="63" cy="49" rx="4" ry="5" fill="#142333"/><path d="M42 63L49 68 56 63Z" fill="#2f2c36"/><path d="M43 72Q49 77 55 72" stroke="#614853" fill="none" stroke-width="2"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#dfae77" stroke-width="1.8" opacity=".7"/></svg>',
    cat: '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-cat-a" cx=".35" cy=".25" r=".95"><stop stop-color="#513b67"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-cat-b" x2="1" y2="1"><stop stop-color="#ecc0b8" stop-opacity=".4"/><stop offset="1" stop-color="#ecc0b8" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-cat-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#ecc0b8" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-cat-b)"/><circle cx="81" cy="20" r="2.5" fill="#ecc0b8"/><circle cx="18" cy="76" r="2" fill="#ecc0b8"/><g><path d="M18 42L24 15 40 31 59 31 76 15 80 42" fill="#b59cb9" stroke="#172331" stroke-width="3"/><path d="M19 42Q18 65 32 75Q48 86 66 74Q80 61 79 42Q65 31 50 36Q34 32 19 42Z" fill="#b59cb9" stroke="#172331" stroke-width="3"/><path d="M26 57Q40 52 49 65Q56 52 73 56Q59 80 48 81Q33 78 26 57Z" fill="#f4e7d9"/><ellipse cx="35" cy="49" rx="4" ry="5" fill="#142333"/><ellipse cx="63" cy="49" rx="4" ry="5" fill="#142333"/><path d="M42 63L49 68 56 63Z" fill="#2f2c36"/><path d="M43 72Q49 77 55 72" stroke="#614853" fill="none" stroke-width="2"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#ecc0b8" stroke-width="1.8" opacity=".7"/></svg>',
    champ:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-champ-a" cx=".35" cy=".25" r=".95"><stop stop-color="#355b56"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-champ-b" x2="1" y2="1"><stop stop-color="#f1dca5" stop-opacity=".4"/><stop offset="1" stop-color="#f1dca5" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-champ-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#f1dca5" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-champ-b)"/><circle cx="81" cy="20" r="2.5" fill="#f1dca5"/><circle cx="18" cy="76" r="2" fill="#f1dca5"/><g><g fill="none" stroke="#f1dca5" stroke-width="6"><path d="M33 21H66V52Q62 67 50 69Q36 64 33 52ZM33 28H20Q19 54 36 54M66 28H79Q82 53 64 54M47 69V79M34 79H66"/></g></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#f1dca5" stroke-width="1.8" opacity=".7"/></svg>',
    club: '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-club-a" cx=".35" cy=".25" r=".95"><stop stop-color="#365b4e"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-club-b" x2="1" y2="1"><stop stop-color="#bce4a3" stop-opacity=".4"/><stop offset="1" stop-color="#bce4a3" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-club-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#bce4a3" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-club-b)"/><circle cx="81" cy="20" r="2.5" fill="#bce4a3"/><circle cx="18" cy="76" r="2" fill="#bce4a3"/><g><g fill="#bce4a3" stroke="#1a2637" stroke-width="3.5" stroke-linejoin="round"><path d="M50 17Q32 15 33 38Q14 34 15 54Q14 73 37 73Q45 70 49 64L39 85H61L51 64Q56 73 65 73Q84 72 84 55Q84 35 66 38Q67 16 50 17Z"/></g><path d="M34 48L50 68 64 43" fill="none" stroke="#fff" stroke-width="2" opacity=".35"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#bce4a3" stroke-width="1.8" opacity=".7"/></svg>',
    crown:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-crown-a" cx=".35" cy=".25" r=".95"><stop stop-color="#5e415a"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-crown-b" x2="1" y2="1"><stop stop-color="#f2c47e" stop-opacity=".4"/><stop offset="1" stop-color="#f2c47e" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-crown-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#f2c47e" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-crown-b)"/><circle cx="81" cy="20" r="2.5" fill="#f2c47e"/><circle cx="18" cy="76" r="2" fill="#f2c47e"/><g><path d="M28 34Q49 24 70 34L73 62Q62 84 47 81Q27 76 25 58Z" fill="#e7c2a5" stroke="#182634" stroke-width="3"/><path d="M25 32L18 12 37 22 49 7 61 22 81 12 74 32Z" fill="#eac476" stroke="#563948" stroke-width="3"/><circle cx="49" cy="17" r="5" fill="#ef718e"/><path d="M34 47L41 48M58 48L65 47" stroke="#172634" stroke-width="5" stroke-linecap="round"/><path d="M42 67Q49 71 56 67" fill="none" stroke="#874a54" stroke-width="3"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#f2c47e" stroke-width="1.8" opacity=".7"/></svg>',
    diamond:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-diamond-a" cx=".35" cy=".25" r=".95"><stop stop-color="#644052"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-diamond-b" x2="1" y2="1"><stop stop-color="#f2a4b0" stop-opacity=".4"/><stop offset="1" stop-color="#f2a4b0" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-diamond-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#f2a4b0" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-diamond-b)"/><circle cx="81" cy="20" r="2.5" fill="#f2a4b0"/><circle cx="18" cy="76" r="2" fill="#f2a4b0"/><g><g fill="#f2a4b0" stroke="#1a2637" stroke-width="3.5" stroke-linejoin="round"><path d="M50 12L81 50 50 87 19 50Z"/></g><path d="M34 48L50 68 64 43" fill="none" stroke="#fff" stroke-width="2" opacity=".35"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#f2a4b0" stroke-width="1.8" opacity=".7"/></svg>',
    dragon:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-dragon-a" cx=".35" cy=".25" r=".95"><stop stop-color="#1b5a50"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-dragon-b" x2="1" y2="1"><stop stop-color="#81e2b5" stop-opacity=".4"/><stop offset="1" stop-color="#81e2b5" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-dragon-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#81e2b5" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-dragon-b)"/><circle cx="81" cy="20" r="2.5" fill="#81e2b5"/><circle cx="18" cy="76" r="2" fill="#81e2b5"/><g><path d="M19 69Q15 41 34 31L31 14 47 28 65 10 65 32Q87 43 79 65L56 81Z" fill="#31866c" stroke="#173a42" stroke-width="3"/><path d="M20 64Q35 73 45 81Q61 80 78 63Q57 69 46 65Z" fill="#9ad4a5"/><path d="M22 44L39 37 38 46M61 38L77 45 61 47" fill="#bce68c"/><circle cx="37" cy="52" r="4" fill="#ffca7d"/><circle cx="64" cy="52" r="4" fill="#ffca7d"/><path d="M48 57L42 66 56 64Z" fill="#164b43"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#81e2b5" stroke-width="1.8" opacity=".7"/></svg>',
    flame:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-flame-a" cx=".35" cy=".25" r=".95"><stop stop-color="#6c3437"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-flame-b" x2="1" y2="1"><stop stop-color="#ffae6a" stop-opacity=".4"/><stop offset="1" stop-color="#ffae6a" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-flame-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#ffae6a" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-flame-b)"/><circle cx="81" cy="20" r="2.5" fill="#ffae6a"/><circle cx="18" cy="76" r="2" fill="#ffae6a"/><g><g fill="#ffae6a" stroke="#1a2637" stroke-width="3.5" stroke-linejoin="round"><path d="M49 10Q66 29 57 41Q84 47 70 75Q55 93 35 76Q17 60 37 38Q38 60 50 51Q59 32 49 10Z"/></g><path d="M34 48L50 68 64 43" fill="none" stroke="#fff" stroke-width="2" opacity=".35"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#ffae6a" stroke-width="1.8" opacity=".7"/></svg>',
    fox: '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-fox-a" cx=".35" cy=".25" r=".95"><stop stop-color="#395c47"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-fox-b" x2="1" y2="1"><stop stop-color="#f6aa61" stop-opacity=".4"/><stop offset="1" stop-color="#f6aa61" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-fox-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#f6aa61" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-fox-b)"/><circle cx="81" cy="20" r="2.5" fill="#f6aa61"/><circle cx="18" cy="76" r="2" fill="#f6aa61"/><g><path d="M18 42L19 14 39 29 60 29 80 14 80 43" fill="#e8a16e" stroke="#172331" stroke-width="3"/><path d="M19 42Q18 65 32 75Q48 86 66 74Q80 61 79 42Q65 31 50 36Q34 32 19 42Z" fill="#e8a16e" stroke="#172331" stroke-width="3"/><path d="M26 57Q40 52 49 65Q56 52 73 56Q59 80 48 81Q33 78 26 57Z" fill="#f4e7d9"/><ellipse cx="35" cy="49" rx="4" ry="5" fill="#142333"/><ellipse cx="63" cy="49" rx="4" ry="5" fill="#142333"/><path d="M42 63L49 68 56 63Z" fill="#2f2c36"/><path d="M43 72Q49 77 55 72" stroke="#614853" fill="none" stroke-width="2"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#f6aa61" stroke-width="1.8" opacity=".7"/></svg>',
    gem: '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-gem-a" cx=".35" cy=".25" r=".95"><stop stop-color="#2d567c"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-gem-b" x2="1" y2="1"><stop stop-color="#7ce5ef" stop-opacity=".4"/><stop offset="1" stop-color="#7ce5ef" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-gem-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#7ce5ef" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-gem-b)"/><circle cx="81" cy="20" r="2.5" fill="#7ce5ef"/><circle cx="18" cy="76" r="2" fill="#7ce5ef"/><g><g fill="#7ce5ef" stroke="#1a2637" stroke-width="3.5" stroke-linejoin="round"><path d="M23 41L38 24H62L78 41 50 81Z"/></g><path d="M34 48L50 68 64 43" fill="none" stroke="#fff" stroke-width="2" opacity=".35"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#7ce5ef" stroke-width="1.8" opacity=".7"/></svg>',
    heart:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-heart-a" cx=".35" cy=".25" r=".95"><stop stop-color="#67383f"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-heart-b" x2="1" y2="1"><stop stop-color="#ef9f9e" stop-opacity=".4"/><stop offset="1" stop-color="#ef9f9e" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-heart-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#ef9f9e" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-heart-b)"/><circle cx="81" cy="20" r="2.5" fill="#ef9f9e"/><circle cx="18" cy="76" r="2" fill="#ef9f9e"/><g><g fill="#ef9f9e" stroke="#1a2637" stroke-width="3.5" stroke-linejoin="round"><path d="M50 84Q16 60 15 39Q15 17 34 18Q46 18 50 32Q57 17 71 18Q91 24 83 46Q75 66 50 84Z"/></g><path d="M34 48L50 68 64 43" fill="none" stroke="#fff" stroke-width="2" opacity=".35"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#ef9f9e" stroke-width="1.8" opacity=".7"/></svg>',
    joker:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-joker-a" cx=".35" cy=".25" r=".95"><stop stop-color="#244864"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-joker-b" x2="1" y2="1"><stop stop-color="#d8ae6b" stop-opacity=".4"/><stop offset="1" stop-color="#d8ae6b" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-joker-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#d8ae6b" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-joker-b)"/><circle cx="81" cy="20" r="2.5" fill="#d8ae6b"/><circle cx="18" cy="76" r="2" fill="#d8ae6b"/><g><path d="M28 34Q49 24 70 34L73 62Q62 84 47 81Q27 76 25 58Z" fill="#dad9d1" stroke="#182634" stroke-width="3"/><path d="M17 38Q4 18 28 14Q45 11 49 28Q58 9 76 15Q92 21 80 39L65 29Q48 36 32 29Z" fill="#d8ae6b" stroke="#172433" stroke-width="3"/><circle cx="19" cy="37" r="7" fill="#ffdd8c"/><circle cx="80" cy="37" r="7" fill="#ffdd8c"/><path d="M34 47L41 48M58 48L65 47" stroke="#172634" stroke-width="5" stroke-linecap="round"/><path d="M42 67Q49 71 56 67" fill="none" stroke="#874a54" stroke-width="3"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#d8ae6b" stroke-width="1.8" opacity=".7"/></svg>',
    knight:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-knight-a" cx=".35" cy=".25" r=".95"><stop stop-color="#344a5e"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-knight-b" x2="1" y2="1"><stop stop-color="#c6d0dc" stop-opacity=".4"/><stop offset="1" stop-color="#c6d0dc" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-knight-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#c6d0dc" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-knight-b)"/><circle cx="81" cy="20" r="2.5" fill="#c6d0dc"/><circle cx="18" cy="76" r="2" fill="#c6d0dc"/><g><path d="M28 34Q49 24 70 34L73 62Q62 84 47 81Q27 76 25 58Z" fill="#dad9d1" stroke="#182634" stroke-width="3"/><path d="M19 41L22 22 48 11 75 25 79 44Z" fill="#a5b9ce" stroke="#263449" stroke-width="4"/><path d="M50 17L50 31M31 34L68 34" stroke="#f6df9f" stroke-width="4"/><path d="M30 46H67V57H30Z" fill="#25354b"/><path d="M37 48H43M48 48H54M59 48H63" stroke="#b6d3da" stroke-width="3"/><path d="M42 67Q49 71 56 67" fill="none" stroke="#874a54" stroke-width="3"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#c6d0dc" stroke-width="1.8" opacity=".7"/></svg>',
    lion: '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-lion-a" cx=".35" cy=".25" r=".95"><stop stop-color="#795333"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-lion-b" x2="1" y2="1"><stop stop-color="#eabb6d" stop-opacity=".4"/><stop offset="1" stop-color="#eabb6d" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-lion-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#eabb6d" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-lion-b)"/><circle cx="81" cy="20" r="2.5" fill="#eabb6d"/><circle cx="18" cy="76" r="2" fill="#eabb6d"/><g><path d="M47 12Q62 8 70 19Q90 21 85 43Q96 64 79 77Q69 95 46 90Q23 96 18 77Q4 61 14 43Q9 22 30 19Q37 10 47 12Z" fill="#95512f" stroke="#e9bd76" stroke-width="3"/><path d="M28 33Q49 18 70 33L72 65Q59 83 46 78Q27 75 27 54Z" fill="#eabb6d"/><circle cx="38" cy="49" r="4" fill="#24303a"/><circle cx="60" cy="49" r="4" fill="#24303a"/><path d="M49 55L42 62 56 62Z" fill="#80513a"/><path d="M39 67Q49 75 59 67" stroke="#402931" stroke-width="3" fill="none"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#eabb6d" stroke-width="1.8" opacity=".7"/></svg>',
    moon: '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-moon-a" cx=".35" cy=".25" r=".95"><stop stop-color="#283a69"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-moon-b" x2="1" y2="1"><stop stop-color="#cbb9f2" stop-opacity=".4"/><stop offset="1" stop-color="#cbb9f2" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-moon-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#cbb9f2" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-moon-b)"/><circle cx="81" cy="20" r="2.5" fill="#cbb9f2"/><circle cx="18" cy="76" r="2" fill="#cbb9f2"/><g><g fill="#cbb9f2" stroke="#1a2637" stroke-width="3.5" stroke-linejoin="round"><path d="M59 17A35 35 0 1 0 76 78A32 32 0 0 1 59 17Z"/></g><path d="M34 48L50 68 64 43" fill="none" stroke="#fff" stroke-width="2" opacity=".35"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#cbb9f2" stroke-width="1.8" opacity=".7"/></svg>',
    owl: '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-owl-a" cx=".35" cy=".25" r=".95"><stop stop-color="#5a476b"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-owl-b" x2="1" y2="1"><stop stop-color="#e8c5a0" stop-opacity=".4"/><stop offset="1" stop-color="#e8c5a0" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-owl-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#e8c5a0" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-owl-b)"/><circle cx="81" cy="20" r="2.5" fill="#e8c5a0"/><circle cx="18" cy="76" r="2" fill="#e8c5a0"/><g><path d="M17 29Q24 17 34 25Q42 17 49 25Q61 17 71 29L73 64Q53 83 28 70Z" fill="#e8c5a0" stroke="#142334" stroke-width="3"/><circle cx="35" cy="45" r="12" fill="#f2e8d2"/><circle cx="63" cy="45" r="12" fill="#f2e8d2"/><circle cx="35" cy="45" r="6" fill="#18202c"/><circle cx="63" cy="45" r="6" fill="#18202c"/><path d="M48 51L41 61 55 61Z" fill="#e6a35c"/><path d="M33 71Q49 91 64 71" fill="none" stroke="#ffe9be" stroke-width="4"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#e8c5a0" stroke-width="1.8" opacity=".7"/></svg>',
    phantom:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-phantom-a" cx=".35" cy=".25" r=".95"><stop stop-color="#2e4d64"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-phantom-b" x2="1" y2="1"><stop stop-color="#c4efff" stop-opacity=".4"/><stop offset="1" stop-color="#c4efff" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-phantom-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#c4efff" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-phantom-b)"/><circle cx="81" cy="20" r="2.5" fill="#c4efff"/><circle cx="18" cy="76" r="2" fill="#c4efff"/><g><path d="M24 72V42Q23 19 50 17Q77 19 75 42V74L67 67 56 76 48 68 38 77 31 66Z" fill="#c4ecf2" stroke="#8cb7d0" stroke-width="3"/><ellipse cx="39" cy="46" rx="6" ry="8" fill="#1e3346"/><ellipse cx="62" cy="46" rx="6" ry="8" fill="#1e3346"/><path d="M46 62Q50 56 54 62" stroke="#33546d" stroke-width="4" fill="none"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#c4efff" stroke-width="1.8" opacity=".7"/></svg>',
    phoenix:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-phoenix-a" cx=".35" cy=".25" r=".95"><stop stop-color="#663b40"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-phoenix-b" x2="1" y2="1"><stop stop-color="#fbab86" stop-opacity=".4"/><stop offset="1" stop-color="#fbab86" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-phoenix-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#fbab86" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-phoenix-b)"/><circle cx="81" cy="20" r="2.5" fill="#fbab86"/><circle cx="18" cy="76" r="2" fill="#fbab86"/><g><path d="M50 8Q69 17 59 33Q92 12 81 50Q94 73 60 81L47 72Q9 80 19 49Q12 25 39 35Z" fill="#df6b53" stroke="#ffe0a1" stroke-width="3"/><path d="M32 55Q50 29 67 54L58 76H42Z" fill="#f6bd64"/><path d="M45 48L31 50 44 58" fill="#ffe9a3"/><circle cx="58" cy="50" r="4" fill="#22313b"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#fbab86" stroke-width="1.8" opacity=".7"/></svg>',
    pirate:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-pirate-a" cx=".35" cy=".25" r=".95"><stop stop-color="#57463f"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-pirate-b" x2="1" y2="1"><stop stop-color="#e8c095" stop-opacity=".4"/><stop offset="1" stop-color="#e8c095" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-pirate-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#e8c095" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-pirate-b)"/><circle cx="81" cy="20" r="2.5" fill="#e8c095"/><circle cx="18" cy="76" r="2" fill="#e8c095"/><g><path d="M28 34Q49 24 70 34L73 62Q62 84 47 81Q27 76 25 58Z" fill="#e7c2a5" stroke="#182634" stroke-width="3"/><path d="M18 36Q21 15 49 13Q77 15 82 36L69 38H30Z" fill="#243343" stroke="#f2d6a9" stroke-width="3"/><path d="M28 30L71 30" stroke="#dd6b71" stroke-width="6"/><path d="M49 18L55 24 49 30 43 24Z" fill="#ecd9b1"/><path d="M30 44L54 55M52 43L29 58" stroke="#182333" stroke-width="4"/><circle cx="63" cy="49" r="4" fill="#182333"/><path d="M42 67Q49 71 56 67" fill="none" stroke="#874a54" stroke-width="3"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#e8c095" stroke-width="1.8" opacity=".7"/></svg>',
    raven:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-raven-a" cx=".35" cy=".25" r=".95"><stop stop-color="#232d48"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-raven-b" x2="1" y2="1"><stop stop-color="#9ca5e0" stop-opacity=".4"/><stop offset="1" stop-color="#9ca5e0" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-raven-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#9ca5e0" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-raven-b)"/><circle cx="81" cy="20" r="2.5" fill="#9ca5e0"/><circle cx="18" cy="76" r="2" fill="#9ca5e0"/><g><path d="M22 75Q15 49 30 27Q44 13 66 28Q82 35 80 63L69 79Z" fill="#222b48" stroke="#96a8d8" stroke-width="3"/><path d="M23 35Q45 22 72 42Q63 65 38 62Z" fill="#526380"/><circle cx="60" cy="45" r="5" fill="#f8e5ba"/><circle cx="60" cy="45" r="2" fill="#243143"/><path d="M31 49L9 52 30 61Z" fill="#e3b076"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#9ca5e0" stroke-width="1.8" opacity=".7"/></svg>',
    shades:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-shades-a" cx=".35" cy=".25" r=".95"><stop stop-color="#2c5b69"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-shades-b" x2="1" y2="1"><stop stop-color="#69d5d9" stop-opacity=".4"/><stop offset="1" stop-color="#69d5d9" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-shades-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#69d5d9" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-shades-b)"/><circle cx="81" cy="20" r="2.5" fill="#69d5d9"/><circle cx="18" cy="76" r="2" fill="#69d5d9"/><g><path d="M28 34Q49 24 70 34L73 62Q62 84 47 81Q27 76 25 58Z" fill="#e7c2a5" stroke="#182634" stroke-width="3"/><path d="M19 38Q15 17 47 17Q80 15 78 41L66 25Q46 40 28 26Z" fill="#162738"/><path d="M26 47H46V59H26Z M52 47H73V59H52Z" fill="#121b29" stroke="#9fe3eb" stroke-width="2"/><path d="M46 53H52" stroke="#cdd9dc" stroke-width="3"/><path d="M42 67Q49 71 56 67" fill="none" stroke="#874a54" stroke-width="3"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#69d5d9" stroke-width="1.8" opacity=".7"/></svg>',
    spade:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-spade-a" cx=".35" cy=".25" r=".95"><stop stop-color="#243a59"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-spade-b" x2="1" y2="1"><stop stop-color="#e7d1a2" stop-opacity=".4"/><stop offset="1" stop-color="#e7d1a2" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-spade-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#e7d1a2" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-spade-b)"/><circle cx="81" cy="20" r="2.5" fill="#e7d1a2"/><circle cx="18" cy="76" r="2" fill="#e7d1a2"/><g><g fill="#e7d1a2" stroke="#1a2637" stroke-width="3.5" stroke-linejoin="round"><path d="M50 13C37 32 17 42 25 61Q35 80 49 65Q44 82 38 86H61Q55 77 51 65Q68 80 77 61Q86 42 50 13Z"/></g><path d="M34 48L50 68 64 43" fill="none" stroke="#fff" stroke-width="2" opacity=".35"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#e7d1a2" stroke-width="1.8" opacity=".7"/></svg>',
    thunder:
      '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-thunder-a" cx=".35" cy=".25" r=".95"><stop stop-color="#3c4b63"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-thunder-b" x2="1" y2="1"><stop stop-color="#f4d06e" stop-opacity=".4"/><stop offset="1" stop-color="#f4d06e" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-thunder-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#f4d06e" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-thunder-b)"/><circle cx="81" cy="20" r="2.5" fill="#f4d06e"/><circle cx="18" cy="76" r="2" fill="#f4d06e"/><g><g fill="#f4d06e" stroke="#1a2637" stroke-width="3.5" stroke-linejoin="round"><path d="M55 9L26 55H47L39 90 77 40H55Z"/></g><path d="M34 48L50 68 64 43" fill="none" stroke="#fff" stroke-width="2" opacity=".35"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#f4d06e" stroke-width="1.8" opacity=".7"/></svg>',
    wolf: '<svg class="karmaAvatarArt" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100"><defs><radialGradient id="av-wolf-a" cx=".35" cy=".25" r=".95"><stop stop-color="#334a67"/><stop offset="1" stop-color="#111d2c"/></radialGradient><linearGradient id="av-wolf-b" x2="1" y2="1"><stop stop-color="#c2d5df" stop-opacity=".4"/><stop offset="1" stop-color="#c2d5df" stop-opacity=".05"/></linearGradient></defs><rect width="100" height="100" rx="20" fill="url(#av-wolf-a)"/><circle cx="50" cy="48" r="45" fill="none" stroke="#c2d5df" stroke-width="1.5" opacity=".6"/><path d="M5 85Q30 65 50 85T95 85V100H5Z" fill="url(#av-wolf-b)"/><circle cx="81" cy="20" r="2.5" fill="#c2d5df"/><circle cx="18" cy="76" r="2" fill="#c2d5df"/><g><path d="M17 40L23 11 43 28 57 28 77 11 83 40" fill="#9aaeb8" stroke="#172331" stroke-width="3"/><path d="M19 42Q18 65 32 75Q48 86 66 74Q80 61 79 42Q65 31 50 36Q34 32 19 42Z" fill="#9aaeb8" stroke="#172331" stroke-width="3"/><path d="M26 57Q40 52 49 65Q56 52 73 56Q59 80 48 81Q33 78 26 57Z" fill="#f4e7d9"/><ellipse cx="35" cy="49" rx="4" ry="5" fill="#142333"/><ellipse cx="63" cy="49" rx="4" ry="5" fill="#142333"/><path d="M42 63L49 68 56 63Z" fill="#2f2c36"/><path d="M43 72Q49 77 55 72" stroke="#614853" fill="none" stroke-width="2"/></g><path d="M25 91Q50 98 75 91" fill="none" stroke="#c2d5df" stroke-width="1.8" opacity=".7"/></svg>',
  };
  PROFILE_AVATARS.push({ ...window.KarmaPassCatalog.avatar, pass: true });
  AVATAR_INLINE_ART['legacy-joker'] =
    '<svg class="karmaAvatarArt" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="18" fill="#26243e"/><circle cx="50" cy="50" r="43" fill="#472e46" stroke="#e4c487" stroke-width="2"/><g stroke="#e4c487" fill="#162c39" stroke-width="2"><path d="M25 35L18 17 38 29 50 12 62 29 82 17 75 35 68 64Q50 86 32 64Z"/><path d="M30 43Q39 34 46 46Q37 52 30 43M70 43Q61 34 54 46Q63 52 70 43" fill="#e4c487"/><path d="M40 60Q50 68 60 60"/></g></svg>';
  function avatarMarkup(value) {
    const avatar = PROFILE_AVATARS.find((a) => a.emoji === value);
    return avatar ? AVATAR_INLINE_ART[avatar.slug] || esc(value) : esc(value || '🃏');
  }
  window.KarmaAvatar = avatarMarkup;
  const PROFILE_ACHIEVEMENTS = [
    {
      id: 'first',
      icon: '🏅',
      title: 'Pirmoji pergalė',
      desc: 'Laimėk pirmą partiją.',
      test: (s) => s.wins >= 1,
    },
    {
      id: 'five',
      icon: '🎴',
      title: 'Įsibėgėjimas',
      desc: 'Užbaik 5 partijas.',
      test: (s) => s.matches >= 5,
    },
    {
      id: 'streak',
      icon: '🔥',
      title: 'Nesustabdomas',
      desc: 'Laimėk 3 partijas iš eilės.',
      test: (s) => s.bestStreak >= 3,
    },
    {
      id: 'ten',
      icon: '⚡',
      title: 'Dešimtakės meistras',
      desc: 'Panaudok dešimtakę 10 kartų.',
      test: (s) => s.special10 >= 10,
    },
    {
      id: 'burn',
      icon: '🌪️',
      title: 'Krūvų valdovas',
      desc: 'Užversk 10 krūvų.',
      test: (s) => s.burns >= 10,
    },
    {
      id: 'veteran',
      icon: '🛡️',
      title: 'Veteranas',
      desc: 'Užbaik 25 partijas.',
      test: (s) => s.matches >= 25,
    },
    { id: 'champ', icon: '👑', title: 'Čempionas', desc: 'Laimėk 25 partijas.', test: (s) => s.wins >= 25 },
    {
      id: 'first-five',
      icon: '🎯',
      title: 'Dešimt iššūkių',
      desc: 'Užbaik 10 partijų.',
      test: (s) => s.matches >= 10,
    },
    {
      id: 'fifty-games',
      icon: '🎮',
      title: 'Ištvermingas',
      desc: 'Užbaik 50 partijų.',
      test: (s) => s.matches >= 50,
    },
    {
      id: 'hundred-games',
      icon: '🛡️',
      title: 'Šimtininkas',
      desc: 'Užbaik 100 partijų.',
      test: (s) => s.matches >= 100,
    },
    {
      id: 'two-wins',
      icon: '✨',
      title: 'Penkios pergalės',
      desc: 'Laimėk 5 partijas.',
      test: (s) => s.wins >= 5,
    },
    {
      id: 'ten-wins',
      icon: '🏅',
      title: 'Pergalių kolekcionierius',
      desc: 'Laimėk 10 partijų.',
      test: (s) => s.wins >= 10,
    },
    {
      id: 'fifty-wins',
      icon: '🏆',
      title: 'Arenos meistras',
      desc: 'Laimėk 50 partijų.',
      test: (s) => s.wins >= 50,
    },
    {
      id: 'streak-five',
      icon: '💥',
      title: 'Penkios iš eilės',
      desc: 'Laimėk 5 partijas iš eilės.',
      test: (s) => s.bestStreak >= 5,
    },
    {
      id: 'streak-ten',
      icon: '🌟',
      title: 'Nenugalimas',
      desc: 'Laimėk 10 partijų iš eilės.',
      test: (s) => s.bestStreak >= 10,
    },
    {
      id: 'twos',
      icon: '♠',
      title: 'Dvejetų taktikas',
      desc: 'Panaudok dvejetą 20 kartų.',
      test: (s) => s.special2 >= 20,
    },
    {
      id: 'threes',
      icon: '♣',
      title: 'Trejetų gudruolis',
      desc: 'Panaudok trejetą 20 kartų.',
      test: (s) => s.special3 >= 20,
    },
    {
      id: 'tens-fifty',
      icon: '🔟',
      title: 'Dešimtakės legenda',
      desc: 'Panaudok dešimtakę 50 kartų.',
      test: (s) => s.special10 >= 50,
    },
    {
      id: 'burn-fifty',
      icon: '🔥',
      title: 'Krūvų naikintojas',
      desc: 'Užversk 50 krūvų.',
      test: (s) => s.burns >= 50,
    },
    {
      id: 'all-places',
      icon: '🎲',
      title: 'Visos vietos',
      desc: 'Užimk 1, 2, 3 ir 4 vietas.',
      test: (s) => s.places.every((n) => n > 0),
    },
    {
      id: 'runner-up',
      icon: '🥈',
      title: 'Sidabrinis finišas',
      desc: '10 kartų užimk antrą vietą.',
      test: (s) => s.places[1] >= 10,
    },
    {
      id: 'stayer',
      icon: '📜',
      title: 'KARMA veteranas',
      desc: 'Užbaik 250 partijų.',
      test: (s) => s.matches >= 250,
    },
  ];
  const PROFILE_REWARDS = [
    {
      id: 'frame-bronze',
      level: 5,
      type: 'frame',
      value: 'bronze',
      icon: '◈',
      title: 'Bronzinis rėmelis',
      desc: 'Bronzinis profilio rėmelis.',
      kind: 'level',
    },
    {
      id: 'frame-gold',
      level: 30,
      type: 'frame',
      value: 'gold',
      icon: '♛',
      title: 'Auksinis rėmelis',
      desc: 'Auksinis profilio akcentas.',
      kind: 'level',
    },
    {
      id: 'frame-legend',
      level: 50,
      type: 'frame',
      value: 'legend',
      icon: '✦',
      title: 'LEGENDOS rėmelis',
      desc: 'Prestižinis rėmelis ir titulas.',
      kind: 'level',
    },
    {
      id: 'frame-copper',
      level: 3,
      type: 'frame',
      value: 'copper',
      icon: '◈',
      title: 'Varinis rėmelis',
      desc: 'Šiltas vario atspalvis.',
      kind: 'level',
    },
    {
      id: 'frame-silver',
      level: 10,
      type: 'frame',
      value: 'silver',
      icon: '✧',
      title: 'Sidabrinis rėmelis',
      desc: 'Šaltas sidabrinis švytėjimas.',
      kind: 'level',
    },
    {
      id: 'frame-ocean',
      level: 15,
      type: 'frame',
      value: 'ocean',
      icon: '❖',
      title: 'Vandenyno rėmelis',
      desc: 'Jūros mėlynumo akcentas.',
      kind: 'level',
    },
    {
      id: 'frame-emerald',
      level: 20,
      type: 'frame',
      value: 'emerald',
      icon: '✦',
      title: 'Smaragdinis rėmelis',
      desc: 'Žalsvas profilio kraštas.',
      kind: 'level',
    },
    {
      id: 'frame-ruby',
      level: 25,
      type: 'frame',
      value: 'ruby',
      icon: '◆',
      title: 'Raudonasis antspaudas',
      desc: 'Karmino ornamentas su rubino šerdimi.',
      kind: 'level',
    },
    {
      id: 'frame-amethyst',
      level: 35,
      type: 'frame',
      value: 'amethyst',
      icon: '✦',
      title: 'Ametisto rėmelis',
      desc: 'Violetinė prabanga.',
      kind: 'level',
    },
    {
      id: 'frame-ice',
      level: 40,
      type: 'frame',
      value: 'ice',
      icon: '❄',
      title: 'Ledinis rėmelis',
      desc: 'Žydras šerkšnas.',
      kind: 'level',
    },
    {
      id: 'frame-flame',
      level: 45,
      type: 'frame',
      value: 'flame',
      icon: '✹',
      title: 'Liepsnos rėmelis',
      desc: 'Ugninis akcentas.',
      kind: 'level',
    },
    {
      id: 'frame-celestial',
      level: 60,
      type: 'frame',
      value: 'celestial',
      icon: '✧',
      title: 'Star Atlas',
      desc: 'Žvaigždynų ir orbitų žemėlapis.',
      kind: 'level',
    },
    {
      id: 'frame-eternal',
      level: 75,
      type: 'frame',
      value: 'eternal',
      icon: '✷',
      title: 'Amžinybės rėmelis',
      desc: 'Ypatingas profilio apvadas.',
      kind: 'level',
    },
    {
      id: 'frame-karma',
      level: 100,
      type: 'frame',
      value: 'karma',
      icon: '♛',
      title: 'KARMA didmeistris',
      desc: 'Aukščiausios pakopos profilio rėmelis.',
      kind: 'level',
    },
    {
      id: 'back-royal-reward',
      level: 12,
      type: 'back',
      value: 'royal',
      icon: '🂠',
      title: 'MONARCH',
      desc: 'Karališkoji karūna, auksas ir mėlynas aksomas.',
      kind: 'level',
    },
    {
      id: 'table-dawn-reward',
      level: 18,
      type: 'table',
      value: 'dawn',
      icon: '▦',
      title: 'Aušros stalas',
      desc: 'Stalo skinas už 18 lygį.',
      kind: 'level',
    },
    {
      id: 'back-aurora-reward',
      level: 38,
      type: 'back',
      value: 'aurora',
      icon: '🂠',
      title: 'BOREALIS',
      desc: 'Pašvaistės švytėjimas virš šiaurinių kalnų.',
      kind: 'level',
    },
    {
      id: 'table-solar-reward',
      level: 55,
      type: 'table',
      value: 'solar',
      icon: '▦',
      title: 'Saulės stalas',
      desc: 'Stalo skinas už 55 lygį.',
      kind: 'level',
    },
  ];
  // Preview only. Product IDs are reserved proposals; displayed prices are NOT live store prices.
  const SHOP_TEST_PACKS = Object.freeze(
    [
      { id: 'bank-small', sku: 'karma.bank.10000', type: 'bank', amount: 10000, price: '0,99 €' },
      { id: 'bank-medium', sku: 'karma.bank.20000', type: 'bank', amount: 20000, price: '1,79 €' },
      { id: 'bank-large', sku: 'karma.bank.30000', type: 'bank', amount: 30000, price: '2,49 €' },
      { id: 'credit-small', sku: 'karma.credits.10', type: 'credits', amount: 10, price: '0,99 €' },
      { id: 'credit-medium', sku: 'karma.credits.20', type: 'credits', amount: 20, price: '1,79 €' },
      { id: 'credit-large', sku: 'karma.credits.30', type: 'credits', amount: 30, price: '2,49 €' },
    ].map(Object.freeze),
  );
  let pendingTopupId = null;
  const PROFILE_STORE = [
    {
      id: 'back-ruby',
      type: 'back',
      value: 'ruby',
      icon: '🂠',
      title: 'SCARLET RUBY',
      desc: 'Briaunuotas rubinas ir karmino raudonio folija.',
      price: 3,
      rarity: 'Rare',
    },
    {
      id: 'back-jade',
      type: 'back',
      value: 'jade',
      icon: '🂠',
      title: 'JADE EMPRESS',
      desc: 'Smaragdo žiedlapiai ir auksinė žvaigždė.',
      price: 4,
      rarity: 'Rare',
    },
    {
      id: 'back-obsidian',
      type: 'back',
      value: 'obsidian',
      icon: '🂠',
      title: 'OBSIDIAN EYE',
      desc: 'Mistinis akies simbolis violetiniame obsidiane.',
      price: 5,
      rarity: 'Rare',
    },
    {
      id: 'table-forest',
      type: 'table',
      value: 'forest',
      icon: '▦',
      title: 'Miško stalas',
      desc: 'Žalsvas stalo paviršius.',
      price: 3,
      rarity: 'Rare',
    },
    {
      id: 'table-midnight',
      type: 'table',
      value: 'midnight',
      icon: '▦',
      title: 'Vidurnakčio stalas',
      desc: 'Mėlynai violetinis stalas.',
      price: 4,
      rarity: 'Rare',
    },
    {
      id: 'table-mahogany',
      type: 'table',
      value: 'mahogany',
      icon: '▦',
      title: 'Raudonmedžio stalas',
      desc: 'Šiltas rudas stalo paviršius.',
      price: 5,
      rarity: 'Rare',
    },
    {
      id: 'back-frost',
      type: 'back',
      value: 'frost',
      icon: '🂠',
      title: 'FROST CROWN',
      desc: 'Sidabrinė snaigė ir šaltai mėlynas kristalas.',
      price: 4,
      rarity: 'Rare',
    },
    {
      id: 'back-sunset',
      type: 'back',
      value: 'sunset',
      icon: '🂠',
      title: 'GOLDEN HORIZON',
      desc: 'Saulės spinduliai virš tolimo kalnų horizonto.',
      price: 4,
      rarity: 'Rare',
    },
    {
      id: 'back-onyx',
      type: 'back',
      value: 'onyx',
      icon: '🂠',
      title: 'BLACK MONOGRAM',
      desc: 'Juodo plieno skydas su platinos monograma.',
      price: 5,
      rarity: 'Epic',
    },
    {
      id: 'back-lavender',
      type: 'back',
      value: 'lavender',
      icon: '🂠',
      title: 'VIOLET HALO',
      desc: 'Švytintis ametisto žiedas ir violetinė folija.',
      price: 3,
      rarity: 'Rare',
    },
    {
      id: 'back-ember',
      type: 'back',
      value: 'ember',
      icon: '🂠',
      title: 'EMBER PHOENIX',
      desc: 'Liepsnos ženklo šerdis ir žėrintis auksas.',
      price: 6,
      rarity: 'Epic',
    },
    {
      id: 'back-pearl',
      type: 'back',
      value: 'pearl',
      icon: '🂠',
      title: 'PEARL MOON',
      desc: 'Perlamutrinis mėnulis ir dangaus šviesa.',
      price: 6,
      rarity: 'Epic',
    },
    {
      id: 'back-deepsea',
      type: 'back',
      value: 'deepsea',
      icon: '🂠',
      title: 'ABYSSAL COMPASS',
      desc: 'Spindintis kompasas tamsaus vandenyno gelmėse.',
      price: 5,
      rarity: 'Rare',
    },
    {
      id: 'back-sand',
      type: 'back',
      value: 'sand',
      icon: '🂠',
      title: 'SANDS OF TIME',
      desc: 'Auksinis smėlio laikrodis ir senovinė bronza.',
      price: 4,
      rarity: 'Rare',
    },
    {
      id: 'table-ice',
      type: 'table',
      value: 'ice',
      icon: '▦',
      title: 'Ledo stalas',
      desc: 'Vėsus mėlynas paviršius.',
      price: 4,
      rarity: 'Rare',
    },
    {
      id: 'table-volcanic',
      type: 'table',
      value: 'volcanic',
      icon: '▦',
      title: 'Ugnikalnio stalas',
      desc: 'Tamsus, raudonai švytintis paviršius.',
      price: 5,
      rarity: 'Epic',
    },
    {
      id: 'table-royal',
      type: 'table',
      value: 'royal',
      icon: '▦',
      title: 'Royal Crest',
      desc: 'Karališkas skydas ir auksinė karūna.',
      price: 5,
      rarity: 'Epic',
    },
    {
      id: 'table-marble',
      type: 'table',
      value: 'marble',
      icon: '▦',
      title: 'Marmuro stalas',
      desc: 'Akmeninis pilkas paviršius.',
      price: 5,
      rarity: 'Rare',
    },
    {
      id: 'table-lagoon',
      type: 'table',
      value: 'lagoon',
      icon: '▦',
      title: 'Lagūnos stalas',
      desc: 'Skaisčiai žalias žydras paviršius.',
      price: 4,
      rarity: 'Rare',
    },
    {
      id: 'table-graphite',
      type: 'table',
      value: 'graphite',
      icon: '▦',
      title: 'Grafito stalas',
      desc: 'Minimalistinis tamsus paviršius.',
      price: 6,
      rarity: 'Epic',
    },
    {
      id: 'table-copper',
      type: 'table',
      value: 'copper',
      icon: '▦',
      title: 'Vario stalas',
      desc: 'Metalinio atspalvio stalas.',
      price: 5,
      rarity: 'Rare',
    },
    {
      id: 'back-eclipse',
      type: 'back',
      value: 'eclipse',
      icon: '🂠',
      title: 'BLACK ECLIPSE',
      desc: 'Juodoji saulė ir metalinis užtemimo vainikas.',
      price: 8,
      rarity: 'Legendary',
    },
    {
      id: 'back-nocturne',
      type: 'back',
      value: 'nocturne',
      icon: '🂠',
      title: 'MIDNIGHT STARS',
      desc: 'Nakties mėnulis ir sidabrinės žvaigždės.',
      price: 7,
      rarity: 'Epic',
    },
    {
      id: 'back-serpent',
      type: 'back',
      value: 'serpent',
      icon: '🂠',
      title: 'EMERALD VIPER',
      desc: 'Smaragdinė gyvatė ir graviruoto aukso linijos.',
      price: 8,
      rarity: 'Legendary',
    },
    {
      id: 'back-lotus',
      type: 'back',
      value: 'lotus',
      icon: '🂠',
      title: 'GILDED LOTUS',
      desc: 'Aukso rožės žiedlapiai ir rožinis perlas.',
      price: 7,
      rarity: 'Epic',
    },
    {
      id: 'back-celestial',
      type: 'back',
      value: 'celestial',
      icon: '🂠',
      title: 'ASTRAL ATLAS',
      desc: 'Žvaigždžių keliai ir švytintis dangaus ženklas.',
      price: 9,
      rarity: 'Legendary',
    },
  ];
  PROFILE_STORE.push(
    ...[
      {
        id: 'back-sovereign',
        type: 'back',
        value: 'sovereign',
        icon: '🂠',
        title: 'SOVEREIGN',
        desc: 'Karūna ir aukso graviūra.',
        price: 10000,
        currency: 'bank',
        rarity: 'Epic',
      },
      {
        id: 'back-oracle',
        type: 'back',
        value: 'oracle',
        icon: '🂠',
        title: 'ORACLE',
        desc: 'Mistinis kompasas ir ametistas.',
        price: 18000,
        currency: 'bank',
        rarity: 'Legendary',
      },
      {
        id: 'back-tide',
        type: 'back',
        value: 'tide',
        icon: '🂠',
        title: 'TIDECREST',
        desc: 'Bangų ir sidabro ornamentas.',
        price: 5000,
        currency: 'bank',
        rarity: 'Rare',
      },
      {
        id: 'back-solaris',
        type: 'back',
        value: 'solaris',
        icon: '🂠',
        title: 'SOLARIS',
        desc: 'Saulės diskas ir vario linijos.',
        price: 30000,
        currency: 'bank',
        rarity: 'Mythic',
      },
      {
        id: 'table-velvet',
        type: 'table',
        value: 'velvet',
        icon: '▦',
        title: 'VELVET',
        desc: 'Sodrus vyno raudonumo aksomas.',
        price: 5000,
        currency: 'bank',
        rarity: 'Rare',
      },
      {
        id: 'table-imperial',
        type: 'table',
        value: 'imperial',
        icon: '▦',
        title: 'IMPERIAL',
        desc: 'Tamsus smaragdo paviršius.',
        price: 10000,
        currency: 'bank',
        rarity: 'Epic',
      },
      {
        id: 'frame-filigree',
        type: 'frame',
        value: 'filigree',
        icon: '◇',
        title: 'FILIGREE',
        desc: 'Dviejų atspalvių auksinis apvadas.',
        price: 10000,
        currency: 'bank',
        rarity: 'Epic',
      },
      {
        id: 'frame-prism',
        type: 'frame',
        value: 'prism',
        icon: '◇',
        title: 'PRISM',
        desc: 'Šaltas kristalinis apvadas.',
        price: 18000,
        currency: 'bank',
        rarity: 'Legendary',
      },
    ],
  );
  PROFILE_STORE.push(
    ...[
      {
        id: 'back-obsidian-rose',
        type: 'back',
        value: 'obsidian-rose',
        icon: '🂠',
        title: 'OBSIDIAN ROSE',
        desc: 'Juodo onikso rožė ir rožinio aukso linijos.',
        price: 10000,
        currency: 'bank',
        rarity: 'Epic',
      },
      {
        id: 'back-imperial-sun',
        type: 'back',
        value: 'imperial-sun',
        icon: '🂠',
        title: 'IMPERIAL SUN',
        desc: 'Auksinis saulės kompasas sodriame mėlyname fone.',
        price: 18000,
        currency: 'bank',
        rarity: 'Legendary',
      },
      {
        id: 'back-jade-dragon',
        type: 'back',
        value: 'jade-dragon',
        icon: '🂠',
        title: 'JADE DRAGON',
        desc: 'Smaragdo drakonas ir nefrito ornamentai.',
        price: 30000,
        currency: 'bank',
        rarity: 'Mythic',
      },
    ],
  );
  // New 1.0.30 cosmetic catalogue; all items use virtual tokens.
  PROFILE_STORE.push(...[
  {
    "id": "table-linen",
    "type": "table",
    "value": "linen",
    "icon": "▦",
    "title": "MIDNIGHT LINEN",
    "desc": "Tamsus austas linas ir sidabro rombai.",
    "price": 2400,
    "currency": "bank",
    "rarity": "Common",
    "new": true
  },
  {
    "id": "back-linen",
    "type": "back",
    "value": "linen",
    "icon": "🂠",
    "title": "MIDNIGHT LINEN",
    "desc": "Tamsus austas linas ir sidabro rombai.",
    "price": 1800,
    "currency": "bank",
    "rarity": "Common",
    "new": true
  },
  {
    "id": "table-cobalt",
    "type": "table",
    "value": "cobalt",
    "icon": "▦",
    "title": "COBALT VAULT",
    "desc": "Kobalto audinys ir geometrinė plieno graviūra.",
    "price": 5500,
    "currency": "bank",
    "rarity": "Rare",
    "new": true
  },
  {
    "id": "back-cobalt",
    "type": "back",
    "value": "cobalt",
    "icon": "🂠",
    "title": "COBALT VAULT",
    "desc": "Kobalto audinys ir geometrinė plieno graviūra.",
    "price": 4200,
    "currency": "bank",
    "rarity": "Rare",
    "new": true
  },
  {
    "id": "table-crimson-empire",
    "type": "table",
    "value": "crimson-empire",
    "icon": "▦",
    "title": "CRIMSON EMPIRE",
    "desc": "Vyno raudonumo aksomas ir karališkos lelijos.",
    "price": 11500,
    "currency": "bank",
    "rarity": "Epic",
    "new": true
  },
  {
    "id": "back-crimson-empire",
    "type": "back",
    "value": "crimson-empire",
    "icon": "🂠",
    "title": "CRIMSON EMPIRE",
    "desc": "Vyno raudonumo aksomas ir karališkos lelijos.",
    "price": 9000,
    "currency": "bank",
    "rarity": "Epic",
    "new": true
  },
  {
    "id": "table-emerald-dynasty",
    "type": "table",
    "value": "emerald-dynasty",
    "icon": "▦",
    "title": "EMERALD DYNASTY",
    "desc": "Smaragdinis audinys ir graviruoti lotoso žiedai.",
    "price": 12500,
    "currency": "bank",
    "rarity": "Epic",
    "new": true
  },
  {
    "id": "back-emerald-dynasty",
    "type": "back",
    "value": "emerald-dynasty",
    "icon": "🂠",
    "title": "EMERALD DYNASTY",
    "desc": "Smaragdinis audinys ir graviruoti lotoso žiedai.",
    "price": 9500,
    "currency": "bank",
    "rarity": "Epic",
    "new": true
  },
  {
    "id": "table-frozen-kingdom",
    "type": "table",
    "value": "frozen-kingdom",
    "icon": "▦",
    "title": "FROZEN KINGDOM",
    "desc": "Ledinis mėlynas paviršius ir kristalų ornamentai.",
    "price": 6500,
    "currency": "bank",
    "rarity": "Rare",
    "new": true
  },
  {
    "id": "back-frozen-kingdom",
    "type": "back",
    "value": "frozen-kingdom",
    "icon": "🂠",
    "title": "FROZEN KINGDOM",
    "desc": "Ledinis mėlynas paviršius ir kristalų ornamentai.",
    "price": 5000,
    "currency": "bank",
    "rarity": "Rare",
    "new": true
  },
  {
    "id": "table-royal-obsidian",
    "type": "table",
    "value": "royal-obsidian",
    "icon": "▦",
    "title": "ROYAL OBSIDIAN",
    "desc": "Juodas audinys, aukso inkrustacijos ir karūna.",
    "price": 23000,
    "currency": "bank",
    "rarity": "Legendary",
    "new": true
  },
  {
    "id": "back-royal-obsidian",
    "type": "back",
    "value": "royal-obsidian",
    "icon": "🂠",
    "title": "ROYAL OBSIDIAN",
    "desc": "Juodas audinys, aukso inkrustacijos ir karūna.",
    "price": 18000,
    "currency": "bank",
    "rarity": "Legendary",
    "new": true
  },
  {
    "id": "table-astral-universe",
    "type": "table",
    "value": "astral-universe",
    "icon": "▦",
    "title": "ASTRAL UNIVERSE",
    "desc": "Žvaigždžių atlasas, orbitos ir violetinė migla.",
    "price": 38000,
    "currency": "bank",
    "rarity": "Mythic",
    "new": true
  },
  {
    "id": "back-astral-universe",
    "type": "back",
    "value": "astral-universe",
    "icon": "🂠",
    "title": "ASTRAL UNIVERSE",
    "desc": "Žvaigždžių atlasas, orbitos ir violetinė migla.",
    "price": 30000,
    "currency": "bank",
    "rarity": "Mythic",
    "new": true
  },
  {
    "id": "table-jester-regalia",
    "type": "table",
    "value": "jester-regalia",
    "icon": "▦",
    "title": "JESTER REGALIA",
    "desc": "Juokdario herbas, auksas ir karališka mozaika.",
    "price": 42000,
    "currency": "bank",
    "rarity": "Mythic",
    "new": true
  },
  {
    "id": "back-jester-regalia",
    "type": "back",
    "value": "jester-regalia",
    "icon": "🂠",
    "title": "JESTER REGALIA",
    "desc": "Juokdario herbas, auksas ir karališka mozaika.",
    "price": 34000,
    "currency": "bank",
    "rarity": "Mythic",
    "new": true
  }
]);
  const COLLECTION_TITLES = [
    { id: 'season-gold', title: 'SEASON GOLD', level: 1, desc: 'Sezono apdovanojimas · 400 RP' },
    { id: 'none', title: '—', level: 1, desc: 'Be titulo' },
    { id: 'joker', title: 'THE JOKER', level: 1, achievement: 'first', desc: 'Pirmoji pergalė' },
    { id: 'tactician', title: 'TACTICIAN', level: 10, desc: '10 LEVEL' },
    {
      id: 'unbroken',
      title: 'UNBROKEN',
      level: 1,
      achievement: 'streak-five',
      desc: 'Penkios pergalės iš eilės',
    },
    { id: 'master', title: 'CARD MASTER', level: 1, achievement: 'champ', desc: '25 pergalės' },
    { id: 'legend', title: 'KARMA LEGEND', level: 50, desc: '50 LEVEL' },
  ];
  const COLLECTION_OFFERS = [
    'back-sovereign',
    'back-oracle',
    'back-tide',
    'back-solaris',
    'table-velvet',
    'table-imperial',
    'frame-filigree',
    'frame-prism',
  ];
  const PROFILE_DEFAULT_COSMETICS = [
    {
      type: 'frame',
      value: 'classic',
      title: 'Klasikinis rėmelis',
      desc: 'Pradinis avataro rėmelis.',
      icon: '◇',
    },
    {
      type: 'back',
      value: 'navy',
      title: 'ORIGIN',
      desc: 'KARMA klasika: išgraviruotas pikų ženklas mėlyname fone.',
      icon: '🂠',
    },
    {
      type: 'table',
      value: 'classic',
      title: 'Klasikinis stalas',
      desc: 'Pradinis KARMA stalas.',
      icon: '▦',
    },
  ];
  const PASS_ITEMS = window.KarmaPassCatalog.items;
  const CASE_ITEMS = window.KarmaCaseCatalog || [];
  const PROFILE_ALL_COSMETICS = [
    ...PROFILE_DEFAULT_COSMETICS,
    ...PROFILE_REWARDS,
    ...PROFILE_STORE,
    ...PASS_ITEMS,
    ...CASE_ITEMS,
  ];
  COLLECTION_TITLES.push(...Object.entries(window.KarmaPassCatalog.titles).map(([id, x]) => ({ id, ...x })));
  function collectionTitleOwned(value, p) {
    if (typeof value !== 'string') return false;
    if (value.startsWith('pass-')) return (p.passTitles || []).includes(value);
    if (value === 'season-gold') return (p.seasonTitles || []).includes(value);
    const t = COLLECTION_TITLES.find((t) => t.id === value);
    return !!t && levelInfo(p.xp).level >= t.level && (!t.achievement || p.unlocked.includes(t.achievement));
  }
  function collectionDay() {
    return Math.floor(Date.now() / 86400000);
  }
  function collectionTimeLeft() {
    const seconds = Math.max(0, Math.ceil(((collectionDay() + 1) * 86400000 - Date.now()) / 1000));
    return [Math.floor(seconds / 3600), Math.floor((seconds % 3600) / 60), seconds % 60]
      .map((n) => String(n).padStart(2, '0'))
      .join(':');
  }
  setInterval(() => {
    const timer = document.querySelector('[data-collection-timer]');
    if (!timer || !el('modal').classList.contains('visible')) return;
    if (Number(timer.dataset.collectionTimer) !== collectionDay()) {
      if (profileTab === 'shop' && ['back','table','frame'].includes(collectionTab)) switchProfileTab('shop');
      return;
    }
    const text = collectionTimeLeft();
    if (timer.textContent !== text) timer.textContent = text;
  }, 1000);
  function collectionOfferIds(day) {
    const n = COLLECTION_OFFERS.length;
    return [COLLECTION_OFFERS[(day * 2) % n], COLLECTION_OFFERS[(day * 2 + 1) % n]];
  }
  function collectionPrice(r, day = null) {
    return day !== null && r.currency === 'bank' && collectionOfferIds(day).includes(r.id)
      ? Math.floor((r.price * 7) / 10)
      : r.price;
  }
  function collectionRarity(r) {
    return (
      r.rarity ||
      (r.price === undefined
        ? r.level >= 30
          ? 'Legendary'
          : r.level
            ? 'Rare'
            : 'Common'
        : r.price >= 15
          ? 'Legendary'
          : r.price >= 10
            ? 'Epic'
            : 'Rare')
    );
  }
  const COLLECTION_RARITIES = ['Common','Rare','Epic','Legendary','Mythic'];
  const COLLECTION_COLORS = ['#a6b0bd','#79b9f1','#c1a0f4','#e4bb6b','#f48c8e'];
  let rarityFilter = 'all';
  function collectionSorted(rs) {
    return rs.slice().sort((a,b) => COLLECTION_RARITIES.indexOf(collectionRarity(a)) - COLLECTION_RARITIES.indexOf(collectionRarity(b)));
  }
  function collectionTitle(p) {
    return (
      COLLECTION_TITLES.find(
        (t) => t.id === p.cosmetics?.title && collectionTitleOwned(t.id, p) && t.id !== 'none',
      )?.title || ''
    );
  }
  function cosmeticOwned(type, value, level, p) {
    if (type === 'title') return collectionTitleOwned(value, p);
    const item = PROFILE_ALL_COSMETICS.find((r) => r.type === type && r.value === value);
    if (!item) return false;
    if (PROFILE_DEFAULT_COSMETICS.includes(item)) return true;
    if (item.kind === 'level') return level >= item.level;
    return Array.isArray(p?.purchasedSkins) && p.purchasedSkins.includes(item.id);
  }
  function profileLevelTitle(level) {
    return level >= 50
      ? 'KARMA Legenda'
      : level >= 30
        ? 'KARMA Meistras'
        : level >= 20
          ? 'Veteranas'
          : level >= 10
            ? 'Patyręs žaidėjas'
            : 'Naujokas';
  }
  function frameAvailable(frame, level, profile = playerProfile) {
    return cosmeticOwned('frame', frame, level, profile);
  }
  function backAvailable(back, level, profile = playerProfile) {
    return cosmeticOwned('back', back, level, profile);
  }
  function tableAvailable(table, level, profile = playerProfile) {
    return cosmeticOwned('table', table, level, profile);
  }

  function caseWeek(now = Date.now()) { return Math.floor((now + 3*86400000) / 604800000); }
  function normalizeCaseProgress(raw, now = Date.now()) {
    const n = v => Number.isSafeInteger(v) && v >= 0 ? Math.min(v, 1000000) : 0;
    const week = caseWeek(now), same = raw?.week === week;
    return {week, matches:same?n(raw.matches):0, wins:same?n(raw.wins):0,
      totalWins:n(raw?.totalWins), classic:same&&raw.classic===true, royal:same&&raw.royal===true,
      legendary:n(raw?.legendary), joker:n(raw?.joker)};
  }
  function caseRecordFree(p, rank) {
    const c = normalizeCaseProgress(p.caseProgress);
    c.matches = Math.min(1000000,c.matches+1);
    if(rank === 1){ c.wins = Math.min(1000000,c.wins+1); c.totalWins = Math.min(1000000,c.totalWins+1); }
    p.caseProgress=c;
  }
  const caseLocalEnabled = () => window.KARMA_LOCAL_PREVIEW === true && !window.KARMA_ACCOUNTS_HOSTED && !window.KarmaAccounts?.active();
  function caseStatus() {
    const p=playerProfile, c=normalizeCaseProgress(p.caseProgress), level=levelInfo(p.xp).level;
    const spec=[['classic',c.matches,10,c.classic?0:Math.min(1,Math.floor(c.matches/10)),c.classic],['royal',c.wins,5,c.royal?0:Math.min(1,Math.floor(c.wins/5)),c.royal],['legendary',c.totalWins,25*(c.legendary+1),Math.max(0,Math.floor(c.totalWins/25)-c.legendary),false],['joker',c.totalWins,50*(c.joker+1),Math.max(0,Math.floor(c.totalWins/50)-c.joker),false]];
    const rarities={classic:['Common','Rare'],royal:['Epic'],legendary:['Legendary'],joker:['Mythic']};
    return spec.map(([id,progress,target,count,claimed])=>{
      const pool=[...CASE_ITEMS.filter(r=>r.case===id),...PROFILE_STORE.filter(r=>['back','table','frame'].includes(r.type)&&rarities[id].includes(collectionRarity(r)))];
      const items=pool.map(r=>({...r,rarity:collectionRarity(r),owned:cosmeticOwned(r.type,r.value,level,p)}));
      const left=items.filter(r=>!r.owned).length;
      return {id,progress,target,count:Math.min(count,left),claimed,items,left,enabled:caseLocalEnabled()};
    });
  }
  function openEarnedCase(id) {
    if(!caseLocalEnabled() || !el('menu').classList.contains('on')) return null;
    const c=caseStatus().find(x=>x.id===id);
    if(!c||!c.count) return null;
    const available=c.items.filter(x=>!x.owned);
    // Equal chance per currently unowned item. Reward and claim saved together.
    const limit=2**32-(2**32%available.length), a=new Uint32Array(1);
    do { crypto.getRandomValues(a); } while(a[0]>=limit);
    const reward=available[a[0]%available.length], next=JSON.parse(JSON.stringify(playerProfile));
    next.caseProgress=normalizeCaseProgress(next.caseProgress);
    if(id==='classic'||id==='royal') next.caseProgress[id]=true; else next.caseProgress[id]++;
    next.purchasedSkins=Array.from(new Set([...(next.purchasedSkins||[]),reward.id]));
    try { localStorage.setItem(PROFILE_KEY,JSON.stringify(next)); } catch (_) { return null; }
    playerProfile=next; paintProfileMini();
    return {...reward,owned:true};
  }

  const MODE_STAT_KEYS = ['classic','duo','express','chaos','adventure','showdown','knockout'];
  function blankModeStats() {
    return Object.fromEntries(MODE_STAT_KEYS.map(k=>[k,{matches:0,wins:0,places:[0,0,0,0],totalProfit:0}]));
  }
  function addModeResult(stats, variant, rank, profit=0) {
    const m=stats[MODE_STAT_KEYS.includes(variant)?variant:'classic'];
    m.matches++; if(rank===1)m.wins++;
    const index=variant==='duo'?(rank===1?0:1):rank-1;
    m.places[index]++; m.totalProfit+=profit;
  }
  function normalizeModeStats(src, history=[]) {
    const out=blankModeStats();
    const valid=src && ['classic','duo','express'].every(k=>src[k] && Array.isArray(src[k].places));
    if(valid){
      for(const k of MODE_STAT_KEYS){
        const v=src[k],m=out[k];
        if(!v || !Array.isArray(v.places)) continue;
        m.places=m.places.map((_,i)=>Number.isSafeInteger(v.places[i])&&v.places[i]>=0?Math.min(v.places[i],100000000):0);
        if(k==='duo'){m.places[2]=0;m.places[3]=0;}
        m.matches=m.places.reduce((a,b)=>a+b,0);m.wins=m.places[0];
        m.totalProfit=Number.isSafeInteger(v.totalProfit)?Math.max(-100000000,Math.min(v.totalProfit,100000000)):0;
      }
    }else{
      // Only identifiable non-Ranked completed matches can be backfilled.
      for(const h of history) if(h.mode!=='ranked')
        addModeResult(out,h.variant,h.rank,h.mode==='stake'&&Number.isSafeInteger(h.payout-h.stake)?h.payout-h.stake:0);
    }
    return out;
  }
  function profileModeStats(p){
    if(window.KarmaAccounts?.active()){
      // The current account server supports classic only; do not merge guest results.
      const out=blankModeStats(),s=p.stats;
      out.classic={matches:s.matches||0,wins:s.wins||0,places:(s.places||[0,0,0,0]).slice(),totalProfit:s.totalProfit||0};
      return out;
    }
    return p.modeStats || normalizeModeStats(null,p.history||[]);
  }
  function normalizeSeries(raw){
    const out={};
    for(const k of ['showdown','knockout']){
      const x=raw?.[k]; if(!x||!Array.isArray(x.roster)||!Array.isArray(x.rounds))continue;
      const roster=x.roster.slice(), rounds=x.rounds.slice();
      // Seat zero is always the human. Survivors retain their original ordering.
      if(roster[0]!==0||roster.length<2||roster.length>4||roster.some((v,i)=>!Number.isInteger(v)||v<0||v>3||(i>0&&v<=roster[i-1])))continue;
      if(k==='showdown'&&(roster.length!==2||roster[1]!==1||rounds.length>5))continue;
      if(k==='knockout'&&rounds.length>3)continue;
      let wins=0,losses=0,status='active',valid=true;
      for(let i=0;i<rounds.length;i++){
        const rank=rounds[i], size=k==='showdown'?2:4-i;
        if(status!=='active'||!Number.isInteger(rank)||rank<1||rank>size){valid=false;break;}
        if(rank===1)wins++;else losses++;
        if(k==='showdown'){if(wins===3)status='won';else if(losses===3)status='lost';}
        else if(rank===size)status='lost';else if(i===2)status='won';
      }
      if(!valid)continue;
      if(status==='active'&&x.status==='lost')status='lost'; // deliberately abandoned series
      if(k==='knockout'){
        const expected=status==='active'?4-rounds.length:status==='won'?2:Math.max(2,4-rounds.length+(rounds.length&&rounds.at(-1)===5-rounds.length?1:0));
        if(roster.length!==expected)continue;
      }
      out[k]={roster,rounds,status};
    }return out;
  }
  function freshProfile() {
    return {
      name: 'Žaidėjas',
      avatar: '🃏',
      xp: 0,
      stats: {
        matches: 0,
        wins: 0,
        places: [0, 0, 0, 0],
        streak: 0,
        bestStreak: 0,
        burns: 0,
        special2: 0,
        special3: 0,
        special10: 0,
        forfeits: 0,
        peakBank: 0,
        totalProfit: 0,
      },
      history: [],
      modeStats: blankModeStats(),
      adventureDone: 0,
      series: {}, seriesTitles:{showdown:0,knockout:0},
      unlocked: [],
      purchasedSkins: [],
      caseProgress: normalizeCaseProgress(),
      cosmetics: { frame: 'classic', back: 'navy', table: 'classic', title: 'none' },
    };
  }
  function safeProfile() {
    const defaults = freshProfile();
    try {
      const src = JSON.parse(localStorage.getItem(PROFILE_KEY) || 'null');
      if (!src || typeof src !== 'object') return defaults;
      const s = src.stats || {},
        dst = defaults.stats;
      for (const k of Object.keys(dst))
        if (k !== 'places')
          dst[k] =
            Number.isSafeInteger(s[k]) && (k === 'totalProfit' || s[k] >= 0)
              ? Math.max(-100000000, Math.min(s[k], 100000000))
              : 0;
      dst.places = [0, 1, 2, 3].map((i) =>
        Number.isSafeInteger(s.places?.[i]) && s.places[i] >= 0 ? Math.min(s.places[i], 100000000) : 0,
      );
      const xp = Number.isSafeInteger(src.xp) && src.xp >= 0 ? Math.min(src.xp, 100000000) : 0;
      const level = levelInfo(xp).level;
      const allowed = PROFILE_AVATARS.some(
        (a) =>
          a.emoji === src.avatar &&
          a.level <= level &&
          (!a.pass || (Array.isArray(src.passAvatars) && src.passAvatars.includes(a.emoji))),
      );
      const restored = {
        name:
          typeof src.name === 'string' && src.name.trim().length >= 2
            ? src.name.trim().slice(0, 16)
            : 'Žaidėjas',
        avatar: allowed ? src.avatar : '🃏',
        xp,
        stats: dst,
        history: Array.isArray(src.history)
          ? src.history
              .slice(0, 20)
              .filter((h) => h && [1, 2, 3, 4].includes(h.rank) && [2, 3, 4].includes(h.players) && h.rank <= h.players)
              .map((h) => ({
                rank: h.rank,
                players: h.players,
                mode: ['stake', 'online', 'ranked'].includes(h.mode) ? h.mode : 'free',
                variant: ['duo','express','chaos','adventure','showdown','knockout'].includes(h.variant) ? h.variant : null,
                stake: Number.isSafeInteger(h.stake)&&h.stake>=0?h.stake:0,
                payout: Number.isSafeInteger(h.payout)&&h.payout>=0?h.payout:0,
                time: Number.isSafeInteger(h.time)&&h.time>=0?h.time:0,
                forfeited: h.forfeited === true,
              }))
          : [],
        unlocked: Array.isArray(src.unlocked)
          ? src.unlocked.filter((id) => PROFILE_ACHIEVEMENTS.some((a) => a.id === id))
          : [],
        purchasedSkins: Array.from(
          new Set([
            ...(Array.isArray(src.purchasedSkins)
              ? src.purchasedSkins.filter((id) => [...PROFILE_STORE, ...PASS_ITEMS, ...CASE_ITEMS].some((r) => r.id === id))
              : []),
            ...(level >= 10 ? ['back-ruby'] : []),
            ...(level >= 20 ? ['table-forest'] : []),
          ]),
        ),
        caseProgress: normalizeCaseProgress(src.caseProgress),
        tutorialDone: src.tutorialDone === true,
        codeClaims: Array.isArray(src.codeClaims)
          ? src.codeClaims.filter((x) => typeof x === 'string').slice(0, 1000)
          : [],
        pass: src.pass,
        passTitles: Array.isArray(src.passTitles)
          ? src.passTitles.filter((x) => Object.hasOwn(window.KarmaPassCatalog?.titles || {}, x))
          : [],
        passAvatars: Array.isArray(src.passAvatars) ? src.passAvatars.filter((x) => x === 'A09') : [],
        cosmetics: { frame: 'classic', back: 'navy', table: 'classic', title: 'none' },
      };
      restored.modeStats=normalizeModeStats(src.modeStats,restored.history);
      restored.adventureDone=Number.isSafeInteger(src.adventureDone)?Math.max(0,Math.min(10,src.adventureDone)):0;
      restored.series=normalizeSeries(src.series);
      restored.seriesTitles={showdown:Math.max(0,Math.min(1000000,Number.isSafeInteger(src.seriesTitles?.showdown)?src.seriesTitles.showdown:0)),knockout:Math.max(0,Math.min(1000000,Number.isSafeInteger(src.seriesTitles?.knockout)?src.seriesTitles.knockout:0))};
      return restored;
    } catch (e) {
      return defaults;
    }
  }
  function levelInfo(xp) {
    let level = 1,
      remaining = xp,
      need = 100;
    while (remaining >= need && level < 500) {
      remaining -= need;
      level++;
      need = 100 + (level - 1) * 40;
    }
    return { level, remaining, need, percent: Math.min(100, Math.floor((100 * remaining) / need)) };
  }
  function applyProfileCosmetics() {
    const app = document.querySelector('.app');
    if (!app) return;
    const lv = levelInfo(playerProfile.xp).level;
    const c = playerProfile.cosmetics || { frame: 'classic', back: 'navy', table: 'classic' };
    if (!frameAvailable(c.frame, lv)) c.frame = 'classic';
    if (!backAvailable(c.back, lv)) c.back = 'navy';
    if (!tableAvailable(c.table, lv)) c.table = 'classic';
    app.dataset.cardSkin = c.back;
    app.dataset.tableSkin = c.table;
    const mini = el('openProfile');
    if (mini) mini.dataset.frame = c.frame;
  }
  function saveProfile() {
    if (window.KarmaAccounts?.active()) {
      applyProfileCosmetics();
      paintProfileMini();
      return;
    }
    try {
      localStorage.setItem(PROFILE_KEY, JSON.stringify(playerProfile));
    } catch (e) {}
    applyProfileCosmetics();
    paintProfileMini();
  }
  let playerProfile = safeProfile(),
    profileTab = 'stats',
    collectionTab = 'back',
    statsMode = 'all';
  // Backfill newly added achievements from counters already saved in this device.
  for (const a of PROFILE_ACHIEVEMENTS)
    if (a.test(playerProfile.stats) && !playerProfile.unlocked.includes(a.id))
      playerProfile.unlocked.push(a.id);
  try {
    const raw = JSON.parse(localStorage.getItem(PROFILE_KEY) || 'null');
    const lv = levelInfo(playerProfile.xp).level;
    for (const type of ['frame', 'back', 'table', 'title']) {
      const candidate = raw?.cosmetics?.[type];
      if (cosmeticOwned(type, candidate, lv, playerProfile)) playerProfile.cosmetics[type] = candidate;
    }
  } catch (e) {}
  function paintProfileMini() {
    const info = levelInfo(playerProfile.xp);
    el('miniName').textContent = playerProfile.name;
    if (el('miniAvatar').dataset.avatar !== playerProfile.avatar) {
      el('miniAvatar').innerHTML = avatarMarkup(playerProfile.avatar);
      el('miniAvatar').dataset.avatar = playerProfile.avatar;
    }
    el('miniLevel').innerHTML = `${info.level} LYGIS<br>${info.remaining} / ${info.need} XP`;
    el('miniXpBar').style.width = info.percent + '%';
    applyProfileCosmetics();
  }
  function recordMatchProfile(rank) {
    if (window.KarmaAccounts?.active())
      return {
        gained: 0,
        newAchievements: [],
        newRewards: [],
        oldXp: playerProfile.xp,
        newXp: playerProfile.xp,
        levelUp: false,
      };
    if (!g || g.profileRecorded || !g.players?.length)
      return { gained: 0, newAchievements: [], newRewards: [], oldXp: playerProfile.xp, newXp: playerProfile.xp, levelUp: false };
    g.profileRecorded = true;
    window.KarmaPass?.earned(rank, false);
    const p = playerProfile,
      s = p.stats,
      oldXp = p.xp,
      oldLevel = levelInfo(p.xp).level;
    s.matches++;
    if(gameConfig.mode === 'free' && caseLocalEnabled()) caseRecordFree(p,rank);
    s.places[rank - 1] = (s.places[rank - 1] || 0) + 1;
    if (rank === 1) {
      s.wins++;
      s.streak++;
      s.bestStreak = Math.max(s.bestStreak, s.streak);
    } else s.streak = 0;
    const round = g.profileRound || { special2: 0, special3: 0, special10: 0, burns: 0 };
    for (const k of ['special2', 'special3', 'special10', 'burns']) s[k] += round[k] || 0;
    const streakBonus = rank === 1 && s.streak === 3 ? 40 : 0;
    const gained = 20 + ([50, 30, 15, 0][rank - 1] || 0) + streakBonus;
    p.xp += gained;
    const stake = gameConfig.mode === 'stake' ? gameConfig.stake : 0;
    const profit=stake?gamePayout(rank,g.players.length,stake)-stake:0;
    if(stake)s.totalProfit+=profit;
    p.modeStats ||= normalizeModeStats(null,p.history);
    addModeResult(p.modeStats,gameConfig.variant,rank,profit);
    s.peakBank = Math.max(s.peakBank, wallet.bank || 0);
    p.history.unshift({
      rank,
      players: g.players.length,
      mode: gameConfig.mode,
      variant: gameConfig.variant || null,
      stake,
      payout: stake ? gamePayout(rank, g.players.length, stake) : 0,
      time: Date.now(),
    });
    p.history = p.history.slice(0, 20);
    const newAchievements = [];
    for (const a of PROFILE_ACHIEVEMENTS)
      if (a.test(s) && !p.unlocked.includes(a.id)) {
        p.unlocked.push(a.id);
        newAchievements.push(a.title);
      }
    const newLevel = levelInfo(p.xp).level;
    const newRewards = PROFILE_REWARDS.filter((r) => r.level > oldLevel && r.level <= newLevel).map(
      (r) => r.title,
    );
    saveProfile();
    return {
      gained,
      newAchievements,
      newRewards,
      levelUp: newLevel > oldLevel,
      oldLevel,
      newLevel,
      oldXp,
      newXp: p.xp,
    };
  }
  function rewardPreview(r) {
    if (r.type === 'back') return `<div class="profilePreviewBack ${r.value}"></div>`;
    if (r.type === 'table') return `<div class="profilePreviewTable ${r.value}"></div>`;
    if (r.type === 'frame') return `<div class="collectionFrame ${r.value}">♠</div>`;
    return `<span class="profileRewardSymbol">${r.icon}</span>`;
  }

  function profileRankedDashboard() {
    const lang = window.KarmaI18n?.language || 'lt';
    const lex = {
      lt: {
        title: 'TAVO RANKED',
        unranked: 'Nereitinguotas',
        calibration: 'Kvalifikacinės partijos',
        next: 'Kitas rangas',
        highest: 'Aukščiausias rangas',
        rp: 'reitingo taškų',
        played: 'Partijos',
        wins: 'Pergalės',
        rate: 'Win Rate',
        action: '◆ Eiti į RANKED',
        note: 'Statistika tik iš RANKED partijų. Botai ir paprastos partijos neįskaitomi.',
        loading: 'Jungiama prie serverio · gaunami tikri RANKED duomenys…',
        offline: 'RANKED statistika nepasiekiama. Patikrink serverio ryšį ir Render versiją.',
        ready: 'Statistika patvirtinta online serverio',
        pre: 'Liko kvalifikacinių partijų',
      },
      en: {
        title: 'YOUR RANKED',
        unranked: 'Unranked',
        calibration: 'Placement matches',
        next: 'Next rank',
        highest: 'Highest rank',
        rp: 'rating points',
        played: 'Matches',
        wins: 'Wins',
        rate: 'Win Rate',
        action: '◆ Go to RANKED',
        note: 'RANKED matches only. Casual games and bots do not count.',
        loading: 'Connecting to server · loading verified RANKED stats…',
        offline: 'RANKED stats unavailable. Check server connection and Render version.',
        ready: 'Stats confirmed by online server',
        pre: 'Placements left',
      },
      ru: {
        title: 'ТВОЙ RANKED',
        unranked: 'Без ранга',
        calibration: 'Квалификационные матчи',
        next: 'Следующий ранг',
        highest: 'Высший ранг',
        rp: 'очков рейтинга',
        played: 'Матчи',
        wins: 'Победы',
        rate: 'Процент побед',
        action: '◆ Перейти в RANKED',
        note: 'Только матчи RANKED. Боты и обычные игры не учитываются.',
        loading: 'Подключение к серверу · загрузка статистики RANKED…',
        offline: 'Статистика RANKED недоступна. Проверь сервер и версию Render.',
        ready: 'Данные подтверждены онлайн-сервером',
        pre: 'Осталось матчей',
      },
    };
    const t = lex[lang] || lex.lt;
    const snap = window.KarmaRanked?.getSnapshot?.() || { status: 'idle', info: null };
    const valid = snap.status === 'ready' && snap.info;
    const data = valid ? snap.info : null;
    const played = valid ? Math.max(0, Number(data.played) || 0) : 0,
      wins = valid ? Math.min(played, Math.max(0, Number(data.wins) || 0)) : 0;
    const points = valid ? Math.max(0, Number(data.points) || 0) : 0,
      placed = valid && played >= 5;
    const tiers = [
      { min: 0, color: '#dc996b', glow: '#dc996b70', name: ['Bronza', 'Bronze', 'Бронза'] },
      { min: 200, color: '#d6e5ed', glow: '#cbe2f180', name: ['Sidabras', 'Silver', 'Серебро'] },
      { min: 400, color: '#edca78', glow: '#edca7890', name: ['Auksas', 'Gold', 'Золото'] },
      { min: 600, color: '#59dab4', glow: '#59dab490', name: ['Smaragdas', 'Emerald', 'Изумруд'] },
      { min: 800, color: '#ec7790', glow: '#ec779090', name: ['Rubinas', 'Ruby', 'Рубин'] },
      { min: 1000, color: '#69e0f6', glow: '#69e0f690', name: ['Deimantinis', 'Diamond', 'Алмазный'] },
      { min: 1200, color: '#d4a0ff', glow: '#d4a0ff90', name: ['Legenda', 'Legend', 'Легенда'] },
    ];
    const li = lang === 'en' ? 1 : lang === 'ru' ? 2 : 0;
    const tierIdx = tiers.reduce((i, t, j) => (points >= t.min ? j : i), 0),
      tier = tiers[tierIdx],
      next = tiers[tierIdx + 1];
    const rankName = placed ? tier.name[li] : t.unranked;
    const rankSub = !valid
      ? '—'
      : placed
        ? `${points.toLocaleString('lt-LT')} RP · ${t.rp}`
        : `${Math.min(played, 5)} / 5 · ${t.calibration}`;
    const progress = valid
      ? placed
        ? next
          ? Math.max(0, Math.min(100, (100 * (points - tier.min)) / (next.min - tier.min)))
          : 100
        : Math.min(100, played * 20)
      : 0;
    const upcoming = placed
      ? next
        ? `${t.next}: ${next.name[li]} (${next.min} RP)`
        : t.highest
      : `${t.pre}: ${valid ? Math.max(0, 5 - played) : '—'}`;
    const gem = placed
      ? `<span class="profileRankDashIcon" style="--rc:${tier.color};--rg:${tier.glow}" aria-label="${tier.name[li]}">◆</span>`
      : `<span class="profileRankDashIcon unknown" aria-hidden="true">${valid ? `${Math.min(played, 5)}/5` : '—'}</span>`;
    const number = (n) => (valid ? n.toLocaleString('lt-LT') : '—');
    const rate = valid && played > 0 ? `${((100 * wins) / played).toFixed(1).replace('.', ',')}%` : '—';
    return `<div class="profileRankDashboard" aria-live="polite">
  <div class="profileRankDashHeader">${gem}<div class="profileRankDashTitle"><small>${t.title}</small><strong>${valid ? rankName : '—'}</strong><span>${rankSub}</span></div></div>
  <div class="profileRankDashProgress"><span style="width:${progress}%"></span></div>
  <div class="profileRankDashMeta"><span>${placed ? `${tier.name[li]} · ${points} RP` : t.calibration}</span><span>${valid ? upcoming : '—'}</span></div>
  <div class="profileRankStatGrid"><div class="profileRankStat"><b>${number(played)}</b><small>${t.played}</small></div><div class="profileRankStat"><b>${number(wins)}</b><small>${t.wins}</small></div><div class="profileRankStat"><b>${rate}</b><small>${t.rate}</small></div></div>
  <p class="profileRankHelp">${t.note}</p>
  <button class="profileRankAction" type="button" data-profile-ranked-online>${t.action}</button>
  <div class="profileRankServerState ${!valid && snap.status !== 'loading' ? 'warning' : ''}" role="status">${valid ? t.ready : snap.status === 'loading' || snap.status === 'idle' ? t.loading : t.offline}</div>
 </div>`;
  }
  function modeStatsMarkup(p) {
    const lang=window.KarmaI18n?.language||'lt';
    const t=({lt:['Bendra','Klasikinis','Partijos','Pergalės','Pergalių %','Be pergalės','Žetonų pokytis','UŽIMTOS VIETOS','vieta','Komandos pergalės','Komandos pralaimėjimai','Ankstesnės partijos be režimo duomenų:','Šiame režime dar nėra užbaigtų partijų.','Papildomi režimai kol kas prieinami svečio režimu.','Ranked statistika pateikiama atskirai.'],en:['Overall','Classic','Matches','Wins','Win rate','Non-wins','Token change','FINISHING PLACES','place','Team wins','Team losses','Earlier matches without mode data:','No completed matches in this mode yet.','Additional modes are currently available in guest mode.','Ranked statistics are shown separately.'],ru:['Общая','Классика','Матчи','Победы','Процент побед','Без побед','Изменение жетонов','ЗАНЯТЫЕ МЕСТА','место','Победы команды','Поражения команды','Ранние матчи без данных о режиме:','В этом режиме пока нет завершённых матчей.','Дополнительные режимы пока доступны в гостевом режиме.','Статистика Ranked отображается отдельно.']})[lang]||[];
    const fmt=n=>Number(n||0).toLocaleString(lang==='en'?'en-US':lang==='ru'?'ru-RU':'lt-LT');
    const modes=profileModeStats(p), missing=Math.max(0,(p.stats.matches||0)-MODE_STAT_KEYS.reduce((n,k)=>n+modes[k].matches,0));
    const tabs=`<div class="modeStatTabs" role="group" data-no-i18n>${[['all',t[0]],['classic',t[1]],['duo','DUO'],['express','EXPRESS'],['chaos','CHAOS'],['adventure','ADVENTURE'],['showdown','SHOWDOWN'],['knockout','EVENTS']].map(([key,label])=>`<button type="button" class="profileTab ${statsMode===key?'current':''}" data-stats-mode="${key}" aria-pressed="${statsMode===key}">${label}</button>`).join('')}</div>`;
    const note=missing?`<p class="profileNote" data-no-i18n>${t[11]} ${fmt(missing)}.</p>`:'';
    if(statsMode==='all')return {tabs:tabs+note,body:null};
    const m=modes[statsMode], duo=statsMode==='duo', title=statsMode==='classic'?t[1]:'KARMA '+statsMode.toUpperCase();
    const tiles=[[fmt(m.matches),t[2]],[fmt(m.wins),t[3]],[m.matches?Math.round(m.wins*100/m.matches)+'%':'0%',t[4]],[fmt(m.matches-m.wins),duo?({lt:'Pralaimėjimai',en:'Losses',ru:'Поражения'}[lang]):t[5]]];
    return {tabs,body:`<section class="modeStatPanel" data-no-i18n><div class="profileSubhead modeStatHeading">${title}</div><div class="profileStatsGrid modeStatGrid">${tiles.map(([v,l])=>`<div class="profileStat"><b>${v}</b><small>${l}</small></div>`).join('')}<div class="profileStat modeStatProfit"><b>${m.totalProfit>0?'+':''}${fmt(m.totalProfit)} ◆</b><small>${t[6]}</small></div></div><div class="profileSubhead">${duo?({lt:'KOMANDOS REZULTATAI',en:'TEAM RESULTS',ru:'РЕЗУЛЬТАТЫ КОМАНДЫ'}[lang]):t[7]}</div><div class="profilePlaceRow modeStatPlaces ${duo?'duo':''}">${m.places.slice(0,duo?2:4).map((v,i)=>`<div class="profilePlaceChip"><b>${fmt(v)}</b><small>${duo?t[9+i]:`${i+1} ${t[8]}`}</small></div>`).join('')}</div>${!m.matches?`<p class="profileNote">${t[12]}</p>`:''}${window.KarmaAccounts?.active()&&statsMode!=='classic'?`<p class="profileNote">${t[13]}</p>`:''}<p class="profileNote">${t[14]}</p>${note}</section>`};
  }
  function profileTabContent(tab) {
    const p = playerProfile,
      s = p.stats,
      fmt = (n) => Number(n || 0).toLocaleString('lt-LT'),
      level = levelInfo(p.xp).level;
    if (tab === 'rewards' || tab === 'levelRewards') {
      const makeRow = (r) => {
        const available = cosmeticOwned(r.type, r.value, level, p),
          selected = p.cosmetics?.[r.type] === r.value;
        const btn = available
          ? `<button type="button" class="profileRewardBtn" data-equip-type="${r.type}" data-equip-value="${r.value}" ${selected ? 'disabled' : ''}>${selected ? 'Naudoji' : 'Pasirinkti'}</button>`
          : `<span class="profileRewardTag">🔒 ${r.level} LVL</span>`;
        return `<div class="profileReward ${available ? '' : 'locked'}"><div class="profileRewardIcon">${rewardPreview(r)}</div><div class="profileRewardContent"><b>${esc(r.title)}</b><small>${esc(r.desc)} · ${r.level ? `${r.level} lygis` : 'Pradinis'}</small></div>${btn}</div>`;
      };
      return (
        `<div class="profileSubhead">LYGIO APDOVANOJIMAI</div><div class="profileSectionIntro">Čia atrakinami <b>profilio rėmeliai ir išskirtiniai skinai už pasiektą LEVEL</b>. Kitus skinus gali įsigyti „Parduotuvėje“.</div>` +
        `<div class="profileSubhead">PROFILIO RĖMELIAI</div><div class="profileRewards">${[
          PROFILE_DEFAULT_COSMETICS[0],
          ...PROFILE_REWARDS.filter((r) => r.type === 'frame'),
        ]
          .sort((a, b) => (a.level || 0) - (b.level || 0))
          .map(makeRow)
          .join('')}</div>` +
        `<div class="profileSubhead">IŠSKIRTINIAI KORTŲ IR STALO SKINAI</div><div class="profileRewards">${PROFILE_REWARDS.filter(
          (r) => r.type !== 'frame',
        )
          .sort((a, b) => a.level - b.level)
          .map(makeRow)
          .join('')}</div>`
      );
    }
    if (tab === 'shop' || tab === 'inventory') {
      const inventory = tab === 'inventory';
      const day = collectionDay(),
        offers = collectionOfferIds(day),
        all = PROFILE_ALL_COSMETICS;
      const makeSkinRow = (r, discount = false) => {
        const available = cosmeticOwned(r.type, r.value, level, p),
          selected = p.cosmetics?.[r.type] === r.value,
          price = collectionPrice(r, discount ? day : null),
          unit = r.currency === 'bank' ? '◆' : '◈',
          canBuy =
            !available &&
            Number.isSafeInteger(price) &&
            wallet[r.currency === 'bank' ? 'bank' : 'credits'] >= price;
        const btn = available
          ? `<button type="button" class="profileRewardBtn" data-equip-type="${r.type}" data-equip-value="${r.value}" ${selected ? 'disabled' : ''}>${selected ? 'Naudoji' : 'Pasirinkti'}</button>`
          : r.level
            ? `<span class="profileRewardTag">🔒 ${r.level} LVL</span>`
            : `<button type="button" class="profileRewardBtn" data-buy-skin="${r.id}" ${discount ? `data-offer-day="${day}"` : ''} ${canBuy ? '' : 'disabled'}>${unit} ${fmt(price)}</button>`;
        const art =
          ['back','table','frame'].includes(r.type)
            ? `<button type="button" class="collectionArt skinPreviewTrigger" data-skin-preview="${esc(r.value)}" data-preview-type="${r.type}" aria-label="Skino peržiūra" title="Skino peržiūra">${rewardPreview(r)}<span class="skinPreviewZoom" aria-hidden="true"><svg viewBox="0 0 24 24"><circle cx="10" cy="10" r="6"/><path d="m15 15 5 5M7 10h6M10 7v6"/></svg></span></button>`
            : `<div class="collectionArt">${rewardPreview(r)}</div>`;
        return `<div class="collectionCard" data-rarity="${collectionRarity(r)}">${art}<div class="collectionInfo"><div class="collectionMeta"><span class="collectionRarity">${collectionRarity(r)}</span>${r.new ? '<span class="collectionNew">NEW</span>' : ''}</div><b>${esc(r.title)}</b><small>${esc(r.desc)}</small>${available ? '<span class="collectionOwned">Turima</span>' : ''}${discount && !available ? `<span class="collectionDiscount"><s>${fmt(r.price)} ${unit}</s> · −30%</span>` : ''}${btn}</div></div>`;
      };
      const titleRows = COLLECTION_TITLES.filter((t) => !inventory || collectionTitleOwned(t.id, p)).map((t) => {
        const got = collectionTitleOwned(t.id, p),
          selected = (p.cosmetics?.title || 'none') === t.id;
        return `<div class="profileReward"><div class="profileRewardContent"><b>${esc(t.title)}</b><small>${esc(t.desc)}</small></div>${got ? `<button class="profileRewardBtn" data-equip-type="title" data-equip-value="${t.id}" ${selected ? 'disabled' : ''}>${selected ? 'Naudoji' : 'Pasirinkti'}</button>` : '<span class="profileRewardTag">🔒</span>'}</div>`;
      }).join('');
      const grid = (rs) =>
        `<div class="collectionGrid">${collectionSorted(rs).map((r) => makeSkinRow(r, offers.includes(r.id))).join('')}</div>`;
      const groupedGrid = (rs, filter = 'all') => {
        const groups = COLLECTION_RARITIES.map((rarity, i) => {
          const matching = rs.filter(r => collectionRarity(r) === rarity);
          if (!matching.length || (filter !== 'all' && filter !== rarity)) return '';
          return `<section class="collectionRarityGroup" style="--tier:${COLLECTION_COLORS[i]}"><h3 class="collectionRarityHead"><span>${rarity}</span><small>${matching.length}</small></h3>${grid(matching)}</section>`;
        }).join('');
        return groups || '<p class="profileNote">Šio retumo daiktų nėra.</p>';
      };
      const filterPanel = (rs) => `<label class="collectionRarityToolbar"><span>Retumas</span><select id="collectionRarityFilter" aria-label="Retumas">${[['all','Visi retumai'],...COLLECTION_RARITIES.map(r=>[r,r])].map(([value,label])=>`<option value="${value}" ${rarityFilter===value?'selected':''}>${label}</option>`).join('')}</select></label>${groupedGrid(rs,rarityFilter)}`;
      const tabs = [
        ['back', 'Kortos'],
        ['table', 'Stalai'],
        ['frame', 'Rėmeliai'],
        ['packs', 'Papildymas'],
        ['gifts', 'Premijos'],
        ['cases', 'Skrynios'],
      ];
      const topupButtons = (type) =>
        SHOP_TEST_PACKS.filter((r) => r.type === type)
          .map(
            (r) =>
              `<button type="button" class="shopTopupButton" data-topup-pack="${r.id}" aria-label="Papildyti ${r.amount} ${type === 'bank' ? 'žetonų' : 'kreditų'} papildymą"><b>${r.amount.toLocaleString('lt-LT')} ${r.type === 'bank' ? '◆' : '◈'}</b><small>${r.price}</small></button>`,
          )
          .join('');
      const walletPanel =
        `<div class="collectionProfileBack"><button type="button" data-profile-tab="stats">‹ Profilis</button></div><div class="shopWalletGrid"><div class="shopWalletCell"><small>◆ TAVO ŽETONAI</small><b>${fmt(wallet.bank)}</b></div><div class="shopWalletCell"><small>◈ TAVO KREDITAI</small><b>${fmt(wallet.credits)}</b></div></div>`;
      const packPanel =
        `<div class="profileSubhead">VALIUTOS IR KREDITŲ PAPILDYMAS </div>` +
        `<p class="shopTopupIntro">Rodomos siūlomos paketų kainos. Pirkti dar negalima: mokėjimai neįjungti.</p>` +
        `<div class="shopTopupGroup" data-shop-focus="bank"><div class="profileSubhead">◆ VIRTUALŪS ŽETONAI</div><div class="shopTopupSection">${topupButtons('bank')}</div></div>` +
        `<div class="shopTopupGroup" data-shop-focus="credits"><div class="profileSubhead">◈ PERŽIŪROS KREDITAI</div><div class="shopTopupSection">${topupButtons('credits')}</div></div>` +
        `<div class="shopTopupFooter">Tai virtualus žaidimo balansas, ne pinigai. Išgryninimas nenumatytas. Galutines kainas rodys programėlių parduotuvė.</div>`;

      const nav = `<div class="collectionTabs" data-shop-anchor="skins">${tabs.map(([id, n]) => `<button class="profileTab ${collectionTab === id ? 'current' : ''}" data-collection-tab="${id}">${n}</button>`).join('')}</div>`;
      let content = '';
      if (inventory) {
        const owned = all.filter((r) => cosmeticOwned(r.type, r.value, level, p));
        content =
          `<div class="profileSubhead">TURIMI DAIKTAI · ${owned.length}/${all.length}</div>` +
          groupedGrid(owned) +
          `<div class="profileSubhead">TITULAI</div>` +
          titleRows +
          `<div class="profileSubhead">AVATARAI · ${PROFILE_AVATARS.filter((a) => a.level <= level && (!a.pass || (p.passAvatars || []).includes(a.emoji))).length}/${PROFILE_AVATARS.length}</div><div class="profileAvatarGrid collectionAvatars">${PROFILE_AVATARS.filter(
            (a) => a.level <= level && (!a.pass || (p.passAvatars || []).includes(a.emoji)),
          )
            .map(
              (a) =>
                `<button class="profileAvatarChoice ${a.emoji === p.avatar ? 'selected' : ''}" data-avatar="${a.emoji}" aria-label="${esc(a.name)}">${avatarMarkup(a.emoji)}</button>`,
            )
            .join('')}</div>`;
      } else if (collectionTab === 'packs') content = packPanel;
      else if (collectionTab === 'gifts') content = window.KarmaWorkshop?.giftMarkup() || '';
      else if (collectionTab === 'cases') content = window.KarmaCases?.shopMarkup() || '';
      else {
        const items = all.filter(r => r.type === collectionTab && !CASE_ITEMS.includes(r) &&
          (!PASS_ITEMS.includes(r) || cosmeticOwned(r.type, r.value, level, p)));
        const daily = items.filter(r => offers.includes(r.id));
        const offerPanel = `<section class="categoryOffers"><div class="categoryOfferHeader"><div><b>Dienos pasiūlymai</b><small>${daily.length ? '−30% · Nauji pasiūlymai 00:00 UTC' : 'Šiandien šioje kategorijoje pasiūlymų nėra.'}</small></div><strong class="collectionTimer" data-no-i18n data-collection-timer="${day}">${collectionTimeLeft()}</strong></div>${daily.length ? `<div class="collectionGrid">${daily.map(r=>makeSkinRow(r,true)).join('')}</div>` : ''}</section>`;
        content = offerPanel + filterPanel(items.filter(r => !offers.includes(r.id)));
      }
      return inventory ? `<div class="profileSectionIntro">Tavo inventorius – turimi skinai, avatarai ir titulai.</div>${content}` : nav + (['gifts','cases'].includes(collectionTab) ? '' : walletPanel) + `<div data-shop-content>${content}</div>`;
    }
    if (tab === 'achievements')
      return (
        `<div class="profileSectionIntro">Pasiekimų kolekcija: ${p.unlocked.length} / ${PROFILE_ACHIEVEMENTS.length} atrakinta. Visi pasiekimai išsaugomi.</div>` +
        PROFILE_ACHIEVEMENTS.map((a) => {
          const got = p.unlocked.includes(a.id);
          return `<div class="profileAchievement ${got ? '' : 'locked'}"><span class="profileAchievementIcon">${got ? a.icon : '🔒'}</span><span class="profileAchievementText"><b>${a.title}</b><small>${a.desc}</small></span><b>${got ? '✓' : ''}</b></div>`;
        }).join('')
      );
    if (tab === 'history')
      return (
        `<div class="profileSectionIntro">Paskutinės 20 užbaigtų partijų.</div>` +
        (p.history.length
          ? p.history
              .map(
                (h) =>
                  `<div class="profileHistory"><div><b>${h.forfeited?cxText('Partija nutraukta','Match abandoned','Матч прерван'):h.variant==='duo'?(h.rank===1?'Komandos pergalė':'Komandos pralaimėjimas'):`${h.rank} vieta iš ${h.players}`}</b><small>${h.variant?'KARMA '+h.variant.toUpperCase()+' · ':''}${h.mode === 'stake' ? `Dėl žetonų · įnašas ${fmt(h.stake)} ◆` : h.mode === 'ranked' ? 'RANKED' : h.mode === 'online' ? 'Online partija' : 'Paprasta partija'} · ${new Date(h.time || Date.now()).toLocaleDateString('lt-LT')}</small></div><b>${h.mode === 'stake' ? `${h.payout - h.stake > 0 ? '+' : ''}${fmt(h.payout - h.stake)} ◆` : 'Baigta'}</b></div>`,
              )
              .join('')
          : '<p class="profileText">Kol kas nėra užbaigtų partijų. Sužaisk pirmąją ir ji atsiras čia.</p>')
      );
    if (tab === 'ranked') return profileRankedDashboard();
    const modeView=modeStatsMarkup(p);
    return `<div class="profileSubhead profileMainStatsTitle">ŽAIDIMO STATISTIKA</div>${modeView.tabs}${modeView.body!==null?modeView.body:`
 <div class="profileStatsGrid">
 <div class="profileStat"><b>${fmt(s.matches)}</b><small>Partijos</small></div>
 <div class="profileStat"><b>${fmt(s.wins)}</b><small>Pergalės</small></div>
 <div class="profileStat"><b>${s.matches ? Math.round((100 * s.wins) / s.matches) : 0}%</b><small>Pergalių %</small></div>
 <div class="profileStat"><b>${fmt(s.bestStreak)}</b><small>Geriausia serija</small></div>
 <div class="profileStat"><b>${fmt(s.burns)}</b><small>Užvertė krūvų</small></div>
 <div class="profileStat"><b>${fmt(p.xp)}</b><small>Iš viso XP</small></div>
 <div class="profileStatsMoneyRow">
 <div class="profileStat profileStatMoney"><b>${fmt(s.peakBank)} ◆</b><small>Aukščiausias bankas*</small></div>
 <div class="profileStat profileStatMoney"><b>${s.totalProfit > 0 ? '+' : ''}${fmt(s.totalProfit)} ◆</b><small>Žetonų pokytis</small></div>
 </div></div>
 <div class="profileNote" style="margin-top:2px">* Didžiausias užfiksuotas balansas nuo šio atnaujinimo.</div>
 <div class="profileSubhead profilePlacesBottomTitle">UŽIMTOS VIETOS</div>
 <div class="profilePlaceRow">${[1, 2, 3, 4].map((i) => `<div class="profilePlaceChip"><b>${fmt(s.places[i - 1])}</b><small>${i} vieta</small></div>`).join('')}</div>
 <div class="profileNote" style="margin-top:12px">Redaguok slapyvardį paspaudęs pieštuką prie vardo, o avatarą – palietęs jo paveikslėlį.</div>`}`;
  }
  function availableProfileFrames() {
    const seen = new Set(),
      items = [];
    const add = (item) => {
      if (!item || item.type !== 'frame' || !item.value || seen.has(item.value)) return;
      seen.add(item.value);
      items.push(item);
    };
    PROFILE_DEFAULT_COSMETICS.filter((x) => x.type === 'frame').forEach(add);
    PROFILE_REWARDS.filter((x) => x.type === 'frame').forEach(add);
    PROFILE_STORE.filter((x) => x.type === 'frame').forEach(add);
    PASS_ITEMS.filter((x) => x.type === 'frame').forEach(add);
    return items;
  }
  function profileFramePickerMarkup(p, level) {
    const rows = availableProfileFrames()
      .map((f) => {
        const owned = cosmeticOwned('frame', f.value, level, p),
          selected = (p.cosmetics?.frame || 'classic') === f.value;
        const hint =
          f.kind === 'level'
            ? `LVL ${f.level}`
            : String(f.id || '').startsWith('pass-') || String(f.desc || '').includes('PASS')
              ? 'PASS'
              : f.currency === 'bank'
                ? `◆ ${f.price}`
                : f.price !== undefined
                  ? `◈ ${f.price}`
                  : '';
        return `<button type="button" class="profileFrameChoice ${selected ? 'selected' : ''}" data-profile-frame="${esc(f.value)}" ${owned ? '' : 'disabled'} aria-label="${esc(f.title || f.value)}" title="${esc(f.title || f.value)}${hint ? ` · ${hint}` : ''}"><span class="collectionFrame ${esc(f.value)}"></span>${hint ? `<span class="profileFrameMeta">${esc(hint)}</span>` : ''}${owned ? '' : '<span class="karmaAvatarLock">🔒</span>'}</button>`;
      })
      .join('');
    return `<div class="profilePickerSection"><div class="profileAvatarPickerHead"><b>PASIRINK RĖMELĮ</b></div><div class="profileFrameGrid">${rows}</div></div>`;
  }
  function openProfile(tab = 'stats') {
    profileTab = ['stats', 'rewards', 'levelRewards', 'shop', 'inventory', 'achievements', 'history', 'ranked'].includes(tab)
      ? tab
      : 'stats';
    const p = playerProfile,
      lv = levelInfo(p.xp),
      title = profileLevelTitle(lv.level),
      cosmetics = p.cosmetics || { frame: 'classic', back: 'navy', table: 'classic' };
    const body = `<div class="profileHero"><button type="button" id="editProfileAvatar" class="profileHeroAvatar profileHeroAvatarButton" data-frame="${cosmetics.frame}" aria-label="Pakeisti avatarą" title="Pakeisti avatarą">${avatarMarkup(p.avatar)}<span class="profileHeroAvatarEdit" aria-hidden="true">✎</span></button><div class="profileHeroInfo"><div class="profileHeroEyebrow">KARMA ŽAIDĖJAS</div><div class="profileHeroNameDisplay" id="profileNameDisplay"><button type="button" id="editProfileName" class="profileHeroNameButton" aria-label="Redaguoti slapyvardį ${esc(p.name)}" title="Pakeisti slapyvardį"><span class="profileDisplayName">${esc(p.name)}</span><span class="profileEditGlyph" aria-hidden="true">✎</span></button></div><div class="profileHeroNameEditor" id="profileNameEditor" hidden><input id="profileNameInput" class="profileEditInput" maxlength="16" autocomplete="off" aria-label="Naujas slapyvardis" value="${esc(p.name)}"><button type="button" class="profileEditBtn" id="saveProfileName" aria-label="Išsaugoti slapyvardį">✓</button><button type="button" class="profileEditBtn profileEditCancel" id="cancelProfileName" aria-label="Atšaukti redagavimą">×</button></div><small>${lv.level} LYGIS · ${title}</small><div class="profileHeroRank" id="collectionHeroTitle">${collectionTitle(p) ? esc(collectionTitle(p)) : '♠ ' + (lv.level >= 50 ? 'LEGENDA' : lv.level >= 30 ? 'MEISTRAS' : lv.level >= 20 ? 'VETERANAS' : lv.level >= 5 ? 'PATYRĘS' : 'NAUJOKAS')}</div></div></div>
 <div class="profileAvatarPicker" id="profileAvatarPicker" hidden><div class="profileAvatarPickerHead"><b>PASIRINK KARMA AVATARĄ</b><button type="button" id="closeProfileAvatars">Uždaryti</button></div><div class="profileAvatarGrid">${PROFILE_AVATARS.map((a) => `<button type="button" class="profileAvatarChoice ${a.emoji === p.avatar ? 'selected' : ''}" data-avatar="${a.emoji}" ${lv.level < a.level || (a.pass && !(p.passAvatars || []).includes(a.emoji)) ? 'disabled' : ''} aria-label="${esc(a.name)}, nuo ${a.level} lygio" title="${esc(a.name)} · ${a.level} LVL">${avatarMarkup(a.emoji)}${lv.level < a.level || (a.pass && !(p.passAvatars || []).includes(a.emoji)) ? '<span class="karmaAvatarLock">🔒</span>' : ''}</button>`).join('')}</div>${profileFramePickerMarkup(p, lv.level)}</div>
 <div class="kaAccountProfile"><span>${window.KarmaAccounts?.active() ? `KARMA ID: #${esc(window.KarmaAccounts.get().id.toUpperCase())}` : 'Svečio profilis'}</span><button type="button" id="kaProfileOpen">${window.KarmaAccounts?.active() ? 'Paskyra ›' : 'Prisijungti'}</button></div>
 <div class="profileXpMeta"><span>Iki ${lv.level + 1} lygio</span><b>${lv.remaining} / ${lv.need} XP</b></div><div class="profileXpTrack"><span style="width:${lv.percent}%"></span></div>
 <div class="profileTabs">${[
   ['stats', 'Profilis'],
   ['history', 'Istorija'],
   ['ranked', 'Ranked'],
   ['achievements', 'Pasiekimai'],
   ['rewards', 'Apdovanojimai'],
   ['inventory', 'Inventorius'],
 ]
   .map(
     ([id, name]) =>
       `<button type="button" class="profileTab ${(profileTab === id || (id === 'rewards' && profileTab === 'levelRewards')) ? 'current' : ''}" data-profile-tab="${id}">${name}</button>`,
   )
   .join('')}</div>
 <div id="profileTabContent">${profileTabContent(profileTab)}</div>`;
    showModal(profileTab === 'shop' ? 'Parduotuvė' : 'Žaidėjo profilis', body, 'profile');
    el('modal').classList.toggle('collectionShopModal', profileTab === 'shop');
    mountShopTabs();
    if (profileTab === 'ranked') window.KarmaRanked?.refreshProfile?.();
  }
  // Shop navigation is a sibling of the scroll viewport, never inside it.
  function mountShopTabs() {
    const body = el('modalBody'),
      dialog = body.parentElement;
    dialog.querySelector(':scope > .collectionTabs')?.remove();
    if (profileTab === 'shop' && el('modal').classList.contains('collectionShopModal')) {
      const nav = body.querySelector('.collectionTabs');
      if (nav) dialog.insertBefore(nav, body);
    }
  }
  // Switching tabs updates content only. The avatar gallery stays mounted and images never flash.
  function switchProfileTab(tab) {
    const body = el('modalBody'),
      target = el('profileTabContent');
    if (!target || !el('modal').classList.contains('profileModal')) {
      openProfile(tab);
      return;
    }
    if (!['stats', 'rewards', 'levelRewards', 'shop', 'inventory', 'achievements', 'history', 'ranked'].includes(tab)) return;
    const previousTab = profileTab;
    profileTab = tab;
    el('modal').classList.toggle('collectionShopModal', tab === 'shop');
    el('modalTitle').textContent = tab === 'shop' ? 'Parduotuvė' : 'Žaidėjo profilis';
    const scroll = body.scrollTop;
    body
      .querySelectorAll('[data-profile-tab]')
      .forEach((b) => b.classList.toggle('current', b.dataset.profileTab === tab || (b.dataset.profileTab === 'rewards' && tab === 'levelRewards')));
    target.innerHTML = profileTabContent(tab);
    mountShopTabs();
    const compact = tab === 'ranked';
    el('modal').classList.toggle('rankedProfileCompact', compact);
    el('modal').classList.toggle('scrollAckMode', !compact);
    body.querySelector('.karmaScrollAck')?.remove();
    if (!compact) {
      target.insertAdjacentHTML(
        'beforeend',
        '<div class="karmaScrollAck"><button class="action" id="closeM" type="button">Supratau</button></div>',
      );
    }
    body.scrollTop = previousTab !== tab ? 0 : scroll;
    if (compact) window.KarmaRanked?.refreshProfile?.();
  }
  function openShopSkins() {
    collectionTab = 'back';
    rarityFilter = 'all';
    openProfile('shop');
  }
  function openWalletChoice(type) {
    const bank = type === 'bank';
    const title = bank ? 'Žetonų papildymas' : 'Kreditų papildymas';
    const symbol = bank ? '◆' : '◈';
    const balance = Number(wallet[type] || 0).toLocaleString('lt-LT');
    showModal(title, `<div class="walletChoiceBalance"><small>Tavo likutis</small><strong>${symbol} ${balance}</strong></div><p class="karmaChoiceHelp">Pasirink, kaip nori papildyti balansą.</p><div class="walletChoiceOptions"><button type="button" class="krLaunch" data-wallet-purchase="${type}"><span><strong>Įsigyti papildymą</strong><small>Peržiūrėti mokamus paketus</small></span><span>›</span></button><button type="button" class="krLaunch" data-kr-open="ads" data-kr-parent="wallet"><span><strong>▶ Gauti nemokamai</strong><small>Atlygiai už reklamas</small></span><span>›</span></button></div>`);
  }
  function openShopFocused(type) {
    collectionTab = 'packs';
    openProfile('shop');
    const shop = el('modal');
    const panel = shop.querySelector('[data-shop-focus="' + type + '"]');
    if (!panel) return;
    // Place the chosen top-up first, without hiding the profile or shop header.
    if (type === 'credits') {
      const bank = shop.querySelector('[data-shop-focus="bank"]');
      if (bank) bank.parentNode.insertBefore(panel, bank);
    }
    panel.classList.add('selectedTopup');
    const content = el('modalBody');
    if (content) content.scrollTop = 0;
  }
  function reopenProfileKeepingScroll(tab) {
    const body = el('modalBody'),
      oldPosition = body?.scrollTop || 0;
    if (
      el('modal').classList.contains('visible') &&
      el('modal').classList.contains('profileModal') &&
      el('profileAvatarPicker')
    ) {
      switchProfileTab(tab);
      const hero = el('editProfileAvatar');
      if (hero) hero.dataset.frame = playerProfile.cosmetics?.frame || 'classic';
      const titleEl = el('collectionHeroTitle');
      if (titleEl) {
        const lv = levelInfo(playerProfile.xp).level;
        titleEl.textContent =
          collectionTitle(playerProfile) ||
          '♠ ' +
            (lv >= 50
              ? 'LEGENDA'
              : lv >= 30
                ? 'MEISTRAS'
                : lv >= 20
                  ? 'VETERANAS'
                  : lv >= 5
                    ? 'PATYRĘS'
                    : 'NAUJOKAS');
      }
      body.scrollTop = oldPosition;
      return;
    }
    openProfile(tab);
    if (el('modalBody')) el('modalBody').scrollTop = oldPosition;
  }
  function reopenProfileAtScroll(tab) {
    const body = el('modalBody');
    const oldScroll = body ? body.scrollTop : 0;
    openProfile(tab);
    const fresh = el('modalBody');
    if (fresh) {
      fresh.scrollTop = oldScroll;
      requestAnimationFrame(() => {
        if (el('modalBody') === fresh) fresh.scrollTop = oldScroll;
      });
    }
  }
  function equipCosmetic(type, value) {
    const returnTab = profileTab;
    if (window.KarmaAccounts?.active()) {
      window.KarmaAccounts.change('equip', { type, value }, () => {
        reopenProfileKeepingScroll(returnTab);
        toast('Išvaizda pakeista');
      });
      return;
    }
    if (!['frame', 'back', 'table', 'title'].includes(type)) return;
    const level = levelInfo(playerProfile.xp).level;
    if (!cosmeticOwned(type, value, level, playerProfile)) return;
    playerProfile.cosmetics[type] = value;
    saveProfile();
    reopenProfileKeepingScroll(returnTab);
    toast('Išvaizda pakeista');
  }
  function openTopupPreview(id) {
    const pack = SHOP_TEST_PACKS.find((p) => p.id === id);
    if (!pack) return;
    pendingTopupId = id;
    const unit = pack.type === 'bank' ? 'žetonų' : 'kreditų',
      symbol = pack.type === 'bank' ? '◆' : '◈';
    const body = `<div class="topupConfirm"><div class="topupConfirmAmount"><strong>+${pack.amount.toLocaleString('lt-LT')} ${symbol}</strong><span>${unit} · ${pack.price}</span></div><p>Mokėjimai dar neįjungti. Tai siūloma kaina, ne tikras pasiūlymas.</p><p>Pirkimas bus galimas tik patvirtinus saugią mokėjimų integraciją. Šiuo metu balansas nesikeičia.</p></div>`;
    showModal('Paketo peržiūra', body, 'topup');
  }
  function confirmTopup() {
    // Fail closed until an authenticated, verified server ledger and native billing are implemented.
    pendingTopupId = null;
    toast('Mokėjimai dar neįjungti');
    openProfile('shop');
  }
  function buyCosmetic(id, offerDay = null) {
    if (window.KarmaAccounts?.active()) {
      window.KarmaAccounts.change('buy', { id, ...(offerDay !== null ? { offerDay } : {}) }, () => {
        reopenProfileKeepingScroll('shop');
        toast('Skinas įsigytas ir pritaikytas');
      });
      return;
    }
    const item = PROFILE_STORE.find((r) => r.id === id);
    if (!item) return;
    const level = levelInfo(playerProfile.xp).level;
    if (cosmeticOwned(item.type, item.value, level, playerProfile)) {
      toast('Šį skiną jau turi');
      return;
    }
    if (
      offerDay !== null &&
      (offerDay !== collectionDay() || !collectionOfferIds(offerDay).includes(id) || item.currency !== 'bank')
    ) {
      toast('Pasiūlymas pasikeitė');
      reopenProfileKeepingScroll('shop');
      return;
    }
    const currency = item.currency === 'bank' ? 'bank' : 'credits',
      price = collectionPrice(item, offerDay);
    if (wallet[currency] < price) {
      toast(currency === 'bank' ? 'Nepakanka žetonų' : 'Nepakanka kreditų');
      return;
    }
    wallet[currency] -= price;
    powerCoins = wallet.credits;
    saveWallet();
    playerProfile.purchasedSkins = Array.from(new Set([...(playerProfile.purchasedSkins || []), item.id]));
    playerProfile.cosmetics[item.type] = item.value;
    saveProfile();
    reopenProfileKeepingScroll('shop');
    toast('Skinas įsigytas ir pritaikytas');
  }
  function toggleProfileNameEdit(force) {
    const edit = el('profileNameEditor'),
      display = el('profileNameDisplay');
    if (!edit || !display) return;
    const opened = force === undefined ? edit.hidden : !!force;
    edit.hidden = !opened;
    display.hidden = opened;
    if (opened) {
      const inp = el('profileNameInput');
      if (inp) {
        inp.focus();
        inp.select();
      }
    }
  }
  function toggleProfileAvatarPicker(force) {
    const picker = el('profileAvatarPicker');
    if (!picker) return;
    const opened = force === undefined ? picker.hidden : !!force;
    picker.hidden = !opened;
    if (opened) {
      const grid = picker.querySelector('.profileFrameGrid');
      if (grid) {
        const next = document.createElement('template');
        next.innerHTML = profileFramePickerMarkup(playerProfile, levelInfo(playerProfile.xp).level);
        grid.replaceWith(next.content.querySelector('.profileFrameGrid'));
      }
      picker.scrollIntoView({ block: 'nearest', behavior: 'instant' });
    }
  }
  function saveProfileName() {
    const inp = el('profileNameInput');
    if (!inp) return;
    const n = inp.value.trim().replace(/\s+/g, ' ');
    if (n.length < 2 || n.length > 16 || !/^[\p{L}\p{N} _.-]+$/u.test(n)) {
      toast('Slapyvardis: 2–16 raidžių arba skaičių');
      return;
    }
    if (window.KarmaAccounts?.active()) {
      window.KarmaAccounts.change('name', { value: n }, () => {
        openProfile(profileTab);
        toast('Slapyvardis išsaugotas');
      });
      return;
    }
    playerProfile.name = n;
    saveProfile();
    openProfile(profileTab);
    toast('Slapyvardis išsaugotas');
  }
  function setProfileAvatar(emoji) {
    const a = PROFILE_AVATARS.find((a) => a.emoji === emoji);
    if (
      !a ||
      levelInfo(playerProfile.xp).level < a.level ||
      (a.pass && !(playerProfile.passAvatars || []).includes(emoji))
    )
      return;
    if (window.KarmaAccounts?.active()) {
      window.KarmaAccounts.change('avatar', { value: emoji }, () => {
        const hero = el('editProfileAvatar');
        if (hero) hero.innerHTML = avatarMarkup(emoji) + '<span class="profileHeroAvatarEdit">✎</span>';
        el('modalBody')
          ?.querySelectorAll('[data-avatar]')
          .forEach((b) => b.classList.toggle('selected', b.dataset.avatar === emoji));
        toast('Avataras pakeistas');
      });
      return;
    }
    playerProfile.avatar = emoji;
    saveProfile();
    const hero = el('editProfileAvatar');
    if (hero) {
      hero.innerHTML =
        avatarMarkup(emoji) + '<span class="profileHeroAvatarEdit" aria-hidden="true">✎</span>';
    }
    el('modalBody')
      ?.querySelectorAll('[data-avatar]')
      .forEach((b) => b.classList.toggle('selected', b.dataset.avatar === emoji));
    toast('Avataras pakeistas');
  }

  function setProfileFrame(frame) {
    const level = levelInfo(playerProfile.xp).level;
    if (!cosmeticOwned('frame', frame, level, playerProfile)) return;
    const apply = () => {
      const hero = el('editProfileAvatar');
      if (hero) hero.dataset.frame = frame;
      el('modalBody')
        ?.querySelectorAll('[data-profile-frame]')
        .forEach((b) => b.classList.toggle('selected', b.dataset.profileFrame === frame));
      paintProfileMini();
      toast('Rėmelis pakeistas');
    };
    const returnTab = profileTab;
    if (window.KarmaAccounts?.active()) {
      window.KarmaAccounts.change('equip', { type: 'frame', value: frame }, apply);
      return;
    }
    playerProfile.cosmetics.frame = frame;
    saveProfile();
    apply();
  }

  // Version 0.20.0: offline daily missions, claim-once XP, and local friend bookmarks.
  const DAILY_KEY = 'trojke_v020_daily_v1',
    FRIENDS_KEY = 'trojke_v020_friends_v1';
  const DAILY_QUESTS = [
    {
      id: 'matches',
      icon: '🎴',
      title: 'Sužaisk 2 partijas',
      desc: 'Užbaik dvi paprastas arba žetonų partijas.',
      max: 2,
      xp: 60,
    },
    {
      id: 'special',
      icon: '⚡',
      title: 'Specialių kortų meistras',
      desc: 'Panaudok 3 kortas: 2, 3 arba 10.',
      max: 3,
      xp: 40,
    },
    {
      id: 'burns',
      icon: '🔥',
      title: 'Užversk 2 krūvas',
      desc: 'Panaudok 10 arba surink 4 vienodas.',
      max: 2,
      xp: 70,
    },
    {
      id: 'wins',
      icon: '🏆',
      title: 'Pirmoji dienos pergalė',
      desc: 'Laimėk bent vieną partiją.',
      max: 1,
      xp: 100,
    },
  ];
  function localDayKey(date = new Date()) {
    const y = date.getFullYear(),
      m = String(date.getMonth() + 1).padStart(2, '0'),
      d = String(date.getDate()).padStart(2, '0');
    return `${y}-${m}-${d}`;
  }
  function freshDaily() {
    return { day: localDayKey(), progress: { matches: 0, special: 0, burns: 0, wins: 0 }, claimed: [] };
  }
  function readDaily() {
    try {
      const raw = JSON.parse(localStorage.getItem(DAILY_KEY) || 'null');
      if (!raw || raw.day !== localDayKey()) return freshDaily();
      const q = freshDaily();
      for (const def of DAILY_QUESTS) {
        const v = raw.progress?.[def.id];
        q.progress[def.id] = Number.isSafeInteger(v) && v >= 0 ? Math.min(v, def.max) : 0;
      }
      q.claimed = Array.isArray(raw.claimed)
        ? Array.from(new Set(raw.claimed.filter((id) => DAILY_QUESTS.some((q) => q.id === id))))
        : [];
      return q;
    } catch (e) {
      return freshDaily();
    }
  }
  let dailyState = readDaily();
  function ensureDaily() {
    if (window.KarmaAccounts?.active()) return dailyState;
    if (dailyState.day !== localDayKey()) dailyState = freshDaily();
    return dailyState;
  }
  function saveDaily() {
    try {
      localStorage.setItem(DAILY_KEY, JSON.stringify(dailyState));
    } catch (e) {}
    paintCommunityMenu();
  }
  function dailyAdvance(id, amount = 1) {
    if (window.KarmaAccounts?.active()) return;
    if (!DAILY_QUESTS.some((q) => q.id === id)) return;
    const d = ensureDaily(),
      max = DAILY_QUESTS.find((q) => q.id === id).max;
    d.progress[id] = Math.min(max, (d.progress[id] || 0) + amount);
    saveDaily();
  }
  function claimDaily(id) {
    if (window.KarmaAccounts?.active()) {
      window.KarmaAccounts.change('claim', { id }, () => {
        openDailyQuests();
        toast('XP atlygis išsaugotas serveryje');
      });
      return;
    }
    const d = ensureDaily(),
      def = DAILY_QUESTS.find((x) => x.id === id);
    if (!def || d.claimed.includes(id) || (d.progress[id] || 0) < def.max) return;
    d.claimed.push(id);
    saveDaily();
    playerProfile.xp += def.xp;
    saveProfile();
    openDailyQuests();
    toast(`+${def.xp} XP už užduotį`);
  }
  function openDailyQuests() {
    const d = ensureDaily();
    const claimed = d.claimed.length;
    const cards = DAILY_QUESTS.map((q) => {
      const n = Math.min(q.max, d.progress[q.id] || 0),
        done = n >= q.max,
        got = d.claimed.includes(q.id);
      return `<div class="questCard"><div class="questTop"><span class="questIcon">${q.icon}</span><div class="questText"><b>${q.title}</b><small>${q.desc}</small></div><span class="questValue">+${q.xp} XP</span></div><div class="questTrack"><span style="width:${(n / q.max) * 100}%"></span></div><div class="questBottom"><span class="questCount">${n} / ${q.max}</span><button type="button" class="questClaim" data-claim-quest="${q.id}" ${!done || got ? 'disabled' : ''}>${got ? '✓ Atsiimta' : done ? 'Atsiimti' : 'Vykdoma'}</button></div></div>`;
    }).join('');
    showModal(
      'Dienos užduotys',
      `<p class="communityLead">Įvykdyk misijas žaisdamas paprastas arba žetonų partijas. Atsiimk XP atlygį – naujos misijos atsiras kitą dieną.</p><div class="communitySummary"><span>Šiandien atsiimta</span><strong>${claimed} / ${DAILY_QUESTS.length}</strong></div>${cards}<p class="communityNote">${window.KarmaAccounts?.active() ? 'Atnaujinama pagal UTC dieną. Progresas ir atlygiai saugomi serveryje.' : 'Atnaujinama pagal įrenginio vietinę kalendorinę dieną. Svečio progresas saugomas naršyklėje.'}</p>`,
      'community',
    );
  }
  function readFriends() {
    try {
      const data = JSON.parse(localStorage.getItem(FRIENDS_KEY) || 'null');
      if (!Array.isArray(data)) return [];
      return data
        .filter((f) => f && typeof f.name === 'string' && typeof f.id === 'string')
        .slice(0, 30)
        .map((f) => ({
          id: f.id.slice(0, 36),
          name: f.name.slice(0, 20),
          date: Number(f.date) || Date.now(),
        }));
    } catch (e) {
      return [];
    }
  }
  let localFriends = readFriends();
  function saveFriends() {
    try {
      localStorage.setItem(FRIENDS_KEY, JSON.stringify(localFriends));
    } catch (e) {}
    paintCommunityMenu();
  }
  function openFriends() {
    if (window.KarmaAccounts?.active() && window.KarmaSocial) {
      window.KarmaSocial.open();
      return;
    }
    const rows = localFriends
      .map(
        (f) =>
          `<div class="friendEntry"><div class="friendFace">👤</div><div class="friendInfo"><b>${esc(f.name)}</b><small>Išsaugotas kontaktas · neprisijungęs online</small></div><button type="button" class="friendDelete" data-remove-friend="${esc(f.id)}" aria-label="Pašalinti ${esc(f.name)}">Pašalinti</button></div>`,
      )
      .join('');
    showModal(
      'Draugai',
      `<button class="kaBtn kxLaunch" type="button" data-kx-open="codes">🎁 Pakviesk draugą · Mano kodas</button><p class="communityLead">Susidaryk draugų sąrašą būsimiems internetiniams kambariams. Kol kas slapyvardžiai saugomi tik tavo įrenginyje.</p><div class="communitySummary"><span>Išsaugota slapyvardžių</span><strong>${localFriends.length} / 30</strong></div><form class="friendForm" id="addFriendForm"><input id="friendNameInput" maxlength="20" placeholder="Draugo slapyvardis" aria-label="Draugo slapyvardis" autocomplete="off"><button type="submit">+ Pridėti</button></form>${rows || '<div class="communityEmpty">👥<br>Kol kas draugų sąrašas tuščias.<br>Įrašyk pirmą slapyvardį!</div>'}<p class="communityNote">Tai nėra tikros žaidėjų paskyros ar išsiųsti draugystės prašymai. Slapyvardžiai niekur nesiunčiami. Pridėjimas, pakvietimai ir prisijungimo būsena pradės veikti sukūrus online serverį.</p>`,
      'community',
    );
  }
  function addFriend() {
    const input = el('friendNameInput');
    if (!input) return;
    const name = input.value.trim().replace(/\s+/g, ' ');
    if (name.length < 2 || name.length > 20 || !/^[\p{L}\p{N} _.-]+$/u.test(name)) {
      toast('Įrašyk 2–20 simbolių slapyvardį');
      return;
    }
    if (localFriends.length >= 30) {
      toast('Draugų sąrašas pilnas');
      return;
    }
    if (localFriends.some((f) => f.name.toLocaleLowerCase('lt-LT') === name.toLocaleLowerCase('lt-LT'))) {
      toast('Šis slapyvardis jau sąraše');
      return;
    }
    const id = String(Date.now()) + '-' + String(Math.floor(Math.random() * 10000000));
    localFriends.push({ id, name, date: Date.now() });
    saveFriends();
    openFriends();
    toast('Slapyvardis įrašytas');
  }
  function removeFriend(id) {
    localFriends = localFriends.filter((f) => f.id !== id);
    saveFriends();
    openFriends();
    toast('Pašalinta iš sąrašo');
  }
  function paintCommunityMenu() {
    const m = el('dailyMenuProgress'),
      f = el('friendMenuCount');
    if (m) {
      const d = ensureDaily();
      m.textContent = `${d.claimed.length} / ${DAILY_QUESTS.length} atsiimta`;
    }
    if (f && !window.KarmaAccounts?.active()) f.textContent = `${localFriends.length} sąraše`;
  }

  let powerCoins = wallet.credits,
    powerState = null,
    powerTimer = null,
    powerRemainingMs = null,
    powerRemainingKey = null,
    powerSerial = 0;
  let selectedMode = null, selectedPlayers = 3, stakeConfig = {},
    chosenStake = 250,
    gameConfig = { mode: 'free', stake: 0 },
    settlementSerial = 0;
  const TURN_SECONDS = 10,
    TURN_MS = TURN_SECONDS * 1000;
  let turnClockState = null,
    turnClockTick = null,
    turnClockAlarm = null,
    lastWarnedTurn = null;
  let motionBusy = false,
    motionSerial = 0,
    motionTimer = null,
    motionRevealTimer = null,
    motionNodes = [],
    motionArrivingCount = 0,
    motionBaseline = null,
    motionDeckBefore = null,
    motionBurnSnapshot = null;
  const SPECIAL_SHOW_MS = 1600;
  function cancelSpecial() {
    clearTimeout(specialTimeout);
    specialTimeout = null;
    pendingSpecial = null;
  }
  const RULE_PREFS = 'karma_game_settings_v1';
  const opts = { players: 3, refill: true, allowEqual: true, animations: true };
  try {
    const saved = JSON.parse(localStorage.getItem(RULE_PREFS));
    if ([2, 3, 4].includes(saved?.players)) opts.players = saved.players;
    for (const key of ['refill', 'allowEqual', 'animations'])
      if (typeof saved?.[key] === 'boolean') opts[key] = saved[key];
  } catch (_) {}
  function saveRulePrefs() {
    try {
      localStorage.setItem(RULE_PREFS, JSON.stringify(opts));
      return true;
    } catch (_) {
      return false;
    }
  }
  function gamePayout(rank, players, stake, variant = gameConfig.variant) {
    if (!Number.isSafeInteger(stake) || stake < 0 || stake > Math.floor(Number.MAX_SAFE_INTEGER / 400)) return 0;
    if (variant === 'duo') return rank === 1 ? stake * 2 : 0;
    const points = PAYOUTS[players];
    if (!points || !Number.isInteger(rank) || rank < 1 || rank > players) return 0;
    // Allocate whole tokens by largest remainder; ties favour the higher place.
    const parts = points.map((point, index) => {
      const units = stake * point;
      return { index, amount: Math.floor(units / 100), remainder: units % 100 };
    });
    const missing = stake * players - parts.reduce((sum, p) => sum + p.amount, 0);
    const ordered = [...parts].sort((a, b) => b.remainder - a.remainder || a.index - b.index);
    for (let i = 0; i < missing; i++) ordered[i].amount++;
    return parts[rank - 1].amount;
  }
  function maxStake() {
    return window.KarmaAccounts?.active() ? Math.min(wallet.bank, 100000) : Math.min(wallet.bank, Math.floor(Number.MAX_SAFE_INTEGER / 400));
  }
  function validStake(n) {
    return Number.isSafeInteger(n) && n >= MIN_STAKE && n <= maxStake();
  }
  function renderStakeChooser() {
    const valid = validStake(chosenStake), base = valid ? chosenStake : 0,
      n = stakeConfig.variant === 'duo' ? 4 : stakeConfig.players || opts.players,
      pool = base * n;
    const optsHtml = STAKES.map(
      (v) =>
        `<button type="button" data-stake="${v}" class="stakeOption ${v === base ? 'selected' : ''}" ${v > wallet.bank ? 'disabled' : ''}>${v}</button>`,
    ).join('');
    const customSelected = !STAKES.includes(chosenStake);
    const customValue = customSelected && Number.isFinite(chosenStake) ? String(chosenStake) : '';
    const positions = (stakeConfig.variant === 'duo' ? [200,0] : PAYOUTS[n])
      .map(
        (r, i) =>
          `<tr><td>${stakeConfig.variant === 'duo' ? (i===0?'Komandos pergalė':'Komandos pralaimėjimas') : ['🥇', '🥈', '🥉', '4.'][i]+' '+(i+1)+' vieta'}</td><td>${gamePayout(i + 1, n, base, stakeConfig.variant || null)} ◆ ${r === 0 ? '(−100%)' : '(' + (r > 100 ? '+' : '') + (r - 100) + '%)'}</td></tr>`,
      )
      .join('');
    (el('quickStakeContent') || el('modalBody')).innerHTML =
      `<div class="stakeSummary"><span>Tavo bankas</span><strong>◆ ${wallet.bank.toLocaleString('lt-LT')}</strong></div><p>Pasirink vienodą įnašą visiems ${n} žaidėjams (kiti – botai).</p><div class="stakeOptions">${optsHtml}<label class="stakeCustom ${customSelected ? 'selected' : ''}" for="customStake"><span class="stakeCustomLabel">MANO SUMA</span><input id="customStake" class="stakeCustomInput" inputmode="numeric" pattern="[0-9]*" autocomplete="off" placeholder="Pvz. 750" value="${customValue}"></label></div><div class="stakeSummary"><span id="stakePoolLabel">${valid?`Prizų fondas (${n} × ${base})`:'Prizų fondas'}</span><strong id="stakePoolValue">${valid?`◆ ${pool.toLocaleString('lt-LT')}`:'—'}</strong></div><table class="stakePayouts" id="stakePayouts">${valid?positions:'<tr><td colspan="2">Įrašyk tinkamą įnašą</td></tr>'}</table><div class="stakeCustomHint">Min. ${MIN_STAKE} ◆ · daugiausia ${maxStake().toLocaleString('lt-LT')} ◆</div><p class="stakeNote">Įnašas nuskaičiuojamas prieš partiją. Išėjus iš neužbaigtos partijos jis negrąžinamas. Tik virtualūs žetonai, be išgryninimo ir tikrų pirkimų.</p>`;
    const custom = el('customStake');
    if (custom) {
      custom.addEventListener('focus', () => custom.closest('.stakeCustom')?.classList.add('selected'));
    }
    el('stakeStart').disabled = !valid;
  }
  function openStakeChooser(config = {}) {
    stakeConfig = {...config, players:config.variant==='duo'?4:['express','chaos'].includes(config.variant)&&[2,3,4].includes(config.players)?config.players:opts.players};
    const valid = validStake(chosenStake);
    chosenStake = valid
      ? Math.floor(Number(chosenStake))
      : STAKES.find((v) => v <= wallet.bank) || Math.min(wallet.bank || MIN_STAKE, 50) || MIN_STAKE;
    showModal('Žaisti dėl žetonų', '', 'stakes');
    if (stakeConfig.fromQuick) el('modalBtns').querySelector('#closeM').id='stakeBackQuick';
    renderStakeChooser();
  }
  function walletInfo() {
    showModal(
      'KARMA bankas',
      `<div class="stakeSummary"><span>Virtualūs žetonai</span><strong>◆ ${wallet.bank.toLocaleString('lt-LT')}</strong></div><div class="stakeSummary"><span>Priešininkų kortų kreditai</span><strong>◈ ${wallet.credits}</strong></div><p>Banko žetonai skirti partijos įnašui. Kreditai leidžia trumpam matyti priešininko rankos kortas ir įsigyti skinus „Parduotuvėje“. Kortų peržiūros neveikia RANKED partijose.</p><p>Šiuo metu naudojama tik virtuali valiuta. Tikrų mokėjimų ir žetonų išgryninimo nėra.</p><p style="font-size:11px">Bankas ir kreditai išsaugomi šiame įrenginyje. Išvalius naršyklės duomenis jie gali dingti.</p>`,
      'wallet',
    );
  }

  function showQuitConfirm(kind) {
    if(g&&!g.ended&&['showdown','knockout'].includes(gameConfig.variant)&&kind==='restart'){toast(cxText('Užbaik etapą arba grįžk į meniu.','Finish the round or return to menu.','Завершите этап или вернитесь в меню.'));return;}
    if (!g || g.ended || gameConfig.mode !== 'stake') {
      if (kind === 'menu') menu(true);
      else newGame(gameConfig);
      return;
    }
    showModal(
      'Palikti partiją?',
      `<p>Partija dar nebaigta. Jei išeisi ar pradėsi iš naujo, <b>${gameConfig.stake} ◆</b> įnašas liks prarastas.</p><p class="stakeNote">Prieš pradėdamas naują partiją galėsi pasirinkti kitą įnašą.</p>`,
      'confirmQuit',
    );
    el('confirmQuit').dataset.action = kind;
  }
  function resultV2Markup(rank, profileResult, stake, payout) {
    const p = playerProfile,
      lv = levelInfo(p.xp),
      old = levelInfo(profileResult.oldXp),
      profit = payout - stake;
    const sign = profit > 0 ? '+' : '',
      gold = rank === 1;
    const showdown = profileResult.seriesResult?.kind === 'showdown';
    const rankLabel = showdown ? (rank === 1 ? cxText('PARTIJA LAIMĖTA!','MATCH WON!','МАТЧ ВЫИГРАН!') : cxText('PARTIJA PRALAIMĖTA','MATCH LOST','МАТЧ ПРОИГРАН')) : isDuo() ? (rank === 1 ? 'KOMANDOS PERGALĖ!' : 'KOMANDOS PRALAIMĖJIMAS') : rank === 1 ? 'PERGALĖ!' : `${rank} VIETA`;
    const bankHtml = stake
      ? `${sign}${profit.toLocaleString('lt-LT')} ◆`
      : rank === 1
        ? 'LAIMĖTA'
        : 'UŽBAIGTA';
    const xpFrom = profileResult.levelUp ? 0 : old.percent;
    const earned = profileResult.gained;
    return `<div class="resultV2 ${showdown?'showdownResultV2':''}"><div class="resultV2Icon">${gold ? '🏆' : rank === g.players.length ? '🃏' : '🏅'}</div><div class="resultV2Title" ${showdown?'data-no-i18n':''}>${rankLabel}</div><div class="resultV2Sub">${gameConfig.variant ? 'KARMA '+gameConfig.variant.toUpperCase()+' · ' : ''}Partija su ${g.players.length} žaidėjais · ${gameConfig.mode === 'stake' ? 'dėl žetonų' : 'paprasta'}</div>
 <div class="resultV2Scores"><div class="resultV2Score"><small>${stake ? 'Žetonų pokytis' : 'Partijos rezultatas'}</small><strong class="${profit < 0 ? 'loss' : ''}">${bankHtml}</strong></div><div class="resultV2Score"><small>Gauta patirties</small><strong>+${earned} XP</strong></div></div>
 <div class="resultV2XP"><div class="resultV2XPHead"><span><b>${lv.level} LYGIS</b> ${profileResult.levelUp ? '✨ Naujas lygis!' : ''}</span><strong>${lv.remaining} / ${lv.need}</strong></div><div class="resultV2Bar"><span style="--xp-from:${xpFrom}%;--xp-to:${lv.percent}%"></span></div></div>
 ${profileResult.seriesResult?seriesResultMarkup(profileResult.seriesResult):''}
 ${profileResult.adventureUnlocked?`<div class="resultV2Achievement"><span>★</span><div><b>${cxText('Etapas įveiktas!','Stage completed!','Этап пройден!')}</b><br>${playerProfile.adventureDone}/10</div></div>`:''}
 ${profileResult.newAchievements.map((a) => `<div class="resultV2Achievement"><span>🏅</span><div><b>Pasiekimas atrakintas!</b><br>${esc(a)}</div></div>`).join('')}
 ${profileResult.newRewards.map((a) => `<div class="resultV2Achievement"><span>🎁</span><div><b>Naujas apdovanojimas!</b><br>${esc(a)} · rasi profilyje</div></div>`).join('')}

 </div>`;
  }
  function endGameForRank(rank) {
    if (!g || g.ended || !el('game').classList.contains('on')) return;
    const profileResult = recordMatchProfile(rank);
    profileResult.adventureUnlocked=adventureWin(rank);
    profileResult.seriesResult=settleSeries(rank);
    dailyAdvance('matches');
    if (rank === 1) dailyAdvance('wins');
    g.ended = true;
    g.last =
      isDuo() ? (rank === 1 ? 'Tavo komanda laimėjo!' : 'Laimėjo priešininkų komanda!') : rank === 1
        ? 'Atsikratei visų kortų – pergalė!'
        : rank === g.players.length
          ? 'Likęs paskutinis – pralaimėjimas.'
          : `Baigei ${rank} vietoje!`;
    cancelPower(false);
    stopTurnClock();
    clearTimeout(turnTimeout);
    cancelSpecial();
    closeHand();
    closeModal();
    render();
    const stake = gameConfig.mode === 'stake' ? gameConfig.stake : 0,
      payout = stake ? gamePayout(rank, g.players.length, stake) : 0;
    if (stake && !g.paid) {
      g.paid = true;
      wallet.bank += payout;
      saveWallet();
      settlementSerial++;
    }
    playerProfile.stats.peakBank = Math.max(playerProfile.stats.peakBank, wallet.bank);
    saveProfile();
    const reveal = g.lastPlayed?.move === g.moves ? g.lastPlayed.cards : null;
    const showResult = () =>
      showModal(
        profileResult.seriesResult?.kind === 'showdown' ? 'KARMA SHOWDOWN' : rank === 1 ? 'Partijos rezultatai' : `${rank} vieta · rezultatai`,
        resultV2Markup(rank, profileResult, stake, payout),
        'end',
      );
    if (reveal?.length) {
      // Even a burning final card stays visible before the results cover the table.
      g.finalReveal = reveal;
      render();
      const epoch = gameEpoch,
        finishedGame = g;
      setTimeout(() => {
        if (gameEpoch === epoch && g === finishedGame && el('game').classList.contains('on')) showResult();
      }, 950);
    } else showResult();
  }
  function deck() {
    const a = [];
    for (const s of suits) for (const r of ranks) a.push({ r, s, id: r + s });
    for (let i = a.length - 1; i > 0; i--) {
      let j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }
  const sort = (a) => a.sort((a, b) => value(a.r) - value(b.r) || suits.indexOf(a.s) - suits.indexOf(b.s));
  const count = (p) => p.hand.length + p.up.filter(Boolean).length + p.down.filter(Boolean).length + (p.mystery?.length||0);
  const top = () => g.pile.at(-1);
  const can = (c) => window.KarmaRules.valid(c, top(), opts.allowEqual);
  function next(i) {
    for (let n = 1; n <= g.players.length; n++) {
      let j = (i + n*(g.direction||1)+g.players.length) % g.players.length;
      if (!g.players[j].out) return j;
    }
    return i;
  }
  function run() {
    if (!g.pile.length) return 0;
    let r = top().r,
      n = 0;
    for (let i = g.pile.length - 1; i >= 0 && g.pile[i].r === r; i--) n++;
    return n;
  }
  // TROJKE v0.14: 1 is always playable if the card fits the pile. Two matching
  // cards need the same rank on the visible pile. Three or four can be played
  // as a group on any legally playable rank; four burn the entire pile.
  // Previous turns' consecutive cards also count towards a four-of-a-kind burn.
  function groupAllowed(cards) {
    return window.KarmaRules.group(cards, top(), opts.allowEqual);
  }
  function newGame(config = { mode: 'free', stake: 0 }) {
    const variant = ['duo','express','chaos','adventure','showdown','knockout'].includes(config?.variant) ? config.variant : null;
    const stage = variant==='adventure'?Number(config.stage):null;
    if(variant==='adventure'&&(!Number.isInteger(stage)||stage<0||stage>=ADVENTURE.length||stage>(playerProfile.adventureDone||0)))return;
    const seriesKind=['showdown','knockout'].includes(variant)?variant:null;
    const series=seriesKind?playerProfile.series?.[seriesKind]:null;
    if(seriesKind&&(!series||series.status!=='active'||window.KarmaAccounts?.active()))return;
    const layout=variant==='adventure'?ADVENTURE[stage][4]:seriesKind?'classic':variant;
    const chaos=variant==='chaos'?CHAOS_RULES.map(x=>x[0]).filter(k=>Array.isArray(config.chaos)&&config.chaos.includes(k)):[];
    if(variant==='chaos'&&!chaos.length){toast(cxText('Pasirink bent vieną chaoso taisyklę','Select at least one chaos rule','Выберите хотя бы одно правило хаоса'));return;}
    const playerCount = seriesKind?series.roster.length:variant==='adventure'?ADVENTURE[stage][3]:layout === 'duo' ? 4 : ['express','chaos'].includes(variant) && [2,3,4].includes(config.players) ? config.players : opts.players;
    if (!variant && window.KarmaAccounts?.active()) {
      closeModal();
      window.TrojkeOnline?.solo?.({
        max: opts.players,
        refill: opts.refill,
        equal: opts.allowEqual,
        stake: config.mode === 'stake' ? Number(config.stake) : 0,
      });
      return;
    }
    if (variant && window.KarmaAccounts?.active()) { toast('Šis režimas kol kas skirtas svečio žaidimui.'); return; }
    const mode = !seriesKind && variant!=='adventure' && config?.mode === 'stake' ? 'stake' : 'free',
      stake = mode === 'stake' ? Number(config.stake) : 0;
    if (mode === 'stake' && (!validStake(stake))) {
      toast('Nepakanka žetonų įnašui');
      openStakeChooser({variant, players:playerCount, chaos});
      return;
    }
    abandonLocalGame();
    window.KarmaCards?.cancel(el('game'));
    window.KarmaExperience?.silence();
    cancelPower(false);
    cancelMotion();
    stopTurnClock();
    gameEpoch++;
    clearTimeout(turnTimeout);
    cancelPrivateReveal();
    cancelSpecial();
    if (mode === 'stake') {
      wallet.bank -= stake;
      saveWallet();
    }
    gameConfig = { mode, stake, variant, layout, chaos, stage, players: playerCount, seriesRound:seriesKind?series.rounds.length:null };
    powerCoins = wallet.credits;
    const d = deck();
    g = {
      players: [],
      deck: d,
      pile: [],
      burned: [],
      turn: 0,
      moves: 0,
      ended: false,
      paid: false,
      profileRecorded: false,
      profileRound: { special2: 0, special3: 0, special10: 0, burns: 0 },
      finishOrder: [],
      direction:1, chaosUsed:Array.from({length:playerCount},()=>({})),
      last: 'Žaidimas prasidėjo. Tavo ėjimas!',
    };
    const names = ['Tu', 'Mantas', 'Ieva', 'Tomas'];
    const faces = ['👤', '🦊', '🌙', '⚡'];
    for (let i = 0; i < playerCount; i++)
      g.players.push({
        name: names[seriesKind?series.roster[i]:i],
        face: faces[seriesKind?series.roster[i]:i],
        seriesSeat: seriesKind?series.roster[i]:i,
        hand: [],
        up: [null, null, null],
        down: [null, null, null],
        out: false,
      });
    for (const zone of layout === 'express' ? ['down', 'up'] : ['down', 'up', 'hand'])
      for (let pos = 0; pos < 3; pos++)
        for (let p of g.players)
          if (zone === 'hand') p.hand.push(d.pop());
          else p[zone][pos] = d.pop();
    for (let p of g.players) sort(p.hand);
    if (!opts.refill || layout === 'express') g.burned.push(...g.deck.splice(0));
    if(isChaos('mystery'))for(const p of g.players){p.mystery=p.up.slice();p.up.fill(null);}
    el('game').dataset.variant = layout || '';
    el('game').dataset.mode = variant || '';
    sel = [];
    closeHand();
    el('menu').classList.remove('on');
    el('game').classList.add('on');
    closeModal();
    el('hand').replaceChildren();
    render();
    if (
      opts.animations &&
      !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches &&
      window.KarmaCards
    ) {
      const serial = startMotion();
      const epoch = gameEpoch;
      el('statusLabel').textContent = 'KORTOS DALINAMOS…';
      window.KarmaCards.deal(el('game'), {
        tableOnly: layout === 'express',
        initialDeckCount: 52,
        finalDeckCount: g.deck.length,
        duration: layout === 'express' ? 2200 : 3600,
        onDone: () => {
          if (serial !== motionSerial || epoch !== gameEpoch) return;
          cancelMotion();
          render();
          if (g.turn !== 0) ai();
        },
      });
    } else window.KarmaExperience?.play('deal');
  }
  function finishCheck() {
    if (!g || g.ended) return !!g?.ended;
    // Respect landing timing of the fourth ordinary card.
    if (motionBusy || pendingSpecial) return false;
    for (let i = 0; i < g.players.length; i++) {
      const p = g.players[i];
      if(p.mystery?.length && !p.down.some(Boolean)){p.down=p.mystery.splice(0,3);}
      if (!p.out && count(p) === 0 && g.deck.length === 0) p.out = true;
      if (p.out && !g.finishOrder.includes(i)) g.finishOrder.push(i);
    }
    if (isDuo()) {
      const blue = g.players[0].out && g.players[2].out;
      const red = g.players[1].out && g.players[3].out;
      if (blue || red) { endGameForRank(blue ? 1 : 4); return true; }
      return false;
    }
    const humanRank = g.finishOrder.indexOf(0) + 1;
    // We can settle as soon as the human's *actual* finishing place is known.
    if(gameConfig.variant==='knockout'){
      const alive=g.players.map((p,i)=>p.out?-1:i).filter(i=>i>=0);
      if(alive.length<=1){g.eliminatedSeat=g.players[alive[0]??g.finishOrder.at(-1)].seriesSeat;endGameForRank(humanRank||g.players.length);return true;}
      return false;
    }
    if (humanRank) {
      endGameForRank(humanRank);
      return true;
    }
    const alive = g.players.filter((p) => !p.out);
    if (alive.length === 1) {
      endGameForRank(g.players.length);
      return true;
    }
    return false;
  }

  // Flying-card effects are purely cosmetic: the state machine always owns the cards.
  // A motion lock prevents bot moves and suspends the 10s clock until the motion ends.
  const motionDuration = 350;
  function cancelMotion() {
    window.KarmaCards?.cancel(el('game'));
    motionSerial++;
    clearTimeout(motionTimer);
    clearTimeout(motionRevealTimer);
    motionTimer = null;
    motionRevealTimer = null;
    motionBusy = false;
    motionArrivingCount = 0;
    motionBaseline = null;
    motionDeckBefore = null;
    motionBurnSnapshot = null;
    document
      .querySelectorAll('#pile .motionArriving')
      .forEach((node) => node.classList.remove('motionArriving'));
    motionNodes.forEach((n) => {
      n.getAnimations().forEach((a) => a.cancel());
      n.remove();
    });
    motionNodes = [];
    const layer = el('motionLayer');
    if (layer) layer.remove();
    el('game').classList.remove('motionBusy');
  }
  function startMotion() {
    cancelMotion();
    // Hold the pre-flight display of each hand. The game state may change now,
    // but incoming cards appear in the visible hand ONLY after their flight lands.
    motionBaseline = g?.players.map((p) => new Set(p.hand.map((c) => c.id))) || null;
    motionDeckBefore = g?.deck.length ?? null;
    motionBusy = true;
    stopTurnClock();
    el('game').classList.add('motionBusy');
    return motionSerial;
  }
  function rectOf(selector) {
    const node = typeof selector === 'string' ? document.querySelector(selector) : selector;
    if (!node) return null;
    const r = node.getBoundingClientRect();
    return { x: r.left, y: r.top, width: r.width, height: r.height };
  }
  function centerOf(selector) {
    const r = rectOf(selector);
    if (!r) return null;
    return {
      x: r.x + r.width / 2,
      y: r.y + r.height / 2,
      width: Math.min(70, r.width),
      height: Math.min(96, r.height),
    };
  }
  function captureSource(i, zone, j, ids) {
    const pile = centerOf('#pile'),
      deck = centerOf('#deck .playing'),
      owner = i === 0;
    const opponent = document.querySelectorAll('#opponents .opp')[i - 1];
    let sources = [];
    if (zone === 'hand') {
      const arr = g.players[i].hand;
      sources = (ids || [])
        .map((id) => {
          const index = arr.findIndex((c) => c.id === id),
            c = arr[index];
          if (!c) return null;
          const drawer = owner && el('handOverlay').classList.contains('visible');
          const node = owner
            ? document.querySelector(`${drawer ? '#handGrid' : '#hand'} [data-index="${index}"]`)
            : opponent?.querySelector('.portrait');
          return { from: centerOf(node) || pile, html: card(c) };
        })
        .filter(Boolean);
    } else {
      const c = g.players[i][zone][j];
      if (c) {
        const node = owner
          ? document.querySelector(`#myTable [data-zone="${zone}"][data-index="${j}"]`)
          : opponent?.querySelectorAll('.oppCardSlot')[j];
        sources = [{ from: centerOf(node) || pile, html: zone === 'down' ? back() : card(c) }];
      }
    }
    return {
      pile,
      deck,
      sources,
      owner,
      i,
      oldDeck: g.deck.length,
      oldHand: g.players[i].hand.map((c) => c.id),
    };
  }
  function humanHandDestination() {
    const node = el('hand');
    const r = rectOf(node);
    if (!r) return centerOf('#openHand');
    const cards = node.querySelectorAll('.playing');
    const last = cards[cards.length - 1];
    return last ? centerOf(last) : { x: r.x + r.width / 2, y: r.y + r.height / 2, width: 60, height: 90 };
  }
  function targetHand(i) {
    if (i === 0) return humanHandDestination();
    const opp = document.querySelectorAll('#opponents .opp')[i - 1];
    return centerOf(opp?.querySelector('.portrait'));
  }
  function makeFlight(layer, from, to, html, delay = 0, duration = motionDuration, rotation = 9) {
    if (!from || !to) return 0;
    const app = rectOf('.app');
    if (!app) return 0;
    const temp = document.createElement('div');
    temp.innerHTML = html.trim();
    const node = temp.firstElementChild;
    if (!node) return 0;
    const w = Math.max(48, Math.min(68, from.width || 62)),
      h = w * 1.44;
    node.classList.add('motionCard');
    node.style.width = w + 'px';
    node.style.minWidth = w + 'px';
    node.style.height = h + 'px';
    node.style.left = from.x - app.x - w / 2 + 'px';
    node.style.top = from.y - app.y - h / 2 + 'px';
    layer.appendChild(node);
    motionNodes.push(node);
    const dx = to.x - from.x,
      dy = to.y - from.y;
    const scaled = Math.max(0.68, Math.min(1.1, (to.width || 62) / w));
    node.animate(
      [
        { transform: 'translate(0px,0px) scale(1) rotate(-5deg)', opacity: 1, offset: 0 },
        {
          transform: `translate(${dx * 0.5}px,${dy * 0.5 - 24}px) scale(1.08) rotate(${rotation}deg)`,
          opacity: 1,
          offset: 0.55,
        },
        { transform: `translate(${dx}px,${dy}px) scale(${scaled}) rotate(0deg)`, opacity: 1, offset: 1 },
      ],
      { duration, delay, easing: 'cubic-bezier(.22,.75,.35,1)', fill: 'forwards' },
    );
    return delay + duration;
  }
  function runMotion(shots, after) {
    const mySerial = motionSerial;
    const skip = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const layer = document.createElement('div');
    layer.id = 'motionLayer';
    layer.className = 'motionLayer';
    el('game').parentElement.appendChild(layer); // .app sibling of game, fixed to game canvas
    const dur = skip
      ? 0
      : Math.max(
          0,
          ...shots.map((s) =>
            makeFlight(
              layer,
              s.from,
              s.to,
              s.html,
              s.delay || 0,
              s.duration || motionDuration,
              s.rotation || 9,
            ),
          ),
        );
    motionTimer = setTimeout(() => {
      if (motionSerial !== mySerial) return;
      cancelMotion();
      if (after) after();
      if (!g || g.ended) return;
      if (finishCheck()) return;
      render();
      if (g.turn !== 0 && !pendingSpecial && !privateReveal) ai();
    }, dur + 24);
  }
  function animationForMove(snapshot) {
    const pile = centerOf('#pile') || snapshot.pile;
    const shots = snapshot.sources.map((src, j) => ({
      from: src.from,
      to: pile,
      html: src.html,
      delay: j * 48,
      duration: 380,
      rotation: j % 2 ? 9 : -9,
    }));
    const drawn = snapshot.oldDeck - g.deck.length;
    const hand = targetHand(snapshot.i);
    const lastDiscardArrival = shots.length
      ? Math.max(...shots.map((s) => (s.delay || 0) + (s.duration || motionDuration)))
      : 0;
    // Do not start drawing a replacement until the played card has landed.
    for (let j = 0; j < drawn; j++)
      shots.push({
        from: snapshot.deck,
        to: hand,
        html: back(),
        delay: lastDiscardArrival + 55 + j * 100,
        duration: 330,
        rotation: -6,
      });
    const expectedSerial = motionSerial;
    runMotion(shots);
    // Resolve the visual burn at actual landing, never when the logical move
    // is applied. The old pile stays visible through the fourth card's flight.
    // The same landing checkpoint also reveals a normal discard before refill.
    if (lastDiscardArrival > 0 && (drawn > 0 || motionBurnSnapshot !== null)) {
      motionRevealTimer = setTimeout(
        () => {
          if (motionSerial !== expectedSerial || !motionBusy) return;
          // Replace finished discard clones with the real pile cards immediately.
          // Leaving these clones while the later draw continues creates a double image.
          const landed = motionNodes.splice(0, snapshot.sources.length);
          landed.forEach((node) => {
            node.getAnimations().forEach((a) => a.cancel());
            node.remove();
          });
          motionArrivingCount = 0;
          motionBurnSnapshot = null; // Now the entire four-of-a-kind pile disappears.
          render();
        },
        window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ? 0 : lastDiscardArrival + 8,
      );
    }
  }
  function animatedPickup(i, visibleCards, source) {
    const dest = targetHand(i),
      shots = [];
    if (source && visibleCards?.length) {
      visibleCards.slice(-7).forEach((c, j) => {
        shots.push({
          from: { ...source, x: source.x + j * 3, y: source.y + j * 2 },
          to: dest,
          html: card(c),
          delay: j * 62,
          duration: 390,
          rotation: j % 2 ? 8 : -8,
        });
      });
    }
    runMotion(shots);
  }

  // Timer is owned by a turn identity, NOT by render(): card selection and scrolling
  // must not reset 10 seconds. performance.now() prevents timer drift.
  function stopTurnClock() {
    clearTimeout(turnClockAlarm);
    clearInterval(turnClockTick);
    turnClockAlarm = null;
    turnClockTick = null;
    turnClockState = null;
    const badge = el('turnClock');
    if (badge) badge.hidden = true;
    const status = el('status');
    if (status) status.classList.remove('clockWarn', 'clockDanger');
  }
  function turnKey() {
    return `${gameEpoch}:${g.turn}:${g.moves}`;
  }
  function paintTurnClock() {
    if (!turnClockState) return;
    const remaining = Math.max(0, turnClockState.deadline - performance.now());
    const seconds = Math.ceil(remaining / 1000);
    el('clockSeconds').textContent = String(seconds);
    el('turnClock').hidden = false;
    el('status').classList.toggle('clockWarn', seconds <= 5 && seconds > 3);
    el('status').classList.toggle('clockDanger', seconds <= 3);
    if (
      g.turn === 0 &&
      seconds > 0 &&
      seconds <= 5 &&
      lastWarnedTurn !== turnClockState.key &&
      !document.hidden
    ) {
      lastWarnedTurn = turnClockState.key;
      window.KarmaExperience?.play('timeWarning', true);
    }
    if (remaining <= 0) expireTurn(turnClockState.key);
  }
  function syncTurnClock() {
    if (
      !g ||
      g.ended ||
      pendingSpecial ||
      privateReveal ||
      motionBusy ||
      powerState ||
      !el('game').classList.contains('on')
    ) {
      stopTurnClock();
      return;
    }
    const key = turnKey();
    if (!turnClockState || turnClockState.key !== key) {
      stopTurnClock();
      const turnMs=isChaos('blitz')?5000:TURN_MS;
      const remainingTime = powerRemainingKey === key ? (powerRemainingMs ?? turnMs) : turnMs;
      powerRemainingMs = null;
      powerRemainingKey = null;
      turnClockState = { key, deadline: performance.now() + remainingTime };
      turnClockTick = setInterval(paintTurnClock, 100);
      turnClockAlarm = setTimeout(() => expireTurn(key), remainingTime);
    }
    paintTurnClock();
  }
  function expireTurn(key) {
    if (
      !turnClockState ||
      turnClockState.key !== key ||
      !g ||
      g.ended ||
      pendingSpecial ||
      privateReveal ||
      powerState ||
      turnKey() !== key
    )
      return;
    // A delayed browser alarm is verified against the deadline before adjudicating.
    if (performance.now() < turnClockState.deadline - 2) return;
    stopTurnClock();
    clearTimeout(turnTimeout);
    closeHand();
    closeModal();
    sel = [];
    const i = g.turn,
      p = g.players[i],
      player = i === 0 ? 'Tu' : p.name;
    if (g.pile.length) {
      const n = g.pile.length;
      transferPile(
        i,
        [],
        `${player}: baigėsi ${isChaos('blitz')?5:TURN_SECONDS} sek. – automatiškai pasiėmė ${kortu(n)} iš krūvos.`,
      );
      return;
    }
    let drawnSource = null;
    if (g.deck.length) {
      if (opts.animations) {
        drawnSource = centerOf('#deck .playing');
        startMotion();
      }
      p.hand.push(g.deck.pop());
      sort(p.hand);
      g.moves++;
      window.KarmaExperience?.play(window.KarmaExperience?.drawKind?.(1) || 'draw', i === 0);
      g.last = `${player}: baigėsi ${isChaos('blitz')?5:TURN_SECONDS} sek. – krūva tuščia, todėl gavo papildomą kortą iš kaladės.`;
    } else {
      // Cannot create a 53rd card or force drawing a card from an empty deck.
      g.moves++;
      g.last = `${player}: baigėsi ${isChaos('blitz')?5:TURN_SECONDS} sek. – krūva ir kaladė tuščios, todėl ėjimas praleistas.`;
    }
    if (finishCheck()) return;
    g.turn = next(i);
    render();
    ai();
    if (drawnSource) runMotion([{ from: drawnSource, to: targetHand(i), html: back(), duration: 390 }]);
  }
  function kortu(n) {
    const a = n % 10,
      b = n % 100;
    return (
      n + ' ' + (a === 1 && b !== 11 ? 'kortą' : a >= 2 && a <= 9 && (b < 10 || b >= 20) ? 'kortas' : 'kortų')
    );
  }
  function transferPile(to, extra = [], description = '') {
    if (!g || g.ended || pendingSpecial || motionBusy || g.turn !== to || !g.pile.length) return;
    const animate = opts.animations,
      source = animate ? centerOf('#pile') : null,
      visibleCards = g.pile.slice(-7);
    if (animate) startMotion();
    const p = g.players[to];
    let n = g.pile.length;
    p.hand.push(...extra, ...g.pile.splice(0));
    sort(p.hand);
    sel = [];
    g.last =
      description ||
      (p.name === 'Tu'
        ? `Tu savo noru pasiėmei ${kortu(n)} iš krūvos.`
        : `${p.name} savo noru pasiėmė ${kortu(n)} iš krūvos.`);
    g.moves++;
    window.KarmaExperience?.play('pickup', to === 0);
    if (finishCheck()) {
      cancelMotion();
      return;
    }
    g.turn = next(to);
    render();
    ai();
    if (animate) animatedPickup(to, visibleCards, source);
  }
  function replenish(p, delay = 0) {
    const before = g.deck.length;
    if (opts.refill) while (p.hand.length < 3 && g.deck.length) p.hand.push(g.deck.pop());
    sort(p.hand);
    const drawn = Math.max(0, before - g.deck.length);
    if (drawn)
      window.KarmaExperience?.play(window.KarmaExperience?.drawKind?.(drawn) || 'draw', false, delay);
  }
  function drop(i, cards, origin) {
    if (g.ended || pendingSpecial || g.turn !== i || !cards.length) return;
    const p = g.players[i],
      rank = cards[0].r;
    if (i === 0) {
      const key = rank === '2' ? 'special2' : rank === '3' ? 'special3' : rank === '10' ? 'special10' : null;
      if (key) {
        g.profileRound[key] += cards.length;
        dailyAdvance('special', cards.length);
      }
      if (rank === '10') {
        g.profileRound.burns++;
        dailyAdvance('burns');
      }
    }
    g.moves++;
    g.lastPlayed = { move: g.moves, cards: cards.map((c) => ({ ...c })) };
    // A refill turn has no table impact; preserve the standalone throw at flight start.
    const audioFlight = motionBusy && !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const discardAt = audioFlight ? 0.38 : 0;
    const audioKind = window.KarmaExperience?.discardKind(rank, cards.length) || 'card';
    const willRefill = opts.refill && p.hand.length < 3 && g.deck.length > 0;
    window.KarmaExperience?.play(audioKind, i === 0, 0, willRefill);
    const refillAt = discardAt + (cards.length > 1 ? (cards.length - 1) * 0.065 + 0.12 : 0.14);
    const desc =
      (p.name === 'Tu'
        ? origin === 'down'
          ? 'Tu atvertei '
          : 'Tu išmetei '
        : p.name + (origin === 'down' ? ' atvertė ' : ' išmetė ')) + cards.map((c) => c.r + c.s).join(', ');
    const threeTake = rank === '3' && cards.length < 4;
    const isSpecial = ['2', '3', '10'].includes(rank);
    // 3 is only temporarily drawn over the existing pile, which is the only pile
    // that the next player may collect. 2 and 10 enter the pile immediately.
    if (!threeTake) {
      g.pile.push(...cards);
      if (!isSpecial && run() >= 4) {
        window.KarmaExperience?.play('burn', false, refillAt);
        replenish(p, refillAt + 0.23);
      } else replenish(p, refillAt);
    }
    if (isSpecial) {
      const epoch = gameEpoch,
        victim = next(i),
        n = g.pile.length;
      pendingSpecial = { player: i, victim, rank, cards: [...cards], epoch };
      const heading = rank === '2' ? 'DVEJETAS' : rank === '3' ? 'TREJETAS' : 'DEŠIMTAKĖ';
      if (rank === '3')
        g.last =
          desc +
          ` – ${heading}! ${g.pile.length ? g.players[victim].name + ' tuoj pasiims krūvą.' : g.players[victim].name + ' tuoj praleis ėjimą.'}`;
      else if (rank === '10') g.last = desc + ` – ${heading}! Krūva netrukus bus užversta.`;
      else g.last = desc + ` – ${heading}! Toliau galima mesti bet kurią kortą.`;
      render();
      // Finish only after the special card effect has been resolved.
      clearTimeout(specialTimeout);
      specialTimeout = setTimeout(() => {
        if (
          !pendingSpecial ||
          g.ended ||
          gameEpoch !== epoch ||
          pendingSpecial.epoch !== epoch ||
          g.turn !== i
        )
          return;
        cancelSpecial();
        if (threeTake) {
          // Discard played 3; it must NEVER be collected with the pile.
          const existing = g.pile.length,
            source = opts.animations && existing ? centerOf('#pile') : null,
            oldCards = existing ? g.pile.slice(-7) : [];
          if (source) startMotion();
          g.burned.push(...cards);
          if (existing) {
            g.players[victim].hand.push(...g.pile.splice(0));
            sort(g.players[victim].hand);
            window.KarmaExperience?.play('pickup', victim === 0);
          }
          replenish(p, existing ? 0.24 : 0);
          g.last =
            desc +
            (existing
              ? ` – ${g.players[victim].name} pasiėmė ${kortu(existing)} ir praleido ėjimą.`
              : ` – krūva tuščia, todėl ${g.players[victim].name} praleido ėjimą.`);
          if (finishCheck()) return;
          g.turn = next(victim);
          render();
          ai();
          if (source) animatedPickup(victim, oldCards, source);
          return;
        }
        if (rank === '10' || run() >= 4) {
          if (i === 0 && rank !== '10') {
            g.profileRound.burns++;
            dailyAdvance('burns');
          }
          g.burned.push(...g.pile.splice(0));
          window.KarmaExperience?.play('burn', false, 0.12);
          g.last = desc + ' – ' + (rank === '10' ? 'dešimtakė' : '4 vienodos') + ' užvertė krūvą!';
        } else if (rank === '2') {
          g.last = desc + ' – po dvejeto galima mesti bet kurią kortą.';
        } else g.last = desc;
        if (finishCheck()) return;
        g.turn = next(i);
        render();
        ai();
      }, SPECIAL_SHOW_MS);
      return;
    }
    if (run() >= 4) {
      if (i === 0) {
        g.profileRound.burns++;
        dailyAdvance('burns');
      }
      g.burned.push(...g.pile.splice(0));
      g.last = desc + ' – 4 vienodos užvertė krūvą!';
    } else g.last = desc;
    applyChaosCard(i,rank);
    if(isChaos('reverse')&&rank==='8'){g.direction*=-1;g.last+=' · REVERSE';announceChaos(cxText('REVERSE · Kryptis pakeista','REVERSE · Direction reversed','REVERSE · Направление изменено'));}
    if(isChaos('freeze')&&rank==='4'){g.last+=' · FREEZE';announceChaos(cxText('FREEZE · Ėjimas praleistas','FREEZE · Turn skipped','FREEZE · Ход пропущен'));}
    if (finishCheck()) return;
    g.turn = isChaos('freeze')&&rank==='4'?next(next(i)):next(i);
    render();
    ai();
  }
  // No card identity leaks to the shared last-move log for failed hidden draws.
  // The player sees their own unsuccessful card for 1.8 seconds; opponents do not.
  function cancelPrivateReveal() {
    clearTimeout(revealTimeout);
    revealTimeout = null;
    privateReveal = null;
    const overlay = el('privateReveal');
    if (overlay) overlay.classList.remove('visible');
    if (el('privateRevealCard')) el('privateRevealCard').innerHTML = '';
  }
  function settleInvalidHiddenCard(i, c) {
    if (!g || g.ended || g.turn !== i) return;
    const p = g.players[i],
      n = g.pile.length;
    p.hand.push(c, ...g.pile.splice(0));
    sort(p.hand);
    sel = [];
    g.moves++;
    window.KarmaExperience?.play('pickup', i === 0);
    // Crucial: do not write c.r or c.s into any common message.
    g.last =
      (i === 0 ? 'Tu atvertei užverstą kortą' : p.name + ' atvertė užverstą kortą') +
      ` – ji netiko, todėl pasiėmė ${kortu(n + 1)} į ranką.`;
    if (finishCheck()) return;
    g.turn = next(i);
    render();
    ai();
  }
  function invalidHiddenCard(i, c) {
    if (i !== 0) {
      settleInvalidHiddenCard(i, c);
      return;
    }
    if (privateReveal) return;
    window.KarmaExperience?.play('flip');
    stopTurnClock();
    const epoch = gameEpoch;
    privateReveal = { epoch, player: i };
    closeHand();
    el('privateRevealCard').innerHTML = card(c);
    el('privateReveal').classList.remove('visible');
    // Reflow restarts the indicator if this happens multiple times in a game.
    void el('privateReveal').offsetWidth;
    el('privateReveal').classList.add('visible');
    clearTimeout(revealTimeout);
    revealTimeout = setTimeout(() => {
      if (!privateReveal || privateReveal.epoch !== epoch || gameEpoch !== epoch) return;
      cancelPrivateReveal();
      settleInvalidHiddenCard(i, c);
    }, 1800);
  }
  function applyMove(i, zone, j = null, ids = null) {
    if (g.ended || privateReveal || pendingSpecial || g.turn !== i) return;
    let p = g.players[i],
      cards = [];
    if (zone === 'hand') {
      cards = ids.map((id) => p.hand.find((c) => c.id === id));
      if (!groupAllowed(cards)) {
        if (i === 0) toast('Gali mesti 1, 3 arba 4 vienodas; dvi – tik ant tokios pačios kortos.');
        return;
      }
      p.hand = p.hand.filter((c) => !ids.includes(c.id));
    } else if (zone === 'up') {
      if (p.hand.length || g.deck.length) return;
      const c = p.up[j];
      if (!c) return;
      p.up[j] = null;
      cards = [c];
      if (!can(c)) {
        p.hand.push(c, ...g.pile.splice(0));
        sort(p.hand);
        g.moves++;
        window.KarmaExperience?.play('pickup', i === 0);
        g.last = `${p.name} pasirinko ${c.r}${c.s}, netiko – pasiėmė kortą ir visą krūvą.`;
        if (finishCheck()) return;
        g.turn = next(i);
        render();
        ai();
        return;
      }
    } else if (zone === 'down') {
      if (p.hand.length || g.deck.length || p.up.some(Boolean)) return;
      const c = p.down[j];
      if (!c) return;
      p.down[j] = null;
      cards = [c];
      if (!can(c)) {
        invalidHiddenCard(i, c);
        return;
      }
    } else return;
    sel = [];
    if (i === 0) closeHand();
    drop(i, cards, zone);
  }
  function move(i, zone, j = null, ids = null) {
    if (!g || g.ended || motionBusy || privateReveal || pendingSpecial || powerState || g.turn !== i) return;
    const p = g.players[i];
    if(!p||p.out||!['hand','up','down'].includes(zone)||!el('game').classList.contains('on'))return;
    if(zone==='hand'&&(!Array.isArray(ids)||!ids.length))return;
    if(zone!=='hand'&&(!Number.isInteger(j)||j<0||j>=3||p.hand.length||g.deck.length||(zone==='down'&&p.up.some(Boolean))))return;
    const c = zone === 'hand' ? p.hand.find((x) => x.id === ids[0]) : p[zone]?.[j];
    if (!c) return;
    // An illegal choice is handled by the original rules without a false flying card.
    const valid =
      zone === 'hand' ? groupAllowed((ids || []).map((id) => p.hand.find((x) => x.id === id))) : can(c);
    if (!valid || !opts.animations) {
      applyMove(i, zone, j, ids);
      return;
    }
    const snapshot = captureSource(i, zone, j, ids);
    // Four ordinary cards (played together or built up across turns) burn at
    // once in the rules. Preserve the PRE-move pile only for the flight's image;
    // do not change the rules, turn sequence, or animation timing.
    const playedCount = zone === 'hand' ? (ids || []).length : 1;
    const fourBurn =
      !['2', '3', '10'].includes(c.r) && (playedCount >= 4 || (top()?.r === c.r && run() + playedCount >= 4));
    startMotion();
    if (fourBurn) motionBurnSnapshot = { cards: g.pile.slice(), last: g.last };
    // A burning pile must not hide its existing top cards during the flight.
    // The arriving card is a separate motion-layer clone until it touches down.
    motionArrivingCount = fourBurn ? 0 : snapshot.sources.length;
    applyMove(i, zone, j, ids);
    if (g.ended) {
      cancelMotion();
      return;
    }
    animationForMove(snapshot);
  }
  function clickCard(zone, j) {
    if (!g || g.ended || motionBusy || privateReveal || pendingSpecial || powerState || g.turn !== 0) return;
    const p = g.players[0];
    if (zone === 'hand') {
      const c = p.hand[j];
      if (!c) return;
      if (!can(c)) {
        toast('Šios kortos dėti negalima');
        return;
      }
      if (sel.includes(c.id)) {
        sel = sel.filter((id) => id !== c.id);
      } else if (sel.length && p.hand.find((x) => x.id === sel[0])?.r !== c.r) {
        sel = [c.id];
      } else {
        sel.push(c.id);
      }
      render();
    } else move(0, zone, j);
  }
  function teamBotChoice(ix, valid, fallback) {
    const target = next(ix), ally = target % 2 === ix % 2;
    // Use public card counts only; never inspect a partner's or rival's hidden cards.
    const safe = valid.filter(c => c.r !== '3');
    const candidates = ally && safe.length ? safe : valid;
    if (!ally && g.pile.length >= 2 && candidates.some(c => c.r === '3')) return candidates.find(c => c.r === '3');
    if (ally && count(g.players[target]) <= 3) return candidates.find(c => c.r === '2' || c.r === '10') || [...candidates].sort((a,b)=>value(a.r)-value(b.r))[0];
    if (!ally && count(g.players[target]) <= 3) return candidates.find(c => c.r === '3') || [...candidates].sort((a,b)=>value(b.r)-value(a.r))[0];
    return candidates.includes(fallback) ? fallback : candidates[0];
  }
  function ai() {
    if (!g || g.ended || pendingSpecial || motionBusy || powerState || g.turn === 0) return;
    const epoch = gameEpoch,
      ix = g.turn;
    clearTimeout(turnTimeout);
    turnTimeout = setTimeout(() => {
      if (
        !g ||
        g.ended ||
        motionBusy ||
        powerState ||
        privateReveal ||
        pendingSpecial ||
        epoch !== gameEpoch ||
        g.turn !== ix
      )
        return;
      const p = g.players[ix];
      if (p.hand.length) {
        const valid = p.hand.filter(can);
        if (!valid.length) {
          transferPile(ix);
          return;
        }
        const specials = valid.filter((c) => ['2', '3', '10'].includes(c.r));
        let choice =
          valid.filter((c) => !['2', '3', '10'].includes(c.r)).sort((a, b) => value(a.r) - value(b.r))[0] ||
          specials.find((c) => c.r === '3' && g.pile.length >= 3) ||
          specials.find((c) => c.r === '10') ||
          specials[0];
        if (g.moves >= 60 && valid.length > 1 && Math.random() < 0.2)
          choice = valid[Math.floor(Math.random() * valid.length)];
        if(gameConfig.variant==='adventure'){const difficulty=ADVENTURE[gameConfig.stage][5];if(difficulty===0&&Math.random()<.5)choice=valid[Math.floor(Math.random()*valid.length)];if(difficulty>=2){const target=next(ix);const groups=valid.filter(c=>p.hand.filter(x=>x.r===c.r).length>=3);choice=groups[0]||(count(g.players[target])<=3?specials.find(c=>c.r==='3')||valid.slice().sort((a,b)=>value(b.r)-value(a.r))[0]:choice);if(difficulty===3&&g.pile.length>=4)choice=specials.find(c=>c.r==='3')||choice;}}
        if (isDuo()) choice = teamBotChoice(ix, valid, choice);
        const matches = p.hand.filter((c) => c.r === choice.r);
        // Opponents also use the 3/4-card combinations, or 2 on a matching pile.
        const n =
          matches.length >= 3
            ? Math.min(4, matches.length)
            : matches.length === 2 && top()?.r === choice.r
              ? 2
              : 1;
        move(
          ix,
          'hand',
          null,
          matches.slice(0, n).map((c) => c.id),
        );
        return;
      }
      if (g.deck.length) {
        replenish(p);
        render();
        ai();
        return;
      }
      if (p.up.some(Boolean)) {
        let choices = p.up.map((c, j) => (c && can(c) ? j : -1)).filter((j) => j !== -1);
        if (!choices.length) choices = p.up.map((c, j) => (c ? j : -1)).filter((j) => j !== -1);
        if (isDuo() && choices.some(j => can(p.up[j]))) {
          const legal = choices.filter(j => can(p.up[j])).map(j => p.up[j]);
          const pick = teamBotChoice(ix, legal, legal[Math.floor(Math.random()*legal.length)]);
          move(ix,'up',p.up.indexOf(pick));
        } else move(ix, 'up', choices[Math.floor(Math.random() * choices.length)]);
        return;
      }
      const indices = p.down.map((c, j) => (c ? j : -1)).filter((j) => j !== -1);
      if (indices.length) move(ix, 'down', indices[Math.floor(Math.random() * indices.length)]);
    }, 470);
  }
  function esc(s) {
    return String(s).replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
  }
  function card(c, cls = '', zone = '', i = 0) {
    if (!c) return `<div class="playing blank ${cls}">—</div>`;
    if ((zone === 'hand' || zone === 'up') && gameConfig.variant === 'chaos') {
      const rule = CHAOS_RULES.find(([key, rank]) => rank === c.r && isChaos(key));
      if (rule && !(['switch','shuffle'].includes(rule[0]) && g?.chaosUsed?.[0]?.[rule[0]])) cls += ' chaosSpecial';
    }
    const inner = `<span class="corner">${esc(c.r)}${esc(c.s)}</span><span class="centerSuit">${esc(c.s)}</span><span class="lowcorner">${esc(c.r)}${esc(c.s)}</span>`;
    const attr = zone ? `data-zone="${zone}" data-index="${i}"` : '';
    return zone
      ? `<button type="button" class="playing ${red(c.s) ? 'red' : ''} ${cls}" ${attr} aria-label="${esc(c.r + c.s)}">${inner}</button>`
      : `<div class="playing ${red(c.s) ? 'red' : ''} ${cls}">${inner}</div>`;
  }
  const back = () => '<div class="playing back"></div>';

  // Bandomieji kreditai išsaugomi vietiniame įrenginyje. Rodomos TIK
  // tikros varžovo rankos kortos, niekada užverstos kortos ant stalo.
  function availablePowerTargets() {
    return g ? g.players.map((p, i) => ({ p, i })).filter(({ p, i }) => i !== 0 && !p.out && !(isDuo() && i === 2) ) : [];
  }
  function powerCanOpen(cost, count) {
    return (
      !!g &&
      !g.ended &&
      !privateReveal &&
      !powerState &&
      !window.KarmaCards?.isDealing(el('game')) &&
      powerCoins >= cost &&
      availablePowerTargets().length >= count &&
      availablePowerTargets().some(({p})=>p.hand.length > 0) &&
      el('game').classList.contains('on')
    );
  }
  function powerOpen(kind) {
    const cost = kind === 'all' ? 3 : 1,
      minimum = kind === 'all' ? 2 : 1;
    if (!powerCanOpen(cost, minimum)) {
      toast('Šis veiksmas dabar negalimas');
      return;
    }
    powerRemainingKey = turnClockState?.key ?? null;
    powerRemainingMs = turnClockState ? Math.max(0, turnClockState.deadline - performance.now()) : null;
    stopTurnClock();
    clearTimeout(turnTimeout);
    powerState = 'choose';
    el('powerOverlay').classList.add('visible');
    el('powerOverlay').setAttribute('aria-hidden', 'false');
    if (kind === 'all') {
      powerReveal(
        availablePowerTargets().map((x) => x.i),
        3,
      );
      return;
    }
    const targets = availablePowerTargets();
    el('powerTitle').textContent = 'Pasirink priešininką';
    el('powerIntro').textContent = 'Už 1 kreditą 4,5 sekundės matysi pasirinkto priešininko rankos kortas.';
    el('powerContent').innerHTML =
      `<div class="powerTargets">${targets.map(({ p, i }) => `<button type="button" class="powerTarget" data-power-target="${i}"><span class="powerAvatar">${p.face}</span><span><strong>${esc(p.name)}</strong><small>${kortu(p.hand.length)} rankoje</small></span></button>`).join('')}</div>`;
    el('powerNote').textContent =
      'Užverstos stalo kortos lieka paslėptos. Jei išeisi neišsirinkęs, kreditas nenuskaičiuojamas.';
    el('powerBarTimer').hidden = true;
    // A target-choice panel cannot freeze the 10-second turn indefinitely.
    const epoch = gameEpoch,
      serial = ++powerSerial;
    clearTimeout(powerTimer);
    powerTimer = setTimeout(() => {
      if (epoch === gameEpoch && serial === powerSerial && powerState === 'choose') cancelPower(true);
    }, POWER_CHOOSE_MS);
  }
  function powerReveal(indices, cost) {
    if (powerState !== 'choose' || !g || g.ended || powerCoins < cost) return;
    const targets = indices.map((i) => ({ i, p: g.players[i] })).filter(({ i, p }) => i > 0 && p && !p.out && !(isDuo() && i === 2));
    if (!targets.length || targets.every(({ p }) => p.hand.length === 0)) {
      cancelPower(true);
      toast('Priešininkai kortų rankoje neturi – kreditai nenuskaičiuoti');
      return;
    }
    window.KarmaExperience?.play('flip');
    powerCoins -= cost;
    wallet.credits = powerCoins;
    saveWallet();
    powerState = 'show';
    el('powerCoins').textContent = String(powerCoins);

    // Take a snapshot: the cards cannot change halfway through the reveal.
    el('powerTitle').textContent =
      targets.length === 1 ? `${targets[0].p.name} · kortos` : 'Priešininkų kortos';
    el('powerIntro').textContent = `Panaudota kreditų: ${cost}. Kortas matysi 4,5 sekundės.`;
    el('powerContent').innerHTML = targets
      .map(
        ({ p }) =>
          `<section class="powerOpponent"><div class="powerOpponentName">${p.face} ${esc(p.name)} · ${kortu(p.hand.length)} rankoje</div><div class="powerCards">${p.hand.length ? p.hand.map((c) => card(c)).join('') : '<span class="powerEmptyHand">Šiuo metu rankoje kortų nėra</span>'}</div></section>`,
      )
      .join('');
    el('powerNote').textContent =
      'Rodomos rankos kortos peržiūros atidarymo momentu. Po peržiūros žaidimas tęsis.';
    const indicator = el('powerBarTimer');
    indicator.hidden = false;
    indicator.style.animation = 'none';
    void indicator.offsetWidth;
    indicator.style.animation = '';
    // animation lives on ::before, restart it by remounting the node.
    const newIndicator = indicator.cloneNode(true);
    indicator.replaceWith(newIndicator);
    const epoch = gameEpoch,
      serial = ++powerSerial;
    clearTimeout(powerTimer);
    powerTimer = setTimeout(() => {
      if (epoch === gameEpoch && serial === powerSerial) cancelPower(true);
    }, POWER_VIEW_MS);
  }
  function cancelPower(resume = false) {
    clearTimeout(powerTimer);
    powerTimer = null;
    powerSerial++;
    const overlay = el('powerOverlay');
    if (overlay) {
      overlay.classList.remove('visible');
      overlay.setAttribute('aria-hidden', 'true');
    }
    if (el('powerContent')) el('powerContent').innerHTML = '';
    if (el('powerBarTimer')) el('powerBarTimer').hidden = true;
    powerState = null;
    if (resume && g && !g.ended && el('game').classList.contains('on')) {
      // Closing mid-flight must re-enable the power buttons immediately. The motion
      // or special-card callback will resume the normal clock when it settles.
      render();
      if (g.turn !== 0 && !pendingSpecial && !motionBusy && !privateReveal) ai();
    } else {
      powerRemainingMs = null;
      powerRemainingKey = null;
    }
  }
  function fitHand(n) {
    const host = el('hand');
    const vw = window.innerWidth,
      vh = window.innerHeight;
    const compact = vh < 720;
    const available = Math.max(215, host.clientWidth - 14);
    // One row on short screens, at most two on tall screens. Additional cards
    // are accessed by swiping horizontally or by opening the full hand grid.
    const rows = n > 13 && vh >= 900 ? 2 : 1;
    const countInRow = Math.max(1, Math.ceil(n / rows));
    const maximum = rows === 2 ? 64 : compact ? 57 : 66;
    const minimum = rows === 2 ? 54 : compact ? 48 : 50;
    const gap = 5;
    const fitted = Math.floor((available - gap * (countInRow - 1)) / countInRow);
    const w = Math.min(maximum, Math.max(minimum, fitted));
    const h = rows === 2 ? (vh < 820 ? 69 : 78) : compact ? (vh < 600 ? 59 : 72) : 92;
    const padTop = rows === 2 ? 9 : 10;
    const total = rows * h + (rows - 1) * 4 + padTop + 4;
    const size = rows === 2 ? Math.min(15, Math.round(w * 0.28)) : Math.min(17, Math.round(w * 0.29));
    const contentWidth = countInRow * w + Math.max(0, countInRow - 1) * gap;
    const scrollable = contentWidth > available;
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
    // Reserve enough height for the face-up card, including its offset.
    // The separate bottom gap prevents the card/shadow from touching the hand button.
    const tableCardHeight = Math.ceil(108 * scale);
    el('game').style.setProperty('--table-scale', String(scale));
    el('game').style.setProperty('--table-row-h', tableCardHeight + 'px');
    el('game').style.setProperty('--table-slot-w', Math.ceil(68 * scale) + 'px');
    host.classList.remove('dense');
    el('game').classList.toggle('manyCards', n > 16);
    host.dataset.rows = String(rows);
    host.dataset.visibleCards = String(n);
    host.dataset.scrollable = String(scrollable);
    host.classList.toggle('is-centered', !scrollable && n > 0);
    return scrollable;
  }
  function render() {
    if (!g) return;
    if (window.KarmaCards?.isDealing(el('game'))) return;
    const previousHand = window.KarmaCards?.snapshot(el('hand'));
    const prevGridScroll = el('handGrid').scrollTop,
      prevHandScroll = el('hand').scrollLeft;
    const p = g.players[0],
      myturn = !g.ended && !p.out && !pendingSpecial && g.turn === 0;
    // During the flight, show only cards that were in the hand when motion began.
    // All new cards exist in the game state but have not visually arrived yet.
    const visibleHand =
      motionBusy && motionBaseline ? p.hand.filter((c) => motionBaseline[0]?.has(c.id)) : p.hand;
    const visibleHandSize = (i) =>
      motionBusy && motionBaseline
        ? g.players[i].hand.filter((c) => motionBaseline[i]?.has(c.id)).length
        : g.players[i].hand.length;
    const shownDeckCount = motionBusy && motionDeckBefore !== null ? motionDeckBefore : g.deck.length;
    el('opponents').innerHTML = g.players
      .slice(1)
      .map(
        (o, i) =>
          `<div class="opp ${g.turn === i + 1 && !g.ended ? 'current' : ''} ${o.out ? 'out' : ''} ${isDuo() ? (i === 1 ? 'teamBlue' : 'teamRed') : ''}"><div class="portrait">${o.face}</div><div class="oppname">${esc(o.name)} ${o.out ? '✓' : ''}</div><div class="oppinfo">${isDuo() ? (i===1?'Draugas · ':'Varžovas · ') : ''}${visibleHandSize(i + 1)} rankoje</div><div class="oppCards" aria-label="${o.up.filter(Boolean).length} atverstų ir ${o.down.filter(Boolean).length} užverstų kortų">${o.up.map((c, j) => `<div class="oppCardSlot">${o.down[j] ? '<div class="playing back oppCardBack" aria-hidden="true"></div>' : ''}${c ? card(c, `oppCardFace ${o.down[j] ? '' : 'solo'}`) : !o.down[j] ? '<div class="mininone oppCardEmpty"></div>' : ''}</div>`).join('')}</div></div>`,
      )
      .join('');
    el('deck').innerHTML = shownDeckCount ? back() : `<div class="playing blank">×</div>`;
    el('deckcount').textContent = `Kaladė · ${shownDeckCount}`;
    const pileShown =
      g.ended && g.finalReveal?.length
        ? g.pile.at(-1)?.id === g.finalReveal.at(-1)?.id
          ? g.pile.slice(-3)
          : g.finalReveal.slice(-3)
        : motionBusy && motionBurnSnapshot !== null
          ? motionBurnSnapshot.cards.slice(-3)
          : pendingSpecial && pendingSpecial.rank === '3' && pendingSpecial.cards.length < 4
            ? [...g.pile.slice(-2), ...pendingSpecial.cards].slice(-3)
            : g.pile.slice(-3);
    el('pile').innerHTML = pileShown.length
      ? pileShown.map((c) => card(c)).join('')
      : `<div class="playing blank">+</div>`;
    if (motionBusy && motionArrivingCount) {
      const arrivalCards = Array.from(el('pile').querySelectorAll('.playing:not(.blank)'));
      arrivalCards.slice(-motionArrivingCount).forEach((node) => node.classList.add('motionArriving'));
    }
    el('pile').classList.toggle('specialShowing', !!pendingSpecial);
    document.querySelector('#game .centerplay').classList.toggle('specialEffectActive', !!pendingSpecial);
    const specialName = pendingSpecial
      ? { 2: 'Dvejetas', 3: 'Trejetas', 10: 'Dešimtakė' }[pendingSpecial.rank]
      : '';
    const visiblePileCount =
      motionBusy && motionBurnSnapshot !== null ? motionBurnSnapshot.cards.length : g.pile.length;
    el('pilecount').textContent = pendingSpecial
      ? `${specialName}! · ${visiblePileCount} kortų krūvoje`
      : `Krūva · ${visiblePileCount}` + (visiblePileCount ? ' · spausk peržiūrai' : '');
    el('pile').disabled = g.ended || !g.pile.length || !!pendingSpecial;
    el('statusLabel').textContent = g.ended
      ? 'Žaidimas baigtas'
      : motionBusy
        ? 'KORTOS JUDA…'
        : pendingSpecial
          ? `${specialName.toUpperCase()} – SPECIALI KORTA`
          : myturn
            ? 'TAVO ĖJIMAS'
            : `ŽAIDŽIA ${g.players[g.turn].name.toUpperCase()}`;
    el('status').classList.toggle('mine', myturn);
    el('last').textContent = motionBusy && motionBurnSnapshot !== null ? motionBurnSnapshot.last : g.last;
    let canUp = myturn && !p.hand.length && !g.deck.length,
      canDown = canUp && !p.up.some(Boolean);
    el('myTable').innerHTML = p.down
      .map(
        (c, j) =>
          `<div class="cardslot">${c ? (canDown ? `<button type="button" class="playing back pickable" data-zone="down" data-index="${j}"></button>` : back()) : '<div class="playing blank">·</div>'}${p.up[j] ? card(p.up[j], `up ${canUp ? (can(p.up[j]) ? 'pickable' : 'risk') : ''}`, canUp ? 'up' : '', j) : ''}</div>`,
      )
      .join('');
    el('hand').innerHTML = visibleHand.length
      ? visibleHand
          .map((c, j) =>
            card(
              c,
              `${sel.includes(c.id) ? 'selected ' : ''}${myturn && can(c) ? 'pickable' : ''}`,
              'hand',
              j,
            ),
          )
          .join('')
      : `<span class="tip">${motionBusy && p.hand.length ? 'Kortos atskrenda…' : 'Ranka tuščia – rinkis kortą ant stalo'}</span>`;
    const originalScroll = fitHand(visibleHand.length);
    const handScrollable = window.KarmaCards?.layout(el('hand'), visibleHand.length) ?? originalScroll;
    el('hand').scrollLeft = 0;
    if (opts.animations) window.KarmaCards?.settle(el('hand'), previousHand);
    el('handGrid').innerHTML = visibleHand.length
      ? visibleHand
          .map((c, j) =>
            card(
              c,
              `${sel.includes(c.id) ? 'selected ' : ''}${myturn && can(c) ? 'pickable' : ''}`,
              'hand',
              j,
            ),
          )
          .join('')
      : '<p class="tip">Ranka tuščia – žaisk nuo stalo.</p>';
    el('handGrid').scrollTop = prevGridScroll;
    el('handCount').textContent = `${visibleHand.length} kortų · pasirink paspausdamas`;
    el('handHint').style.visibility = visibleHand.length > 6 ? 'visible' : 'hidden';
    el('handHint').textContent = handScrollable
      ? 'Brauk į šoną • visas kortas matysi paspaudęs „Visos kortos“'
      : 'Didesnės kortos – „Visos kortos“';
    el('openHand').textContent = `▦ Visos kortos (${visibleHand.length})`;
    el('handlabel').textContent = `TAVO RANKA · ${visibleHand.length}`;
    el('remain').textContent =
      visibleHand.length + p.up.filter(Boolean).length + p.down.filter(Boolean).length + (p.mystery?.length||0);
    el('step').textContent = `Ėjimas ${g.moves + 1}`;
    el('play').textContent = sel.length ? `Mesti pasirinktas (${sel.length})` : 'Mesti kortą';
    const selectedCards = sel.map((id) => p.hand.find((c) => c.id === id));
    const validSelection = groupAllowed(selectedCards);
    el('play').disabled = !myturn || !validSelection;
    el('drawerPlay').disabled = !myturn || !validSelection;
    el('drawerPlay').textContent = sel.length ? `Mesti pasirinktas (${sel.length})` : 'Mesti kortą';
    el('pickup').disabled = !myturn || !g.pile.length;
    const powerTargets = availablePowerTargets(),
      powerEnabled = powerCanOpen(0, 0);
    el('powerOne').disabled = !powerEnabled || powerTargets.length < 1 || powerCoins < 1;
    el('powerAll').disabled = !powerEnabled || powerTargets.length < 2 || powerCoins < 3;
    el('powerCoins').textContent = String(powerCoins);
    el('gameModeLabel').textContent = gameConfig.variant==='chaos'?'CHAOS · '+CHAOS_RULES.filter(r=>gameConfig.chaos.includes(r[0])).map(r=>r[1]+({switch:'⇄',shuffle:'⤨',reverse:'↶',freeze:'❄'}[r[0]])).join('  '):gameConfig.variant==='adventure'?'ADVENTURE · '+(gameConfig.stage+1)+'/10':['showdown','knockout'].includes(gameConfig.variant)?gameConfig.variant.toUpperCase()+' · '+(gameConfig.seriesRound+1)+'/'+(gameConfig.variant==='showdown'?5:3):
      isDuo() ? 'DUO · 2 VS 2' : isExpress() ? 'EXPRESS · PRIEŠ BOTUS' : gameConfig.mode === 'stake' ? `DĖL ŽETONŲ · ĮNAŠAS ${gameConfig.stake}` : 'PRIEŠ KOMPIUTERĮ';
    el('gameModeLabel').title=gameConfig.variant==='chaos'?gameConfig.chaos.map(x=>x.toUpperCase()).join(' · '):'';
    el('gameStakeLabel').textContent =
      isDuo() ? (gameConfig.mode==='stake' ? `● DUO · ◆ ${gameConfig.stake}` : '● MĖLYNA KOMANDA') : isExpress() ? (gameConfig.mode==='stake' ? `⚡ ◆ ${gameConfig.stake}` : '⚡ EXPRESS') : gameConfig.mode === 'stake' ? `◆ ${gameConfig.stake} · VIRTUALŪS` : '♠ NEMOKAMA';
    el('tip').textContent = !myturn
      ? (gameConfig.variant==='knockout'&&p.out&&!g.ended?cxText('Tu baigei! Laukiama kitų rezultatų.','You finished! Waiting for other results.','Вы финишировали! Ожидание результатов.'):isDuo() && p.out && !g.ended ? 'Tu baigei! Palaikyk komandos draugą.' : isDuo() && g.turn === 2 ? 'Komandos draugas renkasi ėjimą…' : 'Varžovas renkasi ėjimą…')
      : canDown
        ? 'Pasirink vieną užverstą kortą.'
        : canUp
          ? 'Žalia korta tinka; oranžinė – pasiimsi visą krūvą.'
          : sel.length
            ? `Pasirinkta ${sel.length} × ${p.hand.find((x) => x.id === sel[0])?.r}${!validSelection ? ' · pridėk trečią vienodą kortą arba palik vieną' : sel.length === 4 || (top()?.r === p.hand.find((x) => x.id === sel[0])?.r && run() + sel.length >= 4) ? ' · UŽVERSI KRŪVĄ' : ''}`
            : 'Pasirink kortą arba stumk ją aukštyn ant stalo.';
    const notice=g.chaosNotice;
    if(gameConfig.variant==='chaos'&&notice&&notice.until>Date.now()&&!sel.length&&!g.ended)el('tip').textContent=notice.text;
    syncTurnClock();
  }
  function toast(msg) {
    el('toast').textContent = msg;
    el('toast').classList.add('active');
    clearTimeout(toastTimeout);
    toastTimeout = setTimeout(() => el('toast').classList.remove('active'), 1900);
  }
  function openHand() {
    if (!g || g.ended || !el('game').classList.contains('on')) return;
    el('handOverlay').classList.add('visible');
    render();
  }
  function closeHand() {
    el('handOverlay').classList.remove('visible');
  }
  function openSkinPreview(value, type = 'back') {
    if (!['shop','inventory'].includes(profileTab) || !el('modal').classList.contains('visible')) return;
    const r = PROFILE_ALL_COSMETICS.find((x) => x.type === type && x.value === value);
    if (!r) return;
    const d = el('skinPreviewDialog'),
      level = levelInfo(playerProfile.xp).level,
      owned = cosmeticOwned(type, value, level, playerProfile),
      selected = playerProfile.cosmetics?.[type] === value;
    const day = collectionDay(),
      discount = collectionOfferIds(day).includes(r.id) && r.currency === 'bank',
      price = collectionPrice(r, discount ? day : null),
      unit = r.currency === 'bank' ? '◆' : '◈',
      fmt = (n) => Number(n).toLocaleString('lt-LT');
    const rarity = collectionRarity(r),
      colors = {
        Common: '#a6b0bd',
        Rare: '#79b9f1',
        Epic: '#c1a0f4',
        Legendary: '#e4bb6b',
        Mythic: '#f48c8e',
      };
    d.style.setProperty('--preview-rarity', colors[rarity] || colors.Common);
    el('skinPreviewHeading').textContent = 'Skino peržiūra';
    el('skinPreviewStage').innerHTML = rewardPreview(r);
    el('skinPreviewRarity').textContent = rarity;
    el('skinPreviewName').textContent = r.title;
    el('skinPreviewDescription').textContent = r.desc;
    const status = el('skinPreviewStatus');
    status.replaceChildren();
    if (owned) status.textContent = selected ? 'Naudoji' : 'Turimas skinas';
    else if (r.level) status.textContent = `🔒 ${r.level} LVL`;
    else if (Number.isSafeInteger(price)) {
      if (discount) {
        const original = document.createElement('s');
        original.textContent = `${unit} ${fmt(r.price)}`;
        status.append(original);
      }
      const now = document.createElement('span');
      now.textContent = `${unit} ${fmt(price)}${discount ? ' · −30%' : ''}`;
      status.append(now);
    } else status.textContent = 'KARMA PASS';
    if (!d.open) d.showModal();
  }
  function closeSkinPreview() {
    const d = el('skinPreviewDialog');
    if (d?.open) d.close();
  }
  let modalBackTrail = [];
  function closeModal() {
    modalBackTrail = [];
    el('modal').classList.remove('visible');
  }
  function backModal() {
    if (el('profileAvatarPicker') && !el('profileAvatarPicker').hidden) { toggleProfileAvatarPicker(false); return; }
    if (el('profileNameEditor') && !el('profileNameEditor').hidden) { toggleProfileNameEdit(false); return; }
    if (el('adventureBack')) { openModeChoice(null); return; }
    if (el('eventsBack')) { eventsPage(); return; }
    if (el('chaosRulesBack')) { chaosRulesPage(); return; }
    if (el('modeBack')) { openQuickChoice(); return; }
    if (el('stakeBackQuick')) { openModeChoice(selectedMode); return; }
    if (el('stayGame')) { closeModal(); return; }
    if (el('modal').classList.contains('resultModal')) { menu(true); return; }
    const previous = modalBackTrail.pop();
    if (previous) { previous(); return; }
    if (el('backToShop')) { pendingTopupId = null; openProfile('shop'); return; }
    closeModal();
  }
  // Record only user-initiated transitions, not redraws after a purchase or XP update.
  function rememberProfile() {
    const tab = profileTab, collection = collectionTab, filter = rarityFilter, scroll = el('modalBody').scrollTop;
    modalBackTrail.push(() => { pendingTopupId = null; collectionTab = collection; rarityFilter = filter; openProfile(tab); el('modalBody').scrollTop = scroll; });
  }
  function showModal(title, body, type = 'ok') {
    el('modalBody').parentElement.querySelector(':scope > .collectionTabs')?.remove();
    el('modal').classList.remove('collectionShopModal');
    el('modal').classList.toggle('pileModal', type === 'pile');
    el('modal').classList.toggle('stakeModal', type === 'stakes');
    el('modal').classList.toggle('profileModal', type === 'profile');
    el('modal').classList.toggle('communityModal', type === 'community');
    el('modal').classList.toggle('resultModal', type === 'end');
    el('modal').classList.toggle('showdownResultModal', type === 'end' && gameConfig.variant === 'showdown');
    el('modalTitle').textContent = title;
    el('modalBody').innerHTML = body;
    el('modalBtns').innerHTML =
      type === 'stakes'
        ? '<button class="action" id="stakeStart">Pradėti partiją</button><button class="action secondary" id="closeM">Atgal</button>'
        : type === 'wallet'
          ? '<button class="action" id="closeM">Supratau</button>'
          : type === 'confirmQuit'
            ? '<button class="action" id="stayGame">Tęsti partiją</button><button class="action secondary" id="confirmQuit">Išeiti</button>'
            : type === 'end'
              ? `<button class="action" id="again">${gameConfig.variant==='showdown'?(playerProfile.series?.showdown?.status==='active'?cxText('Tęsti SHOWDOWN','Continue SHOWDOWN','Продолжить SHOWDOWN'):cxText('SHOWDOWN rezultatai','SHOWDOWN results','Результаты SHOWDOWN')):gameConfig.variant==='knockout'?cxText('Turnyro rezultatai','Series results','Результаты турнира'):gameConfig.variant==='adventure'&&playerProfile.adventureDone>gameConfig.stage?cxText('Karjeros etapai','Career stages','Этапы карьеры'):'Žaisti dar kartą'}</button><button class="action secondary" id="home">Meniu</button>`
              : type === 'settings'
                ? '<button class="action" id="saveSettings">Išsaugoti</button><button class="action secondary" id="closeM">Atgal</button>'
                : type === 'topup'
                  ? '<button class="action" id="confirmTopup" disabled>Mokėjimai dar neįjungti</button><button class="action secondary" id="backToShop">Atgal</button>'
                  : '<button class="action" id="closeM">Supratau</button>';
    el('modal').classList.toggle(
      'singleActionModal',
      el('modalBtns').querySelectorAll('button').length === 1,
    );
    const ackButton = el('modalBtns').querySelector('button');
    const isAck =
      el('modalBtns').querySelectorAll('button').length === 1 &&
      ackButton?.id === 'closeM' &&
      ackButton.textContent.trim() === 'Supratau';
    const compactRankProfile = type === 'profile' && profileTab === 'ranked';
    el('modal').classList.toggle('rankedProfileCompact', compactRankProfile);
    el('modal').classList.toggle('scrollAckMode', isAck && !compactRankProfile);
    if (compactRankProfile) {
      el('modalBtns').innerHTML = '';
      el('modal').classList.remove('singleActionModal');
    } else if (isAck) {
      el('modalBody').insertAdjacentHTML(
        'beforeend',
        '<div class="karmaScrollAck"><button class="action" id="closeM" type="button">Supratau</button></div>',
      );
      el('modalBtns').innerHTML = '';
    }
    el('modal').classList.add('visible');
    el('modalBody').scrollTop = 0;
  }
  new MutationObserver(() => { if (!el('modal').classList.contains('visible')) modalBackTrail = []; }).observe(el('modal'), {attributes:true,attributeFilter:['class']});
  const cxText=(lt,en,ru)=>({lt,en,ru}[window.KarmaI18n?.language||'lt']||lt);
  const CHAOS_RULES = [
    ['switch','5','SWITCH','5 · Sukeičia atsitiktinę kortą su artimiausiu varžovu, turinčiu rankos kortų.','5 · Swap a random card with the next rival holding hand cards.','5 · Обмен случайной картой с ближайшим соперником, у которого есть карты в руке.'],
    ['shuffle','7','SHUFFLE','7 · Sumaišo aktyvių žaidėjų rankas.','7 · Shuffle active hands, preserving counts.','7 · Перемешивает карты в руках игроков.'],
    ['reverse','8','REVERSE','8 · Pakeičia ėjimų kryptį.','8 · Reverse turn order.','8 · Меняет направление ходов.'],
    ['freeze','4','FREEZE','4 · Kitas žaidėjas praleidžia ėjimą.','4 · Skip the next player.','4 · Пропуск хода следующего игрока.']
  ];
  const ADVENTURE = [
    ['Naujokas','Rookie','Новичок',2,'classic',0],['Taktikas','Tactician','Тактик',3,'classic',1],['Greitasis','Speedster','Спринтер',2,'express',1],['Komandos draugas','Ally','Союзник',4,'duo',1],['Karalius','King','Король',4,'classic',2],
    ['Šešėlis','Shadow','Тень',3,'classic',2],['Žaibas','Lightning','Молния',4,'express',2],['Dvikova','Duel','Дуэль',2,'classic',2],['Elitas','Elite','Элита',4,'duo',2],['Jokeris','Joker','Джокер',4,'classic',3]
  ];
  let chaosSelection=['switch','shuffle'];
  const isChaos = key => gameConfig.variant==='chaos' && gameConfig.chaos?.includes(key);
  const isDuo = () => gameConfig.layout==='duo' || gameConfig.variant==='duo';
  const isExpress = () => gameConfig.layout==='express' || gameConfig.variant==='express';
  function chaosConfigMarkup(){
    return `<section class="chaosRules" data-no-i18n><p class="chaosIntro">${cxText('Išmetus atitinkamą kortą, veiksmas įvyksta automatiškai. SWITCH ir SHUFFLE – po kartą kiekvienam žaidėjui.','Play the matching rank to trigger its effect automatically. SWITCH and SHUFFLE once per player.','Эффект карты срабатывает автоматически. SWITCH и SHUFFLE — один раз на игрока.')}</p>${CHAOS_RULES.map(([key,icon,name,lt,en,ru])=>`<label class="chaosRule"><span class="chaosGlyph">${icon}</span><span><b>${name}</b><small>${cxText(lt,en,ru).replace(/^\d · /,'')}</small></span><input type="checkbox" data-chaos-rule="${key}" ${chaosSelection.includes(key)?'checked':''}></label>`).join('')}<button class="action secondary chaosRandomCompact" id="chaosRandom" type="button">⤨ ${cxText('Atsitiktinės taisyklės','Random rules','Случайные правила')}</button></section>`;
  }
  function chaosRulesPage(){
    selectedMode='chaos';
    quickPage('KARMA CHAOS',`<div class="chaosSetup" data-no-i18n><div class="chaosPlayerRow"><label for="expressPlayers">${cxText('Žaidėjai','Players','Игроки')}</label><select id="expressPlayers">${[2,3,4].map(n=>`<option value="${n}" ${n===selectedPlayers?'selected':''}>${n}</option>`).join('')}</select></div>${chaosConfigMarkup()}</div>`,'modeBack');
    el('modalBtns').innerHTML=`<button class="action chaosConfirm" id="chaosConfirm" type="button" data-no-i18n ${chaosSelection.length?'':'disabled'}>${cxText('Patvirtinti taisykles','Confirm rules','Подтвердить правила')}</button>`;
    // Keep an explicit back target for the shared modal header.
    el('modalBtns').insertAdjacentHTML('beforeend','<button id="modeBack" type="button" hidden>Atgal</button>');
  }
  function adventurePage(){
    selectedMode='adventure';
    const done=playerProfile.adventureDone||0, blocked=!!window.KarmaAccounts?.active();
    const stages=ADVENTURE.map((a,i)=>{const title=cxText(a[0],a[1],a[2]);return `${i%5===0?`<h3>${cxText('Skyrius','Chapter','Глава')} ${i/5+1} · ${i===0?cxText('Kelio pradžia','The beginning','Начало пути'):cxText('Kelias į viršūnę','Road to the top','Путь к вершине')}</h3>`:''}<button type="button" class="modeChoice adventureStage" data-adventure-stage="${i}" ${blocked||i>done?'disabled':''}><span class="modeGlyph adventureGlyph">${i<done?'✓':i>done?'▣':String(i+1).padStart(2,'0')}</span><span><b>${title}</b><small>${a[4].toUpperCase()} · ${a[3]} ${cxText('žaidėjai','players','игрока')} · ${i===4||i===9?'★ ':''}${cxText('Sunkumas','Difficulty','Сложность')} ${a[5]+1}/4</small></span><i>${i<done?'✓':'›'}</i></button>`;}).join('');
    quickPage('KARMA ADVENTURE',`<section class="adventureList" data-no-i18n><p class="modeNotice">${cxText('Laimėk etapą ir atrakink kitą. Nemokamos partijos, XP ir kreditai.','Win a stage to unlock the next. Free matches, XP and credits.','Победите, чтобы открыть этап. Бесплатные матчи, XP и кредиты.')}</p><div class="adventureProgress"><b>${done} / ${ADVENTURE.length}</b><div><span style="width:${done*10}%"></span></div></div>${blocked?`<p>${cxText('Kol kas tik svečio režimu.','Guest mode only for now.','Пока только гостевой режим.')}</p>`:''}${stages}</section>`,'adventureBack');
  }
  function adventureWin(rank){
    if(gameConfig.variant!=='adventure'||rank!==1||gameConfig.stage!==(playerProfile.adventureDone||0)) return false;
    playerProfile.adventureDone=gameConfig.stage+1; saveProfile(); return true;
  }
  // Automatic card effects, shared by humans and bots. No additional turn or hidden-card access.
  function announceChaos(text){
    const state=g, notice={text,until:Date.now()+1800};
    state.chaosNotice=notice;
    setTimeout(()=>{if(g===state&&state.chaosNotice===notice){state.chaosNotice=null;if(!state.ended)render();}},1800);
  }
  function applyChaosCard(i,rank){
    const key=rank==='5'?'switch':rank==='7'?'shuffle':null;
    if(!key||!isChaos(key)||g.chaosUsed[i][key])return;
    const p=g.players[i];
    if(key==='switch'){
      // Next active opponent holding cards, in current play order.
      let target=next(i), attempts=0;while(target!==i&&!g.players[target].hand.length&&++attempts<g.players.length)target=next(target);
      if(target===i||!g.players[target]?.hand.length||!p.hand.length)return;
      const other=g.players[target],a=Math.floor(Math.random()*p.hand.length),b=Math.floor(Math.random()*other.hand.length);
      [p.hand[a],other.hand[b]]=[other.hand[b],p.hand[a]];sort(p.hand);sort(other.hand);
    }else{
      const players=g.players.filter(p=>!p.out&&p.hand.length);
      if(players.length<2)return;
      const pool=players.flatMap(p=>p.hand);
      for(let j=pool.length-1;j>0;j--){const k=Math.floor(Math.random()*(j+1));[pool[j],pool[k]]=[pool[k],pool[j]];}
      for(const player of players){player.hand=pool.splice(0,player.hand.length);sort(player.hand);}
    }
    g.chaosUsed[i][key]=true;sel=[];g.last+=' · '+key.toUpperCase();
    announceChaos(key==='switch'?cxText('SWITCH · Kortos sukeistos','SWITCH · Cards swapped','SWITCH · Карты обменены'):cxText('SHUFFLE · Rankos sumaišytos','SHUFFLE · Hands shuffled','SHUFFLE · Карты перемешаны'));
  }
  function seriesResultMarkup(x){
    if(x.kind==='showdown'){
      const status=x.status==='won'?cxText('SHOWDOWN LAIMĖTAS!','SHOWDOWN WON!','ПОБЕДА В SHOWDOWN!'):x.status==='lost'?cxText('SHOWDOWN PRALAIMĖTAS','SHOWDOWN LOST','ПОРАЖЕНИЕ В SHOWDOWN'):cxText('Kita partija · '+(x.rounds.length+1)+'/5','Next match · '+(x.rounds.length+1)+'/5','Следующий матч · '+(x.rounds.length+1)+'/5');
      const rounds=Array.from({length:5},(_,i)=>{const played=x.rounds[i], next=!played&&i===x.rounds.length&&x.status==='active';return `<span class="sdRound ${played?(played===1?'win':'loss'):next?'next':''}" aria-label="${i+1}">${played?(played===1?'✓':'×'):i+1}</span>`;}).join('');
      return `<section class="sdScore" data-no-i18n><h3>SHOWDOWN · BEST OF 5</h3><div class="sdScoreLine"><div><small>${cxText('TU','YOU','ВЫ')}</small><strong>${x.wins}</strong></div><b>:</b><div><small>${esc(g.players[1].name)}</small><strong>${x.losses}</strong></div></div><div class="sdRounds">${rounds}</div><div class="sdStatus">${status}</div></section>`;
    }
    const label=x.kind==='showdown'?`SHOWDOWN · ${x.wins} : ${x.losses}`:`KNOCKOUT · ${x.rounds.length}/3`;
    return `<div class="resultV2Achievement" data-no-i18n><span>${x.status==='won'?'🏆':'★'}</span><div><b>${label}</b><br>${x.status==='won'?cxText('Čempionas!','Champion!','Чемпион!'):x.status==='lost'?cxText('Serija baigta','Series ended','Серия завершена'):cxText('Kitas etapas atrakintas','Next round unlocked','Следующий этап открыт')}</div></div>`;
  }
  function settleSeries(rank){
    const kind=gameConfig.variant;if(!['showdown','knockout'].includes(kind))return null;
    const x=playerProfile.series?.[kind];if(!x||x.status!=='active'||x.rounds.length!==gameConfig.seriesRound)return null;
    x.rounds.push(rank);
    const wins=x.rounds.filter(v=>v===1).length,losses=x.rounds.length-wins;
    if(kind==='showdown'){if(wins>=3)x.status='won';else if(losses>=3)x.status='lost';}
    else if(g.eliminatedSeat===0)x.status='lost';else if(x.roster.length===2)x.status='won';else x.roster=x.roster.filter(v=>v!==g.eliminatedSeat);
    if(x.status==='won'){playerProfile.seriesTitles||={showdown:0,knockout:0};playerProfile.seriesTitles[kind]=(playerProfile.seriesTitles[kind]||0)+1;}
    saveProfile();return {kind,rounds:[...x.rounds],status:x.status,wins,losses};
  }
  function eventsPage(){
    quickPage('KARMA EVENTS',`<section class="seriesPage" data-no-i18n><p class="modeNotice">${cxText('Renginiai · bandomasis sezonas','Events · trial season','События · пробный сезон')}</p><div class="eventHero"><small>${cxText('AKTYVUS RENGINYS','ACTIVE EVENT','АКТИВНОЕ СОБЫТИЕ')}</small><h2>♛ KNOCKOUT</h2><p>${cxText('4 žaidėjai. 3 etapai. 1 čempionas.','4 players. 3 rounds. 1 champion.','4 игрока. 3 этапа. 1 чемпион.')}</p><button id="eventKnockout" type="button" class="action seriesWide">${cxText('Dalyvauti renginyje','Join event','Участвовать')}</button></div><h3>${cxText('Kuriami renginiai','Planned events','Планируемые события')}</h3>${modeCard('eventDuo','♠♠','duoGlyph','DUO CUP',cxText('Kuriama','Planned','В разработке'),true)}${modeCard('eventChaos','⤨','chaosGlyph','CHAOS WEEKEND',cxText('Kuriama','Planned','В разработке'),true)}${modeCard('eventExpress','ϟ','expressGlyph','EXPRESS CUP',cxText('Kuriama','Planned','В разработке'),true)}</section>`,'modeBack');
  }
  function seriesPage(kind){
    const x=playerProfile.series?.[kind], showdown=kind==='showdown',blocked=!!window.KarmaAccounts?.active();
    const rounds=x?.rounds||[],wins=rounds.filter(v=>v===1).length,losses=rounds.length-wins, status=x?.status||'new';
    const names=['Tu','Mantas','Ieva','Tomas'];names[0]=cxText('Tu','You','Вы');
    const roster=x?.roster||(showdown?[0,1]:[0,1,2,3]);
    quickPage('KARMA '+kind.toUpperCase(),`<section class="seriesPage" data-no-i18n><p class="modeNotice">${showdown?cxText('Dvikova iki 3 pergalių prieš tą patį varžovą.','First to 3 wins against the same opponent.','Дуэль до 3 побед против одного соперника.'):cxText('Po kiekvienos partijos iškrenta paskutinis žaidėjas.','The last player is eliminated after each round.','Последний игрок выбывает после каждого раунда.')}</p><div class="eventHero"><small>${status==='won'?cxText('ČEMPIONAS','CHAMPION','ЧЕМПИОН'):status==='lost'?cxText('BAIGTA','FINISHED','ЗАВЕРШЕНО'):showdown?'BEST OF 5':cxText('ETAPAS','ROUND','ЭТАП')+' '+Math.min(rounds.length+1,3)+'/3'}</small><h2>${showdown?wins+' : '+losses:roster.length+' → '+(roster.length===2?'1':roster.length-1)}</h2><p>${roster.map(i=>names[i]).join(' · ')}</p></div><div class="seriesRounds">${Array.from({length:showdown?5:3},(_,i)=>`<div><b>${i+1}</b><span>${rounds[i]?(rounds[i]===1?'✓':showdown?'×':rounds[i]+' '+cxText('vieta','place','место')):'—'}</span></div>`).join('')}</div><p class="modeNotice">${cxText('Nemokamos partijos · XP ir kreditai. Baigti etapai išsaugomi; neužbaigtas etapas pradedamas iš naujo.','Free matches · XP and credits. Completed rounds are saved; unfinished rounds restart.','Бесплатные матчи · XP и кредиты. Завершённые этапы сохраняются; незавершённый начинается заново.')}</p><div class="seriesCount">🏆 ${(showdown?cxText('Laimėtos dvikovos','Duels won','Выигранные дуэли'):cxText('Laimėti turnyrai','Series championships','Чемпионства'))}: ${playerProfile.seriesTitles?.[kind]||0}</div>${blocked?`<p>${cxText('Kol kas tik svečio režimu.','Guest mode only for now.','Пока только гостевой режим.')}</p>`:''}<button type="button" class="action seriesWide" id="seriesStart" data-series="${kind}" ${blocked?'disabled':''}>${status==='active'?(showdown?cxText('Tęsti SHOWDOWN','Continue SHOWDOWN','Продолжить SHOWDOWN'):cxText('Tęsti turnyrą','Continue series','Продолжить')):(showdown?cxText('Pradėti SHOWDOWN','Start SHOWDOWN','Начать SHOWDOWN'):cxText('Pradėti naują turnyrą','Start new series','Начать турнир'))}</button>${status==='active'?`<button class="action secondary seriesWide" id="seriesReset" data-series="${kind}">${(showdown?cxText('Nutraukti dvikovą','Abandon duel','Прервать дуэль'):cxText('Nutraukti turnyrą','Abandon series','Прервать турнир'))}</button>`:''}</section>`,showdown?'modeBack':'eventsBack');
  }
  function resetSeries(kind){if(!['showdown','knockout'].includes(kind)||window.KarmaAccounts?.active())return;if(playerProfile.series?.[kind]?.status==='active'){playerProfile.series[kind].status='lost';saveProfile();}seriesPage(kind);}
  function startSeries(kind){if(!['showdown','knockout'].includes(kind)||window.KarmaAccounts?.active())return;playerProfile.series||={};if(playerProfile.series[kind]?.status!=='active'){playerProfile.series[kind]={status:'active',rounds:[],roster:kind==='showdown'?[0,1]:[0,1,2,3]};saveProfile();}newGame({variant:kind,mode:'free'});}
  const modeNames = {classic:'Klasikinis',duo:'KARMA DUO',express:'KARMA EXPRESS',chaos:'KARMA CHAOS',adventure:'KARMA ADVENTURE'};
  function modeCard(id, glyph, css, name, desc, disabled=false) {
    return `<button type="button" class="modeChoice" id="${id}" ${disabled?'disabled':''}><span class="modeGlyph ${css}">${glyph}</span><span><b>${name}</b><small>${desc}</small></span><i>›</i></button>`;
  }
  function quickPage(title, body, backId) {
    showModal(title,body);
    el('modalBody').querySelector('.karmaScrollAck')?.remove();
    el('modal').classList.remove('scrollAckMode','singleActionModal');
    el('modalBtns').innerHTML = `<button class="karmaChoiceCancel" id="${backId}" type="button">Atgal</button>`;
  }
  function openQuickChoice() {
    selectedMode=null; selectedPlayers=opts.players;
    quickPage('Greitas žaidimas','<p class="karmaChoiceHelp">Pasirink žaidimo režimą.</p><div class="modeChoices">'+modeCard('quickClassic','♠','classicGlyph','Klasikinis','Pagrindinis KARMA režimas')+modeCard('quickDuo','♠♠','duoGlyph','KARMA DUO','2 prieš 2 · Komandinis žaidimas')+modeCard('quickExpress','ϟ','expressGlyph','KARMA EXPRESS','6 kortos · Trumpos partijos')+modeCard('quickChaos','⤨','chaosGlyph','KARMA CHAOS',cxText('Pasirenkamos chaoso taisyklės','Custom chaos rules','Правила хаоса'))+modeCard('quickShowdown','⚔','adventureGlyph','KARMA SHOWDOWN',cxText('Dvikova iki 3 pergalių','Duel · first to 3 wins','Дуэль до 3 побед'))+'</div><div class="eventEntry">'+modeCard('quickEvents','♛','adventureGlyph','KARMA EVENTS',cxText('Renginiai ir čempionatai','Events and tournaments','События и турниры'))+'</div>','closeM');
  }
  function openModeChoice(variant,confirmed=false) {
    selectedMode=variant; if(!confirmed)selectedPlayers=opts.players;
    if(variant==='chaos'&&!confirmed){chaosRulesPage();return;}
    if(variant==='adventure'){adventurePage();return;}
    const pending=!!variant, blocked=pending && !!window.KarmaAccounts?.active();
    const playerPicker=['express','chaos'].includes(variant)?`<label class="quickField" for="expressPlayers">Žaidėjų skaičius</label><select id="expressPlayers">${[2,3,4].map(n=>`<option value="${n}" ${n===selectedPlayers?'selected':''}>${n} žaidėjai</option>`).join('')}</select>`:'';
    quickPage(modeNames[variant||'classic'], `<div class="quickSetup"><h3>Prieš botus</h3>${variant==='chaos'?`<div class="chaosConfirmed" data-no-i18n>${selectedPlayers} ${cxText('žaidėjai','players','игрока')} · ${CHAOS_RULES.filter(r=>chaosSelection.includes(r[0])).map(r=>r[2]).join(' · ')}</div>`:playerPicker}<div class="modeChoices">${modeCard('quickFree','♠','classicGlyph','Žaisti nemokamai','XP · be žetonų įnašo',blocked)}${modeCard('quickStake','◆','expressGlyph','Žaisti dėl žetonų','XP · virtualių žetonų įnašas',blocked)}<div id="quickStakeReveal" class="quickStakeReveal" inert><div class="quickStakeClip"><div class="quickStakeInner"><div id="quickStakeContent"></div><button class="action quickStakeStart" id="stakeStart" type="button" disabled>Pradėti partiją</button></div></div></div></div>${blocked?'<p class="modeNotice">Nauji režimai kol kas veikia tik svečio režimu.</p>':''}<div class="quickOnlineSection"><div class="modeChoices">${!variant?modeCard('quickAdventure','♜','adventureGlyph','KARMA ADVENTURE',cxText('Karjera · 10 etapų','Career · 10 stages','Карьера · 10 этапов')):''}${modeCard('modeOnline','◎','duoGlyph','Žaidimas online',pending?'Dar nepasiekiama · reikalingas serverio atnaujinimas':'Žaisk su tikrais žaidėjais · nemokamai',pending)}</div></div><button class="action secondary tutorialLaunchBtn karmaPlayWide" data-kx-open="tutorial" type="button">Kaip žaisti</button></div>`, variant==='chaos'?'chaosRulesBack':'modeBack');
    const trigger=el('quickStake');
    trigger.setAttribute('aria-controls','quickStakeReveal');
    trigger.setAttribute('aria-expanded','false');
  }
  function toggleQuickStake() {
    const panel=el('quickStakeReveal'), trigger=el('quickStake');
    if (!panel || !trigger || trigger.disabled) return;
    const open=trigger.getAttribute('aria-expanded')!=='true';
    trigger.setAttribute('aria-expanded',String(open));
    panel.inert=!open;
    if (open) {
      stakeConfig=quickConfig();
      if (!validStake(chosenStake)) chosenStake=STAKES.find(v=>validStake(v)) || MIN_STAKE;
      renderStakeChooser();
      panel.classList.add('expanded');
      const reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      setTimeout(()=>{
        if (!panel.isConnected || !panel.classList.contains('expanded') || !el('modal').classList.contains('visible')) return;
        const body=el('modalBody'), target=trigger.getBoundingClientRect().top-body.getBoundingClientRect().top+body.scrollTop-6;
        if (panel.getBoundingClientRect().bottom>body.getBoundingClientRect().bottom) body.scrollTo({top:Math.max(0,target),behavior:reduce?'auto':'smooth'});
      },reduce?0:280);
    } else panel.classList.remove('expanded');
  }
  function quickConfig() {
    selectedPlayers=Number(el('expressPlayers')?.value || selectedPlayers);
    return {variant:selectedMode,players:selectedMode==='duo'?4:selectedMode?selectedPlayers:opts.players,fromQuick:true,chaos:selectedMode==='chaos'?[...chaosSelection]:[]};
  }
  function showPile() {
    if (pendingSpecial) return;
    if (!g || !g.pile.length) {
      toast('Krūva tuščia');
      return;
    }
    const cards = g.pile
      .map(
        (c, idx) =>
          `<div class="playing ${red(c.s) ? 'red' : ''}"><span class="corner">${esc(c.r)}${esc(c.s)}</span><span class="centerSuit">${esc(c.s)}</span><span class="lowcorner">${esc(c.r)}${esc(c.s)}</span></div>`,
      )
      .join('');
    showModal(
      'Krūvos peržiūra',
      `<p class="pileMeta">Apačia → viršus. Iš viso <b>${g.pile.length}</b> kortų.</p><div class="pilePreview">${cards}</div><p class="pileHint">Paskutinė korta tinklelyje yra dabartinis krūvos viršus.</p>`,
      'pile',
    );
  }
  function rules() {
    showModal(
      'Kaip žaisti?',
      `<p>Kiekvienam žaidėjui: <b>3 užverstos</b>, virš jų <b>3 atverstos</b> ir <b>3 rankoje</b>. Tikslas – nelikti paskutiniam su kortomis.</p><div class="rule">♠ Meti tokią pačią arba stipresnę kortą. <b>Vieną kortą</b> gali mesti ant bet kurios tinkamos kortos. <b>Dvi vienodas</b> gali mesti tik ant viršuje gulinčios tokios pačios kortos. <b>Tris vienodas</b> gali mesti iš karto, net jei viršuje kitos vertės korta (vis tiek turi teisėtai ją permušti). <b>Keturias vienodas</b> gali mesti iš karto – krūva užverčiama ir eina kitas žaidėjas. Krūva užverčiama ir tada, kai keturios vienodos susidaro per kelis ėjimus.</div><div class="rule"><b>2</b> – metama ant bet ko; po jos vėl galima bet kuri korta.<br><b>3</b> – parodai kortą; kitas žaidėjas pasiima esamą krūvą ir praleidžia ėjimą. Jei krūva tuščia, tik praleidžia ėjimą.<br><b>10</b> – užverčia visą krūvą.<br><b>4 vienodos iš eilės</b> – užverčia visą krūvą.</div><div class="rule">Gali <b>savo noru pasiimti krūvą</b> net turėdamas tinkamą kortą. Kai nelieka kaladės ir rankos kortų, žaidi po vieną pasirinktą <b>atverstą</b>. Jei netinka – pasirinkta korta ir visa krūva grįžta į ranką. Vėliau aklai atverti <b>užverstas</b> po vieną, <b>tik per savo ėjimą</b>; tada eina kiti žaidėjai, kol vėl ateina tavo eilė. Jei užversta korta netinka, <b>ją trumpam pamatai tik tu</b>; priešininkams kortos vertė nerodoma, o krūva grįžta į tavo ranką.</div><p><b>Ėjimo laikas – 10 sek.</b> Laikui pasibaigus, automatiškai pasiimama krūva. Jei ji tuščia, iš kaladės į ranką paimama viena papildoma korta. Jei tuščia ir kaladė, ėjimas praleidžiamas. Specialių kortų animacijų metu laikas neskaičiuojamas.</p><p>Specialios kortos <b>2, 3 ir 10</b> trumpai paryškinamos prieš tęsiant žaidimą. Prieš botus <b>pergalę gauni iškart, kai atsikratai visų savo kortų</b>. Pagal nutylėjimą po ėjimo papildoma ranka iki 3 kortų, kol yra kaladė. Dėl šios taisyklės galėsim nuspręsti atskirai.</p><p><b>Papildomos galios:</b> už 1 kreditą gali 4,5 sek. peržiūrėti vieno pasirinkto priešininko ranką, už 3 kreditus – visų aktyvių priešininkų rankas. Pradžioje yra 10 peržiūros kreditų, jų likutis išlieka tarp partijų. Užverstos kortos neatskleidžiamos. Galias galima naudoti bet kuriuo aktyvios partijos momentu; per peržiūrą trumpam sustoja einamojo ėjimo laikmatis. Tikrų mokėjimų nėra.</p>`,
    );
  }
  function settings() {
    showModal(
      'Žaidimo nustatymai',
      `<button class="kaBtn kxLaunch" type="button" data-kx-open="tutorial">Interaktyvus apmokymas</button><label for="playersN">Žaidėjų skaičius</label><select id="playersN"><option value="2">2 žaidėjai</option><option value="3">3 žaidėjai</option><option value="4">4 žaidėjai</option></select><label><input type="checkbox" id="refillN" style="accent-color:#e3c48c"> Papildyti ranką iki 3 kortų, kol yra kaladė</label><p>Išjungus rankos papildymą, likusios neišdalintos kortos nenaudojamos.</p><label><input type="checkbox" id="equalN" style="accent-color:#e3c48c"> Leisti mesti vienodos vertės kortą</label><label><input type="checkbox" id="animN" style="accent-color:#e3c48c"> Kortų animacijos</label><p>Animacijos laikinai sustabdo 10 sekundžių laikmatį.</p><p>Nustatymai taikomi naujam žaidimui. Taikoma žaidžiant prieš kompiuterinius varžovus.</p>`,
      'settings',
    );
    el('playersN').value = opts.players;
    el('refillN').checked = opts.refill;
    el('equalN').checked = opts.allowEqual;
    el('animN').checked = opts.animations;
    window.KarmaExperience?.settings();
  }
  function abandonLocalGame() {
    if (!g || g.ended || !el('game').classList.contains('on')) return;
    if (gameConfig.mode==='stake' && !g.profileRecorded && !window.KarmaAccounts?.active()) {
      const p=playerProfile, rank=g.players.length, stake=gameConfig.stake;
      g.profileRecorded=true;
      p.stats.forfeits=(p.stats.forfeits||0)+1;
      p.stats.matches++; p.stats.places[rank-1]++; p.stats.streak=0; p.stats.totalProfit-=stake;
      p.modeStats ||= normalizeModeStats(null,p.history);
      addModeResult(p.modeStats,gameConfig.variant,rank,-stake);
      p.history.unshift({rank,players:g.players.length,mode:'stake',variant:gameConfig.variant||null,stake,payout:0,time:Date.now(),forfeited:true});
      p.history=p.history.slice(0,20);
      saveProfile();
    }
    g.ended=true; // prevent any stale action from settling an abandoned game
  }
  function menu(force = false) {
    if (!force && g && !g.ended && gameConfig.mode === 'stake') {
      showQuitConfirm('menu');
      return;
    }
    abandonLocalGame();
    window.KarmaExperience?.silence();
    cancelPower(false);
    cancelMotion();
    stopTurnClock();
    gameEpoch++;
    clearTimeout(turnTimeout);
    cancelPrivateReveal();
    cancelSpecial();
    closeHand();
    el('game').classList.remove('on');
    el('menu').classList.add('on');
    closeModal();
    paintWallet();
    paintCommunityMenu();
  }
  document.addEventListener('change', e => {
    if (e.target.id !== 'collectionRarityFilter' || profileTab !== 'shop') return;
    rarityFilter = COLLECTION_RARITIES.includes(e.target.value) ? e.target.value : 'all';
    switchProfileTab('shop');
    el('collectionRarityFilter')?.focus({preventScroll:true});
  });
  el('skinPreviewClose').addEventListener('click', closeSkinPreview);
  el('skinPreviewDialog').addEventListener('click', (e) => {
    if (e.target === el('skinPreviewDialog')) closeSkinPreview();
  });
  document.addEventListener('click', (e) => {
    if (e.target.closest('button')) return;
    const card = e.target.closest('.collectionCard');
    const trigger = card?.querySelector('[data-skin-preview]');
    if (trigger) openSkinPreview(trigger.dataset.skinPreview, trigger.dataset.previewType);
  });
  document.addEventListener('click', (e) => {
    const btn = e.target.closest('button');
    if (!btn) return;
    if(btn.hasAttribute('data-adventure-stage')){const stage=Number(btn.dataset.adventureStage);if(Number.isInteger(stage)&&stage>=0&&stage<ADVENTURE.length&&stage<=(playerProfile.adventureDone||0))newGame({variant:'adventure',stage,mode:'free'});return;}
    if (btn.hasAttribute('data-skin-preview')) {
      openSkinPreview(btn.dataset.skinPreview, btn.dataset.previewType);
      return;
    }
    if (btn.hasAttribute('data-claim-quest')) {
      claimDaily(btn.dataset.claimQuest);
      return;
    }
    if (btn.hasAttribute('data-remove-friend')) {
      removeFriend(btn.dataset.removeFriend);
      return;
    }
    if (btn.hasAttribute('data-profile-ranked-online')) {
      closeModal();
      window.TrojkeOnline?.openRanked?.();
      return;
    }
    if(btn.hasAttribute('data-stats-mode')){
      const mode=btn.dataset.statsMode;
      if(['all',...MODE_STAT_KEYS].includes(mode)){statsMode=mode;switchProfileTab('stats');}
      return;
    }
    if (btn.hasAttribute('data-profile-tab')) {
      if (btn.dataset.profileTab !== profileTab) rememberProfile();
      switchProfileTab(btn.dataset.profileTab);
      return;
    }
    if (btn.hasAttribute('data-equip-type')) {
      equipCosmetic(btn.dataset.equipType, btn.dataset.equipValue);
      return;
    }
    if (btn.hasAttribute('data-wallet-purchase')) {
      const type = btn.dataset.walletPurchase;
      modalBackTrail.push(() => openWalletChoice(type));
      openShopFocused(type);
      return;
    }
    if (btn.hasAttribute('data-collection-tab')) {
      if (btn.dataset.collectionTab === 'owned') { switchProfileTab('inventory'); return; }
      collectionTab = btn.dataset.collectionTab;
      rarityFilter = 'all';
      switchProfileTab('shop');
      const anchor = el('modal').querySelector('[data-shop-content]'),
        body = el('modalBody');
      if (body) {
        body.scrollTop = 0;
      }
      return;
    }
    if (btn.hasAttribute('data-buy-skin')) {
      buyCosmetic(
        btn.dataset.buySkin,
        btn.hasAttribute('data-offer-day') ? Number(btn.dataset.offerDay) : null,
      );
      return;
    }
    if (btn.hasAttribute('data-topup-pack')) {
      rememberProfile();
      openTopupPreview(btn.dataset.topupPack);
      return;
    }
    if (btn.hasAttribute('data-avatar')) {
      setProfileAvatar(btn.dataset.avatar);
      return;
    }
    if (btn.hasAttribute('data-profile-frame')) {
      setProfileFrame(btn.dataset.profileFrame);
      return;
    }
    if (motionBusy && ['play', 'drawerPlay', 'pickup', 'openHand'].includes(btn.id)) return;
    if (btn.hasAttribute('data-stake')) {
      const v = Number(btn.dataset.stake);
      if (STAKES.includes(v) && v <= wallet.bank) {
        chosenStake = v;
        renderStakeChooser();
      }
      return;
    }
    if (btn.hasAttribute('data-power-target')) {
      powerReveal([Number(btn.dataset.powerTarget)], 1);
      return;
    }
    if (btn.hasAttribute('data-zone')) {
      clickCard(btn.dataset.zone, Number(btn.dataset.index));
      return;
    }
    switch (btn.id) {
      case 'confirmTopup':
        confirmTopup();
        break;
      case 'backToShop':
        backModal();
        break;
      case 'powerOne':
        powerOpen('one');
        break;
      case 'powerAll':
        powerOpen('all');
        break;
      case 'powerClose':
        cancelPower(true);
        break;
      case 'quick':
        openQuickChoice();
        break;
      case 'quickClassic': openModeChoice(null); break;
      case 'modeOnline': if (!selectedMode) { closeModal(); el('multiplayer').click(); } break;
      case 'stakeBackQuick': openModeChoice(selectedMode); break;
      case 'quickDuo': openModeChoice('duo'); break;
      case 'quickExpress': openModeChoice('express'); break;
      case 'quickChaos': openModeChoice('chaos'); break;
      case 'quickAdventure': adventurePage(); break;
      case 'adventureBack': openModeChoice(null); break;
      case 'quickShowdown': seriesPage('showdown'); break;
      case 'quickEvents': case 'eventsBack': eventsPage(); break;
      case 'eventKnockout': seriesPage('knockout'); break;
      case 'seriesStart': startSeries(btn.dataset.series); break;
      case 'seriesReset': resetSeries(btn.dataset.series); break;
      case 'chaosRulesBack': chaosRulesPage(); break;
      case 'chaosConfirm': if(chaosSelection.length){selectedPlayers=Number(el('expressPlayers').value);openModeChoice('chaos',true);} break;
      case 'chaosRandom': {const bag=CHAOS_RULES.map(x=>x[0]);for(let i=bag.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[bag[i],bag[j]]=[bag[j],bag[i]];}chaosSelection=bag.slice(0,2);document.querySelectorAll('[data-chaos-rule]').forEach(x=>x.checked=chaosSelection.includes(x.dataset.chaosRule));if(el('chaosConfirm'))el('chaosConfirm').disabled=!chaosSelection.length;break;}
      case 'modeBack': openQuickChoice(); break;
      case 'quickFree':
        newGame({ ...quickConfig(), mode: 'free', stake: 0 });
        break;
      case 'quickStake':
        toggleQuickStake();
        break;
      case 'karmaShop':
        openShopSkins();
        break;
      case 'navOnlineChoice':
        closeModal();
        el('multiplayer').click();
        break;
      case 'bankPlus':
        openWalletChoice('bank');
        break;
      case 'creditsPlus':
        openWalletChoice('credits');
        break;
      case 'dailyQuests':
        openDailyQuests();
        break;
      case 'friendsList':
        openFriends();
        break;
      case 'openProfile':
        openProfile();
        break;
      case 'kaProfileOpen':
        window.KarmaAccounts?.open();
        break;
      case 'editProfileName':
        toggleProfileNameEdit(true);
        break;
      case 'cancelProfileName':
        toggleProfileNameEdit(false);
        break;
      case 'editProfileAvatar':
        toggleProfileAvatarPicker();
        break;
      case 'closeProfileAvatars':
        toggleProfileAvatarPicker(false);
        break;
      case 'saveProfileName':
        saveProfileName();
        break;
      case 'menuWallet':
        walletInfo();
        break;
      case 'stakeGame':
        openStakeChooser();
        break;
      case 'stakeStart': {
        if (el('quickStakeReveal') && !el('quickStakeReveal').classList.contains('expanded')) break;
        const stake = Math.floor(Number(chosenStake));
        if (validStake(stake)) newGame({ ...stakeConfig, mode: 'stake', stake });
        else toast('Įrašyk tinkamą įnašą');
        break;
      }
      case 'stayGame':
        closeModal();
        break;
      case 'confirmQuit': {
        const kind = btn.dataset.action;
        closeModal();
        if (kind === 'menu') menu(true);
        else { const previous={...gameConfig,fromQuick:false}; menu(true); openStakeChooser(previous); }
        break;
      }
      case 'openHand':
        openHand();
        break;
      case 'closeHand':
      case 'drawerClose':
      case 'handShade':
        closeHand();
        break;
      case 'drawerPlay':
        if (sel.length) move(0, 'hand', null, [...sel]);
        break;
      case 'back':
        menu();
        break;
      case 'restart':
        showQuitConfirm('restart');
        break;
      case 'menuRules':
        rules();
        break;
      case 'settings':
        settings();
        break;
      case 'multiplayer':
        window.TrojkeOnline?.open();
        break;
      case 'play':
        if (sel.length) move(0, 'hand', null, [...sel]);
        break;
      case 'pickup':
        if (g && !g.ended && !privateReveal && g.turn === 0 && g.pile.length) transferPile(0);
        break;
      case 'pile':
        showPile();
        break;
      case 'modalBack':
        backModal();
        break;
      case 'modalCloseX':
      case 'closeM':
        closeModal();
        break;
      case 'saveSettings':
        window.KarmaExperience?.saveSettings();
        Object.assign(opts, {
          players: Number(el('playersN').value),
          refill: el('refillN').checked,
          allowEqual: el('equalN').checked,
          animations: el('animN').checked,
        });
        closeModal();
        toast(saveRulePrefs() ? 'Nustatymai išsaugoti' : 'Nustatymai galios iki puslapio uždarymo.');
        break;
      case 'again':
        if(gameConfig.variant==='showdown'&&playerProfile.series?.showdown?.status==='active'){menu(true);startSeries('showdown');break;}
        if(['showdown','knockout'].includes(gameConfig.variant)){const k=gameConfig.variant;menu(true);seriesPage(k);break;}
        if(gameConfig.variant==='adventure' && g.ended && playerProfile.adventureDone>gameConfig.stage){menu(true);adventurePage();break;}
        if (gameConfig.mode === 'stake') openStakeChooser(gameConfig);
        else newGame(gameConfig.variant ? gameConfig : { mode: 'free' });
        break;
      case 'home':
        menu(true);
        break;
    }
  });
  function repaintProfileRankedTab() {
    if (
      profileTab !== 'ranked' ||
      !el('modal').classList.contains('visible') ||
      !el('modal').classList.contains('profileModal')
    )
      return;
    const spot = el('profileTabContent');
    if (spot) spot.innerHTML = profileRankedDashboard();
  }
  window.addEventListener('karma-ranked-profile-updated', repaintProfileRankedTab);
  window.addEventListener('karma-language-changed', repaintProfileRankedTab);
  document.addEventListener('submit', (e) => {
    if (e.target && e.target.id === 'addFriendForm') {
      e.preventDefault();
      addFriend();
    }
  });
  document.addEventListener('change', (e) => {
    if(e.target?.matches('[data-chaos-rule]')){chaosSelection=Array.from(document.querySelectorAll('[data-chaos-rule]:checked')).map(x=>x.dataset.chaosRule);if(el('chaosConfirm'))el('chaosConfirm').disabled=!chaosSelection.length;return;}
    if (e.target?.id !== 'expressPlayers') return;
    selectedPlayers=Number(e.target.value);
    if (el('quickStakeReveal')?.classList.contains('expanded')) {
      stakeConfig=quickConfig();
      renderStakeChooser();
    }
  });
  document.addEventListener('input', (e) => {
    if (!(e.target && e.target.id === 'customStake')) return;
    const raw = String(e.target.value).replace(/[^0-9]/g, '');
    if (raw !== e.target.value) e.target.value = raw;
    chosenStake = raw === '' ? NaN : Number(raw);
    e.target.setAttribute('aria-invalid', String(raw !== '' && !validStake(chosenStake)));
    const customWrap = e.target.closest('.stakeCustom');
    if (customWrap) customWrap.classList.add('selected');
    document.querySelectorAll('.stakeOption').forEach((btn) => btn.classList.remove('selected'));
    const valid = validStake(chosenStake);
    const base = valid ? chosenStake : 0,
      n = stakeConfig.variant === 'duo' ? 4 : stakeConfig.players || opts.players,
      pool = base * n;
    const payoutRows = (stakeConfig.variant === 'duo' ? [200,0] : PAYOUTS[n])
      .map(
        (r, i) =>
          `<tr><td>${stakeConfig.variant === 'duo' ? (i===0?'Komandos pergalė':'Komandos pralaimėjimas') : ['🥇', '🥈', '🥉', '4.'][i]+' '+(i+1)+' vieta'}</td><td>${gamePayout(i + 1, n, base, stakeConfig.variant || null)} ◆ ${r === 0 ? '(−100%)' : '(' + (r > 100 ? '+' : '') + (r - 100) + '%)'}</td></tr>`,
      )
      .join('');
    const payouts = el('stakePayouts');
    if (payouts)
      payouts.innerHTML = valid ? payoutRows : '<tr><td colspan="2">Įrašyk tinkamą įnašą</td></tr>';
    const poolLabel = el('stakePoolLabel');
    if (poolLabel) poolLabel.textContent = valid ? `Prizų fondas (${n} × ${base})` : 'Prizų fondas';
    const poolValue = el('stakePoolValue');
    if (poolValue) poolValue.textContent = valid ? `◆ ${pool.toLocaleString('lt-LT')}` : '—';
    const startBtn = el('stakeStart');
    if (startBtn) startBtn.disabled = !valid;
  });
  el('handShade').addEventListener('click', closeHand);
  document.addEventListener('keydown', (e) => {
    if (e.target?.id === 'profileNameInput') {
      if (e.key === 'Enter') {
        e.preventDefault();
        saveProfileName();
        return;
      }
      if (e.key === 'Escape') {
        e.preventDefault();
        toggleProfileNameEdit(false);
        return;
      }
    }
    if (e.key === 'Escape' && powerState) cancelPower(true);
  });
  window.addEventListener('resize', () => {
    if (g && el('game').classList.contains('on') && !window.KarmaCards?.isDealing(el('game'))) {
      const n = el('hand').querySelectorAll(':scope > .playing').length;
      fitHand(n);
      window.KarmaCards?.layout(el('hand'), n);
    }
  });
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && turnClockState) paintTurnClock();
  });
  paintWallet();
  paintProfileMini();
  paintCommunityMenu();

  function setCreditsFromOnline(value) {
    if (window.KarmaAccounts?.active()) return false;
    const n = Number(value);
    if (!Number.isSafeInteger(n) || n < 0 || n > wallet.credits) return false;
    wallet.credits = n;
    powerCoins = n;
    saveWallet();
    return true;
  }
  function recordOnlineMatch(place, players, code, ranked = false) {
    if (window.KarmaAccounts?.active()) return { gained: 0 };
    if (![2,3,4].includes(players) || !Number.isInteger(place) || place < 1 || place > players) return { gained: 0 };
    if (ranked) {
      playerProfile.history.unshift({
        rank: place,
        players,
        mode: 'ranked',
        stake: 0,
        payout: 0,
        time: Date.now(),
      });
      playerProfile.history = playerProfile.history.slice(0, 20);
      saveProfile();
      return { gained: 0 };
    }
    const p = playerProfile,
      s = p.stats,
      oldXp = p.xp,
      oldLevel = levelInfo(oldXp).level;
    s.matches++;
    s.places[place - 1] = (s.places[place - 1] || 0) + 1;
    if (place === 1) {
      s.wins++;
      s.streak++;
      s.bestStreak = Math.max(s.bestStreak, s.streak);
    } else s.streak = 0;
    const bonus = place === 1 && s.streak === 3 ? 40 : 0,
      gained = 20 + ([50, 30, 15, 0][place - 1] || 0) + bonus;
    p.xp += gained;
    p.modeStats ||= normalizeModeStats(null,p.history);
    addModeResult(p.modeStats,'classic',place);
    p.history.unshift({ rank: place, players, mode: 'online', stake: 0, payout: 0, time: Date.now() });
    p.history = p.history.slice(0, 20);
    for (const a of PROFILE_ACHIEVEMENTS) if (a.test(s) && !p.unlocked.includes(a.id)) p.unlocked.push(a.id);
    saveProfile();
    dailyAdvance('matches');
    if (place === 1) dailyAdvance('wins');
    return { gained, oldXp, newXp: p.xp, oldLevel, newLevel: levelInfo(p.xp).level };
  }
  function offlineGesture(node) {
    if (
      !g ||
      g.ended ||
      g.turn !== 0 ||
      motionBusy ||
      privateReveal ||
      pendingSpecial ||
      powerState ||
      !el('game').classList.contains('on')
    )
      return null;
    const zone = node.dataset.zone,
      j = Number(node.dataset.index),
      p = g.players[0],
      c = p[zone]?.[j];
    if (!c || (zone === 'hand' && !can(c))) return null;
    const epoch = gameEpoch,
      moves = g.moves,
      id = c.id;
    return () => {
      if (
        !g ||
        gameEpoch !== epoch ||
        g.moves !== moves ||
        g.turn !== 0 ||
        g.ended ||
        motionBusy ||
        privateReveal ||
        pendingSpecial ||
        powerState ||
        !el('game').classList.contains('on')
      )
        return false;
      if (zone === 'hand') {
        if (!g.players[0].hand.some((x) => x.id === id)) return false;
        const ids = sel.includes(id) ? [...sel] : [id];
        if (!groupAllowed(ids.map((x) => g.players[0].hand.find((y) => y.id === x)))) {
          toast('Šių kortų mesti negalima');
          return false;
        }
        move(0, 'hand', null, ids);
      } else {
        if (g.players[0][zone]?.[j]?.id !== id) return false;
        move(0, zone, j);
      }
      return true;
    };
  }
  window.KarmaPlayerLocal = {
    done: () => !!playerProfile.tutorialDone,
    grant: (key, r) => {
      if (
        !window.KARMA_LOCAL_PREVIEW ||
        window.KARMA_ACCOUNTS_HOSTED ||
        window.KarmaAccounts?.active() ||
        (playerProfile.codeClaims || []).includes(key)
      )
        return false;
      const bank = r.bank || 0,
        credits = r.credits || 0;
      if (
        !Number.isSafeInteger(bank) ||
        !Number.isSafeInteger(credits) ||
        bank < 0 ||
        credits < 0 ||
        wallet.bank + bank > 1000000000 ||
        wallet.credits + credits > 1000000 ||
        (r.skin &&
          !PROFILE_STORE.some((x) => x.id === r.skin) &&
          !['avatar:A09', 'title:pass-legacy', 'title:pass-royal'].includes(r.skin))
      )
        return false;
      playerProfile.codeClaims = [...(playerProfile.codeClaims || []), key];
      if (key === 'TUTORIAL') playerProfile.tutorialDone = true;
      if (r.skin?.startsWith('avatar:') || r.skin?.startsWith('title:')) {
        const k = r.skin.startsWith('avatar:') ? 'passAvatars' : 'passTitles';
        playerProfile[k] = Array.from(new Set([...(playerProfile[k] || []), r.skin.split(':')[1]]));
      } else if (r.skin)
        playerProfile.purchasedSkins = Array.from(new Set([...playerProfile.purchasedSkins, r.skin]));
      wallet.bank += bank;
      wallet.credits += credits;
      powerCoins = wallet.credits;
      saveWallet();
      saveProfile();
      return true;
    },
  };
  window.KarmaPassLocal = {
    get: () => playerProfile.pass,
    put: (state) => {
      if (window.KARMA_ACCOUNTS_HOSTED || window.KarmaAccounts?.active()) return false;
      playerProfile.pass = state;
      saveProfile();
      return true;
    },
    reward: (state, reward) => {
      if (window.KARMA_ACCOUNTS_HOSTED || window.KarmaAccounts?.active()) return false;
      playerProfile.pass = state;
      if (reward.type === 'bank') wallet.bank += reward.value;
      else if (reward.type === 'credits') wallet.credits += reward.value;
      else {
        const k =
          reward.type === 'skin' ? 'purchasedSkins' : reward.type === 'avatar' ? 'passAvatars' : 'passTitles';
        playerProfile[k] = Array.from(new Set([...(playerProfile[k] || []), reward.value]));
      }
      powerCoins = wallet.credits;
      saveWallet();
      saveProfile();
      return true;
    },
    admin: (bank, credits, skin) => {
      if (
        !window.KARMA_LOCAL_PREVIEW ||
        window.KARMA_ACCOUNTS_HOSTED ||
        window.KarmaAccounts?.active() ||
        !Number.isSafeInteger(bank) ||
        !Number.isSafeInteger(credits) ||
        bank < 0 ||
        bank > 1000000 ||
        credits < 0 ||
        credits > 10000 ||
        wallet.bank + bank > 1000000000 ||
        wallet.credits + credits > 1000000
      )
        return false;
      const ids =
        skin === 'all'
          ? PROFILE_STORE.map((x) => x.id)
          : skin && PROFILE_STORE.some((x) => x.id === skin)
            ? [skin]
            : [];
      wallet.bank += bank;
      wallet.credits += credits;
      powerCoins = wallet.credits;
      playerProfile.purchasedSkins = Array.from(new Set([...playerProfile.purchasedSkins, ...ids]));
      saveWallet();
      saveProfile();
      return true;
    },
  };
  window.TrojkeDemo = {
    notify: toast,
    applyAccount: (a) => {
      playerProfile = JSON.parse(JSON.stringify(a.profile));
      wallet = { ...a.wallet };
      powerCoins = wallet.credits;
      if (a.daily) dailyState = JSON.parse(JSON.stringify(a.daily));
      paintWallet();
      paintProfileMini();
      paintCommunityMenu();
    },
    prepareGesture: offlineGesture,
    getDaily: () => JSON.parse(JSON.stringify(ensureDaily())),
    getFriends: () => localFriends.map((f) => ({ ...f })),
    openDailyQuests,
    openFriends,
    claimDaily,
    dailyAdvance,
    equipCosmetic,
    buyCosmetic,
    getRewards: () => PROFILE_REWARDS.map((r) => ({ ...r })),
    getStore: () => PROFILE_STORE.map((r) => ({ ...r })),
    getCases: caseStatus,
    openEarnedCase,
    getAchievements: () => PROFILE_ACHIEVEMENTS.map(({ id, title }) => ({ id, title })),
    getProfile: () => JSON.parse(JSON.stringify(playerProfile)),
    getLevelInfo: () => levelInfo(playerProfile.xp),
    openProfile,
    recordMatchProfile,
    newGame,
    gamePayout,
    getWallet: () => ({ ...wallet }),
    grantGuestReward: (r) => {
      if (
        window.KarmaAccounts?.active() ||
        !el('menu').classList.contains('on') ||
        !r ||
        !Number.isSafeInteger(r.bank) ||
        !Number.isSafeInteger(r.credits) ||
        r.bank < 0 ||
        r.credits < 0 ||
        r.bank > 2000 ||
        r.credits > 3
      )
        return false;
      wallet.bank += r.bank;
      wallet.credits += r.credits;
      powerCoins = wallet.credits;
      saveWallet();
      return true;
    },
    setCreditsFromOnline,
    recordOnlineMatch,
    getGameConfig: () => ({ ...gameConfig }),
    getSettlementSerial: () => settlementSerial,
    finishCheck,
    openStakeChooser,
    getState: () => g,
    play: move,
    settings: opts,
    render,
    openHand,
    closeHand,
    groupAllowed,
    getPrivateReveal: () => privateReveal,
    getPendingSpecial: () => pendingSpecial,
    showPile,
    getTurnClock: () =>
      turnClockState && {
        key: turnClockState.key,
        remainingMs: Math.max(0, turnClockState.deadline - performance.now()),
      },
    getAnimationState: () => ({ busy: motionBusy, serial: motionSerial }),
    getPowerState: () => ({ coins: powerCoins, state: powerState }),
    powerOpen,
  };
  const startGuard = document.getElementById('scriptWarning');
  if (startGuard) startGuard.remove();
})();
