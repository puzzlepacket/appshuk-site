/* Draws a listing's share card in the browser from the page's data, so new listings get one with no extra files. */
(() => {
  'use strict';
  const root = document.querySelector('[data-card]');
  if (!root) return;
  const { name, tagline, icon, url, slug } = root.dataset;
  const SIZES = { tall: [1080, 1920], square: [1080, 1080] };
  const FONT = 'Inter, Rubik, "Helvetica Neue", Arial, sans-serif';
  const preview = root.querySelector('img');
  const status = root.querySelector('[role=status]');
  const shareButton = root.querySelector('[data-card-share]');
  const save = root.querySelector('[data-card-download]');
  const choices = [...root.querySelectorAll('[data-card-size]')];
  let file = null, turn = 0;

  const load = (src) => new Promise((done, fail) => {
    const img = new Image();
    img.onload = () => done(img);
    img.onerror = fail;
    img.src = src;
  });
  const isRtl = (text) => /^[^A-Za-z\u0590-\u08FF]*[\u0590-\u08FF]/.test(text);

  function rounded(c, x, y, w, h, r) {
    c.beginPath();
    c.moveTo(x + r, y);
    c.arcTo(x + w, y, x + w, y + h, r);
    c.arcTo(x + w, y + h, x, y + h, r);
    c.arcTo(x, y + h, x, y, r);
    c.arcTo(x, y, x + w, y, r);
    c.closePath();
  }

  // A name in two scripts, like Hebrew (English), breaks at the seam so each line reads in its own direction.
  function parts(text) {
    const mixed = /[\u0590-\u05FF]/.test(text) && /[A-Za-z]/.test(text);
    return mixed ? text.split(/\s+(?=\()|\s+[-\u2013\u2014\u00B7|]\s+/) : [text];
  }

  function wrap(c, text, width) {
    return parts(text).flatMap((part) => wrapPart(c, part, width));
  }

  function wrapPart(c, text, width) {
    const lines = [];
    let line = '';
    for (const word of text.split(/\s+/).filter(Boolean)) {
      const next = line ? `${line} ${word}` : word;
      if (line && c.measureText(next).width > width) { lines.push(line); line = word; }
      else line = next;
    }
    if (line) lines.push(line);
    return lines;
  }

  // Largest size at which the whole text fits the line limit; nothing is ever cut off.
  function fit(c, text, weight, size, width, maxLines) {
    for (;;) {
      c.font = `${weight} ${size}px ${FONT}`;
      const lines = wrap(c, text, width);
      if ((lines.length <= maxLines && lines.every((l) => c.measureText(l).width <= width)) || size <= 24) {
        return { lines, size, font: c.font, height: lines.length * Math.round(size * 1.24) };
      }
      size -= 2;
    }
  }

  function write(c, block, x, y, color) {
    c.font = block.font;
    c.fillStyle = color;
    const step = Math.round(block.size * 1.24);
    block.lines.forEach((line, i) => {
      c.direction = isRtl(line) ? 'rtl' : 'ltr';
      c.fillText(line, x, y + i * step + block.size);
    });
    c.direction = 'ltr';
  }

  // The storefront awning from the AppShuk mark.
  function awning(c, width, depth) {
    const stripes = 8, w = width / stripes;
    for (let i = 0; i < stripes; i++) {
      c.fillStyle = i % 2 ? '#CBE1FF' : '#FFFFFF';
      c.beginPath();
      c.moveTo(i * w, 0);
      c.lineTo((i + 1) * w, 0);
      c.lineTo((i + 1) * w, depth);
      c.arc(i * w + w / 2, depth, w / 2, 0, Math.PI);
      c.closePath();
      c.fill();
    }
  }

  function draw(kind, appIcon, mark) {
    const [W, H] = SIZES[kind], tall = kind === 'tall', mid = W / 2;
    const canvas = document.createElement('canvas');
    canvas.width = W;
    canvas.height = H;
    const c = canvas.getContext('2d');
    const sky = c.createLinearGradient(0, 0, W * 0.2, H);
    sky.addColorStop(0, '#33A6FF');
    sky.addColorStop(0.52, '#007AFF');
    sky.addColorStop(1, '#0051CC');
    c.fillStyle = sky;
    c.fillRect(0, 0, W, H);
    awning(c, W, tall ? 110 : 26);
    c.textAlign = 'center';
    c.textBaseline = 'alphabetic';

    // Header lockup
    const headY = tall ? 250 : 112, markSize = tall ? 104 : 68;
    c.font = `700 ${tall ? 68 : 46}px ${FONT}`;
    const wordWidth = c.measureText('AppShuk').width;
    const left = mid - (markSize + 22 + wordWidth) / 2;
    c.save();
    rounded(c, left, headY, markSize, markSize, markSize * 0.224);
    c.clip();
    c.drawImage(mark, left, headY, markSize, markSize);
    c.restore();
    c.strokeStyle = 'rgba(255, 255, 255, 0.55)';
    c.lineWidth = 2;
    rounded(c, left, headY, markSize, markSize, markSize * 0.224);
    c.stroke();
    c.textAlign = 'left';
    c.fillStyle = '#FFFFFF';
    c.fillText('AppShuk', left + markSize + 22, headY + markSize * 0.72);
    c.textAlign = 'center';

    // Listing panel
    const px = tall ? 80 : 70, pw = W - px * 2;
    const py = tall ? 420 : 214, ph = tall ? 1090 : 660;
    c.save();
    c.shadowColor = 'rgba(0, 34, 96, 0.30)';
    c.shadowBlur = 50;
    c.shadowOffsetY = 20;
    c.fillStyle = '#FFFFFF';
    rounded(c, px, py, pw, ph, tall ? 60 : 44);
    c.fill();
    c.restore();

    const size = tall ? 360 : 230, gap = tall ? 56 : 26, textGap = tall ? 30 : 14;
    const title = fit(c, name, 700, tall ? 82 : 60, pw - 110, tall ? 3 : 2);
    const line = fit(c, tagline, 400, tall ? 46 : 36, pw - 130, tall ? 5 : 3);
    const total = size + gap + title.height + textGap + line.height;
    let y = py + Math.max(30, (ph - total) / 2);

    const ix = mid - size / 2, r = size * 0.224;
    c.save();
    c.shadowColor = 'rgba(0, 0, 0, 0.18)';
    c.shadowBlur = 36;
    c.shadowOffsetY = 14;
    c.fillStyle = '#FFFFFF';
    rounded(c, ix, y, size, size, r);
    c.fill();
    c.restore();
    c.save();
    rounded(c, ix, y, size, size, r);
    c.clip();
    const iw = appIcon.naturalWidth || size, ih = appIcon.naturalHeight || size;
    const scale = Math.min(size / iw, size / ih);
    c.drawImage(appIcon, mid - (iw * scale) / 2, y + (size - ih * scale) / 2, iw * scale, ih * scale);
    c.restore();
    c.strokeStyle = 'rgba(0, 0, 0, 0.10)';
    c.lineWidth = 2;
    rounded(c, ix, y, size, size, r);
    c.stroke();
    y += size + gap;
    write(c, title, mid, y, '#1C1C1E');
    y += title.height + textGap;
    write(c, line, mid, y, '#636366');

    // Address
    const pillW = tall ? 640 : 500, pillH = tall ? 118 : 88;
    const pillY = tall ? 1640 : 950;
    c.fillStyle = '#FFFFFF';
    if (tall) {
      c.font = `500 44px ${FONT}`;
      c.fillText('Find it on AppShuk', mid, 1598);
    }
    rounded(c, mid - pillW / 2, pillY, pillW, pillH, pillH / 2);
    c.fill();
    c.fillStyle = '#0066D6';
    c.font = `700 ${tall ? 54 : 42}px ${FONT}`;
    c.fillText('theappshuk.com', mid, pillY + pillH / 2 + (tall ? 19 : 15));
    return canvas;
  }

  async function render(kind) {
    const mine = ++turn;
    choices.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.cardSize === kind)));
    status.textContent = 'Making your card…';
    try {
      const sample = `${name} ${tagline} AppShuk`;
      if (document.fonts) await Promise.all([400, 500, 700].map((w) => document.fonts.load(`${w} 40px ${w === 400 ? 'Inter' : 'Inter, Rubik'}`, sample).catch(() => [])));
      const [appIcon, mark] = await Promise.all([load(icon), load(root.dataset.mark)]);
      const blob = await new Promise((done) => draw(kind, appIcon, mark).toBlob(done, 'image/png'));
      if (!blob || mine !== turn) return;
      const filename = `${slug}-appshuk-${kind === 'tall' ? 'status' : 'post'}.png`;
      file = new File([blob], filename, { type: 'image/png' });
      if (preview.src) URL.revokeObjectURL(preview.src);
      preview.src = URL.createObjectURL(blob);
      preview.dataset.size = kind;
      preview.hidden = false;
      save.href = preview.src;
      save.download = filename;
      save.hidden = false;
      shareButton.hidden = !navigator.canShare?.({ files: [file] });
      status.textContent = '';
    } catch {
      if (mine === turn) status.textContent = 'The card could not be made. Please reload the page.';
    }
  }

  shareButton.addEventListener('click', async () => {
    if (!file) return;
    try { await navigator.share({ files: [file], text: url }); }
    catch (e) { if (e?.name !== 'AbortError') status.textContent = 'Sharing did not work here. Download the image instead.'; }
  });
  choices.forEach((b) => b.addEventListener('click', () => render(b.dataset.cardSize)));
  render('tall');
})();
