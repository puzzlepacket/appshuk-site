/* Draws a listing's share card in the browser from the page's data, so new listings get one with no extra files. */
(() => {
  'use strict';
  const SIZES = { tall: [1080, 1920], square: [1080, 1080], wide: [1200, 630] };
  const FONT = 'Inter, Rubik, "Helvetica Neue", Arial, sans-serif';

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
      if ((lines.length <= maxLines && lines.every((l) => c.measureText(l).width <= width)) || size <= 20) {
        return { lines, size, font: c.font, height: lines.length * Math.round(size * 1.22) };
      }
      size -= 2;
    }
  }

  function write(c, block, x, y, color) {
    c.font = block.font;
    c.fillStyle = color;
    const step = Math.round(block.size * 1.22);
    block.lines.forEach((line, i) => {
      c.direction = isRtl(line) ? 'rtl' : 'ltr';
      c.fillText(line, x, y + i * step + block.size);
    });
    c.direction = 'ltr';
  }

  // The storefront awning from the AppShuk mark.
  function awning(c, width, depth, stripes) {
    const w = width / stripes;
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

  const CHIP = {
    price: { bg: '#007AFF', ink: '#FFFFFF' },
    platform: { bg: '#F2F2F7', ink: '#1C1C1E' },
    badge: { bg: '#E5F1FF', ink: '#0055BF' },
  };

  // Rows of pills that wrap inside a width. Returns the height and a painter.
  function chips(c, items, size, width, align) {
    const h = Math.round(size * 1.85), pad = Math.round(size * 0.72), gap = Math.round(size * 0.42);
    c.font = `600 ${size}px ${FONT}`;
    const rows = [];
    for (const item of items) {
      const label = item.kind === 'badge' ? `\u2713 ${item.text}` : item.text;
      const w = c.measureText(label).width + pad * 2;
      let row = rows[rows.length - 1];
      if (!row || row.width + gap + w > width) rows.push(row = { list: [], width: -gap });
      row.list.push({ label, w, kind: item.kind });
      row.width += gap + w;
    }
    return {
      height: rows.length ? rows.length * (h + gap) - gap : 0,
      paint(x, y) {
        c.font = `600 ${size}px ${FONT}`;
        c.textAlign = 'center';
        rows.forEach((row, i) => {
          let at = align === 'center' ? x - row.width / 2 : x;
          const top = y + i * (h + gap);
          for (const chip of row.list) {
            c.fillStyle = CHIP[chip.kind].bg;
            rounded(c, at, top, chip.w, h, h / 2);
            c.fill();
            c.fillStyle = CHIP[chip.kind].ink;
            c.fillText(chip.label, at + chip.w / 2, top + h / 2 + size * 0.36);
            at += chip.w + gap;
          }
        });
      },
    };
  }

  const items = (kind, list) => list.map((text) => ({ kind, text }));

  function picture(c, appIcon, x, y, size) {
    const r = size * 0.224;
    c.save();
    c.shadowColor = 'rgba(0, 0, 0, 0.16)';
    c.shadowBlur = size * 0.1;
    c.shadowOffsetY = size * 0.04;
    c.fillStyle = '#FFFFFF';
    rounded(c, x, y, size, size, r);
    c.fill();
    c.restore();
    c.save();
    rounded(c, x, y, size, size, r);
    c.clip();
    const iw = appIcon.naturalWidth || size, ih = appIcon.naturalHeight || size;
    const scale = Math.min(size / iw, size / ih);
    c.drawImage(appIcon, x + (size - iw * scale) / 2, y + (size - ih * scale) / 2, iw * scale, ih * scale);
    c.restore();
    c.strokeStyle = 'rgba(0, 0, 0, 0.10)';
    c.lineWidth = 2;
    rounded(c, x, y, size, size, r);
    c.stroke();
  }

  function lockup(c, mark, x, y, size, centered) {
    c.font = `700 ${Math.round(size * 0.66)}px ${FONT}`;
    const gap = size * 0.24;
    const left = centered ? x - (size + gap + c.measureText('AppShuk').width) / 2 : x;
    c.save();
    rounded(c, left, y, size, size, size * 0.224);
    c.clip();
    c.drawImage(mark, left, y, size, size);
    c.restore();
    c.strokeStyle = 'rgba(255, 255, 255, 0.6)';
    c.lineWidth = 2;
    rounded(c, left, y, size, size, size * 0.224);
    c.stroke();
    c.textAlign = 'left';
    c.fillStyle = '#FFFFFF';
    c.fillText('AppShuk', left + size + gap, y + size * 0.73);
  }

  function panel(c, x, y, w, h, r) {
    c.save();
    c.shadowColor = 'rgba(0, 34, 96, 0.30)';
    c.shadowBlur = 44;
    c.shadowOffsetY = 16;
    c.fillStyle = '#FFFFFF';
    rounded(c, x, y, w, h, r);
    c.fill();
    c.restore();
  }

  const spaced = (c, value) => { if ('letterSpacing' in c) c.letterSpacing = value; };

  // A stack of blocks: [height, gap above, painter]. Measured first so the panel fits its contents.
  function stack(parts) {
    const list = parts.filter(Boolean);
    return {
      height: list.reduce((sum, [h, gap], i) => sum + h + (i ? gap : 0), 0),
      paint(top) {
        let y = top;
        list.forEach(([h, gap, paint], i) => { if (i) y += gap; paint(y); y += h; });
      },
    };
  }

  // Tall and square cards: everything centered in one panel.
  function upright(c, kind, data, appIcon, mark) {
    const [W, H] = SIZES[kind], tall = kind === 'tall', mid = W / 2;
    awning(c, W, tall ? 80 : 22, tall ? 8 : 14);
    lockup(c, mark, mid, tall ? 196 : 78, tall ? 96 : 64, true);
    const px = tall ? 60 : 56, pw = W - px * 2, inner = pw - (tall ? 110 : 90);
    const top = tall ? 340 : 170, bottom = tall ? 1615 : 932;
    const pad = tall ? 64 : 34;

    const build = (k) => {
      const n = (v) => Math.round(v * k);
      c.textAlign = 'center';
      const size = n(tall ? 300 : 180);
      spaced(c, '2px');
      const eyebrow = fit(c, data.category.toUpperCase(), 700, n(tall ? 32 : 24), inner, 1);
      spaced(c, '0px');
      const title = fit(c, data.name, 700, n(tall ? 80 : 56), inner, tall ? 3 : 2);
      const by = tall && data.developer && data.developer !== data.name ? fit(c, `by ${data.developer}`, 500, n(38), inner, 2) : null;
      const line = fit(c, data.tagline, 400, n(tall ? 46 : 32), inner, tall ? 5 : 3);
      const text = (block, gap, color, spacing) => [block.height, gap, (y) => {
        c.textAlign = 'center';
        spaced(c, spacing || '0px');
        write(c, block, mid, y, color);
        spaced(c, '0px');
      }];
      const group = (label, list, gap) => {
        if (!list.length) return [];
        const row = chips(c, list, n(40), inner, 'center');
        return [
          [n(30), gap, (y) => {
            c.textAlign = 'center';
            c.font = `700 ${n(28)}px ${FONT}`;
            c.fillStyle = '#8E8E93';
            spaced(c, '2px');
            c.fillText(label, mid, y + n(26));
            spaced(c, '0px');
          }],
          [row.height, n(18), (y) => row.paint(mid, y)],
        ];
      };
      const price = data.price ? items('price', [data.price]) : [];
      const facts = [...price, ...items('platform', data.platforms), ...items('badge', data.badges)];
      const flow = chips(c, facts, n(26), inner, 'center');
      const rule = [2, n(44), (y) => { c.fillStyle = '#E5E5EA'; c.fillRect(px + 70, y, pw - 140, 2); }];
      return stack([
        [size, 0, (y) => picture(c, appIcon, mid - size / 2, y, size)],
        text(eyebrow, n(tall ? 44 : 22), '#007AFF', '2px'),
        text(title, n(tall ? 16 : 8), '#1C1C1E'),
        by && text(by, n(8), '#8E8E93'),
        text(line, n(tall ? 28 : 12), '#48484A'),
        ...(tall
          ? [facts.length && rule, ...group('PRICE', price, n(34)), ...group('AVAILABLE ON', items('platform', data.platforms), n(34)), ...group('GOOD TO KNOW', items('badge', data.badges), n(34))].filter(Boolean)
          : [facts.length && [flow.height, n(24), (y) => flow.paint(mid, y)]]),
      ]);
    };

    let k = 1, body = build(k);
    while (body.height > bottom - top - pad * 2 && k > 0.6) body = build(k -= 0.03);
    const ph = Math.max(body.height + pad * 2, tall ? 1100 : 0);
    const py = top + (bottom - top - ph) / 2;
    panel(c, px, py, pw, ph, tall ? 56 : 40);
    body.paint(py + (ph - body.height) / 2);

    c.textAlign = 'center';
    const pillW = tall ? 640 : 460, pillH = tall ? 108 : 80;
    const pillY = tall ? 1712 : 962;
    c.fillStyle = '#FFFFFF';
    if (tall) {
      c.font = `500 42px ${FONT}`;
      c.fillText('See it on AppShuk', mid, 1678);
    }
    rounded(c, mid - pillW / 2, pillY, pillW, pillH, pillH / 2);
    c.fill();
    c.fillStyle = '#0066D6';
    c.font = `700 ${tall ? 52 : 40}px ${FONT}`;
    c.fillText('theappshuk.com', mid, pillY + pillH / 2 + (tall ? 18 : 14));
  }

  // Wide card: the link preview. Icon on the left, text on the right, large enough to read in a chat.
  function wide(c, data, appIcon, mark) {
    const [W, H] = SIZES.wide;
    awning(c, W, 14, 16);
    const px = 36, py = 76, pw = W - 72, ph = 458;
    panel(c, px, py, pw, ph, 32);
    picture(c, appIcon, 80, py + (ph - 270) / 2, 270);
    const x = 392, width = px + pw - 44 - x;

    const build = (k) => {
      const n = (v) => Math.round(v * k);
      spaced(c, '2px');
      const eyebrow = fit(c, data.category.toUpperCase(), 700, n(25), width, 1);
      spaced(c, '0px');
      const title = fit(c, data.name, 700, n(64), width, 2);
      const line = fit(c, data.tagline, 400, n(33), width, 3);
      const facts = [...(data.price ? items('price', [data.price]) : []), ...items('platform', data.platforms), ...items('badge', data.badges)];
      const flow = chips(c, facts, n(25), width, 'left');
      const text = (block, gap, color, spacing) => [block.height, gap, (y) => {
        c.textAlign = 'left';
        spaced(c, spacing || '0px');
        // Each line is anchored at the left edge, whichever way it reads.
        write(c, block, x, y, color);
        spaced(c, '0px');
      }];
      return stack([
        text(eyebrow, 0, '#007AFF', '2px'),
        text(title, n(8), '#1C1C1E'),
        text(line, n(12), '#48484A'),
        facts.length && [flow.height, n(24), (y) => flow.paint(x, y)],
      ]);
    };
    let k = 1, body = build(k);
    while (body.height > ph - 48 && k > 0.6) body = build(k -= 0.03);
    body.paint(py + (ph - body.height) / 2);

    lockup(c, mark, 44, 556, 52, false);
    c.textAlign = 'right';
    c.fillStyle = '#FFFFFF';
    c.font = `700 32px ${FONT}`;
    c.fillText('theappshuk.com', W - 44, 593);
  }

  function draw(kind, data, appIcon, mark) {
    const [W, H] = SIZES[kind];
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
    c.textBaseline = 'alphabetic';
    if (kind === 'wide') wide(c, data, appIcon, mark);
    else upright(c, kind, data, appIcon, mark);
    return canvas;
  }

  // Everything a card needs: the fonts for this text and the two pictures.
  async function make(kind, data) {
    const sample = `${data.name} ${data.tagline} ${data.developer} AppShuk \u2713`;
    if (document.fonts) await Promise.all([400, 500, 600, 700].map((w) => document.fonts.load(`${w} 40px Inter, Rubik`, sample).catch(() => [])));
    const [appIcon, mark] = await Promise.all([load(data.icon), load(data.mark)]);
    return draw(kind, data, appIcon, mark);
  }

  window.AppShukCard = { make };

  const root = document.querySelector('[data-card]');
  if (!root) return;
  const data = JSON.parse(root.dataset.card);
  const { url, slug } = root.dataset;
  const preview = root.querySelector('img');
  const status = root.querySelector('[role=status]');
  const shareButton = root.querySelector('[data-card-share]');
  const save = root.querySelector('[data-card-download]');
  const choices = [...root.querySelectorAll('[data-card-size]')];
  let file = null, turn = 0;

  async function render(kind) {
    const mine = ++turn;
    choices.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.cardSize === kind)));
    status.textContent = 'Making your card…';
    try {
      const canvas = await make(kind, data);
      const blob = await new Promise((done) => canvas.toBlob(done, 'image/png'));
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
