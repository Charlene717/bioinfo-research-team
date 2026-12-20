/* ============================================================================
   Views for the colorectal-cancer results page.
   Every number shown is read from DB (data.json, built from results/tables/*.tsv by make_data.py).
   No statistic is computed in the browser. Counting rows (for a tile) is the only arithmetic used.
   All visible words go through t('key'); strings are defined once below with D(key, en, zh).
   ============================================================================ */

const VIEWS = {};
function D(k, en, zh){ L.en[k] = en; L.zh[k] = zh; }
L.en.tabs = {ov: 'Overview', ctl: 'Controls', sc: 'Scorecard', comp: 'Composition', expr: 'Expression', corr: 'Correlations', aim3: 'Aim 3 hypotheses', meth: 'Methods & limits'};
L.zh.tabs = {ov: '總覽', ctl: '對照關卡', sc: '計分表', comp: '細胞組成', expr: '基因表現', corr: '相關性', aim3: '目標 3 假說', meth: '方法與限制'};

/* ---- global texts ---- */
D('title', 'Colorectal cancer scRNA-seq: tumour versus normal', '大腸癌單細胞轉錄體：腫瘤對正常');
D('sub', 'Deviation analysis (A3) of a public data set: SMC (GSE132465) and KUL3 (GSE144735)', '公開資料集的偏離分析（A3）：SMC（GSE132465）與 KUL3（GSE144735）');
D('banner', 'Pre-registered result: STOPPED at positive control C6 \u2014 no verdict issued. Everything else on this page is a post-data deviation analysis (amendment 3) or exploratory.',
  '預先登記的結果：在陽性對照 C6 停止——未發出任何判定。本頁其餘內容皆為事後（資料已見）的偏離分析（修正案 3）或探索性分析。');
D('footer', 'Data are public and de-identified (Lee et al. 2020; GEO GSE132465, GSE144735). Fractions are of recovered cells, not of tissue. Every number on this page is copied from results/tables/; nothing is recomputed in the browser. Table text (notes, hypotheses) is shown in English as exported.',
  '資料為公開且已去識別化（Lee 等人 2020；GEO GSE132465、GSE144735）。比例是回收細胞中的比例，不是組織中的比例。本頁所有數字皆複製自 results/tables/，瀏覽器不重新計算。表格內的文字（備註、假說）依匯出原樣以英文顯示。');
D('devA3', 'Deviation analysis (A3): not a pre-registered reproduction. KUL3 is a consistency check with no test.',
  '偏離分析（A3）：不是預先登記的重現。KUL3 僅作一致性檢查，不做檢定。');
D('expl3', 'Exploratory, hypothesis only. No mechanism is established.', '探索性，僅為假說。未建立任何機制。');
D('dirNotSize', 'Read direction, not size.', '請看方向，不要看大小。');
D('spp1Dir', 'Direction only: the normal baseline is zero in most samples.', '僅看方向：多數正常樣本的基線為零。');
D('sources', 'Source tables', '來源資料表');
D('tblEn', 'Table text is shown in English as exported.', '表格文字依匯出原樣以英文顯示。');
D('dpTable', 'The numbers behind this chart', '此圖背後的數字');
D('dpRows', '{n} rows', '{n} 列');
D('dlCsv', 'Download CSV', '下載 CSV');
D('dlFail', 'Download failed; use the browser Save as instead.', '下載失敗，請改用瀏覽器的另存。');
D('filter', 'Filter', '篩選'); D('rows', 'rows', '列'); D('showing', 'showing', '顯示'); D('none', 'No matching rows', '沒有符合的資料');
D('case', 'Tumour', '腫瘤'); D('ctl', 'Normal', '正常'); D('bord', 'Border', '邊緣');
D('lfc', 'log2 fold change', 'log2 倍數變化'); D('padj', 'adjusted p', '校正後 p 值');
D('all', 'All', '全部'); D('cohort', 'Cohort', '世代'); D('family', 'Family', '類別'); D('target', 'Target', '目標');
D('contrast', 'Contrast', '比較'); D('analysis', 'Analysis', '分析'); D('model', 'Model', '模型'); D('gene', 'Gene', '基因');
D('clickRow', 'Click a row for notes and caveats.', '點選一列可看備註與注意事項。');
D('notRun', 'not run (untested)', '未執行（未檢驗）');
D('notIssued', 'not issued (C6 STOP)', '未發出（C6 停止）');
D('a3tag', 'deviation analysis (A3)', '偏離分析（A3）');
D('dirOnlyUp', 'direction only: higher in tumour', '僅看方向：腫瘤較高');
D('naCell', 'not available', '無');
D('exactCI', 'Interval as exported (level in the table); HL = Hodges-Lehmann pseudomedian.', '區間依匯出值（信賴水準見資料表）；HL = Hodges-Lehmann 偽中位數。');
D('legendShapes', 'Normal = circle, tumour core = square, border = diamond. Hollow marks are not in the estimate.', '正常 = 圓形、腫瘤核心 = 方形、邊緣 = 菱形。空心標記不納入估計值。');
D('legendCohort', 'SMC = filled circle; KUL3 = hollow circle (consistency only, no test).', 'SMC = 實心圓；KUL3 = 空心圓（僅一致性，不檢定）。');

/* ---- overview ---- */
D('ovH', 'What was planned, what happened', '原定計畫與實際發生的事');
D('ovS', 'The study plan was frozen before any outcome was seen. The first positive control that had to pass before any biology was read stopped the analysis.',
  '研究計畫在看到任何結果前即已凍結。必須先通過才能解讀生物學結果的第一個陽性對照停止了分析。');
D('flow1', '1. Plan frozen (targets R1-R12, controls C1-C8)', '1. 計畫凍結（目標 R1-R12、對照 C1-C8）');
D('flow2', '2. Controls run; C6 (tumour epithelium should be less differentiated than normal) is checked', '2. 執行對照；檢查 C6（腫瘤上皮的分化應低於正常）');
D('flow3', '3. C6 STOP: all usable pairs show the expected direction, but the frozen rule needs 9 usable pairs', '3. C6 停止：所有可用配對方向皆如預期，但凍結規則需要 9 對可用配對');
D('flow4', '4. Pre-registered result: stopped, no verdict issued', '4. 預先登記的結果：停止，未發出判定');
D('flow5', '5. Amendment 3 (post-data): a labelled deviation analysis (A3) is run; it is never merged into the pre-registered scorecard', '5. 修正案 3（事後）：另行執行有標示的偏離分析（A3）；絕不併入預先登記的計分表');
D('flow6', '6. Aim 3: exploratory hypotheses only', '6. 目標 3：僅為探索性假說');
D('amH', 'Plan amendments', '計畫修正案');
D('amNo', 'No.', '編號'); D('amWhen', 'Timing', '時點'); D('amWhat', 'What changed', '修改內容'); D('amWhy', 'Why', '原因');
D('am1w', 'Post-data, control only', '事後，僅限對照'); D('am2w', 'Before any outcome was seen', '看到任何結果之前'); D('am3w', 'Post-data, after C6 and partial R1 numerators were seen', '事後，已看到 C6 與部分 R1 分子之後');
D('am1t', 'Numeric detection rule for the pair-identity control C8; the 20-cell composition minimum counts usable parent cells.', 'C8（配對身分對照）的數值偵測規則；組成分析的 20 細胞下限以可用母群細胞計。');
D('am2t', 'Rule gaps closed before the first run: C2 marker lists, numeric C7 rule, z-score scope, R11 gate eligibility, zero tolerance, trap gate.', '首次執行前補上規則缺口：C2 標記基因清單、C7 數值規則、z 分數範圍、R11 關卡資格、零值容忍度、陷阱關卡。');
D('am3t', 'The STOP usability bar is relaxed for a deviation analysis only; the pre-registered result stays "stopped at C6".', '僅為偏離分析放寬 STOP 的可用性門檻；預先登記的結果仍為「在 C6 停止」。');
D('am1y', 'The frozen plan gave no numeric rule for C8; decided from sex-gene counts before any target outcome.', '凍結的計畫沒有 C8 的數值規則；於看到任何目標結果前，僅依性別基因計數決定。');
D('am2y', 'The frozen plan was silent or not implementable at several points.', '凍結的計畫在數處缺漏或無法執行。');
D('am3y', 'The STOP fired on usability (8 usable pairs, rule needs 9), not on direction. The PI chose: stop as the formal result, plus a labelled deviation analysis.', 'STOP 是因可用配對數觸發（8 對可用，規則要求 9），而非方向。主持人選擇：以停止作為正式結果，另加有標示的偏離分析。');
D('c6H', 'C6: positive control (tumour epithelial differentiation score below normal)', 'C6：陽性對照（腫瘤上皮分化分數應低於正常）');
D('c6S', 'Each line is one patient; the score is a z-score of seven colonocyte genes over the usable pairs only.', '每條線是一位病人；分數為七個結腸上皮基因在可用配對內的 z 分數。');
D('c6Declared', 'Pairs declared', '宣告配對數'); D('c6Used', 'Usable pairs', '可用配對數'); D('c6Down', 'Pairs with lower score in tumour', '腫瘤分數較低的配對數');
D('c6Frozen', 'Frozen rule passed', '凍結規則通過'); D('c6A3', 'Amendment-3 rule passed (permits the deviation analysis only)', '修正案 3 規則通過（僅允許偏離分析）');
D('yes', 'yes', '是'); D('no', 'no', '否');
D('c6Rule', 'Frozen rule', '凍結規則'); D('c6RuleA3', 'Amendment-3 rule', '修正案 3 規則');
D('c6Note', 'The two declared pairs below the usability thresholds have no score and are not drawn.', '未達可用門檻的兩對宣告配對沒有分數，因此未繪出。');
D('zUnits', 'z-score (cohort-standardised units)', 'z 分數（世代內標準化單位）');
D('samplesH', 'Samples in the exported sample sheet', '匯出之樣本表中的樣本數');

/* ---- controls ---- */
D('ctlH', 'Controls', '對照關卡');
D('ctlS', 'Gating controls must pass before a target is read. Flags are non-gating. Choose the cohort.', '關卡型對照須先通過才能解讀目標。旗標不具關卡效力。請選擇世代。');
D('c2H', 'C2: marker sanity (each compartment shows its own markers)', 'C2：標記基因合理性（各區室表現其專屬標記）');
D('tenfold', '10-fold only', '僅憑 10 倍規則');
D('tenfoldNote', 'Rows marked "10-fold only" passed by the 10-fold rule, not by being the top-ranked compartment. They are flagged, not hidden.', '標示「僅憑 10 倍規則」的列是靠 10 倍規則通過，而非該區室排名第一；已標示，未隱藏。');
D('c3H', 'C3: ambient-RNA check for each population', 'C3：各族群的環境 RNA 檢查');
D('c4H', 'C4: stress-score shift (non-gating flag)', 'C4：壓力分數位移（非關卡旗標）');
D('c5H', 'C5: patient coverage per population', 'C5：各族群的病人覆蓋');
D('c7H', 'C7: copy-number pattern per tumour sample (SMC)', 'C7：每個腫瘤樣本的拷貝數型態（SMC）');
D('statusH', 'Status of every control', '各對照關卡狀態');
D('descH', 'Descriptive positive controls (SMC; no verdict, outside every multiplicity family)', '描述性陽性對照（SMC；無判定，不在任何多重比較族群內）');
D('tipH', 'Tip-like endothelial fraction: lower in tumour', 'Tip-like 內皮細胞比例：腫瘤較低');
D('tipNote', 'Negative result. The tip-like endothelial fraction is lower in tumour, the opposite of what was hoped. This is a label-semantics finding (what the author label means), not evidence of depletion.',
  '陰性結果。Tip-like 內皮細胞比例在腫瘤中較低，與預期相反。這是標籤語意的發現（作者標籤的涵義），不是細胞減少的證據。');
D('igH', 'IgG/IgA plasma-cell ratio: direction only', 'IgG/IgA 漿細胞比例：僅看方向');
D('igNote', 'Direction only: the IgG share is higher in tumour in the pairs drawn; no magnitude is quoted.', '僅看方向：所繪配對中，腫瘤的 IgG 占比較高；不引用幅度。');
D('fracOfParent', 'fraction of parent population (k/N)', '占母群比例（k/N）');
D('hlLogit', 'HL estimate on the logit scale', 'HL 估計（logit 尺度）');
D('notRunCohort', 'This control is not available for this cohort.', '此世代沒有這項對照。');

/* ---- scorecard ---- */
D('scH', 'Scorecard browser', '計分表瀏覽');
D('scS', 'One row per target, cohort and contrast. The pre-registered verdict is always "not issued"; the label beside it belongs to the deviation analysis (A3). Core and border are never pooled. No tally, no stars.',
  '每個目標、世代與比較一列。預先登記的判定永遠是「未發出」；旁邊的標籤屬於偏離分析（A3）。核心與邊緣絕不合併。不做統計次數、不加星號。');
D('colPre', 'Pre-registered verdict', '預先登記的判定'); D('colA3', 'Label, deviation analysis (A3)', '標籤，偏離分析（A3）');
D('colEff', 'Effect', '效應'); D('colCI', 'Interval', '區間'); D('colPairs', 'Pairs used / total', '使用 / 全部配對'); D('colPop', 'Population', '族群');
D('scEffNote', 'Gene-set score effects are in z units standardised within each cohort, so overlap between cohorts is a heuristic. No model-based p value is shown; the patient-level count of pairs is shown instead.',
  '基因集分數的效應以各世代內標準化的 z 單位表示，因此世代間的重疊只是經驗法則。不顯示模型 p 值；改顯示病人層級的配對計數。');
D('scGrey', 'Grey rows are not testable; the reason is in the notes.', '灰色列為無法檢定；原因見備註。');
D('detH', 'Row details', '該列詳細資料');
D('measure', 'Effect measure', '效應量測'); D('notesH', 'Notes', '備註'); D('consNotes', 'Consistency notes', '一致性備註');
D('gating', 'Gating controls', '關卡對照'); D('traps', 'Traps connected', '陷阱連結'); D('loo', 'Leave-one-out range', '去一法範圍');
D('concordant', 'Pairs concordant in sign', '符號一致的配對');
D('fAll', 'All families', '所有類別'); D('cAll', 'All cohorts', '所有世代');

/* ---- composition ---- */
D('compH', 'Composition explorer', '細胞組成瀏覽');
D('compS', 'Paired per-patient fractions with the Hodges-Lehmann estimate and its exact interval. Hover a point for k/N.', '每位病人的配對比例，以及 Hodges-Lehmann 估計與精確區間。將滑鼠移到點上可看 k/N。');
D('estH', 'Estimates by analysis', '各分析的估計');
D('pairsH', 'Per-patient pairs', '各病人配對');
D('pairsNone', 'No per-patient rows are exported for this analysis; see the estimate table.', '此分析沒有匯出各病人的列；請見估計表。');
D('logitAxis', 'logit of fraction', '比例的 logit');
D('excl', 'excluded', '排除'); D('reason', 'reason', '原因');
D('annexH', 'Post hoc annex: R4 re-tabulated on SPP1+ cells that carry an SPP1 transcript', '事後附錄：以帶有 SPP1 轉錄本的 SPP1+ 細胞重新計算 R4');
D('annexNote', 'Post hoc: requested after results were seen. It changes no verdict and is not part of the deviation scorecard. HL = Hodges-Lehmann estimate on the logit scale.',
  '事後：在看到結果後才提出。不改變任何判定，也不屬於偏離計分表。HL = logit 尺度上的 Hodges-Lehmann 估計。');
D('annexCells', 'SPP1+-labelled myeloid cells with and without an SPP1 UMI, per sample', '各樣本中標為 SPP1+ 的髓系細胞，有無 SPP1 UMI');
D('postHoc', 'post hoc', '事後');
D('hlEst', 'HL estimate', 'HL 估計');
D('nUsed', 'n pairs used', '使用的配對數');

/* ---- expression ---- */
D('exprH', 'Expression explorer', '基因表現瀏覽');
D('exprS', 'Pseudobulk log2 fold change per gene with Wald intervals (tumour versus normal), for the main model and the stress-adjusted model.', '各基因的 pseudobulk log2 倍數變化與 Wald 區間（腫瘤對正常），含主模型與壓力校正模型。');
D('exprNoP', 'No model-based p value is displayed. Gene-set effects are in z units standardised within each cohort (overlap between cohorts is a heuristic). Per-gene patient-level counts are not in the exported tables; the set-level count of pairs is shown.',
  '不顯示以模型為基礎的 p 值。基因集效應以各世代內標準化的 z 單位表示（世代間重疊僅為經驗法則）。匯出資料表沒有各基因的病人層級計數；此處顯示基因集層級的配對計數。');
D('setH', 'Gene-set scores', '基因集分數');
D('geneH', 'Per-gene log2 fold change', '各基因 log2 倍數變化');
D('setSelect', 'Gene set', '基因集'); D('search', 'Gene search', '基因搜尋');
D('mainModel', 'main', '主模型'); D('stressModel', 'stress-adjusted', '壓力校正');
D('pairsUp', 'pairs up / scored', '上升 / 評分配對');
D('r5bNote', 'R5b (SPP1): direction only. In SMC, 6 of 9 normal pseudobulks have 0 SPP1 UMI, so no fold change is shown or quoted.', 'R5b（SPP1）：僅看方向。SMC 的 9 個正常 pseudobulk 中有 6 個 SPP1 UMI 為 0，因此不顯示也不引用倍數變化。');
D('dirOnly', 'direction only', '僅看方向');
D('notScorable', 'not scorable', '無法評分');
D('upNote', 'higher in tumour', '腫瘤較高');
D('zUnitsHL', 'HL pseudomedian of the gene-set score, z units within cohort', '基因集分數的 HL 偽中位數（世代內 z 單位）');

/* ---- correlations ---- */
D('corrH', 'Correlations across tumours (R10, R11)', '腫瘤間相關性（R10、R11）');
D('corrS', 'One point per tumour; Spearman rho across tumours. A null result is not evidence of no association.', '每個腫瘤一點；腫瘤間的 Spearman rho。無顯著不等於沒有關聯。');
D('rho', 'Spearman rho', 'Spearman rho'); D('nTum', 'tumours used / total', '使用 / 全部腫瘤'); D('minN', 'minimum n', '最少 n');
D('bootCI', 'bootstrap interval', 'bootstrap 區間'); D('permP', 'permutation p (nominal)', '排列檢定 p（名義值）'); D('gate', 'gate passed', '關卡通過');
D('belowMin', 'Hollow marks: parent population below the minimum cell count.', '空心標記：母群細胞數低於下限。');
D('kul3Desc', 'KUL3: n = 4-5 core tumours; descriptive rho only, no consistency label.', 'KUL3：4-5 個核心腫瘤；僅描述性 rho，無一致性標籤。');

/* ---- aim 3 ---- */
D('a3H', 'Aim 3: hypotheses', '目標 3：假說');
D('ledgerH', 'Hypothesis ledger', '假說清單');
D('verdict', 'Verdict (as in ledger)', '判定（依清單）'); D('qual', 'Qualifier', '補充說明'); D('mech', 'Mechanism established', '已建立機制');
D('q3a', 'Leave-one-out instability; uninformative about absence.', '去一法不穩定；無法說明不存在。');
D('q3c', 'Not evaluable as specified.', '依原定規格無法評估。');
D('q3d', 'Inconclusive by criterion; no verdict issued.', '依準則為不確定；未發出判定。');
D('q3b', 'Border caveat: see the colonocyte score below.', '邊緣樣本注意事項：見下方結腸上皮分數。');
D('hyp', 'Hypothesis', '假說'); D('shown', 'What was shown', '實際看到什麼'); D('falsify', 'What would falsify it', '什麼會推翻它'); D('alts', 'Main alternative explanations', '主要替代解釋');
D('validate', 'Required validation experiment', '需要的驗證實驗'); D('caveats', 'Control caveats', '對照注意事項'); D('kul3cons', 'Consistency in KUL3', 'KUL3 的一致性');
D('a3aH', '3a: associations across SMC tumours', '3a：SMC 腫瘤間的關聯');
D('a3aNote', 'Unadjusted and partial Spearman rho with a percentile bootstrap interval. Partial rho adjusts for sample yield and annotation covariates. Myofibroblast to Treg: attenuated, not vanished. The intervals include 0 for all three pairs of partial rho, so none can be read as present or absent.',
  '未校正與偏 Spearman rho，區間為百分位 bootstrap 區間。偏 rho 已校正樣本產量與註解共變項。肌纖維母細胞對 Treg：減弱，但未消失。三組偏 rho 的區間皆含 0，因此無法解讀為存在或不存在。');
D('rhoUnadj', 'unadjusted rho', '未校正 rho'); D('rhoPart', 'partial rho', '偏 rho');
D('a3bH', '3b: normal < border < tumour core in KUL3', '3b：KUL3 中 正常 < 邊緣 < 腫瘤核心');
D('a3bNote', 'CMS share is 0 in every border sample by annotation construction; epithelial share mixes normal and malignant epithelium; the colonocyte score reads tumour-like (at or below -0.5) in 4 of 6 border pieces, so the ordering cannot be separated from tumour content.',
  '依註解的建構方式，每個邊緣樣本的 CMS 占比皆為 0；上皮占比混合了正常與惡性上皮；結腸上皮分數在 6 個邊緣樣本中有 4 個呈腫瘤樣（-0.5 以下），因此此排序無法與腫瘤含量區分。');
D('popSelect', 'Population', '族群');
D('trendH', 'Monotone-order summary (descriptive)', '單調順序摘要（描述性）');
D('borderH', 'Border pieces: epithelial share, CMS share and colonocyte score', '邊緣樣本：上皮占比、CMS 占比與結腸上皮分數');
D('a3cH', '3c: ligand-receptor pairs, per-row scorability', '3c：配體-受體組合，各列可評分性');
D('a3cNote', 'Not evaluable as specified: most rows have no scorable pair in tumour. No permutation p value is shown (it is NA by design).', '依原定規格無法評估：多數列在腫瘤中沒有可評分的配對。不顯示排列檢定 p 值（依設計為 NA）。');
D('a3dH', '3d: R1 direction with re-derived myofibroblast labels', '3d：以重新導出的肌纖維母標籤檢視 R1 方向');
D('a3dNote', 'Same data: a label-robustness check, not independent evidence.', '同一份資料：標籤穩健性檢查，不是獨立證據。');
D('resSelect', 'Clustering resolution', '分群解析度');
D('purityH', 'Matched-cluster purities (all listed)', '配對群集純度（全部列出）');
D('belowMinStromal', 'Hollow: pair below the 20-parent-cell minimum in either arm.', '空心：任一組的母群細胞數低於下限 20 的配對。');
D('fracOfStromal', 'fraction of stromal cells', '占基質細胞比例');

/* ---- methods ---- */
D('methH', 'Methods, limitations and how to reproduce', '方法、限制與重現方式');
D('methBody1', 'Unit of analysis: the patient (paired tumour and normal samples). Composition: Hodges-Lehmann pseudomedian of paired logit differences with an exact interval. Expression: pseudobulk differential expression per patient pair, plus gene-set scores in z units within cohort. Correlations: Spearman rho across tumours.',
  '分析單位：病人（配對的腫瘤與正常樣本）。組成：配對 logit 差的 Hodges-Lehmann 偽中位數與精確區間。表現：每位病人配對的 pseudobulk 差異表現，加上世代內 z 單位的基因集分數。相關性：腫瘤間 Spearman rho。');
D('methLim', 'Limitations', '限制');
D('lim1', 'The pre-registered result is a stop; every other result here is post-data and was run after amendment 3.', '預先登記的結果是停止；此處其他結果皆為事後，於修正案 3 之後執行。');
D('lim2', 'KUL3 is a consistency check with 4-6 pairs; it is never replication and carries no test.', 'KUL3 是只有 4-6 對的一致性檢查；絕非重複驗證，也不做檢定。');
D('lim3', 'Fractions are of recovered cells; dissociation can change cell-type proportions.', '比例是回收細胞中的比例；組織解離可能改變細胞類型比例。');
D('lim4', 'Cell labels come from the original authors; the label for tip-like endothelium and for SPP1+ myeloid cells is not unambiguous.', '細胞標籤來自原作者；tip-like 內皮與 SPP1+ 髓系細胞的標籤並不明確。');
D('lim5', 'Aim 3 is hypothesis generation. Nothing there establishes a mechanism; the ledger lists the experiment that would be needed.', '目標 3 僅為假說生成。其中沒有任何結果建立機制；清單列出所需的實驗。');
D('lim6', 'The tables record no per-gene patient counts, no stated level for the 3a bootstrap interval, and no scores for two declared C6 pairs below the usability thresholds.', '資料表沒有記錄各基因的病人計數、3a bootstrap 區間的水準，也沒有兩對低於可用門檻之 C6 宣告配對的分數。');
D('repro', 'How to reproduce', '如何重現');
D('repro1', 'Tables: results/tables/*.tsv (written by the analysis scripts). Figures: make figures. This page: make interactive (runs make_data.py, then build.py).', '資料表：results/tables/*.tsv（由分析腳本產生）。圖：make figures。本頁：make interactive（先執行 make_data.py，再執行 build.py）。');
D('repro2', 'Plan and amendments: docs/study-plan.md, docs/stats-audit/, PROJECT.md decision log. Static figures: figures/output/fig1-fig5 with figures/legends.md.', '計畫與修正案：docs/study-plan.md、docs/stats-audit/、PROJECT.md 決策紀錄。靜態圖：figures/output/fig1-fig5 與 figures/legends.md。');
D('tabCol', 'Tab', '分頁');
D('pairedPatients', 'paired patients', '位配對病人'); D('belowMinCount', 'pair(s) below the minimum', '對低於下限');
D('srcByView', 'Source tables by tab', '各分頁的來源資料表');

/* ---------------- helpers ---------------- */
const NA_ = v => v === null || v === undefined;
const A = (name, cols) => objs(name).map(o => cols.map(c => o[c]));
const pretty = s => String(s).replace(/_/g, ' ');
const CLS = k => /border/i.test(k) ? {c: 'var(--bord)', s: 'diamond'} : /tum|case/i.test(k) ? {c: 'var(--case)', s: 'square'} : {c: 'var(--ctl)', s: 'circle'};
const SHAPES = {circle: '\u25CF', square: '\u25A0', diamond: '\u25C6'};

function mk(p, shape, x, y, c, hollow, r){
  r = r || 5; const f = hollow ? '#fff' : c; let e;
  if (shape === 'square') e = el('rect', {x: x - r, y: y - r, width: 2 * r, height: 2 * r, fill: f, stroke: c, 'stroke-width': 1.6}, p);
  else if (shape === 'diamond') e = el('polygon', {points: [x, y - r - 1.5, x + r + 1.5, y, x, y + r + 1.5, x - r - 1.5, y].join(' '), fill: f, stroke: c, 'stroke-width': 1.6}, p);
  else e = el('circle', {cx: x, cy: y, r: r, fill: f, stroke: c, 'stroke-width': 1.6}, p);
  return e;
}
function div(cls, text){ const d = document.createElement('div'); if (cls) d.className = cls; if (text) d.textContent = text; return d; }
function warn(parent, key){ const d = div('warn', t(key)); parent.appendChild(d); return d; }
function srcLine(parent, names){
  const p = document.createElement('p'); p.className = 'src';
  p.innerHTML = esc(t('sources')) + ': ' + names.map(n => '<code>' + esc(n) + '.tsv</code>').join(' ');
  parent.appendChild(p);
}
function shapeLegend(parent, items){
  const d = div('legend');
  items.forEach(i => { const s = document.createElement('span'); s.innerHTML = '<span style="color:' + i.c + ';font-size:14px;line-height:1">' + SHAPES[i.s] + '</span> ' + esc(i.l); d.appendChild(s); });
  parent.appendChild(d);
}
function dp(parent, cols, rows, file, heading){ return dataPanel(parent, cols, rows, file, heading || t('dpTable')); }
function sel(opts, val, cb){ return select(opts.map(o => typeof o === 'string' ? {v: o, l: o} : o), cb, val); }
function ctlBar(parent, pairs){ const b = div('ctl'); pairs.forEach(([lab, node]) => b.appendChild(labeled(lab, node))); parent.appendChild(b); return b; }
function tile(parent, v, lab){ const d = div('tile'); const b = document.createElement('b'); b.textContent = v; const s = document.createElement('span'); s.textContent = lab; d.appendChild(b); d.appendChild(s); parent.appendChild(d); }
function yn(v){ return v === true ? t('yes') : v === false ? t('no') : ''; }
function textTable(headers, rows){
  const tb = document.createElement('table'); const hd = document.createElement('thead'); const tr = document.createElement('tr');
  headers.forEach(h => { const th = document.createElement('th'); th.textContent = h; th.style.cursor = 'default'; th.style.whiteSpace = 'normal'; tr.appendChild(th); });
  hd.appendChild(tr); tb.appendChild(hd);
  const bd = document.createElement('tbody');
  rows.forEach(r => { const tr2 = document.createElement('tr'); r.forEach(c => { const td = document.createElement('td'); td.style.whiteSpace = 'normal'; td.textContent = c; tr2.appendChild(td); }); bd.appendChild(tr2); });
  tb.appendChild(bd); const w = div('tw'); w.appendChild(tb); return w;
}
/* a table whose rows can be clicked: returns {node, onPick} ; rows are objects */
function pickTable(cols, objsArr, opt, onPick){
  const data = {cols: cols.concat('_k'), rows: objsArr.map((o, i) => cols.map(c => o[c]).concat(i))};
  const o2 = Object.assign({}, opt || {}, {cols: cols});
  o2.cell = Object.assign({}, (opt && opt.cell) || {});
  const first = cols[0], orig = o2.cell[first];
  o2.cell[first] = (v, r) => {
    const k = r[cols.length];
    const td = orig ? orig(v, r) : '<td>' + esc(fmt(v)) + '</td>';
    return td.replace(/^<td/, '<td data-k="' + k + '"');
  };
  const w = tableEl(data, o2);
  w.addEventListener('click', e => {
    const tr = e.target.closest('tbody tr'); if (!tr) return;
    const td = tr.querySelector('td[data-k]'); if (!td) return;
    w.querySelectorAll('tr.sel').forEach(x => x.classList.remove('sel')); tr.classList.add('sel');
    onPick(objsArr[+td.getAttribute('data-k')]);
  });
  return w;
}

/* ---- charts ---- */
/* interval plot: items [{label, est, lo, hi, hollow, tip, right, grey}] */
function ciPlot(items, opt){
  opt = opt || {};
  const w = opt.w || 780, padL = opt.padL || 230, rowH = 22, padR = opt.right ? 150 : 24, h = items.length * rowH + 62;
  const s = svg(w, h);
  const vals = items.flatMap(d => [d.lo, d.hi, d.est]).filter(v => typeof v === 'number' && isFinite(v));
  let lo = Math.min(...vals, 0), hi = Math.max(...vals, 0); if (hi === lo) hi = lo + 1;
  const st0 = niceStep(hi - lo) || 1; lo = Math.floor(lo / st0 - 1e-9) * st0; hi = Math.ceil(hi / st0 + 1e-9) * st0; const nt = Math.max(1, Math.round((hi - lo) / st0));
  const x0 = padL, x1 = w - padR, X = v => x0 + (v - lo) / (hi - lo) * (x1 - x0);
  el('line', {x1: X(0), x2: X(0), y1: 10, y2: items.length * rowH + 16, stroke: '#9fb0bd', 'stroke-dasharray': '3 3'}, s);
  items.forEach((d, i) => {
    const y = 24 + i * rowH;
    txt(s, padL - 8, y + 4, d.label, {'text-anchor': 'end', 'font-size': 11.5, fill: d.grey ? '#7a8190' : '#1b2230'});
    if (opt.right && d.right) txt(s, w - 6, y + 4, d.right, {'text-anchor': 'end', 'font-size': 11, fill: '#4a5263'});
    if (typeof d.est !== 'number') return;
    const col = d.color || '#1b2230';
    if (typeof d.lo === 'number' && typeof d.hi === 'number'){
      el('line', {x1: X(d.lo), x2: X(d.hi), y1: y, y2: y, stroke: col, 'stroke-width': 1.6, 'stroke-dasharray': d.dash ? '4 3' : ''}, s);
      el('line', {x1: X(d.lo), x2: X(d.lo), y1: y - 4, y2: y + 4, stroke: col, 'stroke-width': 1.3}, s);
      el('line', {x1: X(d.hi), x2: X(d.hi), y1: y - 4, y2: y + 4, stroke: col, 'stroke-width': 1.3}, s);
    }
    const m = mk(s, d.shape || 'circle', X(d.est), y, col, d.hollow, 4.4);
    hover(m, d.tip || (d.label + '\n' + fmt(d.est) + (typeof d.lo === 'number' ? '  [' + fmt(d.lo) + ', ' + fmt(d.hi) + ']' : '')));
  });
  axisX(s, x0, x1, items.length * rowH + 20, lo, hi, opt.xlabel || '', nt);
  return s;
}
/* lines across categories: series [{id, hollow, pts:[{cat, y, tip}]}] */
function lineChart(series, cats, opt){
  opt = opt || {};
  const w = opt.w || 460, h = opt.h || 330, padL = 54, padR = 20, padT = 14, padB = 46;
  const s = svg(w, h);
  const ys = series.flatMap(d => d.pts.map(p => p.y)).filter(v => typeof v === 'number' && isFinite(v));
  if (!ys.length){ txt(s, 20, 30, t('none'), {'font-size': 12}); return s; }
  let lo = opt.lo !== undefined ? opt.lo : Math.min(...ys), hi = opt.hi !== undefined ? opt.hi : Math.max(...ys);
  if (hi === lo) hi = lo + 1;
  const st = niceStep(hi - lo) || 1; lo = Math.floor(lo / st) * st; hi = Math.ceil(hi / st) * st;
  const Y = v => h - padB - (v - lo) / (hi - lo) * (h - padB - padT);
  const xs = {}; cats.forEach((c, i) => xs[c] = padL + 40 + i * ((w - padL - padR - 80) / Math.max(1, cats.length - 1)));
  gridY(s, padL, w - padR, Y, lo, hi, st);
  axisBox(s, padL, padT, w - padR, h - padB);
  series.forEach(d => {
    const pts = d.pts.filter(p => typeof p.y === 'number' && isFinite(p.y)).sort((a, b) => cats.indexOf(a.cat) - cats.indexOf(b.cat));
    for (let i = 0; i < pts.length - 1; i++)
      el('line', {x1: xs[pts[i].cat], y1: Y(pts[i].y), x2: xs[pts[i + 1].cat], y2: Y(pts[i + 1].y), stroke: '#9aa3ad', 'stroke-width': 1.1, 'stroke-dasharray': d.hollow ? '3 3' : ''}, s);
    pts.forEach(p => { const k = CLS(p.cat); hover(mk(s, k.s, xs[p.cat], Y(p.y), k.c, d.hollow || p.hollow, 4.6), p.tip || (d.id + ' ' + p.cat + ': ' + fmt(p.y))); });
  });
  cats.forEach(c => txt(s, xs[c], h - padB + 16, /tum/i.test(c) ? t('case') : /border/i.test(c) ? t('bord') : t('ctl'), {'text-anchor': 'middle', 'font-size': 11.5}));
  if (opt.ylabel) txt(s, 13, (padT + h - padB) / 2, opt.ylabel, {'text-anchor': 'middle', 'font-size': 10.5, transform: 'rotate(-90 13 ' + ((padT + h - padB) / 2) + ')'});
  return s;
}
/* x-y points: pts [{x, y, cls, hollow, tip}] */
function xyChart(pts, opt){
  opt = opt || {};
  const w = opt.w || 460, h = opt.h || 340, padL = 54, padR = 16, padT = 12, padB = 46;
  const s = svg(w, h);
  if (!pts.length){ txt(s, 20, 30, t('none'), {'font-size': 12}); return s; }
  const ext = (a, z) => { let lo = Math.min(0, ...a), hi = Math.max(...a); const st = niceStep(hi - lo) || 1; return [Math.floor(lo / st) * st, Math.ceil(hi / st) * st, st]; };
  const [x0, x1, sx] = ext(pts.map(p => p.x)), [y0, y1, sy] = ext(pts.map(p => p.y));
  const X = v => padL + (v - x0) / (x1 - x0) * (w - padL - padR), Y = v => h - padB - (v - y0) / (y1 - y0) * (h - padB - padT);
  gridY(s, padL, w - padR, Y, y0, y1, sy);
  for (let v = x0; v <= x1 + 1e-9; v += sx){ el('line', {x1: X(v), x2: X(v), y1: padT, y2: h - padB, stroke: '#f4f6f8'}, s); txt(s, X(v), h - padB + 14, fmt(Math.abs(v) < 1e-9 ? 0 : v), {'text-anchor': 'middle', 'font-size': 10}); }
  axisBox(s, padL, padT, w - padR, h - padB);
  pts.forEach(p => { const k = CLS(p.cls || 'Tumor'); hover(mk(s, k.s, X(p.x), Y(p.y), k.c, p.hollow, 4.6), p.tip); });
  if (opt.xlabel) txt(s, (padL + w - padR) / 2, h - 8, opt.xlabel, {'text-anchor': 'middle', 'font-size': 11});
  if (opt.ylabel) txt(s, 13, (padT + h - padB) / 2, opt.ylabel, {'text-anchor': 'middle', 'font-size': 10.5, transform: 'rotate(-90 13 ' + ((padT + h - padB) / 2) + ')'});
  return s;
}

/* ============================ 1. OVERVIEW ============================ */
VIEWS.ov = function(app){
  const c = card(t('ovH'), t('ovS'));
  const flow = div(); flow.style.cssText = 'display:flex;flex-direction:column;gap:6px;margin:8px 0';
  ['flow1', 'flow2', 'flow3', 'flow4', 'flow5', 'flow6'].forEach((k, i) => {
    const d = div('tile', t(k)); d.style.fontSize = '13px';
    if (i === 2 || i === 3) d.style.borderColor = '#e0b800';
    if (i >= 4) d.style.borderStyle = 'dashed';
    flow.appendChild(d);
  });
  c.appendChild(flow);
  h3(c, t('amH'));
  c.appendChild(textTable([t('amNo'), t('amWhen'), t('amWhat'), t('amWhy')], [
    ['1', t('am1w'), t('am1t'), t('am1y')], ['2', t('am2w'), t('am2t'), t('am2y')], ['3', t('am3w'), t('am3t'), t('am3y')]]));
  h3(c, t('samplesH'));
  const ss = objs('sample_sheet'), cs = uniq(ss.map(r => r.cohort)), cl = uniq(ss.map(r => r.class));
  c.appendChild(textTable([t('cohort')].concat(cl), cs.map(co => [co].concat(cl.map(k => String(ss.filter(r => r.cohort === co && r.class === k).length))))));
  srcLine(c, ['sample_sheet']);
  app.appendChild(c);

  const c6 = card(t('c6H'), t('c6S'));
  const sm = objs('c6_summary_SMC')[0], pr = objs('c6_colonocyte_SMC');
  const tl = div('tiles');
  tile(tl, sm.n_pairs_declared, t('c6Declared')); tile(tl, sm.n_used, t('c6Used')); tile(tl, sm.n_pairs_down, t('c6Down'));
  tile(tl, yn(sm.c6_pass), t('c6Frozen')); tile(tl, yn(sm.c6_pass_amendment3), t('c6A3'));
  c6.appendChild(tl);
  const series = pr.map(r => ({id: r.patient, pts: [
    {cat: 'Normal', y: r.score_control, tip: r.patient + '\n' + t('ctl') + ': ' + fmt(r.score_control) + '\nn cells ' + r.n_cells_control + '\nc6_colonocyte_SMC.tsv score_control'},
    {cat: 'Tumour', y: r.score_case, tip: r.patient + '\n' + t('case') + ': ' + fmt(r.score_case) + '\nn cells ' + r.n_cells_case + '\nc6_colonocyte_SMC.tsv score_case'}]}));
  c6.appendChild(lineChart(series, ['Normal', 'Tumour'], {w: 440, h: 320, ylabel: t('zUnits')}));
  shapeLegend(c6, [{c: 'var(--ctl)', s: 'circle', l: t('ctl')}, {c: 'var(--case)', s: 'square', l: t('case')}]);
  note(c6, t('c6Rule') + ': ' + sm.rule);
  note(c6, t('c6RuleA3') + ': ' + sm.rule_amendment3.replace(/^amendment 3:\s*/, ''));
  note(c6, sm.c6_pass_note);
  note(c6, t('c6Note'));
  dp(c6, ['patient', 'sample_case', 'sample_control', 'score_case', 'score_control', 'diff', 'down_in_tumour', 'n_cells_case', 'n_cells_control'],
     A('c6_colonocyte_SMC', ['patient', 'sample_case', 'sample_control', 'score_case', 'score_control', 'diff', 'down_in_tumour', 'n_cells_case', 'n_cells_control']), 'c6_pairs.csv');
  srcLine(c6, ['c6_colonocyte_SMC', 'c6_summary_SMC']);
  app.appendChild(c6);
};

/* ============================ 2. CONTROLS ============================ */
let CTL_CO = 'SMC';
VIEWS.ctl = function(app){
  const c = card(t('ctlH'), t('ctlS'));
  const body = div();
  ctlBar(c, [[t('cohort'), sel(['SMC', 'KUL3'], CTL_CO, v => { CTL_CO = v; draw(); })]]);
  c.appendChild(body); app.appendChild(c);
  function draw(){
    body.innerHTML = ''; const co = CTL_CO, sfx = '_' + co;
    const statusRows = objs('controls_status' + sfx);
    h3(body, t('statusH'));
    const sc = ['control', 'scope', 'gating', 'passes', 'flag', 'contrast'].concat(co === 'SMC' ? ['passes_amendment3'] : []);
    body.appendChild(tableEl({cols: sc, rows: A('controls_status' + sfx, sc)}, {filterMin: 30}));
    /* C2 */
    h3(body, t('c2H'));
    note(body, t('tenfoldNote'));
    const mc = ['compartment', 'gene', 'role', 'marker_rank', 'cp10k', 'top_compartment', 'passes', 'passed_by_10fold_only', 'note'];
    body.appendChild(tableEl({cols: mc, rows: A('c2_marker_sanity' + sfx, mc)}, {filterMin: 30, cell: {
      passed_by_10fold_only: v => '<td>' + (v === true ? '<span class="pill" style="border-color:#8a6d00;font-weight:700">\u25C6 ' + esc(t('tenfold')) + '</span>' : esc(yn(v))) + '</td>',
      passes: v => '<td>' + (v === false ? '<b>FAIL</b>' : esc(yn(v))) + '</td>'}}));
    const c2s = ['compartment', 'n_rules', 'n_failed', 'c2_pass', 'note'];
    body.appendChild(tableEl({cols: c2s, rows: A('c2_summary' + sfx, c2s)}, {filterMin: 30}));
    srcLine(body, ['c2_marker_sanity' + sfx, 'c2_summary' + sfx]);
    /* C3 */
    h3(body, t('c3H'));
    const c3 = ['population', 'parent_cell_type', 'n_evaluable_samples', 'n_failing_samples', 'aggregation', 'c3_pass', 'population_present'];
    body.appendChild(tableEl({cols: c3, rows: A('c3_summary' + sfx, c3)}, {filterMin: 30}));
    srcLine(body, ['c3_summary' + sfx]);
    /* C4 */
    h3(body, t('c4H'));
    const c4 = objs('c4_summary' + sfx);
    body.appendChild(ciPlot(c4.map(r => ({label: r.compartment + (co === 'KUL3' ? ' · ' + pretty(r.contrast) : ''), est: r.hl_estimate, lo: r.ci_low, hi: r.ci_high,
      shape: 'circle', hollow: co === 'KUL3', right: (r.c4_flag ? 'flag' : 'no flag') + ' · ' + fmt(r.n_used) + '/' + fmt(r.n_pairs),
      tip: r.compartment + '\n' + fmt(r.hl_estimate) + ' [' + fmt(r.ci_low) + ', ' + fmt(r.ci_high) + ']\nc4_summary' + sfx + '.tsv hl_estimate'})), {right: true, xlabel: t('zUnits'), w: 760, padL: 200}));
    if (c4.length) note(body, c4[0].note);
    const c4c = ['compartment', 'contrast', 'n_pairs', 'n_used', 'hl_estimate', 'ci_low', 'ci_high', 'ci_level_exact', 'n_majority_sign', 'majority_needed', 'c4_flag', 'gating'];
    dp(body, c4c, A('c4_summary' + sfx, c4c), 'c4_summary_' + co + '.csv');
    srcLine(body, ['c4_summary' + sfx]);
    /* C5 */
    h3(body, t('c5H'));
    const c5 = ['population', 'n_classes', 'n_failing_classes', 'c5_pass'];
    body.appendChild(tableEl({cols: c5, rows: A('c5_summary' + sfx, c5)}, {filterMin: 30}));
    srcLine(body, ['c5_summary' + sfx]);
    if (co !== 'SMC'){ note(body, t('notRunCohort') + ' (C6, C7, descriptive controls)'); return; }
    /* C6 */
    h3(body, t('c6H'));
    const sm = objs('c6_summary_SMC')[0];
    note(body, t('c6Used') + ': ' + sm.n_used + ' / ' + t('c6Declared') + ': ' + sm.n_pairs_declared + ' / ' + t('c6Down') + ': ' + sm.n_pairs_down + '. ' + t('c6Rule') + ': ' + sm.rule);
    srcLine(body, ['c6_colonocyte_SMC', 'c6_summary_SMC']);
    /* C7 */
    h3(body, t('c7H'));
    const c7 = ['sample', 'n_dev_epithelial', 'n_dev_Myeloids', 'n_dev_T_cells', 'n_dev_Stromal_cells', 'evaluable', 'pattern_as_expected'];
    body.appendChild(tableEl({cols: c7, rows: A('c7_per_sample_SMC', c7)}, {}));
    const s7 = objs('c7_summary_SMC'); s7.forEach(r => note(body, r.reference + ': ' + r.n_samples_pattern + ' / ' + r.n_evaluable_tumour_samples + ' - ' + r.rule));
    srcLine(body, ['c7_per_sample_SMC', 'c7_summary_SMC']);
    /* descriptive controls */
    h3(body, t('descH'));
    const dpc = objs('descriptive_positive_controls_SMC');
    const part = (ctrl, head, nt, maskSummary) => {
      const rs = dpc.filter(r => r.control === ctrl && r.level === 'per_pair'), su = dpc.find(r => r.control === ctrl && r.level === 'summary');
      const cc = card(head, null); cc.style.background = '#fcfdfd';
      const series = rs.map(r => ({id: r.patient, pts: [
        {cat: 'Normal', y: r.frac_control, tip: r.patient + ' ' + t('ctl') + ': ' + r.k_control + '/' + r.N_control + ' = ' + fmt(r.frac_control)},
        {cat: 'Tumour', y: r.frac_case, tip: r.patient + ' ' + t('case') + ': ' + r.k_case + '/' + r.N_case + ' = ' + fmt(r.frac_case)}]}));
      cc.appendChild(lineChart(series, ['Normal', 'Tumour'], {w: 440, h: 300, ylabel: t('fracOfParent'), lo: 0, hi: 1}));
      shapeLegend(cc, [{c: 'var(--ctl)', s: 'circle', l: t('ctl')}, {c: 'var(--case)', s: 'square', l: t('case')}]);
      const w = div('warn', nt); cc.appendChild(w);
      if (su && !maskSummary) note(cc, t('hlEst') + ' (' + t('hlLogit') + '): ' + fmt(su.effect_hl_logit) + ' [' + fmt(su.ci_low) + ', ' + fmt(su.ci_high) + '], ' + t('nUsed') + ': ' + su.n_pairs_used + '. ' + su.verdict);
      if (su && maskSummary) note(cc, su.verdict);
      const cols = ['patient', 'sample_case', 'sample_control', 'k_case', 'N_case', 'k_control', 'N_control', 'frac_case', 'frac_control'];
      dp(cc, cols, rs.map(r => cols.map(k => r[k])), ctrl + '.csv');
      body.appendChild(cc);
    };
    part('tip_like_ec_fraction', t('tipH'), t('tipNote'), false);
    part('igg_iga_plasma_ratio', t('igH'), t('igNote'), true);
    srcLine(body, ['descriptive_positive_controls_SMC']);
  }
  draw();
};

/* ============================ 3. SCORECARD ============================ */
let SC_CO = 'all', SC_FAM = 'all';
function scRows(){
  const dev = objs('deviation_A3_scorecard'), pre = objs('reproduction_scorecard');
  const key = r => [r.target_id, r.cohort, r.contrast, r.population].join('|');
  const pm = new Map(pre.map(r => [key(r), r]));
  return dev.map(r => Object.assign({}, r, {pre: (pm.get(key(r)) || {}).verdict_preregistered || (pm.get(key(r)) || {}).verdict || ''}));
}
function effText(r){
  if (r.target_id === 'R5b') return t('dirOnlyUp');
  if (r.target_id === 'R12') return '\u2014';
  return NA_(r.effect) ? '' : fmt(r.effect);
}
VIEWS.sc = function(app){
  const c = card(t('scH'), t('scS'));
  warn(c, 'devA3'); warn(c, 'dirNotSize');
  const rows = scRows();
  const fams = uniq(rows.map(r => r.family)), cohorts = uniq(rows.map(r => r.cohort));
  const body = div(), det = div();
  ctlBar(c, [[t('cohort'), sel([{v: 'all', l: t('cAll')}].concat(cohorts.map(x => ({v: x, l: x}))), SC_CO, v => { SC_CO = v; draw(); })],
             [t('family'), sel([{v: 'all', l: t('fAll')}].concat(fams.map(x => ({v: x, l: pretty(x)}))), SC_FAM, v => { SC_FAM = v; draw(); })]]);
  c.appendChild(body); c.appendChild(det);
  note(c, t('scEffNote')); note(c, t('scGrey')); note(c, t('clickRow')); note(c, t('tblEn'));
  srcLine(c, ['deviation_A3_scorecard', 'reproduction_scorecard']);
  app.appendChild(c);
  function lab(r){ const x = r.verdict_deviation_A3 || r.consistency_label_deviation_A3 || ''; return x; }
  function draw(){
    body.innerHTML = ''; det.innerHTML = '';
    const sub = rows.filter(r => (SC_CO === 'all' || r.cohort === SC_CO) && (SC_FAM === 'all' || r.family === SC_FAM));
    const cols = ['target_id', 'cohort', 'contrast', 'population', 'family', 'pre', 'label', 'effect', 'interval', 'pairs'];
    const lbl = {target_id: t('target'), cohort: t('cohort'), contrast: t('contrast'), population: t('colPop'), family: t('family'), pre: t('colPre'), label: t('colA3'), effect: t('colEff'), interval: t('colCI'), pairs: t('colPairs')};
    const view = sub.map(r => Object.assign({}, r, {label: lab(r), effect: effText(r),
      interval: (r.target_id === 'R5b' || r.target_id === 'R12' || NA_(r.ci_low)) ? '' : '[' + fmt(r.ci_low) + ', ' + fmt(r.ci_high) + ']',
      pairs: NA_(r.n_pairs_used) ? '' : r.n_pairs_used + ' / ' + r.n_pairs_total}));
    const grey = r => /not testable|no consistency label/i.test(r.label) || r.label === '';
    const w0 = pickTable(cols, view, {labels: lbl, filterMin: 99, cell: {
      target_id: (v, row) => { const r = view[row[cols.length]]; return '<td style="' + (grey(r) ? 'color:#7a8190' : '') + '"><b>' + esc(v) + '</b></td>'; },
      pre: () => '<td>' + esc(t('notIssued')) + '</td>',
      label: (v, row) => '<td>' + esc(v ? v + ' \u00B7 ' + t('a3tag') : '') + '</td>',
      effect: (v, row) => { const r = view[row[cols.length]]; return '<td class="num" title="' + esc(r.effect_measure || '') + '">' + esc(v) + '</td>'; }}}, r => showDet(r));
    w0.classList.add('wrapcells'); body.appendChild(w0);
    dp(body, ['target_id', 'cohort', 'contrast', 'population', 'family', 'verdict_preregistered', 'label_deviation_A3', 'effect', 'ci_low', 'ci_high', 'n_pairs_used', 'n_pairs_total', 'n_concordant_pairs'],
       view.map(r => [r.target_id, r.cohort, r.contrast, r.population, r.family, r.pre, lab(r), r.target_id === 'R5b' ? t('dirOnly') : r.target_id === 'R12' ? null : r.effect,
         (r.target_id === 'R5b' || r.target_id === 'R12') ? null : r.ci_low, (r.target_id === 'R5b' || r.target_id === 'R12') ? null : r.ci_high, r.n_pairs_used, r.n_pairs_total, r.n_concordant_pairs]), 'scorecard.csv');
  }
  function showDet(r){
    det.innerHTML = '';
    const cc = card(t('detH') + ': ' + r.target_id + ' \u00B7 ' + r.cohort + ' \u00B7 ' + pretty(r.contrast), null); cc.style.background = '#fcfdfd';
    const lines = [[t('colPre'), t('notIssued')], [t('colA3'), (r.verdict_deviation_A3 || r.consistency_label_deviation_A3 || '') + ' \u00B7 ' + t('a3tag')],
      [t('measure'), r.effect_measure], [t('colEff'), effText(r)], [t('concordant'), NA_(r.n_concordant_pairs) ? '' : r.n_concordant_pairs + ' / ' + r.n_pairs_used],
      [t('loo'), (r.target_id === 'R5b' || NA_(r.loo_min)) ? '' : fmt(r.loo_min) + ' to ' + fmt(r.loo_max)], [t('gating'), r.gating_controls_passed], [t('traps'), r.traps_connected],
      [t('notesH'), r.notes], [t('consNotes'), r.consistency_notes]];
    cc.appendChild(textTable(['', ''], lines.filter(x => x[1] !== null && x[1] !== undefined && x[1] !== '').map(x => [x[0], String(x[1])])));
    if (r.target_id === 'R5b') warn(cc, 'spp1Dir');
    det.appendChild(cc); cc.scrollIntoView({block: 'nearest'});
  }
  draw();
};

/* ============================ 4. COMPOSITION ============================ */
let CP = {target: 'R1', key: 'SMC|tumour_vs_normal', analysis: 'primary', pop: ''};
VIEWS.comp = function(app){
  const E = objs('aim1_composition_estimates').concat(objs('aim2_composition_estimates'), objs('aim2_exploratory_r6_estimates'));
  const P = objs('aim1_composition_per_patient').concat(objs('aim2_composition_per_patient'), objs('aim2_exploratory_r6_per_patient'));
  const targets = ['R1', 'R4', 'R7', 'R6'];
  const c = card(t('compH'), t('compS'));
  warn(c, 'devA3');
  const body = div(), annex = div();
  const tsel = sel(targets, CP.target, v => { CP.target = v; CP.analysis = 'primary'; fillKeys(); draw(); });
  const ksel = document.createElement('select'), asel = document.createElement('select'), psel = document.createElement('select');
  psel.onchange = () => { CP.pop = psel.value; draw(); };
  ksel.onchange = () => { CP.key = ksel.value; draw(); }; asel.onchange = () => { CP.analysis = asel.value; draw(); };
  ctlBar(c, [[t('target'), tsel], [t('cohort') + ' / ' + t('contrast'), ksel], [t('analysis'), asel], [t('popSelect'), psel]]);
  c.appendChild(body); app.appendChild(c); app.appendChild(annex);
  function keysFor(tg){ return uniq(E.filter(r => r.target_id === tg).map(r => r.cohort + '|' + r.contrast)); }
  function fillKeys(){
    const ks = keysFor(CP.target); if (!ks.includes(CP.key)) CP.key = ks[0];
    ksel.innerHTML = ''; ks.forEach(k => { const o = document.createElement('option'); o.value = k; o.textContent = k.split('|')[0] + ' \u00B7 ' + pretty(k.split('|')[1]); ksel.appendChild(o); }); ksel.value = CP.key;
  }
  function draw(){
    body.innerHTML = ''; annex.innerHTML = '';
    const [co, ct] = CP.key.split('|');
    const es = E.filter(r => r.target_id === CP.target && r.cohort === co && r.contrast === ct);
    const ans = uniq(es.map(r => r.analysis)); if (!ans.includes(CP.analysis)) CP.analysis = ans[0];
    asel.innerHTML = ''; ans.forEach(a => { const o = document.createElement('option'); o.value = a; o.textContent = a; asel.appendChild(o); }); asel.value = CP.analysis;
    const pops = uniq(es.map(r => r.population)); if (!pops.includes(CP.pop)) CP.pop = pops[0];
    psel.innerHTML = ''; pops.forEach(a => { const o = document.createElement('option'); o.value = a; o.textContent = a; psel.appendChild(o); }); psel.value = CP.pop;
    if (CP.target === 'R1' || CP.target === 'R4') warn(body, 'dirNotSize');
    if (co === 'KUL3') note(body, t('legendCohort'));
    if (CP.target === 'R6') note(body, t('postHoc') + ': exploratory (aim2_exploratory_r6_estimates).');
    /* estimates, one row per population x analysis */
    h3(body, t('estH'));
    const items = es.map(r => ({label: (es.some(x => x.population !== r.population) ? r.population + ' \u00B7 ' : '') + r.analysis, est: r.effect, lo: r.ci_low, hi: r.ci_high,
      hollow: co === 'KUL3' || r.analysis !== 'primary', color: co === 'KUL3' ? '#4a5263' : '#1b2230', shape: 'circle', right: NA_(r.n_pairs_total) ? fmt(r.n_pairs_used) : fmt(r.n_pairs_used) + ' / ' + fmt(r.n_pairs_total),
      tip: r.target_id + ' ' + r.analysis + '\n' + t('hlEst') + ' ' + fmt(r.effect) + ' [' + fmt(r.ci_low) + ', ' + fmt(r.ci_high) + ']\n' + t('nUsed') + ' ' + fmt(r.n_pairs_used) + '\n' + (co === 'SMC' ? 'aim1' : 'aim2') + '_composition_estimates.tsv effect'}));
    body.appendChild(ciPlot(items, {right: true, xlabel: t('hlLogit'), padL: 240, w: 800}));
    note(body, t('exactCI'));
    const ecol = ['population', 'analysis', 'effect_measure', 'effect', 'ci_low', 'ci_high', 'ci_level_exact', 'n_pairs_total', 'n_pairs_used', 'n_concordant_pairs', 'n_pairs_zero_both', 'n_pairs_zero_one'];
    dp(body, ecol, es.map(r => ecol.map(k => r[k])), 'composition_estimates_' + CP.target + '.csv');
    /* per patient */
    const ps = P.filter(r => r.target_id === CP.target && r.cohort === co && r.contrast === ct && r.analysis === CP.analysis && (pops.length < 2 || (r.population || r.r6_label) === CP.pop));
    h3(body, t('pairsH'));
    if (!ps.length) note(body, t('pairsNone'));
    else {
      const cb = /border/.test(ct) ? 'Border' : 'Tumour';
      const series = ps.map(r => ({id: r.patient, hollow: r.included === false, pts: [
        {cat: 'Normal', y: r.logit_control, tip: r.patient + ' ' + t('ctl') + ': ' + fmt(r.k_control) + '/' + fmt(r.N_control) + (r.included === false ? '\n' + t('excl') + ': ' + (r.exclusion_reason || '') : '')},
        {cat: cb, y: r.logit_case, tip: r.patient + ' ' + t(cb === 'Border' ? 'bord' : 'case') + ': ' + fmt(r.k_case) + '/' + fmt(r.N_case) + (r.included === false ? '\n' + t('excl') + ': ' + (r.exclusion_reason || '') : '')}]}));
      body.appendChild(lineChart(series, ['Normal', cb], {w: 480, h: 340, ylabel: t('logitAxis')}));
      shapeLegend(body, [{c: 'var(--ctl)', s: 'circle', l: t('ctl')}, {c: 'var(--case)', s: 'square', l: t('case')}, {c: 'var(--bord)', s: 'diamond', l: t('bord')}]);
      note(body, t('legendShapes'));
      const pc = ['patient', 'sample_case', 'sample_control', 'k_case', 'N_case', 'k_control', 'N_control', 'logit_case', 'logit_control', 'diff_logit', 'diff_pp', 'included', 'exclusion_reason'];
      dp(body, pc, ps.map(r => pc.map(k => r[k])), 'composition_pairs_' + CP.target + '_' + co + '.csv');
    }
    srcLine(body, co === 'SMC' ? ['aim1_composition_estimates', 'aim1_composition_per_patient'] : CP.target === 'R6' ? ['aim2_exploratory_r6_estimates', 'aim2_exploratory_r6_per_patient'] : ['aim2_composition_estimates', 'aim2_composition_per_patient']);
    /* R4 post hoc annex */
    if (CP.target === 'R4' && co === 'SMC'){
      const cc = card(t('annexH') + ' \u00B7 ' + t('postHoc'), t('annexNote')); cc.className += ' post';
      const r4 = objs('aim1_posthoc_r4_restricted')[0];
      if (r4){
        cc.appendChild(ciPlot([{label: t('postHoc') + ': ' + r4.numerator, est: r4.effect_hl_logit, lo: r4.ci_low, hi: r4.ci_high, hollow: true, dash: true, color: '#5f6877', right: r4.n_used + ' / ' + r4.n_pairs_total,
          tip: t('postHoc') + '\n' + fmt(r4.effect_hl_logit) + ' [' + fmt(r4.ci_low) + ', ' + fmt(r4.ci_high) + ']'}], {right: true, xlabel: t('hlLogit'), padL: 300, w: 820}));
        const rc = ['numerator', 'denominator', 'n_pairs_total', 'n_used', 'n_concordant_pairs', 'effect_hl_logit', 'ci_low', 'ci_high', 'ci_level_exact'];
        dp(cc, rc, A('aim1_posthoc_r4_restricted', rc), 'posthoc_r4_restricted.csv');
      }
      h3(cc, t('annexCells'));
      const sc = ['sample', 'patient', 'class', 'n_parent_cells', 'n_label_cells', 'n_label_cells_with_umi', 'n_label_cells_zero_umi', 'frac_label_cells_zero_umi'];
      cc.appendChild(tableEl({cols: sc, rows: A('aim1_posthoc_spp1_positive_cells', sc)}, {}));
      srcLine(cc, ['aim1_posthoc_r4_restricted', 'aim1_posthoc_spp1_positive_cells']);
      annex.appendChild(cc);
    }
  }
  fillKeys(); draw();
};

/* ============================ 5. EXPRESSION ============================ */
let EX = {key: 'SMC|tumour_vs_normal', set: '', gene: ''};
VIEWS.expr = function(app){
  const T1 = objs('aim1_expression_targets').map(r => Object.assign({}, r, {contrast: r.contrast || 'tumour_vs_normal'}));
  const T2 = objs('aim2_expression_targets');
  const TT = T1.concat(T2);
  const G = objs('aim1_expression_per_gene').concat(objs('aim2_expression_per_gene'));
  const c = card(t('exprH'), t('exprS'));
  warn(c, 'devA3'); warn(c, 'spp1Dir'); note(c, t('exprNoP'));
  const body = div();
  const ksel = sel(uniq(TT.map(r => r.cohort + '|' + r.contrast)).map(k => ({v: k, l: k.split('|')[0] + ' \u00B7 ' + pretty(k.split('|')[1])})), EX.key, v => { EX.key = v; EX.set = ''; draw(); });
  const q = document.createElement('input'); q.type = 'search'; q.placeholder = t('search'); q.value = EX.gene; q.oninput = () => { EX.gene = q.value; drawGenes(); };
  ctlBar(c, [[t('cohort') + ' / ' + t('contrast'), ksel]]);
  c.appendChild(body); app.appendChild(c);
  const geneCard = card(t('geneH'), null); app.appendChild(geneCard);
  const gbar = div('ctl'), gbody = div();
  let sset = document.createElement('select'); sset.onchange = () => { EX.set = sset.value; drawGenes(); };
  gbar.appendChild(labeled(t('setSelect'), sset)); gbar.appendChild(labeled(t('search'), q));
  geneCard.appendChild(gbar); geneCard.appendChild(gbody);
  const lblOf = r => r.target_id + (r.version ? ' \u00B7 ' + r.version : '') + ' (' + r.gene_set + ')';
  function draw(){
    body.innerHTML = '';
    const [co, ct] = EX.key.split('|');
    const rs = TT.filter(r => r.cohort === co && r.contrast === ct);
    h3(body, t('setH'));
    if (co === 'KUL3') note(body, t('legendCohort'));
    body.appendChild(ciPlot(rs.map(r => {
      const dirOnly = r.target_id === 'R5b', ok = !NA_(r.effect) && !dirOnly;
      return {label: lblOf(r), est: ok ? r.effect : null, lo: ok ? r.ci_low : null, hi: ok ? r.ci_high : null, hollow: co === 'KUL3', shape: 'circle',
        right: dirOnly ? t('dirOnlyUp') : NA_(r.effect) ? t('notScorable') : t('pairsUp') + ' ' + fmt(r.score_pairs_up) + '/' + fmt(r.n_pairs_scored),
        tip: lblOf(r) + '\n' + (ok ? fmt(r.effect) + ' [' + fmt(r.ci_low) + ', ' + fmt(r.ci_high) + ']' : dirOnly ? t('dirOnly') : t('notScorable')) + '\n' + (co === 'SMC' ? 'aim1' : 'aim2') + '_expression_targets.tsv'};
    }), {right: true, padL: 330, w: 900, xlabel: t('zUnitsHL')}));
    if (rs.some(r => r.target_id === 'R5b')) note(body, t('r5bNote'));
    const tc = ['target_id', 'version', 'population', 'gene_set', 'n_complete_pairs', 'n_declared_pairs', 'effect', 'ci_low', 'ci_high', 'ci_level_exact', 'score_pairs_up', 'score_pairs_down', 'n_pairs_scored', 'normal_groups_scored', 'normal_groups_zero_umi'];
    dp(body, tc, rs.map(r => tc.map(k => (r.target_id === 'R5b' && ['effect', 'ci_low', 'ci_high'].includes(k)) ? (k === 'effect' ? t('dirOnly') : null) : r[k])), 'expression_set_scores.csv');
    srcLine(body, [co === 'SMC' ? 'aim1_expression_targets' : 'aim2_expression_targets']);
    const sets = uniq(rs.map(r => r.target_id + '|' + r.version));
    sset.innerHTML = ''; sets.forEach(k => { const o = document.createElement('option'); o.value = k; o.textContent = k.replace('|', ' \u00B7 '); sset.appendChild(o); });
    if (!sets.includes(EX.set)) EX.set = sets[0]; sset.value = EX.set;
    drawGenes();
  }
  function drawGenes(){
    gbody.innerHTML = '';
    const [co, ct] = EX.key.split('|'), [tg, ver] = EX.set.split('|');
    const gs = G.filter(r => r.cohort === co && r.contrast === ct && r.target_id === tg && String(r.version) === ver && (!EX.gene || String(r.gene).toLowerCase().includes(EX.gene.toLowerCase())));
    if (!gs.length){ note(gbody, t('none')); return; }
    const genes = uniq(gs.map(r => r.gene));
    const items = [];
    genes.forEach(g => ['main', 'stress_adjusted'].forEach(m => {
      const r = gs.find(x => x.gene === g && x.model === m); if (!r) return;
      const dir = g === 'SPP1' && tg === 'R5b';
      items.push({label: g + ' (' + (m === 'main' ? t('mainModel') : t('stressModel')) + ')', est: dir ? null : r.log2FC, lo: dir ? null : r.ci_low_log2fc, hi: dir ? null : r.ci_high_log2fc,
        hollow: m !== 'main', shape: m === 'main' ? 'circle' : 'square', right: dir ? t('dirOnlyUp') : '',
        tip: g + ' ' + m + '\n' + t('lfc') + ' ' + fmt(r.log2FC) + ' [' + fmt(r.ci_low_log2fc) + ', ' + fmt(r.ci_high_log2fc) + ']\n' + (co === 'SMC' ? 'aim1' : 'aim2') + '_expression_per_gene.tsv log2FC'});
    }));
    gbody.appendChild(ciPlot(items, {right: true, padL: 200, w: 760, xlabel: t('lfc')}));
    shapeLegend(gbody, [{c: '#1b2230', s: 'circle', l: t('mainModel')}, {c: '#1b2230', s: 'square', l: t('stressModel')}]);
    if (tg === 'R5b') note(gbody, t('r5bNote'));
    const gc = ['gene', 'model', 'log2FC', 'lfcSE', 'ci_low_log2fc', 'ci_high_log2fc', 'baseMean'];
    dp(gbody, gc, gs.map(r => gc.map(k => (r.gene === 'SPP1' && tg === 'R5b' && ['log2FC', 'lfcSE', 'ci_low_log2fc', 'ci_high_log2fc'].includes(k)) ? (k === 'log2FC' ? t('dirOnly') : null) : r[k])), 'expression_per_gene_' + tg + '.csv');
    srcLine(gbody, [co === 'SMC' ? 'aim1_expression_per_gene' : 'aim2_expression_per_gene']);
  }
  draw();
};

/* ============================ 6. CORRELATIONS ============================ */
let CR = {co: 'SMC', target: 'R10'};
VIEWS.corr = function(app){
  const c = card(t('corrH'), t('corrS'));
  warn(c, 'devA3');
  const body = div();
  ctlBar(c, [[t('cohort'), sel(['SMC', 'KUL3'], CR.co, v => { CR.co = v; draw(); })], [t('target'), sel(['R10', 'R11'], CR.target, v => { CR.target = v; draw(); })]]);
  c.appendChild(body); app.appendChild(c);
  function draw(){
    body.innerHTML = '';
    const tb = CR.co === 'SMC' ? 'aim1_correlation_targets' : 'aim2_correlation_targets', pt = CR.co === 'SMC' ? 'aim1_correlation_per_tumour' : 'aim2_correlation_per_tumour';
    const r = objs(tb).find(x => x.target_id === CR.target); if (!r){ note(body, t('none')); return; }
    const tl = div('tiles');
    tile(tl, fmt(r.rho), t('rho')); tile(tl, r.n_used + ' / ' + r.n_tumours_total, t('nTum')); tile(tl, r.min_n_used, t('minN'));
    if (CR.co === 'SMC'){ tile(tl, fmt(r.boot_ci_low) + ' to ' + fmt(r.boot_ci_high), t('bootCI')); tile(tl, fmt(r.p_perm), t('permP')); }
    tile(tl, yn(r.gate_passed), t('gate'));
    body.appendChild(tl);
    note(body, r.notes);
    if (CR.co === 'KUL3') note(body, t('kul3Desc'));
    const px = r.variable_x, py = r.variable_y;
    const pts = objs(pt).map(o => ({x: o['frac_' + px], y: o['frac_' + py], cls: 'Tumor', hollow: o['passes_min_parent_' + px] === false || o['passes_min_parent_' + py] === false,
      tip: o.sample + '\n' + pretty(px) + ': ' + o['k_' + px] + '/' + o['N_' + px] + '\n' + pretty(py) + ': ' + o['k_' + py] + '/' + o['N_' + py]})).filter(p => !NA_(p.x) && !NA_(p.y));
    body.appendChild(xyChart(pts, {xlabel: pretty(px) + ' (' + t('fracOfParent').split(' (')[0] + ')', ylabel: pretty(py)}));
    shapeLegend(body, [{c: 'var(--case)', s: 'square', l: t('case')}]); note(body, t('belowMin'));
    const cols = ['sample', 'patient', 'k_' + px, 'N_' + px, 'frac_' + px, 'k_' + py, 'N_' + py, 'frac_' + py];
    dp(body, cols, A(pt, cols), 'correlation_' + CR.target + '_' + CR.co + '.csv');
    srcLine(body, [tb, pt]);
  }
  draw();
};

/* ============================ 7. AIM 3 ============================ */
let A3 = {pop: 'myofibroblast_of_stromal', res: 0.4};
VIEWS.aim3 = function(app){
  const lg = objs('aim3_exploratory_hypothesis_ledger');
  const c = card(t('a3H'), null);
  warn(c, 'expl3'); warn(c, 'devA3');
  h3(c, t('ledgerH'));
  const QUAL = {'3a': t('q3a'), '3b': t('q3b'), '3c': t('q3c'), '3d': t('q3d')};
  const view = lg.map(r => Object.assign({}, r, {vshow: r.verdict === 'not run' ? t('notRun') : r.verdict, qual: QUAL[r.analysis] || '', mech: r.mechanism_established}));
  const cols = ['analysis', 'vshow', 'qual', 'n_patients', 'mech'];
  const det = div();
  const lt = pickTable(cols, view, {labels: {analysis: t('analysis'), vshow: t('verdict'), qual: t('qual'), n_patients: 'n', mech: t('mech')}, filterMin: 99, limit: 50}, r => {
    det.innerHTML = '';
    const cc = card(r.analysis + ' \u00B7 ' + (r.verdict === 'not run' ? t('notRun') : r.verdict), null); cc.style.background = '#fcfdfd';
    const rows = [[t('hyp'), r.hypothesis], [t('shown'), r.criterion_and_what_was_shown], [t('colEff'), r.effect_with_interval], [t('kul3cons'), r.consistency_in_kul3], [t('falsify'), r.what_would_falsify_it],
      [t('alts'), r.main_alternative_explanations], [t('validate'), r.required_validation_experiment], [t('caveats'), r.control_caveats], [t('mech'), r.mechanism_established]];
    cc.appendChild(textTable(['', ''], rows.filter(x => x[1]).map(x => [x[0], String(x[1])])));
    det.appendChild(cc);
  });
  lt.classList.add('wrapcells'); c.appendChild(lt);
  note(c, t('clickRow') + ' ' + t('tblEn'));
  c.appendChild(det);
  srcLine(c, ['aim3_exploratory_hypothesis_ledger']);
  app.appendChild(c);

  /* 3a */
  const ca = card(t('a3aH'), t('a3aNote')); ca.appendChild(div()); 
  const as = objs('aim3_exploratory_3a_associations');
  const items = [];
  as.forEach(r => {
    items.push({label: pretty(r.pair.replace('__', ' / ')) + ' \u00B7 ' + t('rhoUnadj'), est: r.rho_unadjusted, lo: r.rho_ci_low, hi: r.rho_ci_high, shape: 'circle', hollow: true, color: '#4a5263',
      tip: r.pair + '\n' + t('rhoUnadj') + ' ' + fmt(r.rho_unadjusted) + ' [' + fmt(r.rho_ci_low) + ', ' + fmt(r.rho_ci_high) + ']'});
    items.push({label: pretty(r.pair.replace('__', ' / ')) + ' \u00B7 ' + t('rhoPart'), est: r.partial_rho_adjusted, lo: r.partial_ci_low, hi: r.partial_ci_high, shape: 'square', color: '#1b2230',
      tip: r.pair + '\n' + t('rhoPart') + ' ' + fmt(r.partial_rho_adjusted) + ' [' + fmt(r.partial_ci_low) + ', ' + fmt(r.partial_ci_high) + ']'});
  });
  ca.appendChild(ciPlot(items, {padL: 380, w: 900, xlabel: t('rho')}));
  const ac = ['pair', 'n_used', 'rho_unadjusted', 'rho_ci_low', 'rho_ci_high', 'rho_unadjusted_loo_min', 'rho_unadjusted_loo_max', 'partial_rho_adjusted', 'partial_ci_low', 'partial_ci_high', 'partial_loo_min', 'partial_loo_max', 'partial_loo_sign_stable', 'kul3_core_sign', 'adjusted_for'];
  dp(ca, ac, A('aim3_exploratory_3a_associations', ac), 'aim3_3a_associations.csv');
  const kc = ['pair', 'n_core_samples', 'rho_descriptive', 'sign', 'note'];
  ca.appendChild(tableEl({cols: kc, rows: A('aim3_exploratory_3a_kul3_sign_consistency', kc)}, {}));
  srcLine(ca, ['aim3_exploratory_3a_associations', 'aim3_exploratory_3a_kul3_sign_consistency', 'aim3_exploratory_3a_per_tumour']);
  app.appendChild(ca);

  /* 3b */
  const cb = card(t('a3bH'), null); warn(cb, 'a3bNote');
  const pops = uniq(objs('aim3_exploratory_3b_per_patient').map(r => r.population));
  const b3 = div();
  ctlBar(cb, [[t('popSelect'), sel(pops.map(p => ({v: p, l: pretty(p)})), A3.pop, v => { A3.pop = v; drawB(); })]]);
  cb.appendChild(b3);
  function drawB(){
    b3.innerHTML = '';
    const rs = objs('aim3_exploratory_3b_per_patient').filter(r => r.population === A3.pop);
    const pat = uniq(rs.map(r => r.patient));
    const series = pat.map(p => { const own = rs.filter(r => r.patient === p); return {id: p, hollow: own.some(r => r.eligible === false), pts: own.map(r => ({cat: r.class === 'Tumour' ? 'Tumor' : r.class, y: r.fraction, hollow: r.eligible === false,
      tip: p + ' ' + r.class + ': ' + fmt(r.k) + '/' + fmt(r.N) + ' = ' + fmt(r.fraction)}))}; });
    b3.appendChild(lineChart(series, ['Normal', 'Border', 'Tumor'], {w: 520, h: 340, ylabel: t('fracOfParent'), lo: 0}));
    shapeLegend(b3, [{c: 'var(--ctl)', s: 'circle', l: t('ctl')}, {c: 'var(--bord)', s: 'diamond', l: t('bord')}, {c: 'var(--case)', s: 'square', l: t('case')}]);
    note(b3, t('legendShapes'));
    const pc = ['patient', 'sample', 'class', 'k', 'N', 'fraction', 'passes_min200', 'passes_min_parent', 'eligible'];
    dp(b3, pc, rs.map(r => pc.map(k => r[k])), 'aim3_3b_per_patient_' + A3.pop + '.csv');
  }
  drawB();
  h3(cb, t('trendH'));
  const tc = ['population', 'classes_in_predicted_order', 'n_triples', 'patients_used', 'patients_dropped_descriptive_only', 'n_monotone_increasing', 'n_monotone_decreasing', 'n_other', 'n_border_above_core', 'ledger_outcome'];
  cb.appendChild(tableEl({cols: tc, rows: A('aim3_exploratory_3b_trend', tc)}, {}));
  h3(cb, t('borderH'));
  const bc = ['sample', 'patient', 'class', 'n_cells', 'frac_epithelial', 'frac_cells_with_CMS_subtype', 'colonocyte_terminal_score'];
  cb.appendChild(tableEl({cols: bc, rows: A('aim3_exploratory_3b_border_tumour_content', bc)}, {filterMin: 30}));
  srcLine(cb, ['aim3_exploratory_3b_per_patient', 'aim3_exploratory_3b_trend', 'aim3_exploratory_3b_border_tumour_content']);
  app.appendChild(cb);

  /* 3c */
  const cc3 = card(t('a3cH'), t('a3cNote'));
  const pc3 = ['cohort', 'contrast', 'ligand', 'receptor', 'sender', 'receiver', 'n_pairs_contributing', 'n_pairs_declared', 'n_pairs_score_up_in_tumour', 'scorability', 'effect_hl', 'ci_low', 'ci_high'];
  const w3 = tableEl({cols: pc3, rows: A('aim3_exploratory_3c_pairs', pc3)}, {limit: 200}); w3.classList.add('wrapcells'); cc3.appendChild(w3);
  srcLine(cc3, ['aim3_exploratory_3c_pairs']);
  app.appendChild(cc3);

  /* 3d */
  const cd = card(t('a3dH'), null); warn(cd, 'a3dNote');
  const rr = objs('aim3_exploratory_3d_r1_recomputed'), resl = uniq(rr.map(r => r.resolution));
  const b4 = div();
  ctlBar(cd, [[t('resSelect'), sel(resl.map(String), String(A3.res), v => { A3.res = +v; drawD(); })]]);
  cd.appendChild(b4);
  function drawD(){
    b4.innerHTML = '';
    const rs = rr.filter(x => x.resolution === A3.res);
    const pat = uniq(rs.map(x => x.patient)).filter(p => rs.some(x => x.patient === p && x.class === 'Normal') && rs.some(x => x.patient === p && x.class !== 'Normal'));
    const MINP = 20;
    const series = pat.map(p => { const own = rs.filter(x => x.patient === p), small = own.some(x => x.N_stromal_cells < MINP);
      return {id: p, hollow: small, pts: own.map(x => ({cat: x.class === 'Normal' ? 'Normal' : 'Tumor', y: x.fraction_rederived, tip: p + ' ' + x.class + ': ' + fmt(x.k_rederived_myofibroblasts) + '/' + fmt(x.N_stromal_cells) + ' = ' + fmt(x.fraction_rederived)}))}; });
    const nsmall = series.filter(s => s.hollow).length;
    note(b4, pat.length + ' ' + t('pairedPatients') + '; ' + nsmall + ' ' + t('belowMinCount') + '. ' + t('belowMinStromal'));
    b4.appendChild(lineChart(series, ['Normal', 'Tumor'], {w: 460, h: 320, ylabel: t('fracOfStromal'), lo: 0}));
    shapeLegend(b4, [{c: 'var(--ctl)', s: 'circle', l: t('ctl')}, {c: 'var(--case)', s: 'square', l: t('case')}]);
    const dc = ['sample', 'patient', 'class', 'k_rederived_myofibroblasts', 'N_stromal_cells', 'fraction_rederived', 'k_author_label', 'matched_clusters'];
    dp(b4, dc, rs.map(x => dc.map(k => x[k])), 'aim3_3d_r1_resolution_' + A3.res + '.csv');
  }
  drawD();
  h3(cd, t('purityH'));
  const lc = ['resolution', 'cluster', 'n_cells', 'matched_author_label', 'purity_of_match', 'author_label_composition'];
  cd.appendChild(tableEl({cols: lc, rows: A('aim3_exploratory_3d_label_match', lc)}, {filterMin: 20, limit: 100}));
  srcLine(cd, ['aim3_exploratory_3d_r1_recomputed', 'aim3_exploratory_3d_label_match']);
  app.appendChild(cd);
};

/* ============================ 8. METHODS ============================ */
VIEWS.meth = function(app){
  const c = card(t('methH'), null);
  note(c, t('methBody1'));
  h3(c, t('methLim'));
  const ul = document.createElement('ul'); ul.className = 'tight';
  ['lim1', 'lim2', 'lim3', 'lim4', 'lim5', 'lim6'].forEach(k => { const li = document.createElement('li'); li.textContent = t(k); ul.appendChild(li); });
  c.appendChild(ul);
  h3(c, t('repro'));
  note(c, t('repro1')); note(c, t('repro2'));
  h3(c, t('srcByView'));
  const S = RAW.sources || {};
  c.appendChild(textTable([t('tabCol'), t('sources')], Object.keys(S).map(k => [t('tabs.' + k), S[k].map(n => n + '.tsv').join(', ')])));
  app.appendChild(c);
};
D('tipVal', 'Value', '數值');
