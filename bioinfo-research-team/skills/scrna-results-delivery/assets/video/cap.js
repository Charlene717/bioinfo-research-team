/* 影片字幕層：注入到頁面裡的固定橫幅，不改動網頁本身的程式碼 */
module.exports.CAP_CSS = `
#__cap{position:fixed;left:0;right:0;bottom:0;z-index:999999;
  background:linear-gradient(to top,rgba(8,20,28,.96),rgba(8,20,28,.86));
  color:#fff;font:600 23px/1.5 "Noto Sans CJK TC","Noto Sans TC",system-ui,sans-serif;
  padding:18px 34px 20px;letter-spacing:.3px;box-shadow:0 -2px 18px rgba(0,0,0,.35);
  transition:opacity .25s;border-top:3px solid #e07b1f}
#__cap b{color:#f0a258}
#__cap .k{display:block;font-size:15px;font-weight:500;color:#9fb6c4;margin-bottom:4px;letter-spacing:1.4px}
#__ring{position:fixed;z-index:999998;border:3px solid #e07b1f;border-radius:8px;
  box-shadow:0 0 0 4px rgba(224,123,31,.25);pointer-events:none;transition:all .35s ease}
#__title{position:fixed;inset:0;z-index:1000000;background:#0d2430;color:#fff;
  display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;
  font-family:"Noto Sans CJK TC","Noto Sans TC",system-ui,sans-serif;text-align:center}
#__title h1{font-size:46px;margin:0;font-weight:700}
#__title h2{font-size:24px;margin:0;font-weight:400;color:#9fb6c4}
#__title .bar{width:120px;height:4px;background:#e07b1f;border-radius:2px;margin-top:6px}
`;
