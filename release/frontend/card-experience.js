/* KARMA 1.0.28 – cosmetic layout and dealing, no card-state mutations. */
(() => {
  'use strict';
  const reduced = () =>
    window.TrojkeDemo?.settings?.animations === false ||
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  const key = (n) =>
    n.dataset.onlineCard || n.getAttribute('aria-label') || n.querySelector('.corner')?.textContent;
  const cards = (h) => Array.from(h.querySelectorAll(':scope > .playing'));
  function snapshot(h) {
    if (!h || reduced() || !h.closest('.screen.on')) return new Map();
    return new Map(
      cards(h).map((n) => [
        key(n),
        { rect: n.getBoundingClientRect(), selected: n.classList.contains('selected') },
      ]),
    );
  }
  function layout(h, n) {
    // The hand is a fixed-height, non-scrolling tray. Use a second compact fan
    // only when a single row would conceal too many ranks to be playable.
    h.classList.add('karmaFanHand');
    h.classList.remove('dense');
    h.scrollLeft = 0;
    const vh = innerHeight,
      baseW = vh < 600 ? 55 : vh < 720 ? 62 : 72,
      baseH = vh < 600 ? 68 : vh < 720 ? 78 : 94;
    const tray = baseH + 31,
      available = Math.max(60, h.clientWidth - 24);
    const rows = n > Math.max(10, Math.floor((available - 44) / 23) + 1) ? 2 : 1;
    const maxCount = Math.max(1, Math.ceil(n / rows));
    const w =
      rows === 1
        ? Math.round(baseW * Math.max(0.6, 1 - Math.max(0, n - 6) * 0.035))
        : Math.max(16, Math.min(43, Math.floor((tray - 25) / 2 / 1.3), Math.floor(available / maxCount * 1.25)));
    const ht =
      rows === 1
        ? Math.round((baseH * w) / baseW)
        : Math.min(Math.floor((tray - 24) / 2), Math.round(w * 1.3));
    const stepFor = (count) =>
      count <= 1 ? w : Math.min(rows === 1 ? Math.round(w * 0.73) : w + 3, (available - w) / (count - 1));
    const maxStep = stepFor(maxCount),
      stacked = maxStep < 19;
    const font = Math.max(
      8,
      Math.min(rows === 1 ? 18 : 13, Math.floor(w * 0.27), Math.floor(maxStep * (stacked ? 0.87 : 0.65))),
    );
    const compact = rows === 2 || n > 8;
    const vars = {
      '--fan-tray': tray + 'px',
      '--fan-width': w + 'px',
      '--fan-height': ht + 'px',
      '--fan-corner': font + 'px',
      '--fan-suit': Math.max(12, Math.min(36, Math.round(w * 0.48))) + 'px',
      '--fan-low': Math.max(7, Math.round(font * 0.73)) + 'px',
      '--fan-pad': (stacked ? 2 : compact ? 3 : 4) + 'px',
      '--fan-lift': (rows === 2 ? 6 : 12) + 'px',
    };
    for (const [k, v] of Object.entries(vars)) h.style.setProperty(k, v);
    h.classList.toggle('karmaFanStacked', stacked);
    h.classList.toggle('karmaFanCompact', compact);
    const first = Math.ceil(n / rows),
      rowGap = 9;
    cards(h).forEach((c, i) => {
      const row = rows === 2 && i >= first ? 1 : 0,
        count = row ? n - first : first,
        j = row ? i - first : i,
        step = stepFor(count),
        full = w + Math.max(0, count - 1) * step;
      const x = count <= 1 ? 0 : (2 * j) / (count - 1) - 1,
        spread = rows === 2 ? 0 : Math.min(8, (count - 1) * 2.5, Math.max(2, 12 - n * 0.8));
      const top =
        rows === 1
          ? Math.round((tray - ht) / 2 + 1 + x * x * (n > 10 ? 3 : 6))
          : Math.round((tray - 2 * ht - rowGap) / 2) + row * (ht + rowGap);
      c.style.setProperty('--fan-left', `${(h.clientWidth - full) / 2 + j * step}px`);
      c.style.setProperty('--fan-top', `${top}px`);
      c.style.setProperty('--fan-rotation', `${x * spread}deg`);
      c.style.setProperty('--fan-z', String(i + 1));
      const corner = c.querySelector('.corner');
      if (corner) {
        const text = corner.textContent;
        if (stacked && text.length > 1) {
          const chars = Array.from(text);
          const suit = chars.pop();
          const rank = document.createElement('span');
          rank.textContent = chars.join('');
          const symbol = document.createElement('span');
          symbol.textContent = suit;
          corner.replaceChildren(rank, symbol);
        } else if (corner.children.length) corner.textContent = text;
      }
    });
    h.dataset.rows = String(rows);
    h.dataset.scrollable = 'false';
    h.classList.add('is-centered');
    return false;
  }
  function settle(h, before, source) {
    if (
      (!before?.size && !source) ||
      typeof Element.prototype.animate !== 'function' ||
      reduced() ||
      h.closest('.screen')?.classList.contains('karmaDealing')
    )
      return;
    for (const n of cards(h)) {
      const old = before?.get(key(n));
      const r = n.getBoundingClientRect();
      if (!old) {
        if (source) {
          const dx = source.left + source.width / 2 - r.left - r.width / 2,
            dy = source.top + source.height / 2 - r.top - r.height / 2;
          n.animate(
            [
              { translate: `${dx}px ${dy}px`, opacity: 0 },
              { translate: '0px 0px', opacity: 1 },
            ],
            { duration: 310, easing: 'cubic-bezier(.18,.75,.3,1)' },
          );
        }
        continue;
      }
      const dx = old.rect.left - r.left,
        dy = old.rect.top - r.top;
      if (Math.abs(dx) + Math.abs(dy) < 2) continue;
      n.animate([{ translate: `${dx}px ${dy}px` }, { translate: '0px 0px' }], {
        duration: 190,
        easing: 'cubic-bezier(.18,.75,.3,1)',
      });
    }
  }
  const active = new WeakMap();
  function cancel(screen) {
    const job = active.get(screen);
    if (!job) return;
    active.delete(screen);
    clearTimeout(job.timer);
    job.countTimers.forEach(clearTimeout);
    job.restoreDeck();
    job.anims.forEach((a) => a.cancel());
    job.layer.remove();
    screen.classList.remove('karmaDealing');
  }
  function deal(screen, { online = false, onDone = () => {}, duration = 3600, tableOnly = false, initialDeckCount = 52, finalDeckCount } = {}) {
    cancel(screen);
    if (reduced() || duration < 350 || typeof Element.prototype.animate !== 'function') {
      onDone();
      return false;
    }
    const deck = screen.querySelector(online ? '#onlineDeck' : '#deck'),
      deckLabel = screen.querySelector(online ? '#onlineDeckLabel' : '#deckcount'),
      own = screen.querySelector(online ? '#onlineOwnTable' : '#myTable'),
      opp = Array.from(screen.querySelectorAll('.opp')),
      hand = screen.querySelector(online ? '#onlineHand' : '#hand');
    const app = screen.closest('.app'),
      origin = deck?.getBoundingClientRect();
    if (!app || !origin?.width) {
      onDone();
      return false;
    }
    const dests = [],
      ownSlots = Array.from(own.querySelectorAll('.cardslot')),
      hands = cards(hand);
    const seats = [
      { slots: ownSlots, hand: hands },
      ...opp.map((o) => ({
        slots: Array.from(o.querySelectorAll('.oppCardSlot')),
        portrait: o.querySelector('.portrait'),
      })),
    ];
    for (const phase of tableOnly ? ['down','up'] : ['down', 'up', 'hand'])
      for (let pos = 0; pos < 3; pos++)
        for (const seat of seats) {
          let target, face;
          if (phase === 'hand') {
            target = seat.hand?.[pos] || seat.portrait;
            face = !!seat.hand?.[pos];
          } else {
            const slot = seat.slots[pos];
            target = slot?.querySelector(
              phase === 'down' ? '.playing.back' : '.playing:not(.back):not(.blank)',
            );
            face = phase === 'up';
          }
          if (target && target.getBoundingClientRect().width)
            dests.push({ target, face, hide: phase !== 'hand' || !!seat.hand });
        }
    if (!dests.length) {
      onDone();
      return false;
    }
    // Dealing is visual only: the engine has already allocated the cards.
    // Show one decrement per card leaving the deck, then restore the actual
    // remainder (including variants that set the unused stock aside).
    const countTimers = [], originalDeck = deck.innerHTML;
    const finalCount = Number.isSafeInteger(finalDeckCount) ? finalDeckCount : Number(deckLabel?.textContent.match(/\d+\s*$/)?.[0] || 0);
    const startCount = Math.max(0, Number.isSafeInteger(initialDeckCount) ? initialDeckCount : finalCount + dests.length);
    const paintCount = (n) => { if (deckLabel) deckLabel.textContent = `Kaladė · ${Math.max(0,n)}`; };
    const restoreDeck = () => { deck.innerHTML = originalDeck; paintCount(finalCount); };
    if (startCount > 0 && !deck.querySelector('.playing.back')) deck.innerHTML = '<div class="playing back"></div>';
    paintCount(startCount);
    const layer = document.createElement('div');
    layer.className = 'motionLayer karmaDealLayer';
    app.append(layer);
    screen.classList.add('karmaDealing');
    const base = app.getBoundingClientRect(),
      anims = [],
      fromX = origin.left + origin.width / 2,
      fromY = origin.top + origin.height / 2;
    const flight = Math.min(420, duration * 0.3),
      step = Math.max(12, (duration - flight - 65) / Math.max(1, dests.length - 1));
    dests.forEach(({ target, face, hide }, i) => {
      const r = target.getBoundingClientRect(),
        delay = i * step,
        w = Math.max(23, Math.min(68, r.width)),
        h = w * 1.43,
        tx = r.left + r.width / 2,
        ty = r.top + r.height / 2;
      const ghost = document.createElement('div');
      ghost.className = 'playing back motionCard karmaDealCard';
      ghost.style.cssText = `width:${w}px;min-width:${w}px;height:${h}px;left:${fromX - base.left - w / 2}px;top:${fromY - base.top - h / 2}px;`;
      layer.append(ghost);
      // Count the card when it visibly leaves the stock. First card gets a
      // short hold so the full initial deck count is readable.
      countTimers.push(setTimeout(() => paintCount(startCount - i - 1), delay + Math.min(120, flight * 0.3)));
      const dx = tx - fromX,
        dy = ty - fromY;
      anims.push(
        ghost.animate(
          [
            { opacity: 0, transform: 'translate(0,0) rotate(-8deg)', offset: 0 },
            { opacity: 1, transform: 'translate(0,0) rotate(-8deg)', offset: 0.06 },
            {
              opacity: 1,
              transform: `translate(${dx * 0.62}px,${dy * 0.62 - 12}px) rotate(5deg)`,
              offset: 0.65,
            },
            { opacity: 1, transform: `translate(${dx}px,${dy}px) rotate(0deg)`, offset: 0.94 },
            { opacity: 0, transform: `translate(${dx}px,${dy}px)`, offset: 1 },
          ],
          { delay, duration: flight, fill: 'both', easing: 'cubic-bezier(.25,.68,.34,1)' },
        ),
      );
      if (hide)
        anims.push(
          target.animate([{ opacity: 0 }, { opacity: 0 }, { opacity: 1 }], {
            duration: Math.max(1, delay + flight),
            offset: 0,
            fill: 'both',
            easing: 'steps(1,end)',
          }),
        );
    });
    const timer = setTimeout(() => {
      if (!active.has(screen)) return;
      cancel(screen);
      onDone();
    }, duration);
    window.KarmaExperience?.play(duration >= 3200 ? 'dealFull' + seats.length : 'deal');
    active.set(screen, { timer, anims, layer, countTimers, restoreDeck });
    return true;
  }
  window.KarmaCards = { snapshot, layout, settle, deal, cancel, isDealing: (s) => active.has(s) };
})();
