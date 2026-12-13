/* Google H5 Ad Placement test adapter. No real ad requests in this release. */
(() => {
  'use strict';
  let loaded = null;
  function load(publisher) {
    if (!/^ca-pub-\d{16}$/.test(publisher)) return Promise.reject(Error('Invalid publisher ID'));
    if (loaded) return loaded;
    loaded = new Promise((resolve, reject) => {
      let settled = false;
      const finish = (ok) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        ok ? resolve() : reject(Error('Google test ads unavailable'));
      };
      window.adsbygoogle = window.adsbygoogle || [];
      window.adBreak = window.adConfig = (o) => window.adsbygoogle.push(o);
      const tag = document.createElement('script');
      tag.async = true;
      tag.crossOrigin = 'anonymous';
      tag.dataset.adClient = publisher;
      tag.dataset.adbreakTest = 'on';
      tag.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + publisher;
      tag.onerror = () => finish(false);
      tag.onload = () =>
        window.adConfig({ preloadAdBreaks: 'on', sound: 'off', onReady: () => finish(true) });
      const timer = setTimeout(() => finish(false), 12000);
      document.head.append(tag);
    }).catch((e) => {
      loaded = null;
      throw e;
    });
    return loaded;
  }
  async function show(publisher, kind, ask) {
    await load(publisher);
    return new Promise((resolve) => {
      let done = false,
        viewed = false,
        dismissed = false;
      const end = (v) => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        resolve(v);
      };
      const timer = setTimeout(() => end(false), 150000);
      try {
        window.adBreak({
          type: 'reward',
          name: 'karma-' + kind,
          beforeReward: (showAdFn) => {
            if (!done)
              ask(
                () => {
                  if (!done) showAdFn();
                },
                () => end(false),
              );
          },
          beforeAd: () => {},
          afterAd: () => {},
          adDismissed: () => {
            dismissed = true;
          },
          adViewed: () => {
            viewed = true;
          },
          adBreakDone: (info) => end(viewed && !dismissed && info?.breakStatus === 'viewed'),
        });
      } catch (_) {
        end(false);
      }
    });
  }
  window.KarmaRewardAds = { show };
})();
