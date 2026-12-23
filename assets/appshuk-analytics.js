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
  function record(day) {
    try {
      if (localStorage.getItem(reviewKey) === '1' || localStorage.getItem(dayKey) === day) return;
      const gc = window.goatcounter;
      if (!gc?.url || !gc?.filter || gc.filter()) return;
      const raw = gc.url({path:'/metric/engaged-browser-day', title:'Engaged browser-day', referrer:'', event:true, no_session:true});
      if (!raw) return;
      const hit = new URL(raw);
      if (hit.origin !== 'https://theappshuk.goatcounter.com' || hit.pathname !== '/count') return;
      // The metric never sends the page, query, source, typed keys, or a browser ID.
      hit.searchParams.delete('q');
      localStorage.setItem(dayKey, day);
      if (!navigator.sendBeacon?.(hit.href)) {
        const pixel = new Image();
        pixel.referrerPolicy = 'no-referrer';
        pixel.src = hit.href;
      }
    } catch { /* Blocked storage or analytics must not interfere with browsing. */ }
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
})();
