// Submit form: a "Submit it" link from an empty category arrives as ?c=<category> and preselects it.
(function () {
  var sel = document.getElementById('f-cat');
  if (!sel || !window.URLSearchParams) return;
  var c = new URLSearchParams(location.search).get('c');
  if (!c) return;
  for (var i = 0; i < sel.options.length; i++) if (sel.options[i].getAttribute('data-c') === c) { sel.selectedIndex = i; break; }
})();

// ---- Search, filters, sort, list/grid view, "Show more" ----
(function () {
  var body = document.body, ROOT = body.getAttribute('data-root') || '';
  var qs = new URLSearchParams(location.search);
  var overview = document.querySelector('[data-category-overview]');
  // Old links sometimes opened Teacher Tools by filtering the former combined aisle.
  if (location.pathname === '/category/learning/' && qs.get('cat') === 'teacher-tools') {
    qs.delete('cat');
    var forward = qs.toString();
    location.replace('/category/teacher-tools/' + (forward ? '?' + forward : '') + location.hash);
    return;
  }




  var esc = function (s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); };
  var fold = function (s) { return String(s || '').normalize('NFD').replace(/[\u05be\u05c0\u05c3\u05c6]/g, ' ').replace(/[\u0300-\u036f\u0591-\u05bd\u05bf\u05c1-\u05c2\u05c4-\u05c5\u05c7]/g, '').replace(/[ךםןףץ]/g, function (c) { return 'כמנפצ'['ךםןףץ'.indexOf(c)]; }).toLowerCase().replace(/['’"`״׳]/g, '').replace(/o/g, 'a'); };
  // Keep exact maker identity separate from the more permissive topic/transliteration search.
  var makerKey = function (s) { return String(s || '').normalize('NFKC').trim().replace(/\s+/g, ' ').toLowerCase(); };
  var money = function (p) { return p > 0 ? '$' + Number(p).toFixed(2).replace(/\.00$/, '') : 'Free'; };
  var IDX = null, loading = null;
  var build = document.querySelector('meta[name="appshuk-build"]');
  function load() {
    if (IDX) return Promise.resolve(IDX);
    var get = function (f) { return fetch(ROOT + f + (build ? '?v=' + encodeURIComponent(build.content) : '')).then(function (r) { return r.json(); }); };
    if (!loading) loading = Promise.all([get('search-index.json')]).then(function (x) {
      return window.AppShukIndexHook ? window.AppShukIndexHook(x) : x;   // backend build only: listings from the database
    }).then(function (x) {
      var j = x[0];
      j.subBy = {}; j.doorBy = {};
      j.doors.forEach(function (d) { j.doorBy[d.s] = d; });
      j.subs.forEach(function (s) { j.subBy[s.s] = s; });
      j.all = j.apps;
      j.all.forEach(function (a) { a.h = fold(a.h); a.ht = fold(a.ht); a.hm = fold(a.a); });
      IDX = j; return j;
    });
    return loading;
  }
  // Snapshot text must not be maintained separately from the published listing index.
  var catalogCounters = document.querySelectorAll('[data-catalog-count]');
  var doorVisibility = document.querySelectorAll("[data-door-visibility], [data-door-empty-link]");
  if (catalogCounters.length || doorVisibility.length) load().then(function (j) {
    var slugs = new Set(), subs = Object.create(null), doors = Object.create(null);
    function record(map, key, listing) {
      if (!map[key]) map[key] = new Set();
      map[key].add(listing);
    }
    j.all.forEach(function (a) {
      slugs.add(a.s);
      a.c.forEach(function (key) {
        var sub = j.subBy[key];
        if (!sub) return;
        record(subs, key, a.s);
        record(doors, sub.d, a.s);
      });
    });
    doorVisibility.forEach(function (el) {
      var key = el.dataset.doorVisibility || el.dataset.doorEmptyLink;
      var populated = !!doors[key] && doors[key].size > 0;
      el.hidden = el.hasAttribute('data-door-visibility') ? !populated : populated;
    });
    if (overview) {
      var sections = document.querySelectorAll('.catlist .catcard:not([hidden])').length;
      var categories = document.querySelectorAll('.catlist .catcard:not([hidden]) li a').length;
      overview.textContent = sections + ' sections, ' + categories + ' categories. New apps are added as makers submit them.';
    }
    catalogCounters.forEach(function (el) {
      var key = el.getAttribute('data-catalog-count').split(':'), n = slugs.size;
      if (key[0] === 'door') n = doors[key[1]] ? doors[key[1]].size : 0;
      if (key[0] === 'sub') n = subs[key[1]] ? subs[key[1]].size : 0;
      if (key[0] === 'sub') { el.textContent = n; el.hidden = false; }
      else if (key[0] === 'total') el.textContent = n === 1 ? 'Explore 1 app or website' : 'Explore ' + n + ' apps and websites';
      else if (key[0] === 'hint') el.textContent = 'Search ' + n + (n === 1 ? ' app' : ' apps');
      else el.textContent = n + (n === 1 ? ' app' : ' apps') + (!n && el.hasAttribute('data-empty-coming-soon') ? ' · Coming soon' : '');
    });
  }).catch(function () { /* Keep the neutral fallback if the index is unavailable. */ });

  function href(a) { if (a.dyn) return ROOT + 'app/?s=' + encodeURIComponent(a.s); return ROOT + 'apps/' + a.s + '/'; }
  // Related work uses only the published directory, across all categories.
  var listingPath = location.pathname.match(/^\/apps\/([a-z0-9-]+)(?:\/index\.html|\/)?$/);
  var detailGrid = document.querySelector('.detail-main .detail-grid');
  if (listingPath && detailGrid) load().then(function (j) {
    var item = j.all.find(function (a) { return a.s === listingPath[1]; });
    if (!item || !makerKey(item.a)) return;
    var others = j.all.filter(function (a) { return a.s !== item.s && makerKey(a.a) === makerKey(item.a); });
    others.sort(function (a, b) { return a.t.localeCompare(b.t); });
    if (!others.length) return;
    var section = document.createElement('section');
    section.className = 'detail-related';
    section.setAttribute('aria-labelledby', 'h-maker-related');
    section.innerHTML = '<h2 id="h-maker-related">More from this maker</h2><div class="market-related">' + others.map(function (a) {
      var category = j.subBy[a.c[0]];
      return '<a class="market-card" href="' + esc(href(a)) + '"><span class="ico">' + thumb(a) + '</span><div><h3>' + esc(a.t) + '</h3>' + (category ? '<small>' + esc(category.n) + '</small>' : '') + '</div><p>' + esc(a.d) + '</p></a>';
    }).join('') + '</div><p><a class="app-tag-link" href="' + ROOT + 'search/?q=' + encodeURIComponent(item.a) + '">See all listings from ' + esc(item.a) + '</a></p>';
    detailGrid.after(section);
  }).catch(function () { /* A directory load failure does not affect the listing. */ });
  function thumb(a) {
    if (a.img) return '<img src="' + (/^https?:/.test(a.img) ? '' : ROOT) + esc(a.img) + '" alt="" width="56" height="56" loading="lazy">';
    return '<span class="ico-letters" aria-hidden="true">' + esc(a.t.split(/\s+/).slice(0, 2).map(function (w) { return w[0]; }).join('')) + '</span>';
  }
  function row(a) {
    var d = IDX.doorBy[IDX.subBy[a.c[0]].d];
    return '<li class="row" style="--c:' + d.c + ';--t:' + d.t + '"><a href="' + href(a) + '"><span class="ico">' + thumb(a) + '</span><span class="row-main"><span class="row-title">' + esc(a.t) +
      '</span><span class="row-by">' + (a.sm ? '<b class="tag">Sample</b> ' : '') + 'by ' + esc(a.a) + '</span><span class="row-short">' + esc(a.d) +
      '</span></span><span class="row-chips"><span class="chip chip-age">' + esc(a.g) + '</span></span></a></li>';
  }
  // Synonyms: groups of words people use for the same thing (spelling variants, English and Hebrew terms).
  // Any word in a group finds apps that use any other word in it. Edit freely: one array per group.
  var SYN_GROUPS = [
    ['shul', 'synagogue', 'beis knesses', 'beit knesset', 'beis haknesses', 'temple'],
    ['siddur', 'sidur', 'סידור', 'סדור', 'סידורים', 'prayer book', 'prayerbook', 'tefillah', 'tefila', 'tefilla', 'prayers', 'davening'],
    ['daven', 'davening', 'pray', 'prayer', 'tefillah'],
    ['tehillim', 'psalms', 'tehilim', 'tillim'],
    ['chumash', 'bible', 'torah', 'תורה', 'pentateuch', 'tanach', 'tanakh', 'navi'],
    ['gemara', 'talmud', 'gemarah', 'daf yomi', 'daf'],
    ['mishnah', 'mishna', 'mishnayos', 'mishnayot'],
    ['parsha', 'parshah', 'parashah', 'parasha', 'torah portion', 'weekly portion', 'sedra'],
    ['halacha', 'halachah', 'halakha', 'halakhah', 'jewish law', 'psak'],
    ['shabbos', 'שבת', 'shabbat', 'shabbas', 'sabbath', 'shabbes'],
    ['yom tov', 'yomtov', 'holiday', 'holidays', 'chag', 'yontif', 'yom tuv'],
    ['hanukkah', 'chanukah', 'chanuka', 'hanuka', 'channukah', 'hannukah'],
    ['passover', 'pesach', 'pesah', 'pesakh'],
    ['sukkos', 'sukkot', 'succos', 'succot', 'sukkah'],
    ['shavuos', 'shavuot', 'shevuos'],
    ['rosh hashanah', 'rosh hashana', 'rosh hashanna', 'new year'],
    ['yom kippur', 'yom kipur'],
    ['purim', 'megillah', 'megila', 'megilla'],
    ['tisha bav', 'tisha b\'av', 'tishah bav', 'tisha b av'],
    ['kosher', 'כשר', 'כשרות', 'kashrus', 'kashrut', 'kashruth', 'kasher', 'hechsher', 'hechsher'],
    ['mikvah', 'mikveh', 'mikva', 'mikvaot', 'mikvaos', 'ritual bath', 'taharas hamishpacha', 'family purity', 'niddah'],
    ['minyan', 'מניין', 'מנין', 'מניינים', 'minyanim', 'quorum', 'prayer times', 'prayer service'],
    ['zmanim', 'זמנים', 'זמני היום', 'zman', 'zmaniyot', 'halachic times', 'prayer times', 'candle lighting', 'sunset', 'sunrise', 'shkiah', 'shkia'],
    ['luach', 'calendar', 'luach hashana', 'hebrew calendar', 'jewish calendar', 'hebrew date'],
    ['yahrzeit', 'yahrtzeit', 'yartzeit', 'yortzeit', 'jahrzeit', 'memorial', 'kaddish'],
    ['tzedakah', 'tzedaka', 'charity', 'donate', 'donation', 'giving', 'maaser', 'maasar', 'tithe', 'fundraising'],
    ['kriah', 'קריאה', 'קריאת עברית', 'kria', 'reading', 'learn to read', 'hebrew reading', 'aleph bais', 'alef bet', 'alef beis', 'aleph beis', 'alephbet'],
    ['nekudos', 'nikud', 'nekudot', 'vowels'],
    ['chavrusa', 'chevruta', 'chavruta', 'havruta', 'study partner', 'learning partner'],
    ['shidduch', 'shidduchim', 'shiduch', 'dating', 'matchmaking'],
    ['simcha', 'simchas', 'simchah', 'simchos', 'wedding', 'bar mitzvah', 'bas mitzvah', 'bat mitzvah'],
    ['recipe', 'recipes', 'cooking', 'cook', 'baking'],
    ['kids', 'children', 'child', 'kid', 'yeladim', 'little ones', 'toddler', 'preschool', 'ganenet'],
    ['game', 'games', 'puzzle', 'puzzles', 'trivia', 'quiz', 'quizzes'],
    ['teacher', 'teachers', 'rebbi', 'morah', 'educator', 'classroom'],
    ['school', 'yeshiva', 'yeshivah', 'mosad', 'mosdos', 'cheder', 'seminary', 'day school'],
    ['rav', 'rabbi', 'rebbe', 'rabbanim'],
    ['shiur', 'shiurim', 'lecture', 'lectures', 'class', 'classes', 'audio', 'podcast', 'podcasts'],
    ['tefillin', 'tfillin', 'phylacteries', 'tefilin'],
    ['brachos', 'brachot', 'berachos', 'berachot', 'blessings', 'bracha', 'beracha', 'brocha'],
    ['bentching', 'birkas hamazon', 'birkat hamazon', 'benching', 'grace after meals', 'bircas hamazon', 'bentsch'],
    ['hebrew', 'ivrit', 'lashon kodesh', 'loshon kodesh'],
    ['yiddish', 'mamaloshen', 'mame loshn'],
    ['sefiras haomer', 'sefirat haomer', 'omer', 'sefira', 'sefirah', 'counting the omer', 'sfirat haomer'],
    ['teshuva', 'teshuvah', 'repentance', 'tshuva'],
    ['israel', 'eretz yisrael', 'eretz yisroel', 'aliyah', 'aliya'],
    ['chabad', 'lubavitch', 'chitas', 'rebbe', 'tanya'],
    ['ashkenaz', 'ashkenazi', 'ashkenaz'],
    ['sefard', 'sephardi', 'sfard', 'sefardi', 'sephard', 'edot hamizrach', 'mizrach'],
    ['business', 'productivity', 'accounting', 'invoice', 'crm'],
    ['ai', 'artificial intelligence', 'chatbot', 'assistant', 'gpt'],
    ['shopping', 'store', 'stores', 'buy', 'deals', 'clothing', 'clothes', 'fashion'],
    ['community', 'neighborhood', 'regional'],
    ['music', 'songs', 'song', 'niggun', 'nigunim', 'singing'],
    ['stories', 'story', 'books', 'book', 'read aloud', 'sipurim'],
    ['sefarim', 'seforim', 'sefer', 'books', 'jewish books', 'library'],
    ['parenting', 'family', 'chinuch', 'raising kids'],
    ['tznius', 'tznius', 'tzniut', 'modesty', 'modest'],
    ['app', 'apps', 'application', 'software', 'program']
  ];
  var SYN_IDX = null;
  function synIndex() {
    if (SYN_IDX) return SYN_IDX;
    SYN_IDX = {};
    SYN_GROUPS.forEach(function (g, i) {
      g.forEach(function (t) { var k = fold(t); (SYN_IDX[k] = SYN_IDX[k] || []).push(i); });
    });
    return SYN_IDX;
  }
  // Turns the query into "terms"; each term is a list of folded alternatives, any one of which may match.
  // Multi-word phrases ("prayer book") are matched first, then single words.
  function queryTerms(q) {
    var words = fold(q).split(/\s+/).filter(Boolean), idx = synIndex(), out = [], i = 0;
    while (i < words.length) {
      var took = 0;
      for (var n = Math.min(3, words.length - i); n >= 1 && !took; n--) {
        var phrase = words.slice(i, i + n).join(' ');
        if (n > 1 && !idx[phrase]) continue;
        var alts = [phrase], groups = idx[phrase] || [];
        groups.forEach(function (gi) { SYN_GROUPS[gi].forEach(function (t) { var f = fold(t); if (alts.indexOf(f) < 0) alts.push(f); }); });
        out.push({ w: phrase, alts: alts, syn: groups.length > 0 }); took = n;
      }
      i += took || 1;
    }
    return out;
  }
  // Search: every word must match somewhere (or one of its synonyms); exact title matches rank first
  function search(q, list) {
    var key = makerKey(q);
    var makerMatches = key ? list.filter(function (a) { return makerKey(a.a) === key; }) : [];
    if (makerMatches.length) return makerMatches.sort(function (a, b) { return a.t.localeCompare(b.t); });
    var terms = queryTerms(q);
    if (!terms.length) return [];
    return list.map(function (a) {
      var score = 0;
      for (var i = 0; i < terms.length; i++) {
        var t = terms[i], best = 0;
        for (var j = 0; j < t.alts.length; j++) {
          var w = t.alts[j], sc = 0;
          if (a.h.indexOf(w) < 0 && a.hm.indexOf(w) < 0) continue;
          var boundary = new RegExp('(?:^|[^\\p{L}\\p{N}])' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?=$|[^\\p{L}\\p{N}])', 'u');
          if (a.ht === w) sc = 80;
          else if (boundary.test(a.ht)) sc = a.ht.indexOf(w) === 0 ? 63 : 58;
          else if (a.ht.indexOf(w) >= 0) sc = 26;
          var tagExact = a.tags.some(function (tg) { return fold(tg) === w; });
          var tagPhrase = a.tags.some(function (tg) { return boundary.test(fold(tg)); });
          sc = Math.max(sc, boundary.test(a.hm) ? 54 : a.hm.indexOf(w) >= 0 ? 21 : 0, tagExact ? 36 : tagPhrase ? 31 : 0, boundary.test(fold(a.d)) ? 12 : boundary.test(a.h) ? 7 : 2);
          // A Shabbat times feature is more relevant here than a one-off tag on a broader app.
          if (/^(shabbas|shabbat|sabbath|shabbes)$/.test(w) && /\b(?:shabbas|shabbat|sabbath|shabbes) (?:times|zmanim)\b/.test(a.h)) sc = Math.max(sc, 48);
          if (j > 0) sc = Math.max(1, sc - 2); // spelling variants take only a small tie-break penalty
          if (sc > best) best = sc;
        }
        if (!best) return null;
        score += best;
      }
      return { a: a, score: score };
    }).filter(Boolean).sort(function (x, y) { return y.score - x.score || x.a.t.localeCompare(y.a.t); }).map(function (x) { return x.a; });
  }
  // Offer one correction only for a single unambiguous, one-edit miss. Keep normal matches unchanged.
  function oneEdit(a, b) {
    if (a === b || Math.abs(a.length - b.length) > 1) return false;
    if (a.length > b.length) return oneEdit(b, a);
    var i = 0; while (i < a.length && a[i] === b[i]) i++;
    if (a.length < b.length) return a.slice(i) === b.slice(i + 1);
    return a.slice(i + 1) === b.slice(i + 1) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
  }
  function correction(q, apps) {
    if (!/^[a-z]{4,30}$/i.test(q)) return '';
    var word = q.toLowerCase(), candidates = new Map();
    function add(t, preferred) {
      (t.toLowerCase().match(/[a-z]{4,30}/g) || []).forEach(function (w) {
        if (oneEdit(word, w)) candidates.set(w, (candidates.get(w) || false) || preferred);
      });
    }
    SYN_GROUPS.forEach(function (group) { add(group[0], true); });
    apps.forEach(function (a) { add(a.t, false); });
    var viable = []; candidates.forEach(function (preferred, w) { if (search(w, apps).length) viable.push({w:w, canonical:preferred}); });
    var topic = viable.filter(function (v) { return v.canonical; });
    if (topic.length === 1) return topic[0].w;
    return viable.length === 1 ? viable[0].w : '';
  }
  function sectionHits(q) {
    if (IDX.all.some(function (a) { return makerKey(a.a) === makerKey(q); })) return [];
    var w = fold(q).trim(); if (w.length < 2) return [];
    var out = [], ws = queryTerms(q).reduce(function (acc, t) { return acc.concat(t.alts); }, [w]);
    var hit = function (h) { return ws.some(function (x) { return x.length > 1 && h.indexOf(x) >= 0; }); };
    var matchedDoors = IDX.doors.filter(function (d) { return hit(d.h); });
    matchedDoors.forEach(function (d) { out.push({ n: d.n, u: ROOT + 'category/' + (d.path || d.s) + '/', k: 'Section' }); });
    IDX.subs.forEach(function (s) {
      if (!hit(s.h)) return;
      var door = matchedDoors.find(function (d) { return s.d === d.s && makerKey(s.n) === makerKey(d.n); });
      // Keep the broader suggestion only if both names and actual listing sets are identical.
      if (door && IDX.all.every(function (a) {
        return a.c.includes(s.s) === a.c.some(function (key) { return IDX.subBy[key] && IDX.subBy[key].d === door.s; });
      })) return;
      out.push({ n: s.n, u: ROOT + 'category/' + (s.path || ((IDX.doorBy[s.d].path || s.d) + '/' + s.s)) + '/', k: 'Category' });
    });
    IDX.tags.forEach(function (t) { if (fold(t.n).indexOf(w) === 0) out.push({ n: t.n, u: ROOT + 'search/?tag=' + encodeURIComponent(t.n), k: 'Tag' }); });
    return out.slice(0, 4);
  }

  // ---- Instant suggestions under every search box ----
  document.querySelectorAll('.js-search').forEach(function (input) {
    var box = document.getElementById(input.getAttribute('aria-controls'));
    var form = input.form, onSearchPage = !!document.querySelector('.browse[data-scope="search"]') && form.classList.contains('big');
    var hide = function () { box.hidden = true; input.setAttribute('aria-expanded', 'false'); };
    input.addEventListener('focus', load);
    input.addEventListener('input', function () {
      if (onSearchPage) return; // the results list itself updates on the search page
      var q = input.value.trim();
      if (!q) return hide();
      load().then(function () {
        var hits = search(q, IDX.all), secs = sectionHits(q), html = '';
        hits.slice(0, 5).forEach(function (a) {
          var subtitle = !makerKey(a.a) || makerKey(a.a) === makerKey(a.t) ? a.d : a.a;
          html += '<a role="option" class="sg-app" href="' + href(a) + '"><span class="ico">' + thumb(a) + '</span><span><b>' + esc(a.t) + '</b>' + (subtitle ? '<small>' + esc(subtitle) + '</small>' : '') + '</span></a>';
        });
        secs.forEach(function (s) { html += '<a role="option" class="sg-sec" href="' + s.u + '"><small>' + s.k + '</small> ' + esc(s.n) + '</a>'; });
        html += hits.length ? '<a role="option" class="sg-all" href="' + ROOT + 'search/?q=' + encodeURIComponent(q) + '">See all ' + hits.length + ' result' + (hits.length > 1 ? 's' : '') + '</a>'
          : (secs.length ? '' : '<p class="sg-none">No apps match “' + esc(q) + '” yet.</p>');
        box.innerHTML = html; box.hidden = false; input.setAttribute('aria-expanded', 'true');
      });
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') return hide();
      if (box.hidden) return;
      var items = box.querySelectorAll('a[role="option"]');
      if (!items.length) return;
      var cur = -1;
      items.forEach(function (it, i) { if (it.classList.contains('active')) cur = i; });
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        var n = e.key === 'ArrowDown' ? (cur + 1) % items.length : (cur <= 0 ? items.length - 1 : cur - 1);
        items.forEach(function (it) { it.classList.remove('active'); });
        items[n].classList.add('active');
        items[n].scrollIntoView({ block: 'nearest' });
      } else if (e.key === 'Enter' && cur >= 0) {
        e.preventDefault();
        location.href = items[cur].href;
      }
    });
    document.addEventListener('click', function (e) { if (!form.contains(e.target)) hide(); });
  });

  // ---- Browsable lists ----
  var VIEW_KEY = 'appshuk-view';
  function getView() { try { var v = localStorage.getItem(VIEW_KEY); if (v) return v; } catch (e) {} return window.matchMedia('(min-width: 760px)').matches ? 'grid' : 'list'; }
  var F = window.AppShukFilters;
  var CTX = null;
  document.querySelectorAll('.browse').forEach(function (el) {
    var scope = el.getAttribute('data-scope');
    var ul = el.querySelector('.rows');
    if (el.classList.contains('plain')) return;
    var categoryAfter = /^(door|sub):/.test(scope) && document.querySelector('[data-category-updates-after]');
    var categorySlot = categoryAfter ? document.createElement('li') : null;
    if (categorySlot) {
      categorySlot.className = 'category-updates-slot';
      categorySlot.setAttribute('role', 'presentation');
    }
    function renderRows(cards) {
      if (!categorySlot) { ul.innerHTML = cards.map(row).join(''); return; }
      // Keep the same connected form during every filter/sort change, including zero results.
      if (!categorySlot.parentNode) {
        categorySlot.append.apply(categorySlot, Array.from(categoryAfter.childNodes));
        ul.append(categorySlot);
      }
      if (!cards.length && none.nextElementSibling !== ul) ul.before(none);
      Array.from(ul.children).forEach(function (child) { if (child !== categorySlot) child.remove(); });
      categorySlot.insertAdjacentHTML('beforebegin', cards.slice(0, 3).map(row).join(''));
      categorySlot.insertAdjacentHTML('afterend', cards.slice(3).map(row).join(''));
    }
    var st = F.parse(location.search);
    var shown = 20, view = getView();
    var nEl = el.querySelector('[data-n]'), more = el.querySelector('.more-wrap'), none = el.querySelector('.none-msg');
    var panel = el.querySelector('.fpanel'), fbtn = el.querySelector('.fbtn'), badge = el.querySelector('.fbadge');
    var chipsBox = el.querySelector('.achips'), chipsList = el.querySelector('.achips-list');
    var qInput = scope === 'search' ? document.querySelector('.search.big .js-search') : null;
    if (qInput) qInput.value = st.q;
    var sortSel = el.querySelector('select[data-f="sort"]');
    var bestOption = sortSel.querySelector('option[value="best"]');
    sortSel.addEventListener('change', function () { st.sort = sortSel.value; shown = 20; render(true); });
    // Panel inputs <-> state
    var inputs = panel.querySelectorAll('input');
    function toInputs() {
      inputs.forEach(function (i) {
        if (i.name === 'max') i.checked = (+i.value === st.max);
        else i.checked = (st[i.name] || []).indexOf(i.value) >= 0;
      });
      panel.querySelectorAll('.fo-subs').forEach(function (box) {
        var d = box.getAttribute('data-door');
        box.hidden = !(st.sec.indexOf(d) >= 0 || [].some.call(box.querySelectorAll('input'), function (i) { return i.checked; }));
      });
    }
    function fromInputs() {
      F.GROUPS.forEach(function (k) { if (k !== 'tag') st[k] = []; });
      st.max = 0;
      inputs.forEach(function (i) { if (!i.checked) return; if (i.name === 'max') st.max = +i.value; else st[i.name].push(i.value); });
      // a category whose section was unticked goes with it
      if (panel.querySelector('.fo-subs')) st.cat = st.cat.filter(function (c) { return st.sec.indexOf(CTX.subDoor[c]) >= 0; });
    }
    inputs.forEach(function (i) { i.addEventListener('change', function () {
      fromInputs(); toInputs(); shown = 20; render(true);
      if (wide.matches) {
        var start = ul.firstElementChild || (!none.hidden ? none : nEl);
        var top = start.getBoundingClientRect().top;
        if (top < 16) window.scrollTo({top: Math.max(0, window.scrollY + top - 16), behavior: 'instant'});
      }
    }); });
    function clearAll() { var keepQ = st.q, keepSort = st.sort; st = F.empty(); st.q = keepQ; st.sort = keepSort; toInputs(); shown = 20; render(true); }
    el.querySelectorAll('.fp-clear').forEach(function (b) { b.addEventListener('click', clearAll); });
    // Phone: the panel is a full-height sheet
    var wide = window.matchMedia('(min-width: 960px)');
    function openSheet() { panel.classList.add('is-open'); document.documentElement.classList.add('sheet-open'); fbtn.setAttribute('aria-expanded', 'true'); panel.focus(); }
    function closeSheet() { if (!panel.classList.contains('is-open')) return; panel.classList.remove('is-open'); document.documentElement.classList.remove('sheet-open'); fbtn.setAttribute('aria-expanded', 'false'); fbtn.focus(); }
    fbtn.addEventListener('click', function () { if (wide.matches) { panel.focus(); panel.scrollIntoView({ block: 'nearest' }); } else openSheet(); });
    panel.querySelector('.fp-x').addEventListener('click', closeSheet);
    panel.querySelector('.fp-done').addEventListener('click', function () { closeSheet(); el.scrollIntoView({ block: 'start' }); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeSheet(); });
    wide.addEventListener && wide.addEventListener('change', function () { if (wide.matches) closeSheet(); });
    // Chips for active filters, built from the panel's own labels
    function labelOf(name, value) { var i = Array.from(inputs).find(function (input) { return input.name === name && input.value === value; }); return i ? i.parentNode.querySelector('.fo-l').textContent : value; }
    function chips() {
      var html = '';
      F.GROUPS.forEach(function (k) { st[k].forEach(function (v) { html += '<li><button type="button" data-k="' + k + '" data-v="' + esc(v) + '" aria-label="Remove filter: ' + esc(labelOf(k, v)) + '">' + esc(labelOf(k, v)) + '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M6 6l8 8M14 6l-8 8"/></svg></button></li>'; }); });
    // (no price chip: AppShuk shows no prices)
      chipsList.innerHTML = html; chipsBox.hidden = !html;
      chipsList.querySelectorAll('button').forEach(function (b) {
        b.addEventListener('click', function () {
          var k = b.getAttribute('data-k'), v = b.getAttribute('data-v');
          if (k === 'max') st.max = 0; else st[k] = st[k].filter(function (x) { return x !== v; });
          if (k === 'sec') st.cat = st.cat.filter(function (c) { return CTX.subDoor[c] !== v; });
          toInputs(); shown = 20; render(true);
        });
      });
    }
    function setView(v) {
      view = v; el.classList.toggle('as-grid', v === 'grid');
      el.querySelectorAll('[data-view]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-view') === v)); });
    }
    setView(view);
    el.querySelectorAll('[data-view]').forEach(function (b) { b.addEventListener('click', function () { setView(b.getAttribute('data-view')); try { localStorage.setItem(VIEW_KEY, view); } catch (e) {} }); });
    if (more) el.querySelector('.more-btn').addEventListener('click', function () { shown += 20; render(false); });
    function inScope(a) {
      var p = scope.split(':'), k = p[0], v = p[1];
      if (k === 'door') return a.c.some(function (c) { return IDX.subBy[c].d === v; });
      if (k === 'sub') return a.c.indexOf(v) >= 0;
      if (k === 'tag') return a.tags.some(function (t) { return slug(t) === v; });
      return true;
    }
    var noneDefault = none.innerHTML;
    function render(syncUrl) {
      none.innerHTML = noneDefault;
      var q = qInput ? qInput.value.trim() : '';
      st.q = scope === 'search' ? q : '';
      var nf = F.activeCount(st);
      var base = scope === 'search' ? (q ? search(q, IDX.all) : IDX.all) : IDX.all.filter(inScope);
      var list = F.apply(base, st, CTX);
      var defaultSort = q ? 'best' : 'az';
      var effectiveSort = (q || st.sort !== 'best') && st.sort || defaultSort;
      // A hidden legacy option may be present in a bookmarked URL; order and label must still agree.
      if (!Array.from(sortSel.options).some(function (o) { return o.value === effectiveSort; })) effectiveSort = defaultSort;
      if (bestOption) { bestOption.hidden = !q; bestOption.disabled = !q; }
      sortSel.value = effectiveSort; sortSel.classList.toggle('on', effectiveSort !== defaultSort);
      if (effectiveSort !== 'best') list = F.sort(list, effectiveSort);
      renderRows(scope === 'search' ? list : list.slice(0, shown));
      var nTxt = list.length + ' app' + (list.length === 1 ? '' : 's');
      nEl.textContent = (nf ? 'Showing ' : '') + nTxt + (q ? ' for “' + q + '”' : '');
      panel.querySelector('[data-fp-n]').textContent = nTxt;
      panel.querySelector('[data-fp-n2]').textContent = nTxt;
      badge.hidden = !nf; badge.textContent = nf;
      fbtn.classList.toggle('on', !!nf);
      fbtn.setAttribute('aria-label', 'Filters' + (nf ? ', ' + nf + ' on' : ''));
      if (more) more.hidden = scope === 'search' || list.length <= shown;
      // No apps in this place at all (before the first are listed): keep the friendly note, hide the filter bar and count
      var bare = !(scope === 'search' ? IDX.all : IDX.all.filter(inScope)).length;
      el.classList.toggle('is-empty', bare);
      none.hidden = bare ? false : !!list.length;
      if (!list.length && nf && !bare) {
        none.innerHTML = '<div class="empty"><p><strong>No apps match these filters.</strong></p><p>Try removing one, or <button type="button" class="linkbtn">clear all filters</button>.</p></div>';
        none.querySelector('.linkbtn').onclick = clearAll;
      } else if (!list.length && !bare && !noneDefault) {
        none.innerHTML = '<div class="empty"><p><strong>No apps found.</strong></p><p>Try a different search or <a href="' + ROOT + 'search/">browse all apps</a>.</p></div>';
      }
      // counts next to each option; options that would show nothing are greyed
      var fc = F.facets(base, st, CTX);
      panel.querySelectorAll('[data-fn]').forEach(function (i) {
        var p = i.getAttribute('data-fn').split(':'), n = (fc[p[0]] || {})[p[1]] || 0;
        i.textContent = n; i.parentNode.classList.toggle('zero', !n);
      });
      panel.querySelectorAll('.fg').forEach(function (g) {
        var k = g.getAttribute('data-f'), c = k === 'price' ? st.price.length + (st.max ? 1 : 0) : k === 'sec' ? st.sec.length + st.cat.length : (st[k] || []).length;
        var b = g.querySelector('.fg-n'); b.hidden = !c; b.textContent = c;
        if (c) g.open = true;
      });
      chips();
      if (syncUrl && history.replaceState) {
        var s = F.toQuery(st, location.search);
        history.replaceState(null, '', location.pathname + (s ? '?' + s : ''));
      }
      if (scope === 'search') {
        var ss = document.querySelector('.sugg-sections'), secs = q ? sectionHits(q) : [];
        var fix = document.querySelector('.search-correction');
        if (fix) {
          var suggestion = q && !base.length && !secs.length ? correction(q, IDX.all) : '';
          fix.hidden = !suggestion; fix.replaceChildren();
          if (suggestion) {
            var target = document.createElement('a');
            target.href = '?' + F.toQuery(Object.assign({}, st, {q:suggestion}), location.search);
            target.textContent = suggestion;
            fix.append('Did you mean ', target, '?');
          }
        }
        ss.hidden = !secs.length;
        ss.innerHTML = secs.length ? '<ul class="chips">' + secs.map(function (s) { return '<li><a href="' + s.u + '"><small>' + s.k + '</small> ' + esc(s.n) + '</a></li>'; }).join('') + '</ul>' : '';
      }
    }
    load().then(function (j) {
      if (!CTX) { CTX = { subDoor: {} }; j.subs.forEach(function (s) { CTX.subDoor[s.s] = s.d; }); }
      toInputs(); render(false);
      if ((qs.get('filters') === '1' || location.hash === '#filters') && !wide.matches) openSheet();
    });
    if (qInput) {
      qInput.addEventListener('input', function () { shown = 20; if (IDX) render(true); });
      qInput.form.addEventListener('submit', function (e) { e.preventDefault(); qInput.blur(); if (IDX) render(true); });
    }
  });
  function byNew(x, y) { return (y.dt || '').localeCompare(x.dt || '') || x.t.localeCompare(y.t); }
  function slug(t) { return String(t).trim().toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9\u0590-\u05ff]+/g, '-').replace(/^-|-$/g, ''); }

})();

// Submit form: tags limited to 5
(function () {
  var t = document.getElementById('f-tags');
  if (!t) return;
  t.addEventListener('input', function () {
    var n = t.value.split(',').filter(function (x) { return x.trim(); }).length;
    t.setCustomValidity(n > 5 ? 'Up to 5 tags, please.' : '');
  });
})();

// "Request a quote" (school / organization licenses): opens a short form; sending builds an email to the maker with AppShuk copied.
(function () {
  var btns = document.querySelectorAll('.quote-open');
  btns.forEach(function (btn) {
    var form = document.getElementById(btn.getAttribute('aria-controls'));
    if (!form) return;
    btn.addEventListener('click', function () {
      var open = form.hidden;
      form.hidden = !open;
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) { var f = form.querySelector('input'); if (f) { form.scrollIntoView({ behavior: 'smooth', block: 'start' }); setTimeout(function () { f.focus({ preventScroll: true }); }, 350); } }
    });
    form.addEventListener('submit', function (e) {
      if (!form.checkValidity()) return;
      e.preventDefault();
      var fd = new FormData(form), lines = [];
      fd.forEach(function (v, k) { if (String(v).trim()) lines.push(k + ': ' + String(v).trim()); });
      var app = form.getAttribute('data-app');
      var body = 'Hello,\n\nI found ' + app + ' on AppShuk and would like a quote.\n\n' + lines.join('\n') +
        '\n\nThank you.\n\n(Sent from AppShuk, theappshuk.com. AppShuk is copied on this request.)';
      var href = 'mailto:' + form.getAttribute('data-to') +
        '?cc=' + encodeURIComponent(form.getAttribute('data-cc')) +
        '&subject=' + encodeURIComponent('AppShuk quote request: ' + app) +
        '&body=' + encodeURIComponent(body);
      form.setAttribute('data-sent', href);
      window.location.href = href;
    });
  });
})();

// Submit form: the Pricing choice shows the matching price field. The price is information only (shown on the listing):
// it's optional, has no minimum, and the field for a type that isn't picked is turned off so it isn't sent.
(function () {
  var box = document.getElementById('pricing');
  if (!box) return;
  function cur() { var c = box.querySelector('input[name="Pricing"]:checked'); return c ? c.getAttribute('data-p') : 'free'; }
  function update() {
    var p = cur();
    box.querySelectorAll('[data-show]').forEach(function (d) {
      var off = d.getAttribute('data-show') !== p;
      d.hidden = off;
      d.querySelectorAll('input').forEach(function (i) { i.disabled = off; });
    });
  }
  box.addEventListener('change', update);
  update();
})();

/* AppShuk analytics: count outbound clicks on Visit and Website links. */
document.addEventListener('click', function(e){
  var a = e.target.closest && e.target.closest('a[data-visit], a.listing-website');
  if (!a || !window.goatcounter || !goatcounter.count) return;
  var slug = a.getAttribute('data-visit');
  if (!slug && a.classList.contains('listing-website')) {
    var route = location.pathname.match(/^\/apps\/([a-z0-9-]+)(?:\/index\.html)?\/?$/);
    if (route) slug = route[1];
  }
  if (slug && /^[a-z0-9-]+$/.test(slug)) goatcounter.count({path: '/visit/' + slug, title: 'Visit ' + slug, event: true});
});

// Collection actions only copy a canonical public URL or open WhatsApp's chooser.
(function () {
  document.querySelectorAll('[data-copy-collection]').forEach(function (button) {
    button.addEventListener('click', async function () {
      var url = button.getAttribute('data-copy-collection');
      var note = button.parentElement.querySelector('.coll-share-note');
      try { await navigator.clipboard.writeText(url); note.textContent = 'Link copied.'; }
      catch (_) {
        var link = document.createElement('a'); link.href = url; link.textContent = 'Open or copy this collection link';
        note.replaceChildren(link);
      }
    });
  });
})();
