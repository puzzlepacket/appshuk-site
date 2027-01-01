import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('../', import.meta.url));
const read = file => fs.readFileSync(path.join(ROOT, file), 'utf8');
const catalog = JSON.parse(read('data/catalog.json'));

test('catalog.json has no duplicate apps and includes doadaf and halachic-times', () => {
  const cat = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/catalog.json'), 'utf8'));
  const slugs = new Set(cat.apps.map(a => a.slug));
  assert.equal(slugs.size, cat.apps.length, 'Duplicate slug in catalog');
  assert.ok(slugs.has('doadaf'), 'doadaf missing');
  assert.ok(slugs.has('halachic-times'), 'halachic-times missing');
  assert.ok(slugs.has('siddur-one'), 'siddur-one missing');
});

test('all app detail HTML pages exist with real canonical links and no mockup scaffolding', () => {
  const cat = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/catalog.json'), 'utf8'));
  for (const app of cat.apps) {
    const p = path.join(ROOT, 'apps', app.slug, 'index.html');
    assert.ok(fs.existsSync(p), `Missing app page: ${p}`);
    const html = fs.readFileSync(p, 'utf8');
    assert.match(html, /name="viewport" content="width=device-width, initial-scale=1/);
    assert.ok(!html.includes('Admin Studio'), `Found mockup Admin Studio in ${app.slug}`);
    assert.ok(!html.includes('href="#/'), `Found hash route in ${app.slug}`);
  }
});

test('category grid hides empty News & Media and uses responsive grid', () => {
  const html = fs.readFileSync(path.join(ROOT, 'category/index.html'), 'utf8');
  const catalog = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/catalog.json'), 'utf8'));
  const hasNews = catalog.apps.some((app) => app.primarySectionSlug === 'news');
  assert.equal(html.includes('News &amp; Media'), hasNews, 'News & Media should show on /category/ only when it has apps');
  assert.ok(html.includes('Torah &amp; Learning'), 'Torah & Learning missing');
  assert.ok(html.includes('class="cat-fan"'), 'Fanned squircle icons missing');
});

test('submit, home, and analytics preserve live Cloudflare Workers and Turnstile hooks', () => {
  const home = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  assert.ok(home.includes('updates.js'), 'updates.js missing on home');
  assert.ok(home.includes('feedback.js'), 'feedback.js missing on home');
  assert.ok(home.includes('new-since.js'), 'new-since.js missing on home');
  assert.ok(home.includes('0x4AAAAAAG1A4_M0f88zCdTp'), 'Turnstile sitekey missing on home');
  assert.ok(!home.includes('Admin Studio'), 'Mockup Admin Studio leaked onto home');

  const submit = fs.readFileSync(path.join(ROOT, 'submit/index.html'), 'utf8');
  assert.ok(submit.includes('id="submit-form"'), '#submit-form missing');
  assert.ok(submit.includes('id="draft-demo"'), '#draft-demo missing');
  assert.ok(submit.includes('maker-intake.js'), 'maker-intake.js missing');
  assert.ok(submit.includes('draft-link.js'), 'draft-link.js missing');

  const analytics = fs.readFileSync(path.join(ROOT, 'analytics/index.html'), 'utf8');
  assert.ok(analytics.includes('appshuk-analytics.puzzlepacket.workers.dev'), 'analytics worker missing');
});

test('local assets and screenshots referenced in HTML exist on disk', () => {
  const cat = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/catalog.json'), 'utf8'));
  for (const app of cat.apps) {
    assert.ok(fs.existsSync(path.join(ROOT, app.icon.replace(/^\/+/, ''))), `Missing icon: ${app.icon}`);
    for (const sh of app.shots) {
      if (sh.src.startsWith('/')) {
        assert.ok(fs.existsSync(path.join(ROOT, sh.src.replace(/^\/+/, ''))), `Missing shot: ${sh.src}`);
      }
    }
  }
  assert.ok(fs.existsSync(path.join(ROOT, 'assets/appstore-v2.css')));
  assert.ok(fs.existsSync(path.join(ROOT, 'assets/appstore-v2.js')));
});

test('typography uses Inter + Apple system stack with zero Rubik or 800 weight, and dual icon variants exist with blue active', () => {
  const home = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  const catHtml = fs.readFileSync(path.join(ROOT, 'category/index.html'), 'utf8');
  const appHtml = fs.readFileSync(path.join(ROOT, 'apps/doadaf/index.html'), 'utf8');
  for (const doc of [home, catHtml, appHtml]) {
    assert.ok(doc.includes('/fonts/inter.css'), 'Missing /fonts/inter.css');
    assert.ok(!doc.includes('/fonts/rubik.css'), 'Should not load /fonts/rubik.css');
  }
  assert.ok(fs.existsSync(path.join(ROOT, 'fonts/inter.css')));
  for (const w of [400, 500, 600, 700]) {
    assert.ok(fs.existsSync(path.join(ROOT, `fonts/inter-latin-${w}.woff2`)), `Missing inter ${w}`);
  }

  const css = fs.readFileSync(path.join(ROOT, 'assets/appstore-v2.css'), 'utf8');
  assert.ok(css.includes('"SF Pro Display", "SF Pro Text", "Inter"'), 'Updated --font-sans missing');
  assert.ok(!/font-weight:\s*800/.test(css), 'font-weight: 800 should be capped at 700');

  const buildPy = fs.readFileSync(path.join(ROOT, 'scripts/build_site.py'), 'utf8');
  assert.match(buildPy, /^ICON_THEME\s*=\s*"blue"/m, 'ICON_THEME should default to "blue"');

  for (const v of ['blue', 'navy']) {
    for (const f of ['favicon.svg', 'favicon-96.png', 'favicon.ico', 'appshuk-180.png', 'appshuk-192.png', 'appshuk-512.png', 'appshuk-maskable-512.png']) {
      assert.ok(fs.existsSync(path.join(ROOT, 'icons/variants', v, f)), `Missing variant ${v}/${f}`);
    }
  }
  const activeSvg = fs.readFileSync(path.join(ROOT, 'favicon.svg'), 'utf8');
  const blueSvg = fs.readFileSync(path.join(ROOT, 'icons/variants/blue/favicon.svg'), 'utf8');
  assert.equal(activeSvg, blueSvg, 'Active favicon.svg should match blue variant');
  const mf = JSON.parse(fs.readFileSync(path.join(ROOT, 'manifest.webmanifest'), 'utf8'));
  const maskable = mf.icons.filter(icon => icon.purpose === 'maskable');
  assert.equal(maskable.length, 1, 'Android should have one dedicated adaptive icon');
  assert.match(maskable[0].src, /^\/icons\/appshuk-maskable-512\.png\?v=[0-9a-f]{10}$/);
  assert.equal(maskable[0].sizes, '512x512');
  for (const f of ['appshuk-maskable-source.svg', 'appshuk-maskable-512.png']) {
    assert.deepEqual(fs.readFileSync(path.join(ROOT, 'icons', f)), fs.readFileSync(path.join(ROOT, 'icons/variants/blue', f)));
  }
  assert.match(fs.readFileSync(path.join(ROOT, 'icons/appshuk-maskable-source.svg'), 'utf8'), /scale\(1\.18 1\.05\)/, 'Current blue mark stays wide in the Android maskable icon');
});

test('Discover remains the homepage and the first mobile tab is labeled Home', () => {
  const home = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  const catHtml = fs.readFileSync(path.join(ROOT, 'category/learning/index.html'), 'utf8');
  const appHtml = fs.readFileSync(path.join(ROOT, 'apps/doadaf/index.html'), 'utf8');
  const notFound = fs.readFileSync(path.join(ROOT, '404.html'), 'utf8');

  assert.match(home, /<h1 class="v2-page-title">Discover<\/h1>/, 'Homepage H1 should be Discover');
  assert.match(home, /<aside class="v2-sidebar"[\s\S]*?<span>Discover<\/span>/, 'Sidebar nav should have Discover');
  for (const doc of [home, catHtml, appHtml, notFound]) {
    const mobile = doc.match(/<nav class="v2-mobile-tabbar"[\s\S]*?<\/nav>/)?.[0];
    assert.ok(mobile, 'Mobile tab bar is present');
    assert.match(mobile, /<a class="v2-tab-item" href="\/"[^>]*>[\s\S]*?<span>Home<\/span><\/a>/, 'Home tab links to the homepage');
    assert.doesNotMatch(mobile, /<span>Discover<\/span>/);
    assert.equal((mobile.match(/class="v2-tab-item"/g) ?? []).length, 5);
  }

  for (const doc of [catHtml, appHtml]) {
    assert.match(doc, /<div class="v2-breadcrumbs">[\s\S]*?<a href="\/">Discover<\/a>/, 'Breadcrumbs should root at Discover');
  }
  assert.ok(notFound.includes('Go to Discover'), '404 CTA should say Go to Discover');

  for (const doc of [home, catHtml, appHtml, notFound]) {
    assert.ok(!doc.includes('<span>Today</span>'), 'Found leftover <span>Today</span> nav label');
    assert.ok(!doc.includes('>Today<'), 'Found leftover >Today< UI label');
    assert.ok(!doc.includes('Go to Today'), 'Found leftover Go to Today');
  }
});

test('Featured renders the screenshot eligible apps once each, with no demo pins, and Spotlight rotates collections', () => {
  const home = read('index.html');
  const config = JSON.parse(read('data/featured.json'));
  const shotKinds = new Set(['mob', 'desk', 'maker', 'curated', 'ios', 'android']);
  const expected = config.mode === 'auto'
    ? catalog.apps.filter(app => app.shots.some(shot => shot.src && shotKinds.has(shot.kind))).map(app => app.slug)
    : config.pinned;
  assert.match(home, /id="featured-heading">Featured<\/h2>/);
  assert.doesNotMatch(home, /App of the Day/);
  const featured = [...home.matchAll(/class="today-card today-card--feature" href="\/apps\/([^/]+)\/"/g)].map(([, slug]) => slug);
  if (config.mode === 'auto') assert.deepEqual(featured.toSorted(), expected.toSorted());
  else assert.deepEqual(featured, expected);
  assert.equal(new Set(featured).size, featured.length);
  if (expected.length > 1) {
    assert.ok(home.includes(`data-carousel="featured" data-carousel-mode="${config.mode}"`));
    assert.match(home, /data-carousel-step="-1"[^>]+aria-controls="featured-slides"/);
    assert.match(home, /data-carousel-step="1"[^>]+aria-controls="featured-slides"/);
    assert.match(home, /data-carousel-toggle[^>]+aria-controls="featured-slides"/);
  }
  const spotlight = [...home.matchAll(/class="today-card today-card--highlight" href="\/collections\/#([^"]+)"/g)].map(([, id]) => id);
  assert.deepEqual(spotlight, catalog.collections.slice(1).map(collection => collection.id));
  assert.match(home, /data-carousel="collection-spotlight"/);
});

test('narrow Discover can move the collection promos after New without duplicating cards', () => {
  const home = read('index.html');
  const featured = home.indexOf('data-carousel="featured"');
  const marker = home.indexOf('<template data-discover-collection-start></template>');
  const spotlight = home.indexOf('data-carousel="collection-spotlight"');
  const newApps = home.indexOf('>New on AppShuk</h2>');
  const mobile = home.indexOf('<section aria-label="Featured collections" data-discover-mobile-collections hidden>');
  const picks = home.indexOf('>Editorial Picks</h2>');
  assert.ok(featured >= 0 && featured < marker && marker < spotlight && spotlight < newApps && newApps < mobile && mobile < picks);
  assert.equal(home.match(/data-carousel="collection-spotlight"/g).length, 1);
  const asset = 'assets/discover-mobile-layout.js';
  const hash = createHash('sha256').update(read(asset)).digest('hex').slice(0, 10);
  assert.ok(home.includes(`<script defer src="/${asset}?v=${hash}"></script>`));
});

test('Featured config preserves explicit pin order, allows single/app-icon pins, and rejects invalid pins', () => {
  execFileSync('python3', ['-B', '-c', `
from scripts.build_site import feature_shot, render_feature_app, render_carousel, select_featured_apps

apps = [
  {'slug': 'first', 'name': 'First', 'icon': '/first.png', 'shots': [{'src': '/shot.png', 'kind': 'mob'}]},
  {'slug': 'second', 'name': 'Second', 'icon': '/second.png', 'shots': [{'src': '/fallback.png', 'kind': 'placeholder'}]},
]
assert [app['slug'] for app in select_featured_apps(apps, {'mode': 'auto', 'pinned': ['second']})] == ['first']
pins = select_featured_apps(apps, {'mode': 'pinned', 'pinned': ['second', 'first']})
assert [app['slug'] for app in pins] == ['second', 'first']
assert feature_shot(pins[0]) is None
single = render_carousel([render_feature_app(pins[0])], name='test', label='Test', mode='pinned')
assert 'today-feature-icon' in single and 'data-carousel=' not in single
for config in ({'mode': 'other'}, {'mode': 'pinned', 'pinned': []}, {'mode': 'pinned', 'pinned': ['typo']}, {'mode': 'pinned', 'pinned': ['first', 'first']}):
  try:
    select_featured_apps(apps, config)
  except ValueError:
    continue
  raise AssertionError(f'Invalid featured config passed: {config}')
`], { cwd: ROOT, stdio: 'pipe' });
});

test('canonical app URLs remain in every generated detail, sitemap, and search index', () => {
  const sitemap = read('sitemap.xml');
  const indexed = new Set(JSON.parse(read('search-index.json')).apps.map(app => app.s));
  for (const { slug } of catalog.apps) {
    const url = `https://theappshuk.com/apps/${slug}/`;
    assert.ok(read(`apps/${slug}/index.html`).includes(`<link rel="canonical" href="${url}">`), slug);
    assert.ok(sitemap.includes(`<loc>${url}</loc>`), slug);
    assert.ok(indexed.has(slug), slug);
  }
  for (const doc of ['/category/', '/category/learning/', '/category/tefillah/', '/category/kids/', '/category/shul/']) {
    assert.ok(read(`${doc.slice(1)}index.html`));
    assert.ok(sitemap.includes(`<loc>https://theappshuk.com${doc}</loc>`), doc);
  }
});

test('a collapsed footer appearance fallback keeps System selected by default', () => {
  for (const doc of ['index.html', 'apps/jigzi/index.html', 'category/learning/index.html']) {
    const html = read(doc);
    const header = html.match(/<header class="v2-mobile-topbar(?: v2-mobile-topbar--home)?">[\s\S]*?<\/header>/)?.[0];
    const footer = html.match(/<footer class="v2-site-footer">[\s\S]*?<\/footer>/)?.[0];
    assert.ok(header && footer, doc);
    assert.doesNotMatch(header, /data-theme-choice/);
    if (doc === "index.html") {
      assert.doesNotMatch(header, /aria-label="Quick search"/);
      assert.match(header, /class="v2-mobile-topbar-right home-mobile-actions"/);
      assert.match(header, /href="\/my-shuk\/">My Shuk<\/a>/);
      assert.match(header, /href="\/submit\/">Submit an App<\/a>/);
    }
    else assert.match(header, /aria-label="Quick search"/);
    assert.doesNotMatch(html.match(/<aside class="v2-sidebar"[\s\S]*?<\/aside>/)[0], /data-theme-choice/);
    assert.match(footer, /<details class="v2-footer-appearance">\s*<summary>Appearance<\/summary>/);
    assert.match(footer, /data-theme-choice="auto" aria-pressed="true">System<\/button>/);
    assert.match(footer, /data-theme-choice="light" aria-pressed="false"/);
    assert.match(footer, /data-theme-choice="dark" aria-pressed="false"/);
  }
});

test('homepage and related shelves never leave a blank slot in a row', () => {
  for (const f of ['index.html', 'apps/doadaf/index.html', 'apps/jigzi/index.html']) {
    const doc = fs.readFileSync(path.join(ROOT, f), 'utf8');
    const shelves = [...doc.matchAll(/<div class="(v2-shelf-grid[^"]*)"([^>]*)>\s*((?:<a class="v2-app-row"[\s\S]*?<\/a>\s*)+)<\/div>/g)];
    assert.ok(shelves.length, `${f}: no shelves found`);
    for (const [, cls, attrs, inner] of shelves) {
      const n = inner.split('class="v2-app-row"').length - 1;
      for (const cols of [2, 3]) {
        if (n <= cols || n % cols === 0) continue;
        assert.ok(cls.includes(`shelf-swipe-${cols}`), `${f}: ${n} apps leave a hole in ${cols} columns`);
        const rows = Number(attrs.match(new RegExp(`--rows-${cols}:(\\d)`))[1]);
        assert.equal(n % rows, 0);
      }
    }
  }
});

test('app count, search index, sitemap and app pages all match the catalog', () => {
  const cat = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/catalog.json'), 'utf8'));
  const index = JSON.parse(fs.readFileSync(path.join(ROOT, 'search-index.json'), 'utf8'));
  const home = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  const sitemap = fs.readFileSync(path.join(ROOT, 'sitemap.xml'), 'utf8');
  const slugs = cat.apps.map(a => a.slug);
  assert.deepEqual(index.apps.map(a => a.s), slugs, 'search-index.json is out of date: run python3 scripts/build_site.py');
  assert.ok(home.includes(`<a class="v2-see-all" href="/new/">See All ${slugs.length} ›</a>`), 'Homepage New link count is out of date');
  assert.ok(home.includes('<p class="v2-page-sub">Apps and websites for your Jewish life.</p>'), 'Homepage Discover hero wording is out of date');
  for (const s of slugs) assert.ok(sitemap.includes(`/apps/${s}/`), `${s} missing from sitemap`);
  for (const a of index.apps) assert.ok(a.h && a.ht && a.img && a.dt, `Incomplete search entry for ${a.s}`);
});

test('one-time appearance tip starts hidden on every page', () => {
  for (const f of ['index.html', 'apps/doadaf/index.html', '404.html']) assert.match(read(f), /id="v2-theme-tip"[^>]*hidden/);
});

test('every icon link carries the fingerprint of the current file, so old logos cannot linger', () => {
  const hash = f => createHash('sha256').update(fs.readFileSync(path.join(ROOT, f))).digest('hex').slice(0, 10);
  const check = (src, where) => {
    const m = src.match(/^\/([^?]+)\?v=([0-9a-f]{10})$/);
    assert.ok(m, `${where}: ${src} has no fingerprint`);
    assert.equal(m[2], hash(m[1]), `${where}: ${src} is out of date`);
  };
  for (const icon of JSON.parse(read('manifest.webmanifest')).icons) check(icon.src, 'manifest');
  for (const f of ['index.html', 'apps/jigzi/index.html', '404.html', 'analytics/index.html']) {
    const links = [...read(f).matchAll(/<link rel="(?:icon|apple-touch-icon)"[^>]*href="([^"]+)"/g)];
    assert.ok(links.length >= 2, `${f}: icon links missing`);
    for (const [, href] of links) check(href, f);
  }
  for (const [, src] of read('index.html').matchAll(/class="v2-brand-mark" src="([^"]+)"/g)) check(src, 'brand mark');
});

test('every shared link shows the intended preview image for its route', () => {
  const cat = JSON.parse(read('data/catalog.json'));
  const hashes = new Map();
  const hashOf = image => {
    if (!hashes.has(image)) hashes.set(image, createHash('sha256').update(fs.readFileSync(path.join(ROOT, 'img', image))).digest('hex').slice(0, 10));
    return hashes.get(image);
  };
  for (const f of ['index.html', 'submit/index.html', 'makers/index.html', 'collections/index.html']) { // listing pages: see the share card test below
    const isHome = f === 'index.html';
    const image = isHome ? 'og-appshuk-homepage.jpg' : 'og-appshuk.jpg';
    const alt = isHome ? 'Jewish apps. One shuk. AppShuk storefront with shelves of app icons.' : 'AppShuk: Jewish apps. One shuk.';
    const doc = read(f);
    assert.deepEqual([...doc.matchAll(/<meta property="og:image" content="([^"]+)">/g)].map(m => m[1]), [`https://theappshuk.com/img/${image}?v=${hashOf(image)}`], `${f}: incorrect preview image or fingerprint`);
    for (const [key, value] of Object.entries({type: 'image/jpeg', width: '1200', height: '630', alt})) {
      assert.ok(doc.includes(`<meta property="og:image:${key}" content="${value}">`), `${f}: incorrect preview ${key}`);
    }
    assert.ok(doc.includes('<meta name="twitter:card" content="summary_large_image">'), `${f}: large preview card missing`);
  }
});

test('the shared review wording matches About and links to the existing contact', () => {
  const notice="Every app here is reviewed with a Jewish household in mind, but we're a directory, not the maker. Please <a href=\"/about/#contact\">tell us</a> if something seems off.";
  for(const file of ['index.html','about/index.html','404.html','apps/living-chitas/index.html','submit/index.html']) assert.ok(read(file).includes(`<p class="v2-footer-review">${notice}</p>`), file);
  const about=read('about/index.html'); assert.ok(about.includes(`<p class="about-review-notice">${notice}</p>`)); assert.match(about, /id="contact"/);
});

test('all public shell pages use one production-guarded tracker loader', () => {
  for (const f of ['index.html','new/index.html','apps/living-chitas/index.html','about/index.html','404.html']) {
    const html=read(f); assert.equal((html.match(/src="\/assets\/appshuk-analytics\.js\?/g)||[]).length,1,f); assert.doesNotMatch(html,/gc\.zgo\.at\/count\.js/);
  }
  assert.doesNotMatch(read('analytics/index.html'),/src="\/assets\/appshuk-analytics/);
});

test('maker destination buttons and information links have a matching app marker',()=>{
 const listing=read('apps/living-chitas/index.html');
 assert.equal((listing.match(/data-visit-slug="living-chitas"/g)||[]).length,4);
 assert.match(listing, /href="https:\/\/livingchitas\.com\/" data-visit-slug="living-chitas"/);
 assert.doesNotMatch(listing, /data-visit-slug[^>]*data-ms-save/);
 for (const f of ['index.html','new/index.html','category/teacher-tools/index.html','collections/index.html','search/index.html']) {
   assert.doesNotMatch(read(f), /data-get-links|class="v2-app-row"[^>]*data-visit-slug/, f);
 }
 assert.match(read('assets/appshuk-analytics.js'), /a\[data-visit-slug\]/);
});

test('Mchon Imnusy listing keeps the approved gallery order and does not imply an age rating',()=>{
 const listing=read('apps/mchon-imnusy/index.html');
 assert.match(listing,/Free \+ Paid/);
 assert.match(listing,/shot-gallery--desktop-trio/);
 assert.match(listing,/English, Hebrew, Yiddish \(interface\)/);
 assert.match(listing,/https:\/\/mchonimnusy\.com\/\?lang=en/);
 assert.doesNotMatch(listing,/All ages|<dt>Ages<\/dt>|chatbot/i);
 assert.deepEqual([...listing.matchAll(/data-shot-full="([^"]+)"/g)].map(x=>x[1]),[
  '/img/shots/mchon-imnusy-1-home.webp','/img/shots/mchon-imnusy-2-siddurim.webp','/img/shots/mchon-imnusy-3-chumashim.webp',
 ]);
});


test('listing price shows only when the catalog has explicit pricing', () => {
  for (const app of catalog.apps) {
    const page = read(`apps/${app.slug}/index.html`);
    const badge = page.match(/<p class="detail-price">Price: <strong>([^<]+)<\/strong><\/p>/);
    if (app.pricing) {
      assert.equal(badge?.[1], app.pricingLabel, app.slug);
    } else {
      assert.equal(badge, null, app.slug);
    }
  }
  const bySlug = Object.fromEntries(catalog.apps.map(a => [a.slug, a.pricing]));
  assert.equal(bySlug['nmb-minyanim'], 'free');
  assert.equal(bySlug['shalev'], 'free-plus-paid');
  assert.equal(bySlug['bible-contest'], 'free-plus-paid');
  assert.equal(bySlug['minik-hebrew-adventures'], 'one-time');
  assert.ok(!bySlug['lessondj']);
  assert.ok(!bySlug['easy-call-and-answer']);
  assert.ok(!bySlug['doadaf']);
});

test('Pricing filter is labeled on Search and category pages without changing stored pricing',()=>{
 const filterOptions=[['all','All prices'],['free','Free'],['free-plus-paid','Free + paid'],['one-time','One-time purchase'],['subscription','Subscription']];
 for(const path of ['search/index.html','category/learning/index.html','category/learning/torah-study/index.html']){
  const page=read(path);
  const select=page.match(/<label[^>]*>Pricing\s*<select[^>]*data-v2-price[^>]*>(.*?)<\/select>/s)?.[1];
  assert.ok(select,path);
  const expected = path==='search/index.html' ? [...filterOptions.slice(0,2),['paid','Paid'],...filterOptions.slice(2)] : filterOptions;
  assert.deepEqual([...select.matchAll(/<option value="([^"]+)">([^<]+)<\/option>/g)].map(x=>[x[1],x[2]]),expected);
  assert.doesNotMatch(page,/data-filter-group="price"/);
 }
 const page=read('search/index.html');
 assert.match(page,/data-app-slug="doadaf"[^>]*data-pricing=""/);
 assert.match(page,/data-app-slug="mchon-imnusy"[^>]*data-pricing="free-plus-paid"/);
});

test('browse rows and their View pills are one same-site link to app details', () => {
  for (const file of ['index.html','new/index.html','collections/index.html','search/index.html','category/teacher-tools/index.html','category/kids/games-puzzles/index.html','apps/review-day-games/index.html']) {
    const html = read(file);
    const rows = [...html.matchAll(/<a class="v2-app-row" href="\/apps\/([a-z0-9-]+)\/"([^>]*)>([\s\S]*?)<\/a>/g)];
    assert.ok(rows.length, file);
    assert.equal(rows.length, (html.match(/class="v2-app-row"/g)||[]).length, file);
    for (const [, slug, metadata, contents] of rows) {
      assert.ok(metadata.includes(`data-app-slug="${slug}"`), file);
      assert.match(contents, /<span class="v2-get-btn" aria-hidden="true">VIEW<\/span>/, file);
      assert.doesNotMatch(contents, /<(?:a|button)\b/, file);
    }
  }
  assert.match(read('index.html'), /<span class="story-caption-cta">VIEW<\/span>/);
  assert.match(read('apps/review-day-games/index.html'), /href="https:\/\/reviewdaygames\.com\/" data-visit-slug="review-day-games"[^>]*>Visit website ↗<\/a>/);
});


test('detail pages split destinations and utilities, with full metadata outside the removed strip', () => {
  for (const app of catalog.apps) {
    const page = read(`apps/${app.slug}/index.html`);
    assert.doesNotMatch(page, /detail-strip|detail-stat/, app.slug);
    assert.doesNotMatch(page, /feature-card/, app.slug);
    assert.ok(page.indexOf('id="h-about"') < page.indexOf('aria-label="Information"'), app.slug);
    if (app.shots?.length) assert.ok(page.indexOf('id="h-about"') < page.indexOf('aria-label="Screenshots"'), app.slug);
    assert.match(page, /class="detail-dev"[^>]*>[^<]+<a href="\/category\//, app.slug);
    assert.equal(page.includes('<h3 id="h-topics">Topics</h3>'), Boolean(app.tags?.length), app.slug);
    const information = page.match(/<aside class="detail-box" aria-label="Information">(.*?)<\/aside>/s)?.[1] ?? '';
    for (const [label, value] of [['Platforms', app.platformsLabel], ['Languages', app.languagesLabel], ['Ages', app.ages]]) {
      const tag = `<dt>${label}</dt>`;
      const expected = value ? 1 : 0;
      assert.equal(page.split(tag).length - 1, expected, app.slug);
      assert.equal(information.split(tag).length - 1, expected, app.slug);
    }
    assert.doesNotMatch(page, /<dt>Audience<\/dt>/, app.slug);
    assert.equal(page.includes('<dt>App Store rating</dt>'), Boolean(app.rating), app.slug);
    const destinations = page.match(/<div class="detail-destinations"[^>]*>(.*?)<\/div>/s)?.[1] ?? '';
    const links = [...destinations.matchAll(/<a class="([^"]+)" href="([^"]+)"/g)];
    assert.equal(links.length, app.ctaLinks?.length ?? 0, app.slug);
    for (const [, cls] of links) assert.equal(cls, 'v2-action-btn detail-destination', app.slug);
    assert.match(page, /<div class="detail-actions">\s*<button[^>]+data-ms-save/, app.slug);
    assert.doesNotMatch(destinations, /data-ms-save|data-app-share/, app.slug);
  }
});


test('shared listing link groups keep actual Windows, Mac and custom link paths', () => {
  const cases = {
    filterplus: ['Visit website ↗'],
    artscroll: ['App Store ↗', 'Google Play ↗'],
    anydo: ['Website ↗', 'See pricing ↗', 'App Store ↗'],
    myrabbi: ['Website ↗', 'Try the reader ↗'],
    'alef-bet-practice': ['Website ↗', 'Open the student view ↗'],
  };
  const escape = x => x.replaceAll('&', '&amp;').replaceAll('"', '&quot;');
  for (const [slug, labels] of Object.entries(cases)) {
    const page = read(`apps/${slug}/index.html`);
    const links = [...page.matchAll(/<a class="v2-action-btn detail-destination" href="([^"]+)"[^>]*>([^<]+)<\/a>/g)];
    assert.deepEqual(links.map(m => m[2]), labels, slug);
    assert.deepEqual(links.map(m => m[1]), catalog.apps.find(a => a.slug === slug).ctaLinks.map(a => escape(a.url)), slug);
  }
});


test('Discover offers search and a direct chip to each nonempty directory category', () => {
  const home = read('index.html');
  const area = home.match(/<nav class="home-category-nav"[^>]*>([\s\S]*?)<\/nav>/)?.[1];
  assert.ok(area);
  assert.match(home, /<button type="button" class="v2-spotlight-btn home-search-btn" data-open-spotlight/);
  assert.match(home, /<a class="v2-action-btn home-submit-btn" href="\/submit\/">Submit an App/);
  const dirs = [...read('category/index.html').matchAll(/<a class="cat-tile" href="([^"]+)"/g)].map(m => m[1]);
  assert.deepEqual([...area.matchAll(/<a class="home-category-chip" href="([^"]+)"/g)].map(m => m[1]), dirs);
  assert.ok(home.indexOf('class="home-fast-lane"') < home.indexOf('id="featured-heading"'));
  assert.ok(home.indexOf('class="home-category-nav"') < home.indexOf('data-updates="home"'));
  assert.ok(home.indexOf("New on AppShuk") < home.indexOf('class="home-category-nav"'));
  assert.doesNotMatch(read('new/index.html'), /home-fast-lane/);
});


test('multi-image galleries explain the mobile swipe without changing gallery contents', () => {
  for (const app of catalog.apps) {
    const page = read(`apps/${app.slug}/index.html`);
    assert.equal(page.includes('Swipe to see more screenshots'), (app.shots?.length ?? 0) > 1, app.slug);
    assert.equal((page.match(/data-shot-full=/g) ?? []).length, app.shots?.length ?? 0, app.slug);
  }
});


test('collection overviews show four picks, with complete lists only for larger sets', () => {
  const overview = read('collections/index.html');
  const sitemap = read('sitemap.xml');
  const knownCategories = new Set([...catalog.doors, ...catalog.subs].map(x => x.url));
  for (const col of catalog.collections) {
    const card = overview.split(`<article class="col-card" id="${col.id}">`)[1]?.split('</article>')[0];
    assert.ok(card, col.id);
    const appSlugs = html => [...html.matchAll(/data-app-slug="([^"]+)"/g)].map(x => x[1]);
    assert.deepEqual(appSlugs(card), col.apps.slice(0, 4), col.id);
    const path = `/collections/${col.id}/`;
    if (col.apps.length > 4) {
      assert.ok(card.includes(`class="col-full-link" href="${path}"`), col.id);
      assert.ok(card.includes(`See all ${col.apps.length} apps`), col.id);
      const full = read(`${path.slice(1)}index.html`);
      assert.deepEqual(appSlugs(full), col.apps, col.id);
      assert.ok(full.includes(`href="/collections/#${col.id}"`), col.id);
      assert.ok(sitemap.includes(`https://theappshuk.com${path}`), col.id);
    } else {
      assert.doesNotMatch(card, /class="col-full-link"/, col.id);
      assert.ok(!sitemap.includes(`https://theappshuk.com${path}`), col.id);
    }
    if (col.categoryUrl) {
      assert.ok(knownCategories.has(col.categoryUrl), col.id);
      assert.ok(card.includes(`class="col-category-link" href="${col.categoryUrl}"`), col.id);
    } else {
      assert.doesNotMatch(card, /class="col-category-link"/, col.id);
    }
  }
});

test('Discover and New Apps use listing date, then release time for same-day listings', () => {
  const home = read('index.html');
  const section = home.match(/<section data-new-on-appshuk>([\s\S]*?)<\/section>/)[1];
  const slugs = html => [...html.matchAll(/data-app-slug="([^"]+)"/g)].map(m => m[1]);
  const compare = (a, b) => b.dateAdded.localeCompare(a.dateAdded)
    || ((Date.parse(b.listingReleasedAt) || 0) - (Date.parse(a.listingReleasedAt) || 0))
    || (a.name.toLowerCase() < b.name.toLowerCase() ? -1 : a.name.toLowerCase() > b.name.toLowerCase() ? 1 : 0)
    || a.slug.localeCompare(b.slug);
  const expected = catalog.apps.toSorted(compare).map(a => a.slug);
  const rendered = slugs(section);
  assert.deepEqual(rendered, expected.slice(0, 9));
  assert.deepEqual(slugs(read('new/index.html')), expected);
  for (const [newer, older] of [['torah-live', 'rebbis-toolbox'], ['rebbis-toolbox', 'chinuch-app-marketplace'], ['chinuch-app-marketplace', 'siyag']]) {
    assert.ok(expected.indexOf(newer) < expected.indexOf(older));
  }
  assert.match(section, /--rows-2:1/);
  assert.match(section, /class="v2-new-listing" hidden><span class="v2-unread-dot" aria-hidden="true"><\/span>New since your last visit/);
  assert.doesNotMatch(read('new-since.js'), /replaceChildren/);
});

test('quick search has a field, results and Filters link, without chips', () => {
  const home = read('index.html');
  const overlay = home.slice(home.indexOf('id="v2-spotlight"'), home.indexOf('id="v2-lightbox"'));
  assert.match(overlay, /<input id="v2-spotlight-input" type="search"/);
  assert.match(overlay, /href="\/search\/">Filters<\/a>/);
  assert.match(overlay, /id="v2-spotlight-results"/);
  assert.doesNotMatch(overlay, /data-sp-chip|spotlight-chips|Quick filters/);
  assert.match(read('search/index.html'), /data-v2-price/);
});

test('Search exposes all active categories and platforms and each row carries every category', () => {
  const page = read('search/index.html');
  const options = attr => [...page.match(new RegExp(`<select[^>]+${attr}[^>]*>([\\s\\S]*?)<\\/select>`))[1].matchAll(/<option value="([^"]+)">/g)].map(m=>m[1]);
  const parent = new Map(catalog.subs.map(s=>[s.slug,s.doorSlug]));
  const categoriesByApp = new Map(catalog.apps.map(a=>[a.slug,[...new Set(a.categories.map(c=>parent.get(c)).filter(Boolean))]]));
  const active = new Set([...categoriesByApp.values()].flat());
  assert.deepEqual(options('data-v2-category'), ['all',...catalog.doors.filter(d=>active.has(d.slug)).map(d=>d.slug)]);
  assert.deepEqual(options('data-v2-platform'), ['all','ios','android','web','mac','windows']);
  const rows = [...page.matchAll(/data-app-slug="([^"]+)"[^>]*data-browse-categories="([^"]*)"/g)];
  assert.equal(rows.length,catalog.apps.length);
  for (const [,slug,categories] of rows) assert.deepEqual(categories.split(',').filter(Boolean),categoriesByApp.get(slug),slug);
  assert.doesNotMatch(read('category/learning/index.html'), /data-v2-category|data-v2-platform/);
});

test('AppShuk shell provides the same accessible appearance Settings on desktop and phone', () => {
  for (const file of ['index.html', 'search/index.html', 'apps/review-day-games/index.html', 'submit/index.html']) {
    const html = read(file);
    assert.match(html, /class="v2-nav-link v2-settings-trigger" data-open-settings aria-haspopup="dialog" aria-controls="v2-settings"/);
    assert.match(html, /class="v2-mobile-settings" data-open-settings aria-haspopup="dialog" aria-controls="v2-settings"/);
    const panel = html.match(/<dialog id="v2-settings"[^>]*>[\s\S]*?<\/dialog>/)?.[0];
    assert.ok(panel);
    assert.match(panel, /aria-labelledby="v2-settings-title"/);
    assert.match(panel, /<form method="dialog">/);
    assert.deepEqual([...panel.matchAll(/data-theme-choice="(\w+)"[^>]*>(\w+)<\/button>/g)].map(([, value, label]) => [value, label]), [['auto', 'System'], ['light', 'Light'], ['dark', 'Dark']]);
  }
});


test('Discover keeps both existing phone shortcuts beside Settings and no added quick search', () => {
  const header = read('index.html').match(/<header class="v2-mobile-topbar v2-mobile-topbar--home">([\s\S]*?)<\/header>/)?.[1];
  assert.ok(header);
  assert.match(header, /href="\/my-shuk\/">My Shuk/);
  assert.match(header, /href="\/submit\/">Submit an App/);
  assert.match(header, /data-open-settings/);
  assert.doesNotMatch(header, /data-open-spotlight/);
  const innerHeader=read('search/index.html').match(/<header class="v2-mobile-topbar">([\s\S]*?)<\/header>/)?.[1];
  assert.match(innerHeader, /data-open-settings[\s\S]*data-open-spotlight/);
  assert.match(read('search/index.html'), /data-v2-category/);
});

test('every listing has an unindexed share card linked from its page, and no card outlives its listing', () => {
  const cat = JSON.parse(read('data/catalog.json'));
  const sitemap = read('sitemap.xml');
  for (const app of cat.apps) {
    const card = read(`apps/${app.slug}/card/index.html`);
    assert.ok(card.includes('<meta name="robots" content="noindex">'), app.slug);
    assert.ok(card.includes(`data-url="https://theappshuk.com/apps/${app.slug}/"`), app.slug);
    assert.ok(read(`apps/${app.slug}/index.html`).includes(`href="/apps/${app.slug}/card/"`), app.slug);
  }
  assert.ok(!sitemap.includes('/card/'));
  const slugs = new Set(cat.apps.map((a) => a.slug));
  for (const dir of fs.readdirSync(path.join(ROOT, 'apps'))) if (fs.existsSync(path.join(ROOT, 'apps', dir, 'card'))) assert.ok(slugs.has(dir), dir);
});

test('every listing link previews with its own share card picture', () => {
  const cat = JSON.parse(read('data/catalog.json'));
  const hashes = JSON.parse(read('data/share-images.json'));
  for (const app of cat.apps) {
    const image = `img/share/${app.slug}.jpg`;
    const size = fs.statSync(path.join(ROOT, image)).size;
    assert.ok(size > 10000 && size < 300000, `${image} ${size}`);
    assert.ok(read(`apps/${app.slug}/index.html`).includes(`<meta property="og:image" content="https://theappshuk.com/${image}?v=${hashes[app.slug]}">`), app.slug);
  }
  assert.equal(fs.readdirSync(path.join(ROOT, 'img/share')).length, cat.apps.length);
});

test('every listing has Report this listing, and feedback stays one tap away', () => {
  const cat = JSON.parse(read('data/catalog.json'));
  for (const app of cat.apps) assert.ok(read(`apps/${app.slug}/index.html`).includes('>Report this listing</button>'), app.slug);
  for (const f of ['index.html', 'new/index.html', 'search/index.html', 'apps/jigzi/index.html']) assert.ok(read(f).includes('class="feedback-fab"'), f);
});

test('search puts an exact app name first, then names, makers and descriptions', () => {
  const js = read('assets/appstore-v2.js');
  const part = (from, to) => js.slice(js.indexOf(from), js.indexOf(to));
  const { rank, fold } = new Function(`${part('  function foldText', '  /* Search ranking')}${part('  const CATEGORY_WORDS', '  async function ensureIndex')}return { rank: searchRank, fold: foldText };`)();
  const apps = JSON.parse(read('search-index.json')).apps;
  const find = (typed) => apps.map((a) => ({ a, r: rank(fold(typed), fold(a.t), fold(a.hc), fold(a.hg), fold(`${a.t} ${a.a} ${a.d} ${a.h}`), fold(a.a)) }))
    .filter((m) => m.r !== null).sort((x, y) => x.r - y.r);
  for (const a of apps) assert.equal(find(a.t)[0].a.t, a.t, `exact name not first: ${a.t}`);
  assert.equal(find('Amud')[0].a.s, 'amud');
  assert.ok(find('Michael Behar').some((m) => m.a.s === 'daf-in-pictures' && m.r >= 200 && m.r < 300), 'maker name');
  assert.ok(find('picture riddle').some((m) => m.a.s === 'daf-in-pictures'), 'listing text');
  assert.ok(find('chazara schedule').length, 'description words');
});

test("search finds PuzzlePacket by its maker's surname", () => {
  const index = JSON.parse(read("search-index.json"));
  const rows = Array.isArray(index) ? index : index.apps;
  assert.deepEqual(rows.filter((r) => r.h.includes("platzker") ).map((r) => r.s), ["puzzlepacket"]); // the index folds o to a
});

test('new-since marks clear after the New page or 30 minutes, however often someone visits', async () => {
  const store = new Map();
  const visit = async (slugs, minute, pathname = '/') => {
    const badge = { hidden: true, textContent: '' };
    const run = new Function('localStorage', 'Date', 'fetch', 'document', 'location', read('new-since.js'));
    run(
      { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) },
      { now: () => 1_000_000 + minute * 60_000 },
      async () => ({ ok: true, json: async () => ({ apps: slugs.map((s) => ({ s })) }) }),
      { querySelector: () => null, querySelectorAll: (q) => (q === '[data-new-since]' ? [badge] : []) },
      { pathname, search: '' },
    );
    await new Promise((resolve) => setImmediate(resolve));
    return badge.hidden ? 0 : Number.parseInt(badge.textContent, 10);
  };
  assert.equal(await visit(['a'], 0), 0);
  assert.equal(await visit(['a', 'b'], 60), 1);
  assert.equal(await visit(['a', 'b'], 80), 1);
  assert.equal(await visit(['a', 'b'], 100), 0, 'frequent visits must not keep the mark alive');
  assert.equal(await visit(['a', 'b', 'c'], 200), 1);
  assert.equal(await visit(['a', 'b', 'c'], 201, '/new/'), 1);
  assert.equal(await visit(['a', 'b', 'c'], 202), 0, 'seen on the New page');
});

test('search filters and analytics know every catalog section and subcategory', () => {
  const cat = JSON.parse(read('data/catalog.json'));
  const index = JSON.parse(read('search-index.json'));
  assert.deepEqual(index.doors.map(d => d.s), cat.doors.map(d => d.slug));
  assert.deepEqual(index.subs.map(s => `${s.d}/${s.s}`), cat.subs.map(s => `${s.doorSlug}/${s.slug}`));
});
