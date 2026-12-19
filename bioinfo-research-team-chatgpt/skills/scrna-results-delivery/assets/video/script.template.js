/* script.js — 影片分鏡。rec.js 已經開好站、注入好字幕層，這裡只寫「做什麼、說什麼」。
   原則：講「這裡可以做什麼、按哪裡」，不講分析結論；語氣平實客氣。
   cap() 的字幕要跟當下畫面上的卡片對得起來——先 scrollCard 捲到那張卡，再 cap。 */
module.exports = async function (c) {
  const { p, cap, title, tab, sleep, cardBy, setup } = c;

  /* ---------- 共用動作 ---------- */

  /* 依卡片標題的正規表示式捲到那張卡 */
  const scrollCard = async (re, off = -80) => {
    const el = await cardBy(re);
    if (!el) { console.log('找不到卡片', re.source); return null; }
    await p.evaluate(([e, o]) => window.scrollTo(
      { top: e.getBoundingClientRect().top + window.scrollY + o, behavior: 'smooth' }), [el, off]);
    await sleep(1300);
    return el;
  };

  /* 操作卡片裡第 idx 個下拉選單（指定值），讓觀眾看到畫面跟著變 */
  const pickIn = async (el, idx, val) => {
    try {
      const sels = await el.$$('select');
      if (!sels[idx]) return false;
      await sels[idx].selectOption(val);
      await sleep(1600); return true;
    } catch (e) { return false; }
  };

  /* 同上，但選第 n 個選項（不必知道 value 長怎樣） */
  const pickNth = async (el, idx, n) => {
    try {
      const sels = await el.$$('select');
      if (!sels[idx]) return false;
      const vs = await sels[idx].$$eval('option', os => os.map(o => o.value));
      if (!vs[n]) return false;
      await sels[idx].selectOption(vs[n]);
      await sleep(1600); return true;
    } catch (e) { return false; }
  };

  /* 在卡片的輸入框打字（基因查詢之類） */
  const typeIn = async (el, text) => {
    try {
      const i = await el.$('input');
      if (!i) return false;
      await i.click(); await i.type(text, { delay: 110 });
      await sleep(1500); return true;
    } catch (e) { return false; }
  };

  /* ★ 點多選標籤（chip / toggle）把項目「加入」選取。
     每點一次卡片會重繪，先抓好的元素控制碼就失效，所以每次都在頁面上依文字重找；
     而且只點目前沒選的（class 不含 on），否則等於取消，畫面看起來毫無變化。 */
  const addChips = async (cardRe, names) => {
    for (const nm of names){
      const ok = await p.evaluate(([re, n]) => {
        const c = [...document.querySelectorAll('#app .card')]
          .find(x => new RegExp(re).test(x.textContent));
        if (!c) return 'nocard';
        const b = [...c.querySelectorAll('.chip, .tog')].find(x => x.textContent.trim() === n);
        if (!b) return 'nochip';
        if (/\bon\b/.test(b.className)) return 'already';
        b.click(); return 'ok';
      }, [cardRe.source, nm]);
      if (ok !== 'ok') console.log('chip', nm, ok);   // 看 log 就知道哪個名字打錯了
      await sleep(1100);
    }
    await sleep(800);
  };

  /* ---------- 分鏡 ---------- */

  await title('<網頁標題>', '操作教學　｜　無配音，請看字幕', 4000);

  /* 每個分頁一段：切分頁 → 捲到卡片 → 說明 → 實際操作一次給人看 */
  await tab('<分頁名稱>');
  await cap('分頁 1／N　<分頁名稱>', '這一頁在看什麼、上方的選單控制什麼。', 4800);
  let el = await scrollCard(/^\s*<卡片標題開頭>/);
  if (el) await pickNth(el, 0, 1);              // 換一個選項給人看畫面會變
  await cap('', '換選單之後圖會跟著重畫，<b>下方的表格也會一起換</b>。', 4200);

  /* …其餘分頁比照辦理… */

  /* ── 收尾：一定要講的兩件事 ── */
  await tab('<第一個分頁>');
  await cap('最後兩個常用的按鈕', '右上角的 <b>EN</b> 可以把整頁切換成英文，再按一次切回中文。', 4400);
  await cap('', '每一張圖下方的表格都附有「下載 CSV」，可以把該圖背後的數字取出另作使用。', 4600);
  await title('以上是操作說明', '檔案：<成品檔名>　｜　下載後點兩下即可開啟', 4200);
};
