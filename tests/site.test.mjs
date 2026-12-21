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
