/* Only the public production directory reports analytics. A review link keeps this browser out. */
(() => {
  'use strict';
  if (location.origin !== 'https://theappshuk.com' || window.top !== window.self) return;
  const params = new URLSearchParams(location.search);
  const reviewKey = 'appshuk-review-no-count';
  const dayKey = 'appshuk-last-engagement-day';
  try {
    if (params.get('review') === '1') localStorage.setItem(reviewKey, '1');
    if (params.get('review') === '0') localStorage.removeItem(reviewKey);
    if (localStorage.getItem(reviewKey) === '1' || params.get('review') === '0') return;
  } catch { return; }
  if (navigator.webdriver || /\b(?:bot|crawler|spider)\b|HeadlessChrome|ChatGPT-User|Claude-User|Perplexity-User|GoogleOther|Googlebot|Bingbot|DuckDuckBot|YandexBot|Baiduspider|GPTBot|OAI-SearchBot|ClaudeBot|PerplexityBot|Applebot|Bytespider|Amazonbot|facebookexternalhit|Slurp/i.test(navigator.userAgent)) return;

  const count = document.createElement('script');
  count.src = 'https://gc.zgo.at/count.js';
  count.dataset.goatcounter = 'https://theappshuk.goatcounter.com/count';
  document.head.append(count);

  const fmt = new Intl.DateTimeFormat('en-CA', {timeZone:'America/New_York', year:'numeric', month:'2-digit', day:'2-digit'});
  const keys = new Set(['Enter',' ','Tab','ArrowUp','ArrowDown','PageUp','PageDown','Home','End','Escape']);
  const queued = new Set();
  function eventHit(path, title, noSession = false, beforeSend = () => {}) {
    try {
      if (localStorage.getItem(reviewKey) === '1') return;
      const gc = window.goatcounter;
      if (!gc?.url || !gc?.filter || gc.filter()) return;
      const raw = gc.url({path, title, referrer:'', event:true, no_session:noSession});
      if (!raw) return;
      const hit = new URL(raw);
      if (hit.origin !== 'https://theappshuk.goatcounter.com' || hit.pathname !== '/count') return;
      // Send the event name, never the destination URL, page query, or visitor identity.
      hit.searchParams.delete('q');
      beforeSend();
      if (!navigator.sendBeacon?.(hit.href)) {
        const pixel = new Image();
        pixel.referrerPolicy = 'no-referrer';
        pixel.src = hit.href;
      }
    } catch { /* Blocked storage or analytics must not interfere with browsing. */ }
  }
  function record(day) {
    try {
      if (localStorage.getItem(dayKey) === day) return;
      eventHit('/metric/engaged-browser-day', 'Engaged browser-day', true, () => localStorage.setItem(dayKey, day));
    } catch { /* Storage not available. */ }
  }
  function makerClick(event) {
    if (!event.isTrusted || (event.type === 'auxclick' ? event.button !== 1 : event.button !== 0)) return;
    const anchor = event.target?.closest?.('a[data-visit-slug]');
    let slug = anchor?.dataset.visitSlug, target = anchor?.href;
    if (!anchor && event.type === 'click') {
      const button = event.target?.closest?.('button[data-get-links][data-get-slug]');
      if (!button) return;
      try {
        const links = JSON.parse(button.dataset.getLinks);
        if (!Array.isArray(links) || links.length !== 1) return;
        slug = button.dataset.getSlug;
        target = links[0]?.url;
      } catch { return; }
    }
    if (!typeSafeDestination(slug, target)) return;
    const send = () => eventHit('/visit/' + slug, 'Visit ' + slug);
    if (window.goatcounter?.url) send();
    else count.addEventListener('load', send, {once:true});
  }
  function typeSafeDestination(slug, target) {
    if (typeof slug !== 'string' || !/^[a-z0-9-]{1,100}$/.test(slug) || typeof target !== 'string') return false;
    try {
      const link = new URL(target, location.origin);
      return /^https?:$/.test(link.protocol) && link.origin !== location.origin;
    } catch { return false; }
  }
  function qualify(event) {
    if (!event.isTrusted || document.visibilityState !== 'visible') return;
    if (event.type === 'pointerdown' && event.button !== 0) return;
    if (event.type === 'keydown' && (event.repeat || !keys.has(event.key))) return;
    const day = fmt.format(new Date());
    if (queued.has(day)) return;
    queued.clear();
    queued.add(day);
    const send = () => {
      if (navigator.locks?.request) {
        navigator.locks.request('appshuk-engagement-record', () => record(day)).catch(() => record(day));
      } else record(day);
    };
    if (window.goatcounter?.url) send();
    else count.addEventListener('load', send, {once:true});
  }
  document.addEventListener('pointerdown', qualify, {capture:true, passive:true});
  document.addEventListener('click', qualify, {capture:true, passive:true});
  document.addEventListener('keydown', qualify, {capture:true, passive:true});
  document.addEventListener('click', makerClick, {capture:true, passive:true});
  document.addEventListener('auxclick', makerClick, {capture:true, passive:true});
})();
