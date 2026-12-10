// AppShuk listings editor: a tiny Cloudflare Worker (free plan).
// - Password login (cookie). Everything under /api needs the cookie.
// - It only talks to GitHub: reads the site files and commits the pages the editor page builds in the browser.
const enc = new TextEncoder();
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
async function hmac(key, msg) {
  const k = await crypto.subtle.importKey('raw', enc.encode(key), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return hex(await crypto.subtle.sign('HMAC', k, enc.encode(msg)));
}
const safeEq = (a, b) => { if (a.length !== b.length) return false; let r = 0; for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i); return r === 0; };
const json = (obj, status = 200, extra = {}) => new Response(JSON.stringify(obj), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store', ...extra } });
const SEC = { 'x-frame-options': 'DENY', 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', 'x-robots-tag': 'noindex, nofollow', 'cache-control': 'no-store' };

// Paths the editor may write: generated pages, the listings data and app icons. Nothing else.
const ALLOWED = /^(index\.html|search\/index\.html|search-index\.json|sitemap\.xml|robots\.txt|admin\/index\.html|category\/[a-z0-9\/-]+\/index\.html|category\/index\.html|apps\/[a-z0-9-]+\/index\.html|build\/listings\.json|img\/apps\/[A-Za-z0-9._-]+\.(png|jpg|jpeg|webp))$/;
const MANAGED = /^(index\.html|search\/index\.html|search-index\.json|sitemap\.xml|robots\.txt|admin\/index\.html|category\/.+|apps\/.+)$/;

async function gh(env, path, init = {}) {
  const r = await fetch('https://api.github.com/repos/' + env.REPO + path, {
    ...init,
    headers: { authorization: 'Bearer ' + env.GITHUB_TOKEN, accept: init.raw ? 'application/vnd.github.raw+json' : 'application/vnd.github+json', 'user-agent': 'appshuk-admin', 'content-type': 'application/json', 'x-github-api-version': '2022-11-28' },
  });
  return r;
}
async function ghJson(env, path, init) {
  const r = await gh(env, path, init);
  if (!r.ok) {
    const t = await r.text();
    const e = new Error('GitHub ' + r.status + (r.status === 401 ? ' (the GitHub access has expired and needs renewing)' : '') + ': ' + t.slice(0, 200));
    e.status = r.status; throw e;
  }
  return r.json();
}

async function authed(req, env) {
  const m = /(?:^|; )as=([^;]+)/.exec(req.headers.get('cookie') || '');
  if (!m) return false;
  const [exp, sig] = m[1].split('.');
  if (!exp || !sig || Number(exp) < Date.now()) return false;
  return safeEq(sig, await hmac(env.SESSION_SECRET, 's' + exp));
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    try {
      if (req.method === 'GET' && url.pathname === '/') return new Response(PAGE, { headers: { 'content-type': 'text/html; charset=utf-8', ...SEC } });
      if (req.method === 'GET' && url.pathname === '/favicon.ico') return new Response('', { status: 204 });
      if (!url.pathname.startsWith('/api/')) return new Response('Not found', { status: 404 });

      if (url.pathname === '/api/login' && req.method === 'POST') {
        if (req.headers.get('x-admin') !== '1') return json({ error: 'bad request' }, 400);
        const { password } = await req.json();
        const a = await hmac(env.SESSION_SECRET, 'pw' + String(password || ''));
        const b = await hmac(env.SESSION_SECRET, 'pw' + env.ADMIN_PASSWORD);
        if (!safeEq(a, b)) { await new Promise((r) => setTimeout(r, 1500)); return json({ error: 'Wrong password' }, 401); }
        const exp = Date.now() + 14 * 864e5;
        const cookie = 'as=' + exp + '.' + (await hmac(env.SESSION_SECRET, 's' + exp)) + '; Path=/; Max-Age=' + 14 * 86400 + '; HttpOnly; Secure; SameSite=Strict';
        return json({ ok: true }, 200, { 'set-cookie': cookie });
      }
      if (url.pathname === '/api/logout') return json({ ok: true }, 200, { 'set-cookie': 'as=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Strict' });
      if (!(await authed(req, env))) return json({ error: 'login' }, 401);
      if (req.method !== 'GET' && req.headers.get('x-admin') !== '1') return json({ error: 'bad request' }, 400);

      if (url.pathname === '/api/me') return json({ ok: true, branch: env.BRANCH, live: env.BRANCH === 'main', site: env.SITE_URL, repo: env.REPO });

      if (url.pathname === '/api/state') {
        const [ref, tree, listings, buildpy, blob] = await Promise.all([
          ghJson(env, '/git/ref/heads/' + env.BRANCH),
          ghJson(env, '/git/trees/' + env.BRANCH + '?recursive=1'),
          gh(env, '/contents/build/listings.json?ref=' + env.BRANCH, { raw: true }),
          gh(env, '/contents/build/build.py?ref=' + env.BRANCH, { raw: true }),
          gh(env, '/contents/build/admin-blob.json?ref=' + env.BRANCH, { raw: true }),
        ]);
        if (!listings.ok || !buildpy.ok) throw new Error('Could not read the site files from GitHub (' + listings.status + '/' + buildpy.status + ')');
        return json({
          branch: env.BRANCH, live: env.BRANCH === 'main', site: env.SITE_URL, commit: ref.object.sha,
          tree: tree.tree.filter((t) => t.type === 'blob' && MANAGED.test(t.path)).map((t) => [t.path, t.sha]),
          listings: await listings.text(), buildpy: await buildpy.text(), adminblob: blob.ok ? await blob.text() : '',
        });
      }

      if (url.pathname === '/api/publish' && req.method === 'POST') {
        const body = await req.json();
        const files = body.files || {};
        const paths = Object.keys(files);
        if (!paths.length) return json({ error: 'Nothing to save' }, 400);
        for (const p of paths) if (!ALLOWED.test(p)) return json({ error: 'Path not allowed: ' + p }, 400);
        const ref = await ghJson(env, '/git/ref/heads/' + env.BRANCH);
        if (body.expect && ref.object.sha !== body.expect) return json({ error: 'The site changed since this page loaded. Reload and try again.' }, 409);
        const commit = await ghJson(env, '/git/commits/' + ref.object.sha);
        const entries = [];
        for (const p of paths) {
          const f = files[p];
          if (f === null) entries.push({ path: p, mode: '100644', type: 'blob', sha: null });
          else if (f.b64 !== undefined) {
            const b = await ghJson(env, '/git/blobs', { method: 'POST', body: JSON.stringify({ content: f.b64, encoding: 'base64' }) });
            entries.push({ path: p, mode: '100644', type: 'blob', sha: b.sha });
          } else entries.push({ path: p, mode: '100644', type: 'blob', content: f.c });
        }
        const tree = await ghJson(env, '/git/trees', { method: 'POST', body: JSON.stringify({ base_tree: commit.tree.sha, tree: entries }) });
        const msg = String(body.message || 'Update listings from the admin editor').slice(0, 200);
        const nc = await ghJson(env, '/git/commits', { method: 'POST', body: JSON.stringify({ message: msg, tree: tree.sha, parents: [ref.object.sha], author: { name: 'AppShuk Admin', email: 'info@theappshuk.com' } }) });
        await ghJson(env, '/git/refs/heads/' + env.BRANCH, { method: 'PATCH', body: JSON.stringify({ sha: nc.sha, force: false }) });
        return json({ ok: true, commit: nc.sha, changed: paths.length });
      }
      return json({ error: 'not found' }, 404);
    } catch (e) {
      return json({ error: String(e.message || e) }, e.status && e.status < 500 ? 502 : 500);
    }
  },
};
