// Draws link-preview pictures with the same code as the share-card page. Run by build_site.py.
// Input (stdin): [{slug, data}]. Output: img/share/<slug>.jpg
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';

const root = process.cwd();
const jobs = JSON.parse(fs.readFileSync(0, 'utf8'));
const TYPES = { '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const page = '<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="/fonts/inter.css"><link rel="stylesheet" href="/fonts/rubik.css"><script src="/share-card.js"></script>';
const server = http.createServer((req, res) => {
  const name = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (name === '/') return res.writeHead(200, { 'content-type': 'text/html' }).end(page);
  const file = path.join(root, path.normalize(name));
  if (!file.startsWith(root) || !fs.existsSync(file)) return res.writeHead(404).end();
  res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' }).end(fs.readFileSync(file));
});
await new Promise((done) => server.listen(0, '127.0.0.1', done));

const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'share-chrome-'));
const chrome = spawn(process.env.CHROME || 'google-chrome', ['--headless=new', '--no-sandbox', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
chrome.on('error', () => { console.error('Share images need Google Chrome (set CHROME to its path).'); process.exit(1); });
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
try {
  let tab;
  for (let i = 0; i < 100 && !tab; i++) {
    await sleep(200);
    try {
      const port = fs.readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0];
      tab = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((t) => t.type === 'page');
    } catch { /* Chrome is still starting. */ }
  }
  if (!tab) throw new Error('Chrome did not start.');
  const ws = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((done) => { ws.onopen = done; });
  let id = 0;
  const waiting = new Map();
  ws.onmessage = (m) => { const d = JSON.parse(m.data); waiting.get(d.id)?.(d); };
  const send = (method, params = {}) => new Promise((done) => { waiting.set(++id, done); ws.send(JSON.stringify({ id, method, params })); });
  const run = async (expression) => {
    const { result } = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
    return result.result.value;
  };
  await send('Page.enable');
  await send('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/` });
  for (let i = 0; i < 50 && !(await run('!!window.AppShukCard')); i++) await sleep(100);
  for (const { slug, data } of jobs) {
    const jpeg = await run(`window.AppShukCard.make('wide', ${JSON.stringify(data)}).then((c) => c.toDataURL('image/jpeg', 0.88))`);
    fs.writeFileSync(path.join(root, 'img', 'share', `${slug}.jpg`), Buffer.from(jpeg.split(',')[1], 'base64'));
  }
  console.log(`Drew ${jobs.length} share images.`);
  ws.close();
} finally {
  chrome.kill();
  server.close();
}
