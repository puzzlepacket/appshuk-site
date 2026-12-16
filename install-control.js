(() => {
  const offer = document.querySelector('[data-install-offer]');
  if (!offer) return;
  const guide = offer.tagName === 'A';
  const status = document.getElementById('install-status');
  const mode = window.matchMedia('(display-mode: standalone)');
  const mobileApple = /iPad|iPhone|iPod/.test(navigator.userAgent) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const manual = guide && mobileApple;
  const key = 'appshuk-install-complete';
  let prompt = null, installed = false;
  try { installed = localStorage.getItem(key) === '1'; } catch {}
  function markInstalled() {
    installed = true; prompt = null;
    try { localStorage.setItem(key, '1'); } catch {}
    update();
  }
  function update() {
    offer.hidden = mode.matches || navigator.standalone === true || installed || (!prompt && !manual);
  }
  function message(text) {
    if (!status) return;
    status.hidden = false;
    status.textContent = text;
  }
  if (mode.matches || navigator.standalone === true) markInstalled();
  update();
  if (mode.addEventListener) mode.addEventListener('change', update);
  window.addEventListener('appinstalled', markInstalled);
  window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault();
    if (mode.matches || navigator.standalone === true) return;
    // If the browser offers installation again (for example after uninstall), trust it.
    installed = false;
    try { localStorage.removeItem(key); } catch {}
    prompt = event;
    update();
  });
  offer.addEventListener('click', async event => {
    if (!prompt) return;
    event.preventDefault();
    const pending = prompt;
    prompt = null;
    update();
    try {
      await pending.prompt();
      const result = await pending.userChoice;
      if (result.outcome === 'accepted') {
        if (status) message('Adding AppShuk to your home screen.');
      }
    } catch {
      if (guide) location.assign(offer.href);
      else message('Use the browser menu steps below to try again.');
    }
  });
})();
