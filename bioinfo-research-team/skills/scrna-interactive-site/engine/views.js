/* ---------------- 各分頁怎麼畫 ----------------
   一個分頁一個 VIEWS.<key>(app)。app 是 <main>，已經清空。
   慣例：每一塊內容做成一張 card，card 裡依序放
         選單（.ctl）→ 圖（svg）→ 圖註（note）→ 實際數字表（dataPanel）。
   換選單時只重畫那張卡片的內容，不要整頁 render()。                */
const VIEWS = {};

/* ===== 1. 總覽 ===== */
VIEWS.ov = function(app){
  const ds = objs('ds_overview');          // [{dataset, cells, donors}, ...]

  const c = card(t('ovH'), t('ovS'));

  /* 數字磚 */
  const tiles = document.createElement('div'); tiles.className = 'tiles';
  const tile = (v, lab) => {
    const d = document.createElement('div'); d.className = 'tile';
    d.innerHTML = '<b>' + v.toLocaleString() + '</b><span>' + lab + '</span>';
    tiles.appendChild(d);
  };
  tile(ds.reduce((s, x) => s + x.cells, 0),  t('cells'));
  tile(ds.reduce((s, x) => s + x.donors, 0), t('donors'));
  tile(ds.length, t('dataset'));
  c.appendChild(tiles);

  /* 每個資料集的細胞數 */
  h3(c, t('ovDsH'));
  c.appendChild(bars(ds.map(x => ({label: x.dataset, value: x.cells})), {w: 680, unit: t('cells')}));

  dataPanel(c, ['dataset', 'cells', 'donors'],
            ds.map(x => [x.dataset, x.cells, x.donors]), 'dataset_overview.csv');
  app.appendChild(c);
};

/* ===== 2. 差異表現：一張圖＋一個選單 ===== */
VIEWS.de = function(app){
  const rows = objs('de_results');         // [{cell_type, gene, log2FC, padj, baseMean}, ...]
  const cts  = uniq(rows.map(r => r.cell_type)).sort();

  const c = card(t('deH'), t('deS'));
  const body = document.createElement('div');          // 只重畫這一塊

  const sel = select(cts, () => draw(sel.value), cts[0]);
  const bar = document.createElement('div'); bar.className = 'ctl';
  bar.appendChild(labeled(t('pop'), sel));
  c.appendChild(bar); c.appendChild(body);

  function draw(ct){
    body.innerHTML = '';
    const rs = rows.filter(r => r.cell_type === ct);
    /* volcano 吃的是已經算好的 {x, y, label, padj}，不是取值函式 */
    body.appendChild(volcano(rs.map(r => ({
      x: r.log2FC, y: -Math.log10(r.padj), label: r.gene, padj: r.padj
    })), {w: 700}));
    note(body, t('deNote'));
    dataPanel(body, ['gene', 'log2FC', 'padj', 'baseMean'],
              rs.sort((a, b) => a.padj - b.padj)
                .map(r => [r.gene, fmt(r.log2FC, 2), r.padj, fmt(r.baseMean, 1)]),
              'de_' + ct + '.csv');
  }
  draw(cts[0]);
  app.appendChild(c);
};
