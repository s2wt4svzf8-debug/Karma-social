/* Shared client legality for offline and online. Server independently verifies. */
(() => {
  'use strict';
  const ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A'];
  function valid(c, top, equal) {
    return (
      !!c &&
      ranks.includes(c.r) &&
      (!top ||
        ['2', '3', '10'].includes(c.r) ||
        top.r === '2' ||
        ranks.indexOf(c.r) > ranks.indexOf(top.r) ||
        (equal && c.r === top.r))
    );
  }
  function group(cards, top, equal) {
    return (
      Array.isArray(cards) &&
      cards.length >= 1 &&
      cards.length <= 4 &&
      cards.every((c) => c && c.r === cards[0].r) &&
      new Set(cards.map((c) => c.id)).size === cards.length &&
      valid(cards[0], top, equal) &&
      (cards.length !== 2 || top?.r === cards[0].r)
    );
  }
  window.KarmaRules = Object.freeze({ valid, group });
})();
