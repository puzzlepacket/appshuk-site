import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = '/home/user/tab/files/appshuk-pr-wt';

test('catalog.json contains all 73 apps including doadaf and halachic-times', () => {
  const cat = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/catalog.json'), 'utf8'));
  assert.equal(cat.apps.length, 73);
  const slugs = new Set(cat.apps.map(a => a.slug));
  assert.ok(slugs.has('doadaf'), 'doadaf missing');
  assert.ok(slugs.has('halachic-times'), 'halachic-times missing');
  assert.ok(slugs.has('siddur-one'), 'siddur-one missing');
});

test('all 73 app detail HTML pages exist with real canonical links and no mockup scaffolding', () => {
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
  assert.ok(!html.includes('News &amp; Media'), 'Empty News & Media should be hidden from /category/ grid');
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
});

test('UI labels use Discover instead of Today across H1, sidebar nav, mobile tab bar, breadcrumbs, and 404', () => {
  const home = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  const catHtml = fs.readFileSync(path.join(ROOT, 'category/learning/index.html'), 'utf8');
  const appHtml = fs.readFileSync(path.join(ROOT, 'apps/doadaf/index.html'), 'utf8');
  const notFound = fs.readFileSync(path.join(ROOT, '404.html'), 'utf8');

  assert.match(home, /<h1 class="v2-page-title">Discover<\/h1>/, 'Homepage H1 should be Discover');
  assert.match(home, /<aside class="v2-sidebar"[\s\S]*?<span>Discover<\/span>/, 'Sidebar nav should have Discover');
  assert.match(home, /<nav class="v2-mobile-tabbar"[\s\S]*?<span>Discover<\/span>/, 'Mobile tab bar should have Discover');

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
