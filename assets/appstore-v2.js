/* ==========================================================================
   AppShuk v2 — Interactive App Store Chrome, Spotlight (Cmd+K),
   Theme Switcher (Auto | Light | Dark), GET Popover, Lightbox & Live Filter
   ========================================================================== */
(() => {
  'use strict';

  const THEME_KEY = 'appshuk-theme';
  const NEW_SINCE_KEY = 'appshuk-new-since-v1';

  /* 1. Theme Switcher (Auto | Light | Dark) */
  function applyTheme(choice) {
    const val = (choice === 'light' || choice === 'dark') ? choice : 'auto';
    if (val === 'auto') {
      delete document.documentElement.dataset.theme;
    } else {
      document.documentElement.dataset.theme = val;
    }
    try { localStorage.setItem(THEME_KEY, val); } catch {}
    document.querySelectorAll('[data-theme-choice]').forEach(btn => {
      btn.setAttribute('aria-pressed', String(btn.dataset.themeChoice === val));
    });
  }

  let initialTheme = 'auto';
  try {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved === 'light' || saved === 'dark') initialTheme = saved;
  } catch {}
  applyTheme(initialTheme);

  document.addEventListener('click', e => {
    const btn = e.target.closest('[data-theme-choice]');
    if (btn) applyTheme(btn.dataset.themeChoice);
  });

  /* 2. Icon Fallback Handler (capturing phase) */
  const FALLBACK_COLORS = ['#007aff', '#5856d6', '#34c759', '#ff9500', '#af52de', '#00838f', '#c62828'];
  function makeFallbackIcon(img) {
    if (img.dataset.fallbackApplied) return;
    img.dataset.fallbackApplied = '1';
    const name = img.dataset.appName || img.alt || 'A';
    const initials = name.trim().split(/\s+/).slice(0, 2).map(w => w[0] || '').join('').toUpperCase() || 'A';
    let hash = 0;
    for (let i = 0; i < name.length; i++) hash = (hash * 31 + name.charCodeAt(i)) >>> 0;
    const bg = FALLBACK_COLORS[hash % FALLBACK_COLORS.length];
    const span = document.createElement('span');
    span.className = img.className + ' v2-icon-fallback';
    span.style.background = bg;
    span.textContent = initials;
    span.setAttribute('aria-hidden', 'true');
    img.replaceWith(span);
  }
  document.addEventListener('error', e => {
    const img = e.target;
    if (img && img.tagName === 'IMG' && img.classList.contains('v2-squircle')) {
      makeFallbackIcon(img);
    }
  }, true);

  /* 3. Unread #007AFF Dots for New Since Last Visit */
  try {
    const raw = localStorage.getItem(NEW_SINCE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed?.prior) && Array.isArray(parsed?.current)) {
        const priorSet = new Set(parsed.prior);
        const fresh = new Set(parsed.current.filter(s => !priorSet.has(s)));
        if (fresh.size) {
          document.querySelectorAll('[data-app-slug]').forEach(row => {
            if (fresh.has(row.dataset.appSlug)) {
              const dot = row.querySelector('.v2-unread-dot');
              if (dot) dot.hidden = false;
            }
          });
        }
      }
    }
  } catch {}

  /* 4. Multi-Platform GET Popover */
  const popover = document.getElementById('v2-get-popover');
  let activeGetTrigger = null;

  function closePopover() {
    if (!popover) return;
    popover.hidden = true;
    popover.replaceChildren();
    activeGetTrigger = null;
  }

  function linkLabel(url, fallback) {
    if (/apps\.apple\.com/i.test(url)) return 'View on App Store';
    if (/play\.google\.com/i.test(url)) return 'Get on Google Play';
    if (fallback && !/open link/i.test(fallback)) return fallback;
    return 'Visit Website';
  }

  function openPopover(btn, title, links, slug) {
    if (!popover) return;
    if (activeGetTrigger === btn && !popover.hidden) {
      closePopover();
      return;
    }
    activeGetTrigger = btn;
    popover.replaceChildren();

    const head = document.createElement('div');
    head.className = 'get-popover-title';
    head.textContent = title || 'Open App';
    popover.appendChild(head);

    links.forEach(item => {
      const a = document.createElement('a');
      a.href = item.url;
      a.target = '_blank';
      a.rel = 'noopener';
      a.innerHTML = '<span></span><span aria-hidden="true">↗</span>';
      a.firstElementChild.textContent = linkLabel(item.url, item.label);
      a.addEventListener('click', () => setTimeout(closePopover, 50));
      popover.appendChild(a);
    });

    const copyBtn = document.createElement('button');
    copyBtn.type = 'button';
    copyBtn.innerHTML = '<span>Copy AppShuk Link</span><span aria-hidden="true">⎘</span>';
    copyBtn.addEventListener('click', async () => {
      const shareUrl = location.origin + '/apps/' + slug + '/';
      try { await navigator.clipboard.writeText(shareUrl); } catch {}
      copyBtn.firstElementChild.textContent = 'Copied!';
      setTimeout(closePopover, 650);
    });
    popover.appendChild(copyBtn);

    popover.hidden = false;
    const rect = btn.getBoundingClientRect();
    const popRect = popover.getBoundingClientRect();
    const top = Math.min(window.innerHeight - popRect.height - 12, rect.bottom + 6);
    const left = Math.max(12, Math.min(window.innerWidth - popRect.width - 12, rect.right - popRect.width));
    popover.style.top = Math.max(12, top) + 'px';
    popover.style.left = left + 'px';
  }

  document.addEventListener('click', e => {
    const getBtn = e.target.closest('[data-get-links]');
    if (getBtn) {
      e.preventDefault();
      e.stopPropagation();
      let links = [];
      try { links = JSON.parse(getBtn.dataset.getLinks || '[]'); } catch {}
      const title = getBtn.dataset.getTitle || '';
      const slug = getBtn.dataset.getSlug || '';
      if (links.length === 1) {
        window.open(links[0].url, '_blank', 'noopener');
      } else if (links.length > 1) {
        openPopover(getBtn, title, links, slug);
      } else if (slug) {
        location.href = '/apps/' + slug + '/';
      }
      return;
    }
    if (popover && !popover.hidden && !e.target.closest('#v2-get-popover')) {
      closePopover();
    }
  });

  /* 5. Full-Screen Screenshot Lightbox */
  const lightbox = document.getElementById('v2-lightbox');
  const lbImg = document.getElementById('v2-lightbox-img');
  const lbCap = document.getElementById('v2-lightbox-cap');
  const lbPrev = document.getElementById('v2-lightbox-prev');
  const lbNext = document.getElementById('v2-lightbox-next');
  const lbClose = document.getElementById('v2-lightbox-close');
  let lbItems = [];
  let lbIndex = 0;

  function showLightboxItem(idx) {
    if (!lbItems.length || !lbImg) return;
    lbIndex = (idx + lbItems.length) % lbItems.length;
    const item = lbItems[lbIndex];
    lbImg.src = item.src;
    lbImg.alt = item.alt || '';
    if (lbCap) lbCap.textContent = (item.caption ? item.caption + ' · ' : '') + (lbIndex + 1) + ' / ' + lbItems.length;
    if (lbPrev) lbPrev.hidden = lbItems.length < 2;
    if (lbNext) lbNext.hidden = lbItems.length < 2;
  }

  function closeLightbox() {
    if (!lightbox) return;
    lightbox.hidden = true;
    if (lbImg) lbImg.removeAttribute('src');
  }

  document.addEventListener('click', e => {
    const shot = e.target.closest('.shot-card[data-shot-index]');
    if (shot && lightbox) {
      e.preventDefault();
      const cards = [...document.querySelectorAll('.shot-card[data-shot-index]')];
      lbItems = cards.map(c => {
        const im = c.querySelector('img');
        const cap = c.querySelector('figcaption');
        return {
          src: c.dataset.shotFull || im?.src || '',
          alt: im?.alt || '',
          caption: cap?.textContent?.trim() || ''
        };
      });
      showLightboxItem(Number(shot.dataset.shotIndex) || 0);
      lightbox.hidden = false;
      lbClose?.focus();
    }
  });

  lbPrev?.addEventListener('click', () => showLightboxItem(lbIndex - 1));
  lbNext?.addEventListener('click', () => showLightboxItem(lbIndex + 1));
  lbClose?.addEventListener('click', closeLightbox);
  lightbox?.addEventListener('click', e => { if (e.target === lightbox) closeLightbox(); });

  /* 6. Cmd+K / / Frosted Spotlight Search Modal */
  const spotlight = document.getElementById('v2-spotlight');
  const spInput = document.getElementById('v2-spotlight-input');
  const spResults = document.getElementById('v2-spotlight-results');
  let spCatalog = null;
  let spChip = 'all';
  let spSelected = 0;

  function foldText(s) {
    return String(s || '')
      .normalize('NFD')
      .replace(/[\u05be\u05c0\u05c3\u05c6]/g, ' ')
      .replace(/[\u0300-\u036f\u0591-\u05bd\u05bf\u05c1-\u05c2\u05c4-\u05c5\u05c7]/g, '')
      .replace(/[ךםןףץ]/g, c => 'כמנפצ'['ךםןףץ'.indexOf(c)])
      .toLowerCase()
      .replace(/['’"`״׳]/g, '')
      .replace(/o/g, 'a');
  }

  async function ensureIndex() {
    if (spCatalog) return spCatalog;
    const res = await fetch('/search-index.json');
    if (!res.ok) throw new Error('index');
    spCatalog = await res.json();
    return spCatalog;
  }

  function renderSpotlight() {
    if (!spResults || !spCatalog) return;
    const q = foldText((spInput?.value || '').trim());
    const apps = (spCatalog.apps || []).filter(a => {
      if (spChip === 'free' && a.pricing && a.pricing !== 'free' && a.pricing !== 'freemium' && a.pricing !== 'free-plus-paid') return false;
      if (spChip === 'ios' && !(a.pf || []).includes('ios')) return false;
      if (spChip === 'teacher-tools' && !(a.c || []).includes('teacher-tools')) return false;
      if (spChip === 'web' && !(a.pf || []).includes('web')) return false;
      if (!q) return true;
      const hay = foldText(a.t + ' ' + a.a + ' ' + a.d + ' ' + (a.tags || []).join(' ') + ' ' + (a.h || ''));
      return q.split(/\s+/).every(tok => hay.includes(tok));
    }).slice(0, 14);

    spResults.replaceChildren();
    spSelected = Math.min(spSelected, Math.max(0, apps.length - 1));

    if (!apps.length) {
      const empty = document.createElement('div');
      empty.style.padding = '20px';
      empty.style.textAlign = 'center';
      empty.style.color = 'var(--ink-secondary)';
      empty.textContent = 'No matching apps found.';
      spResults.appendChild(empty);
      return;
    }

    apps.forEach((a, i) => {
      const item = document.createElement('a');
      item.href = '/apps/' + a.s + '/';
      item.className = 'spotlight-item';
      item.setAttribute('role', 'option');
      item.setAttribute('aria-selected', String(i === spSelected));

      const img = document.createElement('img');
      img.className = 'v2-squircle v2-squircle--sm';
      img.src = '/' + String(a.img || '').replace(/^\/+/, '');
      img.alt = '';
      img.dataset.appName = a.t;

      const meta = document.createElement('div');
      meta.className = 'v2-row-meta';
      const t = document.createElement('div');
      t.className = 'v2-row-title';
      t.textContent = a.t;
      const sub = document.createElement('div');
      sub.className = 'v2-row-sub';
      sub.textContent = a.a + ' · ' + a.d;
      meta.append(t, sub);

      const pill = document.createElement('span');
      pill.className = 'v2-get-btn';
      pill.textContent = 'OPEN';

      item.append(img, meta, pill);
      spResults.appendChild(item);
    });
  }

  async function openSpotlight() {
    if (!spotlight) return;
    spotlight.hidden = false;
    spSelected = 0;
    spInput?.focus();
    try {
      await ensureIndex();
      renderSpotlight();
    } catch {}
  }

  function closeSpotlight() {
    if (!spotlight) return;
    spotlight.hidden = true;
  }

  document.addEventListener('click', e => {
    if (e.target.closest('[data-open-spotlight]')) {
      e.preventDefault();
      openSpotlight();
      return;
    }
    const chip = e.target.closest('[data-sp-chip]');
    if (chip) {
      spChip = chip.dataset.spChip || 'all';
      document.querySelectorAll('[data-sp-chip]').forEach(c => {
        c.setAttribute('aria-pressed', String(c === chip));
      });
      spSelected = 0;
      renderSpotlight();
    }
  });

  spotlight?.addEventListener('click', e => { if (e.target === spotlight) closeSpotlight(); });
  spInput?.addEventListener('input', () => { spSelected = 0; renderSpotlight(); });

  document.addEventListener('keydown', e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      if (spotlight?.hidden) openSpotlight(); else closeSpotlight();
      return;
    }
    if (e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey) {
      const tag = (document.activeElement?.tagName || '').toLowerCase();
      if (tag !== 'input' && tag !== 'textarea' && tag !== 'select') {
        e.preventDefault();
        openSpotlight();
        return;
      }
    }
    if (e.key === 'Escape') {
      closePopover();
      closeLightbox();
      closeSpotlight();
      return;
    }
    if (lightbox && !lightbox.hidden) {
      if (e.key === 'ArrowLeft') showLightboxItem(lbIndex - 1);
      if (e.key === 'ArrowRight') showLightboxItem(lbIndex + 1);
      return;
    }
    if (spotlight && !spotlight.hidden) {
      const items = [...(spResults?.querySelectorAll('.spotlight-item') || [])];
      if (!items.length) return;
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        spSelected = (spSelected + 1) % items.length;
        items.forEach((n, idx) => n.setAttribute('aria-selected', String(idx === spSelected)));
        items[spSelected].scrollIntoView({ block: 'nearest' });
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        spSelected = (spSelected - 1 + items.length) % items.length;
        items.forEach((n, idx) => n.setAttribute('aria-selected', String(idx === spSelected)));
        items[spSelected].scrollIntoView({ block: 'nearest' });
      } else if (e.key === 'Enter' && document.activeElement === spInput) {
        e.preventDefault();
        items[spSelected]?.click();
      }
    }
  });

  /* 7. Live Search & Category Filtering on /search/ and /category/... */
  const filterScope = document.querySelector('[data-v2-browse]');
  if (filterScope) {
    const listEl = filterScope.querySelector('[data-v2-list]');
    const countEl = filterScope.querySelector('[data-v2-count]');
    const searchInput = filterScope.querySelector('[data-v2-search-input]');
    const clearBtn = filterScope.querySelector('[data-v2-search-clear]');
    const sortSel = filterScope.querySelector('[data-v2-sort]');
    const rows = [...(listEl?.querySelectorAll('[data-app-slug]') || [])];
    const activeFilters = { pf: 'all', price: 'all', compat: 'all' };

    // Read URL params on /search/
    const params = new URLSearchParams(location.search);
    if (searchInput && (params.get('q') || params.get('tag'))) {
      searchInput.value = params.get('q') || params.get('tag') || '';
    }
    if (params.get('on')) activeFilters.pf = params.get('on');
    if (params.get('price')) activeFilters.price = params.get('price');

    function updateBrowse() {
      const qRaw = (searchInput?.value || '').trim();
      const q = foldText(qRaw);
      if (clearBtn) clearBtn.hidden = !qRaw;

      const sortBy = sortSel?.value || 'default';
      const sorted = [...rows];
      if (sortBy === 'az') {
        sorted.sort((a, b) => (a.dataset.title || '').localeCompare(b.dataset.title || '', 'en'));
      } else if (sortBy === 'new') {
        sorted.sort((a, b) => (b.dataset.dt || '').localeCompare(a.dataset.dt || '') || (a.dataset.title || '').localeCompare(b.dataset.title || '', 'en'));
      }
      sorted.forEach(r => listEl?.appendChild(r));

      let visible = 0;
      sorted.forEach(r => {
        const pfs = (r.dataset.pf || '').split(',');
        const pricing = r.dataset.pricing || '';
        const compat = (r.dataset.compat || '').split('|');
        const hay = foldText(r.dataset.hay || '');

        let ok = true;
        if (activeFilters.pf !== 'all' && !pfs.includes(activeFilters.pf)) ok = false;
        if (activeFilters.price === 'free' && pricing && !['free', 'freemium', 'free-plus-paid'].includes(pricing)) ok = false;
        if (activeFilters.compat !== 'all' && !compat.includes(activeFilters.compat)) ok = false;
        if (q && !q.split(/\s+/).every(tok => hay.includes(tok))) ok = false;

        r.hidden = !ok;
        if (ok) visible++;
      });

      if (countEl) countEl.textContent = visible + (visible === 1 ? ' app' : ' apps');
      const emptyNote = filterScope.querySelector('[data-v2-empty]');
      if (emptyNote) emptyNote.hidden = visible > 0;
    }

    filterScope.addEventListener('click', e => {
      const chip = e.target.closest('[data-filter-group]');
      if (!chip) return;
      const grp = chip.dataset.filterGroup;
      const val = chip.dataset.filterVal;
      activeFilters[grp] = (activeFilters[grp] === val && val !== 'all') ? 'all' : val;
      filterScope.querySelectorAll(`[data-filter-group="${grp}"]`).forEach(b => {
        b.setAttribute('aria-pressed', String(b.dataset.filterVal === activeFilters[grp]));
      });
      updateBrowse();
    });

    searchInput?.addEventListener('input', updateBrowse);
    clearBtn?.addEventListener('click', () => {
      if (searchInput) { searchInput.value = ''; searchInput.focus(); }
      updateBrowse();
    });
    sortSel?.addEventListener('change', updateBrowse);
    updateBrowse();
  }

  /* 8. Collections Share Buttons */
  document.addEventListener('click', async e => {
    const copyCol = e.target.closest('[data-col-copy]');
    if (copyCol) {
      const id = copyCol.dataset.colCopy;
      const url = location.origin + '/collections/#' + id;
      try { await navigator.clipboard.writeText(url); } catch {}
      const orig = copyCol.textContent;
      copyCol.textContent = 'Copied!';
      setTimeout(() => { copyCol.textContent = orig; }, 1400);
    }
  });
})();
