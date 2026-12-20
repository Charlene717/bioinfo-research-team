/* ---------------- extra viz primitives ----------------
   shell.html 已經有 heat / bubble 以外的基本元件（forest、boxes、bars、volcano、
   heat、fcGrid、panelBubble、themeGrid、tableEl、card、select…）。
   這個檔補上其餘常用的圖，照原樣貼進 shell.html 的 /*__CHARTS__*\/ 位置。
   顏色一律用 CSS 變數（var(--case)、var(--ctl)…），不要寫死色碼，換主題才會整份跟著變。 */
/* CASE_RE 決定哪些組別標籤算「病例組」（暖色）；換成自己資料的組別名稱即可。 */
const CASE_RE = /case|disease|tumou?r|treated|patient/i;
const COND = v => CASE_RE.test(String(v)) ? 'var(--case)' : 'var(--ctl)';
const CONDHEX = v => CASE_RE.test(String(v)) ? '#e07b1f' : '#1f5f4a';   /* 疾病組橘、對照墨綠 */
const condLabel = v => {
  const x = String(v);
  if (/^(case|disease)$/i.test(x)) return t('case');
  if (/^control$/i.test(x)) return t('ctl');
  return x;                       /* COPD、SSc_ILD… 照原名，不要誤標成對照 */
};
/* 匯出的細胞常含同一批資料集裡的其他疾病組；它們不在疾病-vs-對照的比較裡，
   畫圖時要能分辨出來，不要混進對照組。 */
const OTHER_COND = v => !/^(case|disease|control)$/i.test(String(v));
const PAL = ['#12566b','#1a7f8c','#4ea8a8','#86c2b8','#c0392b','#e07a5f','#f2cc8f','#8a92a3','#6b4e71','#b5838d','#4f6d7a','#9bb1a3'];

function axisBox(s, x0, y0, x1, y1){
  el('line', {x1: x0, x2: x1, y1: y1, y2: y1, stroke: '#c7cdd6'}, s);
  el('line', {x1: x0, x2: x0, y1: y0, y2: y1, stroke: '#c7cdd6'}, s);
}
function gridY(s, x0, x1, Y, lo, hi, step){
  for (let v = lo; v <= hi + 1e-9; v += step){
    const y = Y(v);
    el('line', {x1: x0, x2: x1, y1: y, y2: y, stroke: '#eef0f3'}, s);
    txt(s, x0 - 6, y + 3.5, fmt(Math.abs(v) < 1e-9 ? 0 : v), {'text-anchor': 'end', 'font-size': 10});
  }
}

/* dot plot / bubble: get(row,col) -> {size 0..1, val} */
function bubble(rowsL, colsL, get, opt){
  opt = opt || {};
  const cw = opt.cw || 34, ch = opt.ch || 21, padL = opt.padL || 120, padT = opt.padT || 110;
  const w = padL + colsL.length * cw + 16, h = padT + rowsL.length * ch + 86;
  const s = svg(w, h);
  let max = 0;
  rowsL.forEach(r => colsL.forEach(c => { const d = get(r, c); if (d && isFinite(d.val)) max = Math.max(max, Math.abs(d.val)); }));
  max = max || 1;
  colsL.forEach((c, j) => txt(s, padL + cw * (j + .5), padT - 7, c, {'text-anchor': 'start', 'font-size': 10.5,
    transform: 'rotate(-55 ' + (padL + cw * (j + .5)) + ' ' + (padT - 7) + ')'}));
  rowsL.forEach((r, i) => {
    txt(s, padL - 7, padT + ch * (i + .66), r, {'text-anchor': 'end', 'font-size': 10.8});
    el('line', {x1: padL, x2: padL + colsL.length * cw, y1: padT + ch * (i + .5), y2: padT + ch * (i + .5), stroke: '#f4f6f8'}, s);
    colsL.forEach((c, j) => {
      const d = get(r, c); if (!d) return;
      const rad = 2 + Math.sqrt(Math.max(0, Math.min(1, d.size))) * (Math.min(cw, ch) / 2 - 2.5);
      const circ = el('circle', {cx: padL + cw * (j + .5), cy: padT + ch * (i + .5), r: rad,
        fill: divColor(d.val, max), stroke: '#9aa3b0', 'stroke-width': .5}, s);
      hover(circ, r + ' · ' + c + '\n' + (opt.vlabel || 'z') + ': ' + fmt(d.val) + '\n' + (opt.slabel || '%') + ': ' + fmt(d.size * 100, 0));
    });
  });
  /* 圖例分兩列：大小在上、顏色在下。
     本來擠在同一列，slabel 一長就會壓到色條（使用者 12-03 回報）。 */
  const ly = padT + rowsL.length * ch + 16;
  [.25, .5, 1].forEach((f, k) => {
    const cx = padL + 14 + k * 46;
    el('circle', {cx, cy: ly + 7, r: 2 + Math.sqrt(f) * (Math.min(cw, ch) / 2 - 2.5), fill: '#c7cdd6'}, s);
    txt(s, cx + 12, ly + 11, Math.round(f * 100) + '%', {'font-size': 9.5});
  });
  txt(s, padL + 14 + 3 * 46 + 10, ly + 11, opt.slabel || '', {'font-size': 10});
  const ly2 = ly + 26;
  for (let i = 0; i < 30; i++){
    const f = i / 29;
    el('rect', {x: padL + 14 + 90 * f, y: ly2 + 2, width: 4, height: 9, fill: divColor((f * 2 - 1) * max, max)}, s);
  }
  txt(s, padL + 14, ly2 + 23, fmt(-max), {'font-size': 9.5});
  txt(s, padL + 108, ly2 + 23, fmt(max), {'text-anchor': 'end', 'font-size': 9.5});
  txt(s, padL + 120, ly2 + 11, opt.vlabel || '', {'font-size': 10});
  return s;
}

/* stacked composition: items = [{label, cond, parts:[{k,v}]}], keys ordered */
function stacked(items, keys, opt){
  opt = opt || {};
  const bh = opt.bh || 13, padL = opt.padL || 92, w = opt.w || 780;
  /* 圖例先排版再決定高度：類別多的時候（例如 L2 的 51 個細胞型）要折好幾行，
     以前換行只把 x 歸零、y 沒有往下移，整個圖例會疊在同一行上。 */
  const LROW = 14, LGAP = 16;
  const lw = k => 12 + textW(k) + LGAP;
  const legendRows = (function(){
    let x = padL, rows = 1;
    keys.forEach(k => {
      const ww = lw(k);
      if (x + ww > w - 8 && x > padL){ x = padL; rows++; }
      x += ww;
    });
    return rows;
  })();
  const h = items.length * bh + 34 + legendRows * LROW + 10;
  const s = svg(w, h);
  const bw = w - padL - 16;
  const ci = {}; keys.forEach((k, i) => ci[k] = PAL[i % PAL.length]);
  items.forEach((d, i) => {
    const y = 10 + i * bh, tot = d.parts.reduce((a, p) => a + (p.v || 0), 0) || 1;
    txt(s, padL - 6, y + bh - 3, d.label, {'text-anchor': 'end', 'font-size': 9.5, fill: d.cond ? CONDHEX(d.cond) : '#4a5263'});
    let x = padL;
    d.parts.forEach(p => {
      const pw = (p.v || 0) / tot * bw;
      if (pw <= 0) return;
      const r = el('rect', {x, y: y + 1, width: pw, height: bh - 2.5, fill: ci[p.k] || '#ccc'}, s);
      hover(r, d.label + '\n' + p.k + ': ' + fmt(p.v / tot * 100, 1) + '%');
      x += pw;
    });
  });
  let ly = 10 + items.length * bh + 14, lx = padL;
  keys.forEach(k => {
    const ww = lw(k);
    if (lx + ww > w - 8 && lx > padL){ lx = padL; ly += LROW; }
    el('rect', {x: lx, y: ly, width: 9, height: 9, fill: ci[k]}, s);
    const tn = txt(s, lx + 12, ly + 8.5, k, {'font-size': 9.8});
    hover(tn, k);
    lx += ww;
  });
  s.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
  s.style.maxWidth = w + 'px';
  return s;
}

/* xy scatter with optional regression */
function scatter(pts, opt){
  opt = opt || {};
  const w = opt.w || 460, h = opt.h || 360, padL = 54, padB = 46, padT = 12, padR = 14;
  const s = svg(w, h);
  const xs = pts.map(p => p.x), ys = pts.map(p => p.y);
  let x0 = opt.x0 !== undefined ? opt.x0 : Math.min(...xs), x1 = Math.max(...xs);
  let y0 = opt.y0 !== undefined ? opt.y0 : Math.min(...ys), y1 = Math.max(...ys);
  const sx = niceStep(x1 - x0) || 1, sy = niceStep(y1 - y0) || 1;
  x0 = Math.floor(x0 / sx) * sx; x1 = Math.ceil(x1 / sx) * sx;
  y0 = Math.floor(y0 / sy) * sy; y1 = Math.ceil(y1 / sy) * sy;
  const X = v => padL + (v - x0) / (x1 - x0) * (w - padL - padR);
  const Y = v => h - padB - (v - y0) / (y1 - y0) * (h - padB - padT);
  gridY(s, padL, w - padR, Y, y0, y1, sy);
  for (let v = x0; v <= x1 + 1e-9; v += sx){
    el('line', {x1: X(v), x2: X(v), y1: padT, y2: h - padB, stroke: '#f4f6f8'}, s);
    txt(s, X(v), h - padB + 14, fmt(Math.abs(v) < 1e-9 ? 0 : v), {'text-anchor': 'middle', 'font-size': 10});
  }
  axisBox(s, padL, padT, w - padR, h - padB);
  if (opt.reg && pts.length > 2){
    const n = pts.length, mx = xs.reduce((a, b) => a + b, 0) / n, my = ys.reduce((a, b) => a + b, 0) / n;
    let num = 0, den = 0;
    pts.forEach(p => { num += (p.x - mx) * (p.y - my); den += (p.x - mx) ** 2; });
    if (den > 0){ const b = num / den, a = my - b * mx;
      el('line', {x1: X(x0), y1: Y(a + b * x0), x2: X(x1), y2: Y(a + b * x1), stroke: '#12566b', 'stroke-width': 1.4, 'stroke-dasharray': '5 4'}, s); }
  }
  pts.forEach(p => {
    const c = el('circle', {cx: X(p.x), cy: Y(p.y), r: p.r || 3.2, fill: p.color || 'var(--acc2)', 'fill-opacity': .62, stroke: p.color || 'var(--acc2)', 'stroke-width': .7}, s);
    hover(c, (p.label ? p.label + '\n' : '') + (opt.xlabel || 'x') + ': ' + fmt(p.x) + '\n' + (opt.ylabel || 'y') + ': ' + fmt(p.y));
  });
  if (opt.xlabel) txt(s, (padL + w - padR) / 2, h - 7, opt.xlabel, {'text-anchor': 'middle', 'font-size': 11});
  if (opt.ylabel) txt(s, 13, (padT + h - padB) / 2, opt.ylabel, {'text-anchor': 'middle', 'font-size': 10.5, transform: 'rotate(-90 13 ' + ((padT + h - padB) / 2) + ')'});
  if (opt.annot) txt(s, w - padR - 4, padT + 14, opt.annot, {'text-anchor': 'end', 'font-size': 11, fill: '#12566b'});
  return s;
}

/* dumbbell: items [{label, a, b}] a=control b=case */
function dumbbell(items, opt){
  opt = opt || {};
  const w = opt.w || 700, padL = opt.padL || 180, rowH = 18, h = items.length * rowH + 48;
  const s = svg(w, h);
  const all = items.flatMap(d => [d.a, d.b]).filter(v => isFinite(v));
  let lo = Math.min(...all, 0), hi = Math.max(...all);
  const st = niceStep(hi - lo) || 1; lo = Math.floor(lo / st) * st; hi = Math.ceil(hi / st) * st;
  const X = v => padL + (v - lo) / (hi - lo) * (w - padL - 22);
  for (let v = lo; v <= hi + 1e-9; v += st){
    el('line', {x1: X(v), x2: X(v), y1: 8, y2: items.length * rowH + 12, stroke: '#f1f3f6'}, s);
    txt(s, X(v), items.length * rowH + 26, fmt(Math.abs(v) < 1e-9 ? 0 : v), {'text-anchor': 'middle', 'font-size': 10});
  }
  items.forEach((d, i) => {
    const y = 18 + i * rowH;
    txt(s, padL - 8, y + 4, d.label, {'text-anchor': 'end', 'font-size': 10.8});
    if (isFinite(d.a) && isFinite(d.b)) el('line', {x1: X(d.a), x2: X(d.b), y1: y, y2: y, stroke: '#c7cdd6', 'stroke-width': 1.6}, s);
    if (isFinite(d.a)){ const c = el('circle', {cx: X(d.a), cy: y, r: 3.6, fill: 'var(--ctl)'}, s); hover(c, d.label + '\n' + t('ctl') + ': ' + fmt(d.a)); }
    if (isFinite(d.b)){ const c = el('circle', {cx: X(d.b), cy: y, r: 3.6, fill: 'var(--case)'}, s); hover(c, d.label + '\n' + t('case') + ': ' + fmt(d.b)); }
  });
  if (opt.xlabel) txt(s, (padL + w) / 2, h - 4, opt.xlabel, {'text-anchor': 'middle', 'font-size': 11});
  return s;
}

/* paired slope chart: pairs [{label, a, b, group}] */
function slope(pairs, opt){
  opt = opt || {};
  const w = opt.w || 360, h = opt.h || 320, padT = 16, padB = 40, padL = 48, padR = 30;
  const s = svg(w, h);
  const all = pairs.flatMap(p => [p.a, p.b]).filter(v => isFinite(v));
  let lo = 0, hi = Math.max(...all);
  const st = niceStep(hi - lo) || 1; hi = Math.ceil(hi / st) * st;
  const Y = v => h - padB - (v - lo) / (hi - lo) * (h - padB - padT);
  const xa = padL + 30, xb = w - padR - 30;
  gridY(s, padL, w - padR, Y, lo, hi, st);
  axisBox(s, padL, padT, w - padR, h - padB);
  pairs.forEach(p => {
    if (!isFinite(p.a) || !isFinite(p.b)) return;
    const col = p.b > p.a ? 'var(--up)' : 'var(--dn)';
    const ln = el('line', {x1: xa, y1: Y(p.a), x2: xb, y2: Y(p.b), stroke: col, 'stroke-width': 1, 'stroke-opacity': .5}, s);
    hover(ln, p.label + '\n' + (opt.la || 'A') + ': ' + fmt(p.a) + '\n' + (opt.lb || 'B') + ': ' + fmt(p.b));
    el('circle', {cx: xa, cy: Y(p.a), r: 2.4, fill: col, 'fill-opacity': .6}, s);
    el('circle', {cx: xb, cy: Y(p.b), r: 2.4, fill: col, 'fill-opacity': .6}, s);
  });
  txt(s, xa, h - padB + 15, opt.la || 'A', {'text-anchor': 'middle', 'font-size': 10.8});
  txt(s, xb, h - padB + 15, opt.lb || 'B', {'text-anchor': 'middle', 'font-size': 10.8});
  if (opt.ylabel) txt(s, 13, (padT + h - padB) / 2, opt.ylabel, {'text-anchor': 'middle', 'font-size': 10.5, transform: 'rotate(-90 13 ' + ((padT + h - padB) / 2) + ')'});
  if (opt.annot) txt(s, w - padR, padT + 12, opt.annot, {'text-anchor': 'end', 'font-size': 11, fill: '#12566b'});
  return s;
}

/* circular network: nodes [names], links [{s,t,w}] — 連線依送出者上色，漸層到接收者 */
function arcNet(nodes, links, opt){
  opt = opt || {};
  const size = opt.size || 440, cx = size / 2, cy = size / 2, R = size / 2 - 92;
  const s = svg(size, size);
  const col = {};
  nodes.forEach((n, i) => col[n] = (opt.colors && opt.colors[n]) || PAL[i % PAL.length]);
  const ang = {}; nodes.forEach((n, i) => ang[n] = -Math.PI / 2 + i * 2 * Math.PI / nodes.length);
  const P = n => [cx + R * Math.cos(ang[n]), cy + R * Math.sin(ang[n])];
  const mx = Math.max(...links.map(l => Math.abs(l.w) || 0), 1e-9);
  const defs = el('defs', {}, s), gid = {};
  links.forEach((l, i) => {
    if (!l.w) return;
    const key = l.s + '>' + l.t;
    if (gid[key]) return;
    gid[key] = 'ag' + (opt.idp || '') + i;
    const [x1, y1] = P(l.s), [x2, y2] = P(l.t);
    const lg = el('linearGradient', {id: gid[key], gradientUnits: 'userSpaceOnUse', x1, y1, x2, y2}, defs);
    el('stop', {offset: '0%', 'stop-color': col[l.s], 'stop-opacity': .9}, lg);
    el('stop', {offset: '100%', 'stop-color': col[l.t], 'stop-opacity': .35}, lg);
  });
  links.slice().sort((a2, b2) => Math.abs(a2.w) - Math.abs(b2.w)).forEach(l => {
    if (!l.w) return;
    const [x1, y1] = P(l.s), [x2, y2] = P(l.t);
    const mxp = (x1 + x2) / 2, myp = (y1 + y2) / 2, k = l.s === l.t ? 0 : .45;
    const qx = cx + (mxp - cx) * k, qy = cy + (myp - cy) * k;
    const f = Math.abs(l.w) / mx, op = .28 + .6 * f;
    const pth = el('path', {d: 'M' + x1 + ',' + y1 + ' Q' + qx + ',' + qy + ' ' + x2 + ',' + y2,
      fill: 'none', stroke: 'url(#' + gid[l.s + '>' + l.t] + ')',
      'stroke-opacity': op, 'stroke-width': .7 + 6 * f, 'stroke-linecap': 'round'}, s);
    pth.addEventListener('mouseenter', () => pth.setAttribute('stroke-opacity', 1));
    pth.addEventListener('mouseleave', () => pth.setAttribute('stroke-opacity', op));
    hover(pth, l.s + ' → ' + l.t + '\n' + (opt.vlabel || 'weight') + ': ' + fmt(l.w));
  });
  nodes.forEach(n => {
    const [x, y] = P(n), a2 = ang[n], right = Math.cos(a2) >= -0.01;
    el('circle', {cx: x, cy: y, r: 5.5, fill: col[n], stroke: '#fff', 'stroke-width': 1.4}, s);
    txt(s, x + Math.cos(a2) * 12, y + Math.sin(a2) * 12 + 3.5, n,
      {'text-anchor': right ? 'start' : 'end', 'font-size': 10.5, fill: col[n], 'font-weight': 600});
  });
  return s;
}

/* two-column sankey: links [{s,t,v}] */
function sankey(links, opt){
  opt = opt || {};
  const w = opt.w || 700, padT = 14, gap = 3;
  const L = uniq(links.map(l => l.s)), R = uniq(links.map(l => l.t));
  const tot = links.reduce((a, l) => a + l.v, 0) || 1;
  const H = opt.h || Math.max(260, Math.max(L.length, R.length) * 34);
  const h = H + 28;
  const s = svg(w, h);
  const avail = H - padT - (Math.max(L.length, R.length) - 1) * gap;
  const sumL = {}, sumR = {};
  links.forEach(l => { sumL[l.s] = (sumL[l.s] || 0) + l.v; sumR[l.t] = (sumR[l.t] || 0) + l.v; });
  const posL = {}, posR = {};
  let y = padT; L.forEach(n => { const hh = sumL[n] / tot * avail; posL[n] = {y, h: hh, cur: y}; y += hh + gap; });
  y = padT; R.forEach(n => { const hh = sumR[n] / tot * avail; posR[n] = {y, h: hh, cur: y}; y += hh + gap; });
  const x1 = opt.padL || 150, x2 = w - (opt.padR || 150);
  L.forEach((n, i) => { const p = posL[n];
    el('rect', {x: x1 - 9, y: p.y, width: 9, height: Math.max(1.5, p.h), fill: PAL[i % PAL.length]}, s);
    txt(s, x1 - 13, p.y + p.h / 2 + 3.5, n, {'text-anchor': 'end', 'font-size': 10.5}); });
  R.forEach((n, i) => { const p = posR[n];
    el('rect', {x: x2, y: p.y, width: 9, height: Math.max(1.5, p.h), fill: '#8a92a3'}, s);
    txt(s, x2 + 13, p.y + p.h / 2 + 3.5, n, {'font-size': 10.5}); });
  links.slice().sort((a, b) => b.v - a.v).forEach(l => {
    const a = posL[l.s], b = posR[l.t], hh = l.v / tot * avail;
    const y1 = a.cur, y2 = b.cur; a.cur += hh; b.cur += hh;
    const i = L.indexOf(l.s);
    const d = 'M' + x1 + ',' + y1 + ' C' + ((x1 + x2) / 2) + ',' + y1 + ' ' + ((x1 + x2) / 2) + ',' + y2 + ' ' + x2 + ',' + y2 +
              ' L' + x2 + ',' + (y2 + hh) + ' C' + ((x1 + x2) / 2) + ',' + (y2 + hh) + ' ' + ((x1 + x2) / 2) + ',' + (y1 + hh) + ' ' + x1 + ',' + (y1 + hh) + ' Z';
    const p = el('path', {d, fill: PAL[i % PAL.length], 'fill-opacity': .32}, s);
    hover(p, l.s + ' → ' + l.t + '\n' + fmt(l.v) + (opt.vlabel ? ' ' + opt.vlabel : ''));
  });
  return s;
}

/* donut share: parts [{k,v}] */
function donut(parts, opt){
  opt = opt || {};
  const size = opt.size || 210, cx = size / 2, cy = size / 2, R = size / 2 - 8, r = R * .58;
  const s = svg(size + 230, size);
  const tot = parts.reduce((a, p) => a + p.v, 0) || 1;
  let a0 = -Math.PI / 2;
  parts.forEach((p, i) => {
    const a1 = a0 + p.v / tot * 2 * Math.PI, big = (a1 - a0) > Math.PI ? 1 : 0;
    const d = 'M' + (cx + R * Math.cos(a0)) + ',' + (cy + R * Math.sin(a0)) +
      ' A' + R + ',' + R + ' 0 ' + big + ' 1 ' + (cx + R * Math.cos(a1)) + ',' + (cy + R * Math.sin(a1)) +
      ' L' + (cx + r * Math.cos(a1)) + ',' + (cy + r * Math.sin(a1)) +
      ' A' + r + ',' + r + ' 0 ' + big + ' 0 ' + (cx + r * Math.cos(a0)) + ',' + (cy + r * Math.sin(a0)) + ' Z';
    const pa = el('path', {d, fill: PAL[i % PAL.length], stroke: '#fff'}, s);
    hover(pa, p.k + ': ' + fmt(p.v / tot * 100, 1) + '%');
    el('rect', {x: size + 8, y: 12 + i * 17, width: 9, height: 9, fill: PAL[i % PAL.length]}, s);
    txt(s, size + 21, 20.5 + i * 17, p.k + '  ' + fmt(p.v / tot * 100, 1) + '%', {'font-size': 10.5});
    a0 = a1;
  });
  if (opt.center) txt(s, cx, cy + 4, opt.center, {'text-anchor': 'middle', 'font-size': 12, fill: '#1b2230'});
  return s;
}

/* enrichment dot plot: items [{label, x, size, n}] */
function goDot(items, opt){
  opt = opt || {};
  const w = opt.w || 740, padL = opt.padL || 310, rowH = 19, h = items.length * rowH + 54;
  const s = svg(w, h);
  const hi = Math.max(...items.map(d => d.x), 1), mn = Math.max(...items.map(d => d.size), 1);
  const st = niceStep(hi) || 1, top = Math.ceil(hi / st) * st;
  const X = v => padL + v / top * (w - padL - 30);
  for (let v = 0; v <= top + 1e-9; v += st){
    el('line', {x1: X(v), x2: X(v), y1: 8, y2: items.length * rowH + 12, stroke: '#f1f3f6'}, s);
    txt(s, X(v), items.length * rowH + 26, fmt(v), {'text-anchor': 'middle', 'font-size': 10});
  }
  items.forEach((d, i) => {
    const y = 18 + i * rowH;
    txt(s, padL - 8, y + 4, d.label.length > 48 ? d.label.slice(0, 47) + '…' : d.label, {'text-anchor': 'end', 'font-size': 10.6});
    const rad = 3 + Math.sqrt(d.size / mn) * 5;
    const c = el('circle', {cx: X(d.x), cy: y, r: rad, fill: heatColor(d.x, top), stroke: '#12566b', 'stroke-width': .6}, s);
    hover(c, d.label + '\n−log10 ' + t('padj') + ': ' + fmt(d.x) + '\n' + (opt.slabel || 'n') + ': ' + d.size + (d.extra ? '\n' + d.extra : ''));
  });
  txt(s, (padL + w) / 2, h - 4, '−log10 ' + t('padj'), {'text-anchor': 'middle', 'font-size': 11});
  return s;
}

/* ---------------- 圖下方的「實際數字」表 + 下載鈕 ---------------- */
function dataPanel(parent, cols, rows, filename, heading){
  const wrap = document.createElement('div');
  wrap.style.cssText = 'margin-top:10px';
  const bar = document.createElement('div'); bar.className = 'ctl';
  const h = document.createElement('strong');
  h.style.cssText = 'font-size:13px;color:var(--ink)';
  h.textContent = heading || t('dpTable');
  bar.appendChild(h);
  const cnt = document.createElement('span'); cnt.className='note'; cnt.style.margin='0';
  cnt.textContent = t('dpRows').replace('{n}', rows.length.toLocaleString());
  bar.appendChild(cnt);
  const btn = document.createElement('button'); btn.textContent = t('dlCsv');
  btn.style.cssText='background:var(--ink);color:#fff;border:0;border-radius:6px;padding:4px 11px;font-size:12.5px;cursor:pointer;font-family:inherit';
  btn.onclick = async () => {
    const esc2 = v => { const s = String(v ?? ''); return /[",\n]/.test(s) ? '"' + s.replace(/"/g,'""') + '"' : s; };
    const csv = [cols.join(',')].concat(rows.map(r => r.map(esc2).join(','))).join('\n');
    if (!await saveCsv(filename, csv)) alert(t('dlFail'));
};
  bar.appendChild(btn);
  wrap.appendChild(bar);
  wrap.appendChild(tableEl({cols, rows}, {}));
  parent.appendChild(wrap);
  return wrap;
}
