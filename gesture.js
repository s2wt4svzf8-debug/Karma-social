/* Pointer gestures: vertical drag/flick, ordinary tap, horizontal scroll. */
(() => {
  'use strict';
  let drag = null,
    suppress = null;
  const selector =
    '#hand button[data-zone],#myTable button[data-zone],#onlineHand button[data-online-card],#onlineOwnTable button[data-online-table]';
  function cleanup() {
    if (!drag) return;
    drag.ghost?.remove();
    drag.node.classList.remove('karmaDragSource');
    drag.center.classList.remove('karmaDropReady');
    drag = null;
  }
  function position(d, e) {
    d.ghost.style.left = e.clientX - d.ox + 'px';
    d.ghost.style.top = e.clientY - d.oy + 'px';
  }
  document.addEventListener(
    'pointerdown',
    (e) => {
      if (!e.isPrimary || e.button !== 0 || drag) return;
      suppress = null;
      const node = e.target.closest(selector);
      if (!node) return;
      const screen = node.closest('.screen.on');
      if (!screen) return;
      const action =
        screen.id === 'game'
          ? window.TrojkeDemo?.prepareGesture(node)
          : window.TrojkeOnline?.prepareGesture(node);
      if (!action) return;
      const r = node.getBoundingClientRect();
      drag = {
        node,
        screen,
        center: screen.querySelector('.centerplay'),
        action,
        id: e.pointerId,
        x: e.clientX,
        y: e.clientY,
        ox: e.clientX - r.left,
        oy: e.clientY - r.top,
        w: r.width,
        h: r.height,
        ghost: null,
      };
    },
    true,
  );
  document.addEventListener(
    'pointermove',
    (e) => {
      const d = drag;
      if (!d || e.pointerId !== d.id) return;
      const dx = e.clientX - d.x,
        dy = e.clientY - d.y;
      if (!d.node.isConnected || !d.screen.classList.contains('on')) {
        cleanup();
        return;
      }
      if (!d.ghost) {
        if (Math.abs(dx) > 15 && Math.abs(dx) > Math.abs(dy) * 1.25) {
          cleanup();
          return;
        }
        if (dy > -12 || Math.abs(dy) < Math.abs(dx) * 0.8) return;
        const ghost = d.node.cloneNode(true);
        ghost.removeAttribute('id');
        ghost.setAttribute('aria-hidden', 'true');
        ghost.classList.add('karmaDragGhost');
        ghost.style.width = d.w + 'px';
        ghost.style.minWidth = d.w + 'px';
        ghost.style.height = d.h + 'px'; // The ghost lives outside .app; preserve the resolved skin, including SVG backs.
        const visual = getComputedStyle(d.node);
        for (const prop of [
          'background-image',
          'background-color',
          'background-size',
          'background-repeat',
          'background-position',
          'border-color',
          'border-width',
          'border-style',
          'border-radius',
        ])
          ghost.style.setProperty(prop, visual.getPropertyValue(prop), 'important');
        document.body.append(ghost);
        d.ghost = ghost;
        d.node.classList.add('karmaDragSource');
        d.center.classList.add('karmaDropReady');
        try {
          d.node.setPointerCapture(e.pointerId);
        } catch (_) {}
      }
      if (e.cancelable) e.preventDefault();
      position(d, e);
    },
    { capture: true, passive: false },
  );
  document.addEventListener(
    'pointerup',
    (e) => {
      const d = drag;
      if (!d || e.pointerId !== d.id) return;
      const moved = !!d.ghost;
      if (moved) {
        const r = d.center.getBoundingClientRect(),
          app = d.screen.getBoundingClientRect(),
          dx = e.clientX - d.x,
          dy = e.clientY - d.y;
        const inside =
          e.clientX >= app.left && e.clientX <= app.right && e.clientY >= app.top && e.clientY <= app.bottom;
        const onTable =
          e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
        const flick = dy <= -78 && Math.abs(dy) >= Math.abs(dx) * 0.8;
        suppress = { until: performance.now() + 650, screen: d.screen };
        if (e.cancelable) e.preventDefault();
        cleanup();
        if (inside && (onTable || flick)) d.action();
      } else cleanup();
    },
    true,
  );
  for (const type of ['pointercancel', 'lostpointercapture'])
    document.addEventListener(
      type,
      (e) => {
        if (drag?.id === e.pointerId && (type === 'pointercancel' || e.target === drag.node)) cleanup();
      },
      true,
    );
  window.addEventListener('blur', cleanup);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) cleanup();
  });
  document.addEventListener(
    'click',
    (e) => {
      if (
        suppress &&
        performance.now() < suppress.until &&
        e.detail !== 0 &&
        e.target.closest(suppress.screen.id === 'game' ? '#game' : '#onlineGame')
      ) {
        suppress = null;
        e.preventDefault();
        e.stopImmediatePropagation();
      }
    },
    true,
  );
})();
