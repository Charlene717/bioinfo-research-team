/* rec.js — 錄製互動網頁的操作教學（無配音，中文字幕）。
   用 Playwright 錄 webm，之後再用 ffmpeg 轉 mp4。 */
const { chromium } = require('playwright');
const { CAP_CSS } = require('./cap.js');

/* 用法：node rec.js <要錄的 HTML 檔絕對路徑> <輸出資料夾>
   例：node rec.js /home/claude/site/index.html ./raw            */
const W = 1600, H = 1000;
const SITE = 'file://' + (process.argv[2] || '/home/claude/site/index.html');
const OUT  = process.argv[3] || './raw';

const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: W, height: H },
    recordVideo: { dir: OUT, size: { width: W, height: H } } });
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));

  /* ---------- 工具 ---------- */
  const setup = async () => p.addStyleTag({ content: CAP_CSS });
  async function cap(kicker, html, hold = 3200) {
    await p.evaluate(([k, t]) => {
      let c = document.getElementById('__cap');
      if (!c) { c = document.createElement('div'); c.id = '__cap'; document.body.appendChild(c); }
      c.innerHTML = (k ? '<span class="k">' + k + '</span>' : '') + t;
    }, [kicker, html]);
    await sleep(hold);
  }
  async function ring(sel, pad = 6) {
    await p.evaluate(([s, pd]) => {
      const el = document.querySelector(s); if (!el) return;
      const r = el.getBoundingClientRect();
      let o = document.getElementById('__ring');
      if (!o) { o = document.createElement('div'); o.id = '__ring'; document.body.appendChild(o); }
      o.style.left = (r.left - pd) + 'px'; o.style.top = (r.top - pd) + 'px';
      o.style.width = (r.width + pd * 2) + 'px'; o.style.height = (r.height + pd * 2) + 'px';
      o.style.display = 'block';
    }, [sel, pad]);
  }
  const unring = () => p.evaluate(() => { const o = document.getElementById('__ring'); if (o) o.style.display = 'none'; });
  async function title(h1, h2, hold = 3000) {
    await p.evaluate(([a, c]) => {
      let t = document.getElementById('__title');
      if (!t) { t = document.createElement('div'); t.id = '__title'; document.body.appendChild(t); }
      t.innerHTML = '<h1>' + a + '</h1><h2>' + c + '</h2><div class="bar"></div>';
      t.style.display = 'flex';
    }, [h1, h2]);
    await sleep(hold);
    await p.evaluate(() => { const t = document.getElementById('__title'); if (t) t.style.display = 'none'; });
  }
  async function tab(name) {
    for (const el of await p.$$('#nav button'))
      if ((await el.textContent()).trim() === name) { await el.click(); break; }
    await sleep(1800);
    await setup();
  }
  async function scrollTo(sel, offset = -90) {
    await p.evaluate(([s, o]) => {
      const el = document.querySelector(s); if (!el) return;
      window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY + o, behavior: 'smooth' });
    }, [sel, offset]);
    await sleep(1300);
  }
  async function cardBy(re) {
    const cs = await p.$$('#app .card');
    for (const c of cs) if (re.test(await c.textContent())) return c;
    return null;
  }

  /* 開站並注入字幕層；分鏡腳本不必自己 goto。 */
  await p.goto(SITE, { waitUntil: 'load' });
  await sleep(1200);
  await setup();

  module.exports = {};
  global.__ctx = { p, cap, ring, unring, title, tab, scrollTo, cardBy, sleep, setup, errs, SITE };
  await require('./script.js')(global.__ctx);

  await ctx.close();
  await b.close();
  console.log('ERR', errs.length, errs.slice(0, 5));
})();
