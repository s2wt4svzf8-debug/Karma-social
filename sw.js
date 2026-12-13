const CACHE = 'karma-v110-rc2-server';
const ASSETS = [
  "./dialog-back.css?v=1.1.0-rc2",
  "./dialog-back.js?v=1.1.0-rc2",
  "./workshop.js?v=1.1.0-rc2",
  "./workshop.css?v=1.1.0-rc2",
  "./assets/cases/classic-motion.webp",
  "./assets/cases/royal-motion.webp",
  "./assets/cases/legendary-motion.webp",
  "./assets/cases/joker-motion.webp",

  "./assets/cases/classic-lid-outer.webp",
  "./assets/cases/classic-lid-inner.webp",
  "./assets/cases/classic-base-closed.webp",
  "./assets/cases/classic-base-open.webp",
  "./assets/cases/royal-lid-outer.webp",
  "./assets/cases/royal-lid-inner.webp",
  "./assets/cases/royal-base-closed.webp",
  "./assets/cases/royal-base-open.webp",
  "./assets/cases/legendary-lid-outer.webp",
  "./assets/cases/legendary-lid-inner.webp",
  "./assets/cases/legendary-base-closed.webp",
  "./assets/cases/legendary-base-open.webp",
  "./assets/cases/joker-lid-outer.webp",
  "./assets/cases/joker-lid-inner.webp",
  "./assets/cases/joker-base-closed.webp",
  "./assets/cases/joker-base-open.webp",

  "./cases.js?v=1.1.0-rc2",
  "./cases.css?v=1.1.0-rc2",
  "./case-catalog.js?v=1.1.0-rc2",
  "./cases-skins.css?v=1.1.0-rc2",
  "./assets/cases/classic-closed.webp",
  "./assets/cases/classic-open.webp",
  "./assets/cases/royal-closed.webp",
  "./assets/cases/royal-open.webp",
  "./assets/cases/legendary-closed.webp",
  "./assets/cases/legendary-open.webp",
  "./assets/cases/joker-closed.webp",
  "./assets/cases/joker-open.webp",
  "./assets/cards/moonlit-vault.svg",
  "./assets/tables/moonlit-vault.svg",
  "./assets/cards/violet-court.svg",
  "./assets/tables/violet-court.svg",
  "./assets/cards/gilded-eclipse.svg",
  "./assets/tables/gilded-eclipse.svg",
  "./assets/cards/infernal-jester.svg",
  "./assets/tables/infernal-jester.svg",

  "./assets/emotes/laugh.webp?v=1.0.30.6",
  "./assets/emotes/cool.webp?v=1.0.30.6",
  "./assets/emotes/move.webp?v=1.0.30.6",
  "./assets/emotes/nice.webp?v=1.0.30.6",
  "./assets/emotes/smug.webp?v=1.0.30.6",
  "./assets/emotes/clap.webp?v=1.0.30.6",
  "./assets/emotes/thanks.webp?v=1.0.30.6",
  "./assets/emotes/love.webp?v=1.0.30.6",
  "./assets/emotes/kiss.webp?v=1.0.30.6",
  "./assets/emotes/gift.webp?v=1.0.30.6",
  "./assets/emotes/wow.webp?v=1.0.30.6",
  "./assets/emotes/tearlaugh.webp?v=1.0.30.6",
  "./assets/emotes/angry.webp?v=1.0.30.6",
  "./assets/emotes/sad.webp?v=1.0.30.6",
  "./assets/emotes/oops.webp?v=1.0.30.6",
  "./assets/emotes/think.webp?v=1.0.30.6",
  "./assets/emotes/luck.webp?v=1.0.30.6",
  "./assets/emotes/gg.webp?v=1.0.30.6",
  "./assets/emotes/special2.webp?v=1.0.30.6",
  "./assets/emotes/special3.webp?v=1.0.30.6",
  "./assets/emotes/special10.webp?v=1.0.30.6",
  "./assets/emotes/sleepy.webp?v=1.0.30.6",
  "./assets/emotes/nervous.webp?v=1.0.30.6",
  "./assets/emotes/cheer.webp?v=1.0.30.6",
  "./assets/emotes/fire.webp?v=1.0.30.6",

  "./cosmetics.css?v=1.1.0-rc2",
  "./assets/tables/linen.svg",
  "./assets/cards/linen.svg",
  "./assets/tables/cobalt.svg",
  "./assets/cards/cobalt.svg",
  "./assets/tables/crimson-empire.svg",
  "./assets/cards/crimson-empire.svg",
  "./assets/tables/emerald-dynasty.svg",
  "./assets/cards/emerald-dynasty.svg",
  "./assets/tables/frozen-kingdom.svg",
  "./assets/cards/frozen-kingdom.svg",
  "./assets/tables/royal-obsidian.svg",
  "./assets/cards/royal-obsidian.svg",
  "./assets/tables/astral-universe.svg",
  "./assets/cards/astral-universe.svg",
  "./assets/tables/jester-regalia.svg",
  "./assets/cards/jester-regalia.svg",

  './assets/ads/juokingoji-saika.jpg',
  './navigation.css?v=1.1.0-rc2',
  './navigation.js?v=1.1.0-rc2',
  './game.js?v=1.1.0-rc2',
  './card-experience.js?v=1.1.0-rc2',
  './card-experience.css?v=1.1.0-rc2',
  './player.css?v=1.1.0-rc2',
  './player.js?v=1.1.0-rc2',
  './notifications.css?v=1.1.0-rc2',
  './notifications.js?v=1.1.0-rc2',
  './pass.css?v=1.1.0-rc2',
  './pass.js?v=1.1.0-rc2',
  './pass-catalog.js?v=1.1.0-rc2',
  './assets/cards/legacy.svg',
  './assets/avatars/legacy-joker.svg',
  './assets/cards/obsidian-rose.svg',
  './assets/cards/imperial-sun.svg',
  './assets/cards/jade-dragon.svg',
  './assets/cards/sovereign.svg',
  './assets/cards/oracle.svg',
  './assets/cards/tide.svg',
  './assets/cards/solaris.svg',
  './',
  './index.html',
  './manifest.webmanifest',
  './icon-192.png',
  './icon-512.png',
  './online.js?v=1.1.0-rc2',
  './rules.js?v=1.1.0-rc2',
  './gesture.js?v=1.1.0-rc2',
  './gesture.css?v=1.1.0-rc2',
  './accounts.js?v=1.1.0-rc2',
  './accounts.css?v=1.1.0-rc2',
  './social.js?v=1.1.0-rc2',
  './social.css?v=1.1.0-rc2',
  './competitive.js?v=1.1.0-rc2',
  './competitive.css?v=1.1.0-rc2',
  './experience.js?v=1.1.0-rc2',
  './experience.css?v=1.1.0-rc2',
  './rewards.css?v=1.1.0-rc2',
  './rewards.js?v=1.1.0-rc2',
  './reward-ads.js?v=1.1.0-rc2',
  './karma-config.js?v=1.1.0-rc2',
  './i18n.js?v=1.1.0-rc2',
  './karma-jokers.png',
  './assets/avatars/bear.svg',
  './assets/avatars/cat.svg',
  './assets/avatars/champ.svg',
  './assets/avatars/club.svg',
  './assets/avatars/crown.svg',
  './assets/avatars/diamond.svg',
  './assets/avatars/dragon.svg',
  './assets/avatars/flame.svg',
  './assets/avatars/fox.svg',
  './assets/avatars/gem.svg',
  './assets/avatars/heart.svg',
  './assets/avatars/joker.svg',
  './assets/avatars/knight.svg',
  './assets/avatars/lion.svg',
  './assets/avatars/moon.svg',
  './assets/avatars/owl.svg',
  './assets/avatars/phantom.svg',
  './assets/avatars/phoenix.svg',
  './assets/avatars/pirate.svg',
  './assets/avatars/raven.svg',
  './assets/avatars/shades.svg',
  './assets/avatars/spade.svg',
  './assets/avatars/thunder.svg',
  './assets/avatars/wolf.svg',
  './assets/cards/aurora.svg',
  './assets/cards/celestial.svg',
  './assets/cards/deepsea.svg',
  './assets/cards/eclipse.svg',
  './assets/cards/ember.svg',
  './assets/cards/frost.svg',
  './assets/cards/jade.svg',
  './assets/cards/lavender.svg',
  './assets/cards/lotus.svg',
  './assets/cards/navy.svg',
  './assets/cards/nocturne.svg',
  './assets/cards/obsidian.svg',
  './assets/cards/onyx.svg',
  './assets/cards/pearl.svg',
  './assets/cards/royal.svg',
  './assets/cards/ruby.svg',
  './assets/cards/sand.svg',
  './assets/cards/serpent.svg',
  './assets/cards/sunset.svg',
];
const allowed = new Set(ASSETS.map((p) => new URL(p, self.registration.scope).href));
self.addEventListener('install', (event) =>
  event.waitUntil(
    caches
      .open(CACHE)
      .then((cache) =>
        cache.addAll(
          ASSETS.map((p) => new Request(new URL(p, self.registration.scope), { cache: 'reload' })),
        ),
      )
      .then(() => self.skipWaiting()),
  ),
);
self.addEventListener('activate', (event) =>
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys.filter((key) => key.startsWith('karma-') && key !== CACHE).map((key) => caches.delete(key)),
        ),
      )
      .then(() => self.clients.claim()),
  ),
);
self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET' || !allowed.has(req.url)) return;
  event.respondWith(
    (async () => {
      const cache = await caches.open(CACHE);
      // Versioned, immutable emote artwork: never wait for network revalidation on a hit.
      if (/\/assets\/(emotes|cases)\//.test(new URL(req.url).pathname)) {
        const cached = await cache.match(req);
        if (cached) return cached;
      }
      try {
        const response = await fetch(req, { cache: 'no-cache' });
        if (
          response.ok &&
          !response.redirected &&
          !/no-store|private/i.test(response.headers.get('Cache-Control') || '')
        ) {
          try {
            await cache.put(req, response.clone());
          } catch (_) {}
        }
        return response;
      } catch (_) {
        return (await cache.match(req)) || new Response('Offline', { status: 503, statusText: 'Offline' });
      }
    })(),
  );
});
