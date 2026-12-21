#!/usr/bin/env python3
"""Build the English and Traditional Chinese walkthrough decks for crc-lee2020.

One bilingual content structure (SLIDES below) -> two .pptx files with identical slides.
Numbers that appear on slides are read from results/tables/ and data/processed/ at build time (dictionary V).
Figures are the existing PNGs in figures/output/ (cropped, never redrawn).

Run from anywhere:  python3 slides/build_deck.py
Requires: python-pptx 1.0.2, pandas, Pillow.
"""
import math
import re
import sys
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "slides"
CROPS = OUT / "crops"
FIG = ROOT / "figures" / "output"
TAB = ROOT / "results" / "tables"
SEP = "====================================="

# ---------------------------------------------------------------- palette / fonts
INK = RGBColor(0x1F, 0x29, 0x33)
MUTED = RGBColor(0x4A, 0x55, 0x62)
BLUE = RGBColor(0x00, 0x72, 0xB2)      # normal
VERM = RGBColor(0xD5, 0x5E, 0x00)      # tumour core
ORANGE = RGBColor(0xE6, 0x9F, 0x00)    # border
PALE = RGBColor(0xF1, 0xF4, 0xF7)
PALE_V = RGBColor(0xFB, 0xEC, 0xE0)
PALE_B = RGBColor(0xE3, 0xF0, 0xF8)
DARK = RGBColor(0x1B, 0x26, 0x3B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RULE = RGBColor(0xC9, 0xD1, 0xD9)

FONT_LATIN = "Arial"
FONT_EA = "Noto Sans CJK TC"
SW, SH = 13.333, 7.5


# ---------------------------------------------------------------- numbers from results/tables
def T(name, root=TAB):
    return pd.read_csv(root / name, sep="\t")


def trunc(x, sig=3):
    """Truncate (not round) to sig significant digits, strip trailing zeros: 0.00390625 -> 0.0039."""
    if x == 0:
        return "0"
    e = math.floor(math.log10(abs(x)))
    f = 10 ** (e - sig + 1)
    v = math.floor(abs(x) / f + 1e-9) * f
    s = f"{v:.{max(0, -(e - sig + 1))}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def f2(x):
    return f"{x:+.2f}".replace("+", "")  # no leading plus for positive


def sg(x):
    return f"{x:+.2f}".replace("-", "\u2212")


def build_values():
    V = {}
    c6 = T("c6_summary_SMC.tsv").iloc[0]
    V["c6_decl"] = int(c6.n_pairs_declared)
    V["c6_used"] = int(c6.n_used)
    V["c6_down"] = int(c6.n_pairs_down)
    V["c6_p"] = trunc(c6.sign_test_p_one_sided, 2)
    m = re.search(r"p <= ([0-9.]+)", c6.rule_amendment3)
    V["a3_p"] = m.group(1)
    V["c6_need"] = int(re.search(r"n_used >= (\d+)", c6.rule).group(1))
    V["c6_pass"] = bool(c6.c6_pass)
    V["c6_pass_a3"] = bool(c6.c6_pass_amendment3)
    assert V["c6_pass"] is False and V["c6_pass_a3"] is True

    ss = T("sample_sheet.tsv", ROOT / "data" / "processed")
    for coh in ("SMC", "KUL3"):
        g = ss[ss.cohort == coh]
        V[f"{coh}_pat"] = g.patient.nunique()
        V[f"{coh}_samp"] = len(g)
        V[f"{coh}_cells"] = f"{int(g.n_cells.sum()):,}"
    sc = T("deviation_A3_scorecard.tsv")
    smc = sc[sc.cohort == "SMC"].set_index("target_id")
    core = sc[(sc.cohort == "KUL3") & (sc.contrast == "tumour_vs_normal (primary)")].set_index("target_id")
    bord = sc[(sc.cohort == "KUL3") & (sc.contrast == "border_vs_normal (secondary)")].set_index("target_id")

    def est(r, d=2):
        return f"{sg(r.effect)} [{sg(r.ci_low)}, {sg(r.ci_high)}]"

    for t in ("R1", "R4", "R7", "R3", "R9"):
        r = smc.loc[t]
        V[f"{t}_est"] = est(r)
        V[f"{t}_hl"] = f"{r.effect:.2f}"
        V[f"{t}_n"] = None if pd.isna(r.n_pairs_used) else int(r.n_pairs_used)
        V[f"{t}_q"] = trunc(r.q_BH, 3) if r.q_BH > 1e-6 else None
        V[f"{t}_pex"] = trunc(r.p_exact, 3)
    V["R3_pairs"] = int(smc.loc["R3", "n_complete_pairs"])
    V["R9_pairs"] = int(smc.loc["R9", "n_complete_pairs"])
    V["R5b_pairs"] = int(smc.loc["R5b", "n_complete_pairs"])
    for t in ("R10", "R11"):
        r = smc.loc[t]
        V[f"{t}_rho"] = f"{r.effect:.3f}"
        V[f"{t}_ci"] = f"{sg(r.ci_low)} to {sg(r.ci_high)}"
        V[f"{t}_ci_zh"] = f"{sg(r.ci_low)} 至 {sg(r.ci_high)}"
        V[f"{t}_q"] = trunc(r.q_BH, 3)
        V[f"{t}_n"] = int(r.n_pairs_used)
    V["R1_loo"] = f"{smc.loc['R1','loo_min']:.2f}\u2013{smc.loc['R1','loo_max']:.2f}"
    V["K_R1_core"] = est(core.loc["R1"])
    V["K_R1_border"] = est(bord.loc["R1"])
    V["K_R3_core"] = f"{core.loc['R3','effect']:.2f}"
    V["K_R3_border"] = f"{bord.loc['R3','effect']:.2f}"
    V["K_pairs_core"] = int(core.loc["R1", "n_pairs_total"])
    V["K_pairs_border"] = int(bord.loc["R1", "n_pairs_total"])
    V["K_R4_core"] = est(core.loc["R4"])
    V["K_R4_core_n"] = int(core.loc["R4", "n_pairs_used"])
    V["K_R12"] = int(sc[sc.target_id == "R12"].iloc[0].effect)

    r4 = T("aim1_posthoc_r4_restricted.tsv")
    r4 = r4[r4.numerator.str.contains(">= 1 SPP1 UMI")].iloc[0]
    V["R4ph_est"] = f"{sg(r4.effect_hl_logit)} [{sg(r4.ci_low)}, {sg(r4.ci_high)}]"
    V["R4ph_n"] = int(r4.n_used)
    V["R4ph_conc"] = int(r4.n_concordant_pairs)
    V["R4ph_p"] = trunc(r4.p_exact_nominal, 3)

    cp = T("aim1_composition_per_patient.tsv")
    cp = cp[(cp.cohort == "SMC") & (cp.target_id == "R1") & (cp.analysis == "primary") & (cp.included == True)]
    V["R1_k_norm"] = f"{int(cp.k_control.min())}\u2013{int(cp.k_control.max())}"
    V["R1_k_tum"] = f"{int(cp.k_case.min())}\u2013{int(cp.k_case.max())}"
    V["R1_zero_norm"] = int((cp.k_control == 0).sum())
    V["R1_pairs"] = len(cp)

    led = T("aim3_exploratory_hypothesis_ledger.tsv").set_index("analysis")
    for a in ("3a", "3b", "3c", "3d", "H-1", "H-2", "H-3", "H-4", "H-5"):
        V[f"L_{a}"] = led.loc[a, "verdict"]
    assert (led.mechanism_established == "NO").all()
    V["L_n"] = len(led)

    c2 = T("c2_summary_SMC.tsv")
    c7 = T("c7_summary_SMC.tsv").iloc[0]
    V["c7_pat"] = f"{int(c7.iloc[3])} of {int(c7.iloc[2])}"
    V["c7_k"], V["c7_n"] = int(c7.iloc[3]), int(c7.iloc[2])
    c8 = T("c8_summary.tsv").iloc[0]
    V["c8_n"] = int(c8.n_pairs)
    V["c8_bad"] = int(c8.n_discordant_pairs)
    V["c8_old"] = int(c8.superseded_1umi_n_discordant)
    rp = T("reproduction_scorecard.tsv")
    V["repro_rows"] = len(rp)
    return V


V = build_values()
print("values loaded:", {k: V[k] for k in ("c6_used", "c6_down", "c6_p", "a3_p", "R1_est", "R7_est", "R4_est")})

# ---------------------------------------------------------------- figure crops (crop only, never redraw)
F1, F2, F3, F4, F5 = ("fig1_design_and_controls.png", "fig2_composition_smc.png", "fig3_expression_smc.png",
                      "fig4_scorecard_and_validation.png", "fig5_aim3_hypotheses.png")
# crop boxes (left, top, right, bottom) in original pixels; a list of boxes is stacked vertically (blank rows
# between sections removed; nothing is redrawn). Boundaries were chosen from the blank bands between sections.
CROP_SPECS = {
    "f1_flow": (F1, [(0, 0, 2125, 925)]),
    "f1_c6": (F1, [(0, 1019, 1010, 1733)]),
    "f1_c2": (F1, [(1040, 1019, 2125, 1733)]),
    "f1_d": (F1, [(0, 1783, 1050, 2535)]),
    "f1_e": (F1, [(1130, 1783, 2125, 2340)]),
    "f2_main": (F2, [(0, 40, 2125, 908), (0, 1055, 2125, 1433)]),
    "f3_all": (F3, [(0, 36, 2125, 1168)]),
    "f4_comp": (F4, [(0, 0, 2125, 230), (0, 274, 2125, 978)]),
    "f4_expr": (F4, [(0, 0, 2125, 230), (0, 1016, 2125, 1685), (0, 1695, 2125, 2090)]),
    "f5_ab": (F5, [(0, 12, 2125, 938)]),
    "f5_cd": (F5, [(0, 944, 2125, 1745)]),
    "f5_e": (F5, [(0, 1772, 2125, 2704)]),
}


def make_crops():
    CROPS.mkdir(exist_ok=True)
    for k, (fn, boxes) in CROP_SPECS.items():
        im = Image.open(FIG / fn).convert("RGB")
        parts = [im.crop(b) for b in boxes]
        gap = 14
        canvas = Image.new("RGB", (parts[0].width, sum(q.height for q in parts) + gap * (len(parts) - 1)), "white")
        y = 0
        for q in parts:
            canvas.paste(q, (0, y))
            y += q.height + gap
        canvas.save(CROPS / f"{k}.png")
    # R4 + post-hoc annex: panel B (dot plot) beside panel D, pasted side by side (pure crop + paste)
    im = Image.open(FIG / F2).convert("RGB")
    b = im.crop((790, 40, 1420, 908))
    d = im.crop((770, 1536, 1430, 2150))
    canvas = Image.new("RGB", (b.width + d.width + 30, max(b.height, d.height)), "white")
    canvas.paste(b, (0, 0))
    canvas.paste(d, (b.width + 30, 0))
    canvas.save(CROPS / "f2_r4.png")


# ---------------------------------------------------------------- pptx helpers
def style_run(run, size, bold=False, color=INK, italic=False, lang="en"):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    f.name = FONT_LATIN
    rPr = run._r.get_or_add_rPr()
    rPr.set("lang", "zh-TW" if lang == "zh" else "en-US")
    latin = rPr.find(qn("a:latin"))
    for tag in ("a:ea", "a:cs"):
        el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", FONT_EA if tag == "a:ea" else FONT_LATIN)
        # keep schema order: latin, ea, cs
    # reorder: move ea/cs directly after latin
    ea = rPr.find(qn("a:ea"))
    cs = rPr.find(qn("a:cs"))
    latin.addnext(ea)
    ea.addnext(cs)


def add_runs(par, text, size, color=INK, bold=False, lang="en", italic=False):
    parts = re.split(r"(\*\*.+?\*\*)", text)
    for p in parts:
        if not p:
            continue
        b = bold
        if p.startswith("**") and p.endswith("**"):
            p = p[2:-2]
            b = True
        r = par.add_run()
        r.text = p
        style_run(r, size, b, color, italic, lang)


def set_bullet(par, char="\u2022", level_indent=0.28):
    pPr = par._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(level_indent))))
    pPr.set("indent", str(-int(Inches(level_indent))))
    bf = etree.SubElement(pPr, qn("a:buFont"))
    bf.set("typeface", "Arial")
    bc = etree.SubElement(pPr, qn("a:buChar"))
    bc.set("char", char)


def textbox(slide, x, y, w, h, items, size=18, color=INK, lang="en", bullet=False, bold=False,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space_after=8, name=None, line=1.0, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor
    if isinstance(items, str):
        items = [items]
    for i, it in enumerate(items):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = align
        par.space_after = Pt(space_after)
        par.line_spacing = line
        add_runs(par, it, size, color, bold, lang, italic)
        if bullet:
            set_bullet(par)
    return tb


def box(slide, x, y, w, h, fill=PALE, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None, lw=1.25):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.06
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(lw)
    s.shadow.inherit = False
    return s


def callout(slide, x, y, w, h, text, lang, size=18, fill=PALE_V, line=VERM, color=INK, bold=False):
    box(slide, x, y, w, h, fill, line)
    textbox(slide, x + 0.15, y + 0.08, w - 0.3, h - 0.16, text, size, color, lang, bold=bold,
            anchor=MSO_ANCHOR.MIDDLE, space_after=4)


def add_picture_fit(slide, path, x, y, w, h, align="left", alt=""):
    im = Image.open(path)
    ar = im.width / im.height
    if w / h > ar:
        ph, pw = h, h * ar
    else:
        pw, ph = w, w / ar
    px = x if align == "left" else x + (w - pw) / 2
    if align == "right":
        px = x + w - pw
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(y), Inches(pw), Inches(ph))
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


def est_row_heights(rows, col_w, w, lang, size=14):
    tot = sum(col_w)
    cpi = (72.0 / size) / (0.52 if lang == "en" else 1.0)   # characters per inch
    hs = []
    for r in rows:
        lines = 1
        for j, txt in enumerate(r):
            cw = w * col_w[j] / tot - 0.16
            n = len(txt.replace("**", ""))
            lines = max(lines, math.ceil(n / max(1.0, cw * cpi)))
        hs.append(lines * size * 1.25 / 72 + 0.16)
    return hs


def add_table(slide, x, y, w, rows, col_w, lang, size=14, row_h=0.5, header_fill=DARK):
    nr, nc = len(rows), len(rows[0])
    assert nr <= 6, "tables on slides are <= 6 rows"
    hs = est_row_heights(rows, col_w, w, lang, size)
    gt = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(sum(hs)))
    gt.name = "Table"
    tbl = gt.table
    tot = sum(col_w)
    for j, cw in enumerate(col_w):
        tbl.columns[j].width = Inches(w * cw / tot)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(hs[i])
        for j, txt in enumerate(row):
            c = tbl.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = header_fill if i == 0 else (WHITE if i % 2 else PALE)
            tf = c.text_frame
            tf.word_wrap = True
            par = tf.paragraphs[0]
            add_runs(par, txt, size, WHITE if i == 0 else INK, bold=(i == 0), lang=lang)
    gt.est_height = sum(hs)
    return gt


FOOT = {
    "ctrl": ("Pre-registered result: stopped at control C6 (no verdict). Shown: gating controls",
             "預先註冊結果：在對照 C6 處停止（未發出判定）。本頁所示：關卡對照"),
    "a3": ("Pre-registered result: stopped at control C6 (no verdict). Shown: post-data deviation analysis (A3)",
           "預先註冊結果：在對照 C6 處停止（未發出判定）。本頁所示：事後偏離分析（A3）"),
    "aim3": ("Pre-registered result: stopped at control C6 (no verdict). Shown: exploratory, hypothesis only",
             "預先註冊結果：在對照 C6 處停止（未發出判定）。本頁所示：探索性分析，僅為假說"),
    "id": ("bioinfo-research-team \u00b7 crc-lee2020 worked example", "bioinfo-research-team \u00b7 crc-lee2020 示範專案"),
}


# ---------------------------------------------------------------- content
# Each slide: dict(kind, title=(en, zh), ...). Strings are (en, zh) tuples. Numbers come from V.
def S(**kw):
    return kw


def build_slides():
    v = V
    sl = []

    # 1 ------------------------------------------------------------------ title
    sl.append(S(
        kind="title",
        title=("A worked example, run end to end by an agent team", "由多代理人團隊從頭到尾完成的示範專案"),
        sub=("Patient-level re-analysis of a public colorectal-cancer single-cell study (Lee et al. 2020, PMID 32451460)",
             "對一份公開的大腸癌單細胞研究（Lee et al. 2020，PMID 32451460）做以病人為單位的重新分析"),
        callout=("Pre-registered result: STOPPED at positive control C6. No verdict issued.",
                 "預先註冊結果：在陽性對照（positive control）C6 處停止，未發出任何判定（verdict）"),
        small=("bioinfo-research-team \u00b7 cohorts SMC (GSE132465) and KUL3 (GSE144735)",
               "bioinfo-research-team \u00b7 資料集 SMC（GSE132465）與 KUL3（GSE144735）"),
        footer="id",
        say=("This deck walks through a finished worked example: an open-source team of AI agents, each with a defined role, carried out a bioinformatics study from plan to report. They re-analysed a published colorectal-cancer single-cell dataset. The biology is not the point, because most of it is already published. The point is what a pre-registered, audited pipeline does when its own rules fire against it. So the pre-registered result comes first: the study stopped at positive control C6 and issued no verdict. Everything after that is labelled either a post-data deviation analysis or exploratory. Along the way you will see what went wrong and what the process caught.",
             "這份簡報帶你走過一個已經完成的示範專案：一支開源的 AI 代理人團隊，每個成員各有明確角色，從計畫一路做到報告。他們重新分析了一份已發表的大腸癌單細胞資料。重點不在生物學，因為大部分結果早已發表；重點是一條預先註冊、經過稽核的分析流程，當它自己的規則對自己觸發時，會發生什麼事。所以預先註冊的結果放在最前面：研究在陽性對照 C6 處停止，沒有發出任何判定。之後的內容，一律標示為事後偏離分析或探索性分析。過程中你會看到哪裡出了錯，以及流程抓到了什麼。"),
        q=("Abbreviations: SMC = the discovery cohort (GSE132465, Korea); KUL3 = the second cohort (GSE144735, Belgium); GEO = Gene Expression Omnibus; PMID = PubMed identifier; C6 = positive control 6 (loss of terminal colonocyte markers in tumour epithelium).\nSource: REPORT.md section 1; results/tables/c6_summary_SMC.tsv.\nQ: Is this a new biological finding? A: No. It is a demonstration of process; the underlying study is Lee et al. 2020.\nQ: Were humans involved? A: Yes. The PI approved the plan (gate G1) and made the one decision after the stop.",
           "縮寫：SMC＝探索世代（GSE132465，韓國）；KUL3＝第二個世代（GSE144735，比利時）；GEO＝Gene Expression Omnibus；PMID＝PubMed 編號；C6＝陽性對照 6（腫瘤上皮的終末結腸細胞標記下降）。\n來源：REPORT.md 第 1 節；results/tables/c6_summary_SMC.tsv。\n問：這是新的生物學發現嗎？答：不是，這是流程的示範；底層研究是 Lee et al. 2020。\n問：有人參與嗎？答：有。PI 核准計畫（關卡 G1），並在停止之後做了唯一的一項決定。"),
    ))

    # 2 ------------------------------------------------------------------ the answer
    sl.append(S(
        kind="answer",
        title=("The pre-registered answer: the study stopped at control C6 and issued no verdict",
               "預先註冊的答案：研究在對照 C6 處停止，沒有發出判定"),
        tiles=[
            (f"{v['c6_down']} of {v['c6_used']}", f"{v['c6_down']} / {v['c6_used']}",
             ("usable pairs lower in tumour, as expected (one-sided sign test p = " + v['c6_p'] + ")",
              "可評估配對在腫瘤中較低，與預期一致（單尾符號檢定 p = " + v['c6_p'] + "）")),
            (f"{v['c6_need']} needed", f"需要 {v['c6_need']} 對",
             (f"the frozen rule required at least {v['c6_need']} usable pairs; only {v['c6_used']} of {v['c6_decl']} declared pairs were usable",
              f"凍結的規則要求至少 {v['c6_need']} 對可評估配對；{v['c6_decl']} 對宣告配對中只有 {v['c6_used']} 對可用")),
            ("0 verdicts", "0 個判定",
             ("for R1\u2013R12. The plan's STOP fired for all of Aims 1\u20133",
              "R1\u2013R12 皆無判定。計畫中的 STOP 對 Aims 1\u20133 全面生效")),
        ],
        callout=("Everything else in this deck is a post-data deviation analysis (A3) chosen by the PI after the stop, or exploratory.",
                 "本簡報其餘內容，若非 PI 在停止後選擇的事後偏離分析（deviation analysis，A3），就是探索性分析。"),
        footer="id",
        say=(f"Here is the whole answer on one slide. Positive control C6 asks whether markers of mature colon cells are lower in tumour epithelium than in matched normal epithelium. They were lower in all {v['c6_used']} usable pairs. But the frozen rule demanded at least {v['c6_need']} usable pairs, and only {v['c6_used']} existed, because two of the ten declared pairs had too few epithelial cells. So the control failed on usability, not on direction, and the plan said: stop. No target received a verdict. Everything else you will see is a separately labelled post-data deviation analysis, or exploratory, and never replaces this result.",
             f"整個答案放在這一頁。陽性對照 C6 在問：腫瘤上皮中，成熟結腸細胞的標記是否低於配對的正常上皮？{v['c6_used']} 對可評估配對全部都較低。但凍結的規則要求至少 {v['c6_need']} 對可評估配對，實際只有 {v['c6_used']} 對，因為十對宣告配對中有兩對上皮細胞太少。所以這個對照是敗在可用性，不是方向，而計畫的規定是：停止。沒有任何標的取得判定。之後看到的一切，都是另外標示的事後偏離分析或探索性分析，絕不取代這個結果。"),
        q=(f"C6 = positive control on terminal-colonocyte markers (7 genes). Usable pair = both epithelial pseudobulks have >= 20 cells. p = exact one-sided sign test, {v['c6_down']} of {v['c6_used']}.\nSource: results/tables/c6_summary_SMC.tsv (n_used, n_pairs_down, sign_test_p_one_sided, c6_pass = False); results/tables/reproduction_scorecard.tsv holds only 'not issued (C6 STOP)' in all {v['repro_rows']} rows.\nQ: Why not just count the targets that came out right? A: A count of targets 'reproduced (deviation analysis, A3)' may never replace the pre-registered 'not issued'.\nQ: Did the control fail on biology? A: No, on usability.",
           f"C6＝終末結腸細胞標記（7 個基因）的陽性對照。可評估配對＝兩個上皮 pseudobulk 都至少 20 個細胞。p＝精確單尾符號檢定，{v['c6_used']} 中有 {v['c6_down']}。\n來源：results/tables/c6_summary_SMC.tsv（n_used、n_pairs_down、sign_test_p_one_sided、c6_pass = False）；results/tables/reproduction_scorecard.tsv 的全部 {v['repro_rows']} 列都只寫「not issued (C6 STOP)」。\n問：為什麼不直接數有幾個標的結果正確？答：任何「再現（偏離分析 deviation analysis，A3）」的計數，都不能取代預先註冊的「未發出判定」。\n問：對照是因為生物學失敗嗎？答：不是，是可用性。"),
    ))

    # 3 ------------------------------------------------------------------ question & data
    sl.append(S(
        kind="table_text",
        title=("Two public cohorts, the patient as the unit, and the authors' own cell labels",
               "兩個公開資料集、以病人為單位、使用作者自己的細胞標籤"),
        table=(
            [["Cohort", "Source", "Patients", "Samples", "Cells", "Tumour\u2013normal pairs"],
             ["SMC (discovery)", "GSE132465, Korea", str(v['SMC_pat']), str(v['SMC_samp']), v['SMC_cells'], f"{v['c6_decl']} declared"],
             ["KUL3 (second)", "GSE144735, Belgium", str(v['KUL3_pat']), str(v['KUL3_samp']), v['KUL3_cells'], f"{v['K_pairs_core']} core, {v['K_pairs_border']} border (eligible)"]],
            [["世代", "來源", "病人數", "樣本數", "細胞數", "腫瘤\u2013正常配對"],
             ["SMC（探索）", "GSE132465，韓國", str(v['SMC_pat']), str(v['SMC_samp']), v['SMC_cells'], f"{v['c6_decl']} 對（宣告）"],
             ["KUL3（第二）", "GSE144735，比利時", str(v['KUL3_pat']), str(v['KUL3_samp']), v['KUL3_cells'], f"核心 {v['K_pairs_core']}、邊界 {v['K_pairs_border']}（符合資格）"]],
            [2.0, 2.2, 1.1, 1.1, 1.3, 2.9]),
        bullets=(
            ["**Question:** do the published findings of Lee et al. 2020 hold when each **patient**, not each cell, is one data point?",
             "Twelve abstract-level targets (R1\u2013R12) and eight controls (C1\u2013C8), written down before any expression value was read.",
             "Raw UMI counts plus the authors' Cell_type / Cell_subtype labels; no re-annotation. Fractions are within a parent compartment and are fractions of recovered cells, not tissue densities."],
            ["**問題：**當每一位**病人**（而不是每一個細胞）才算一個資料點時，Lee et al. 2020 的已發表發現是否仍然成立？",
             "十二個摘要層級的標的（R1\u2013R12）與八個對照（C1\u2013C8），在讀取任何表現量之前就已寫定。",
             "使用原始 UMI 計數與作者的 Cell_type / Cell_subtype 標籤，不重新註解。比例是在母細胞區間內計算，是回收到的細胞比例，不是組織中的密度。"]),
        footer="id",
        say=("The question is simple: do the published findings of this colorectal-cancer study survive when each patient, rather than each cell, is the unit of analysis? Treating cells as independent samples inflates certainty, so every number here is one value per patient and class. We used two public cohorts: a Korean discovery cohort with ten tumour-normal pairs and a Belgian second cohort with core, border and normal tissue from each of six patients. We kept the authors' own cell labels. Twelve targets and eight controls were fixed in writing before any expression value was read.",
             "問題很單純：當分析單位是病人而不是細胞時，這篇大腸癌研究的已發表發現還站得住嗎？把細胞當重複樣本會讓信心被灌水，所以這裡每個數字都是每位病人、每個類別一個值。我們用了兩個公開資料集：韓國的探索世代，有十對腫瘤與正常配對；比利時的第二世代，六位病人各有核心、邊界與正常組織。我們沿用作者自己的細胞標籤。十二個標的與八個對照，在讀取任何表現量之前就用文字固定下來。"),
        q=("UMI = unique molecular identifier (a read-count unit for single-cell data). Parent compartment = the broader cell class a fraction is taken from (e.g. myofibroblasts / stromal cells). Pseudobulk = counts summed over cells of one patient, sample and class.\nSource: data/processed/sample_sheet.tsv (patients, samples, cells); results/tables/c6_summary_SMC.tsv (declared pairs); results/tables/deviation_A3_scorecard.tsv (KUL3 eligible pairs).\nQ: Why not re-annotate? A: The PI fixed author labels as primary; this creates annotation circularity, listed under limitations.\nQ: Why are targets abstract-level? A: the full text was never obtained (see the what-went-wrong slides).",
           "UMI＝unique molecular identifier（單細胞資料的計數單位）。母細胞區間＝比例所依據的較大細胞類別（例如肌纖維母細胞 ÷ 基質細胞）。Pseudobulk＝同一病人、樣本、類別的細胞計數加總。\n來源：data/processed/sample_sheet.tsv（病人、樣本、細胞數）；results/tables/c6_summary_SMC.tsv（宣告配對）；results/tables/deviation_A3_scorecard.tsv（KUL3 符合資格的配對）。\n問：為什麼不重新註解？答：PI 決定以作者標籤為主；這會造成註解循環性，列在限制中。\n問：為什麼標的是摘要層級？答：從未取得全文（見「哪裡出錯」那幾頁）。"),
    ))

    # 4 ------------------------------------------------------------------ team & gates
    sl.append(S(
        kind="team",
        title=("Eight roles, five gates, and a plan frozen before the data were read",
               "八個角色、五道關卡，以及在讀資料之前就凍結的計畫"),
        roles=[("orchestrator", "協調者"), ("study designer", "研究設計者"), ("data engineer", "資料工程師"),
               ("lead analyst", "主分析師"), ("biostatistician", "生物統計師"), ("domain expert", "領域專家"),
               ("figure designer", "圖表設計者"), ("PI", "PI（研究主持人）")],
        gates=[("G1", ("plan approved and frozen", "計畫核准並凍結")), ("G2", ("results audited", "結果通過稽核")),
               ("G3", ("internal review", "內部審查")), ("G4", ("reproduced", "重現性檢查")),
               ("G5", ("submission package", "投稿包"))],
        bullets=(
            [f"**Frozen at G1** (tag g1-plan-approved), after three audit rounds and a domain review: the estimand, one primary test, all gene sets, one numeric pass rule per control, the verdict lists, the multiple-testing family, the usable-pair bar.",
             "The second cohort is a **consistency check with no test and no verdict**.",
             "G1 and G2 were passed in this example; G3\u2013G5 concern manuscript review and submission and were not part of it."],
            ["**在 G1 凍結**（標籤 g1-plan-approved），經過三輪稽核與一次領域審查：估計量、唯一的主要檢定、所有基因集、每個對照各一條數值通過規則、判定清單、多重檢定家族、可用配對門檻。",
             "第二個世代只做**一致性檢查，不做檢定、不發判定**。",
             "本示範通過了 G1 與 G2；G3\u2013G5 屬於論文審查與投稿，不在本示範範圍內。"]),
        footer="id",
        say=("The team has eight roles: an orchestrator, a study designer, a data engineer, a lead analyst, a biostatistician, a domain expert, a figure designer, and the PI, who is the human with the final say. Work moves through five gates. At gate G1 the plan was approved and frozen. That plan fixed the estimand, a single primary test, every gene set, one numeric pass rule for each control, the ordered verdict lists and the multiple-testing family. The second cohort was declared a consistency check with no test. Gate G2 was the audited-results gate, and this example passed G1 and G2.",
             "團隊有八個角色：協調者、研究設計者、資料工程師、主分析師、生物統計師、領域專家、圖表設計者，以及握有最後決定權的人類 PI。工作要通過五道關卡。在關卡 G1，計畫被核准並凍結。這份計畫固定了估計量、唯一的主要檢定、每一組基因集、每個對照各一條數值通過規則、依序判讀的判定清單，以及多重檢定家族。第二個世代被宣告為不做檢定的一致性檢查。關卡 G2 是結果稽核關，本示範通過了 G1 與 G2。"),
        q=("G1 = plan approved; G2 = results audited; G3 = internal review passed; G4 = reproducibility check; G5 = submission package complete (definitions in CLAUDE.md; status in PROJECT.md).\nEstimand = Hodges-Lehmann pseudomedian of paired logit differences with an exact Walsh-average interval; primary test = exact paired Wilcoxon signed-rank; multiple-testing family m = 8 (confirmatory).\nSource: REPORT.md section 2; docs/study-plan.md.\nQ: Who decided what? A: Agents proposed and audited; only the PI approved gates and chose after the stop.",
           "G1＝計畫核准；G2＝結果通過稽核；G3＝內部審查通過；G4＝重現性檢查；G5＝投稿包完成（定義見 CLAUDE.md；狀態見 PROJECT.md）。\n估計量＝成對 logit 差的 Hodges-Lehmann 擬中位數，搭配精確 Walsh 平均區間；主要檢定＝精確成對 Wilcoxon 符號秩檢定；多重檢定家族 m = 8（確證性）。\n來源：REPORT.md 第 2 節；docs/study-plan.md。\n問：誰決定了什麼？答：代理人提案與稽核；只有 PI 核准關卡，並在停止後做出選擇。"),
    ))

    # 5 ------------------------------------------------------------------ amendments
    sl.append(S(
        kind="table_text",
        tsize=14,
        title=("Three plan amendments: two before any target outcome, one after the stop",
               "三次計畫修訂：兩次在任何標的結果之前，一次在停止之後"),
        table=(
            [["#", "What changed", "When", "Decided by"],
             ["1", "Numeric detection rule for pair-identity control C8; 20-cell minimum counts usable parent cells", "Post-data, controls only; before any target outcome", "Biostatistician proposed; PI informed"],
             ["2", "18 implementation gaps closed (C2, C7 rules, z-score scope, trap gate, and more)", "Before any script ran on real data", "Biostatistician proposed; PI informed"],
             ["3", "After C6 fired: stop stays the result; a labelled deviation analysis is allowed under an evidential bar", "**Post-data**, after C6 and partial R1 counts were seen", "**PI** chose; biostatistician wrote the rule"]],
            [["#", "改了什麼", "時點", "由誰決定"],
             ["1", "為配對身分對照 C8 補上數值偵測規則；20 細胞下限改以可用母細胞數計算", "事後、僅涉及對照；在任何標的結果之前", "生物統計師提出；已告知 PI"],
             ["2", "補齊 18 處實作缺口（C2、C7 規則、z 分數範圍、陷阱測試關卡等）", "在任何腳本跑真實資料之前", "生物統計師提出；已告知 PI"],
             ["3", "C6 觸發後：停止仍是結果；允許在證據強度門檻下做標示過的偏離分析", "**事後**，在 C6 與部分 R1 計數被看到之後", "**PI** 選擇；生物統計師撰寫規則"]],
            [0.5, 5.0, 3.2, 3.0]),
        bullets=(
            [f"Amendment 3's evidential bar: n_used \u2265 8, n_down \u2265 \u23080.8 n_used\u2309, one-sided sign p \u2264 {v['a3_p']}.",
             "All three were made on 2026-12-19 and tagged before the work they governed (g1-plan-amend-1, -2, -3)."],
            [f"修訂 3 的證據強度門檻：n_used \u2265 8、n_down \u2265 \u23080.8 n_used\u2309、單尾符號檢定 p \u2264 {v['a3_p']}。",
             "三次修訂都在 2026-12-19 完成，並在其所規範的工作之前打上標籤（g1-plan-amend-1、-2、-3）。"]),
        footer="id",
        say=("The plan changed three times, and the timing matters. Amendment one added a numeric detection rule for the pair-identity control. It was post-data but touched a control only, before any target outcome. Amendment two closed eighteen implementation gaps before any analysis script ran on real data. Amendment three came after the stop. It lets a clearly labelled deviation analysis run under an evidential bar instead of a pair count, while the pre-registered result stays as it was. The PI, not the agents, chose that path, and the biostatistician wrote the rule.",
             "計畫修改了三次，而時點很重要。修訂一為配對身分對照補上數值偵測規則；它是事後做的，但只動到對照，且在任何標的結果之前。修訂二在任何分析腳本跑真實資料之前，補齊了十八處實作缺口。修訂三發生在停止之後：它讓一份清楚標示的偏離分析，可以在「證據強度」而非「配對數」的門檻下進行，而預先註冊的結果維持原樣。選擇這條路的是 PI，不是代理人；規則由生物統計師撰寫。"),
        q=("C8 = pair-identity control (sex genes must agree within a declared tumour-normal pair). C2 = compartment marker sanity. C7 = pseudobulk arm-scale expression surrogate for aneuploidy. Trap gate = a test-suite check that blocks verdicts if a required trap test is not passing.\nSource: REPORT.md section 2 table; docs/stats-audit/plan-amendment-1.md, plan-amendment-2.md, c6-stop-assessment.md; notebook/LAB-NOTEBOOK.md.\nQ: Was amendment 1 really harmless? A: It was post-data for the control only; the superseded 1-UMI default had flagged 7 of 22 pairs from stray molecules, and the amended rule is parameter-invariant over a 240-combination grid.\nQ: Why is amendment 3 not just a protocol change? A: It was made after the stop and after partial R1 counts were seen, so it is labelled post-data everywhere.",
           "C8＝配對身分對照（宣告的腫瘤\u2013正常配對內，性別基因必須一致）。C2＝區間標記合理性。C7＝以 pseudobulk 染色體臂尺度表現量替代非整倍體的代理指標。陷阱測試關卡（trap gate）＝若必要的陷阱測試未通過，就擋下判定的測試套件檢查。\n來源：REPORT.md 第 2 節表格；docs/stats-audit/plan-amendment-1.md、plan-amendment-2.md、c6-stop-assessment.md；notebook/LAB-NOTEBOOK.md。\n問：修訂 1 真的無害嗎？答：它只對對照是事後的；被取代的「1 UMI」預設值曾因雜訊分子標出 22 對中的 7 對，而修訂後的規則在 240 種參數組合下結果不變。\n問：修訂 3 為什麼不只是流程調整？答：它在停止之後、部分 R1 計數被看到之後才做，所以處處標示為事後。"),
    ))

    # 6 ------------------------------------------------------------------ flow / controls overview
    sl.append(S(
        kind="image_top",
        title=("Controls run first; a failed gating control stops the analysis",
               "對照先跑；關卡對照一旦失敗，分析就停止"),
        image="f1_flow", img_h=4.15,
        alt=("Figure 1 panel A: study flow from data, frozen plan and positive control C6 to the pre-registered result and the post-data deviation analysis.",
             "圖 1 面板 A：研究流程，從資料、凍結計畫與陽性對照 C6，到預先註冊結果與事後偏離分析。"),
        bullets=(
            ["Controls C1\u2013C8 are checked before any target is read. Two branches leave C6: the frozen rule says STOP (the result of record); amendment 3 permits a labelled deviation analysis beside it.",
             ],
            ["在讀任何標的之前，先檢查對照 C1\u2013C8。C6 之後分成兩條路：凍結的規則說停止（正式結果）；修訂 3 則允許在旁邊另做一份標示過的偏離分析。",
             ]),
        footer="ctrl",
        say=("This is the study flow. Data come in, the plan is frozen, and the controls run first. A gating control is a check that, if it fails, stops all biology, because it would mean something is wrong with the data or the pipeline. C6 is the one that fired. Two branches leave it. The thick grey box on the left is the pre-registered result: stopped, no verdict. The dashed box on the right is the post-data deviation analysis that amendment three allowed, covering Aim one in the discovery cohort, Aim two as a consistency check, and Aim three as exploratory hypotheses only.",
             "這是研究流程。資料進來、計畫凍結、對照先跑。關卡對照的意思是：它一旦失敗，就停止所有生物學分析，因為這表示資料或流程可能有問題。觸發的就是 C6。從它出發有兩條路：左邊粗灰框是預先註冊的結果，停止、沒有判定；右邊虛線框是修訂三所允許的事後偏離分析，包含 Aim 1（探索世代）、Aim 2（一致性檢查）與 Aim 3（只做探索性假說）。"),
        q=("Aim 1 = patient-level re-analysis in SMC; Aim 2 = KUL3 consistency check; Aim 3 = exploratory hypotheses. A3 = amendment 3 label carried by every post-data table (column 'deviation', rule-id suffix '-A3').\nSource: figures/legends.md (Figure 1 panel A); results/tables/controls_status_SMC.tsv.\nQ: What does a gating control gate? A: C1, C2, C6, C8 can stop the analysis; C3, C4, C5, C7 are annex or non-gating flags.\nQ: Is the left box a finding? A: It is the pre-registered outcome: a stop, not a biological claim.",
           "Aim 1＝SMC 的病人層級重新分析；Aim 2＝KUL3 一致性檢查；Aim 3＝探索性假說。A3＝修訂 3 的標籤，每張事後產生的表都帶有（欄位 deviation、規則編號後綴 -A3）。\n來源：figures/legends.md（圖 1 面板 A）；results/tables/controls_status_SMC.tsv。\n問：關卡對照擋的是什麼？答：C1、C2、C6、C8 可以讓分析停止；C3、C4、C5、C7 是附錄或不具關卡效力的旗標。\n問：左邊那個框是發現嗎？答：它是預先註冊的結果：一次停止，不是生物學宣稱。"),
    ))

    # 7 ------------------------------------------------------------------ C6 stop detail
    sl.append(S(
        kind="image_side",
        title=(f"C6: all {v['c6_used']} usable pairs went the right way, but the rule needed {v['c6_need']} pairs",
               f"C6：{v['c6_used']} 對可評估配對方向全部正確，但規則要求 {v['c6_need']} 對"),
        image="f1_c6", img_w=6.3,
        alt=("Figure 1 panel B: terminal-colonocyte score per usable pair, lower in tumour in 8 of 8.",
             "圖 1 面板 B：每一對可評估配對的終末結腸細胞分數，8 對中 8 對在腫瘤較低。"),
        bullets=(
            [f"{v['c6_down']} of {v['c6_used']} usable pairs lower in tumour (p = {v['c6_p']}); two declared pairs fell below the 20-cell minimum.",
             f"**The bar was miscalibrated by the team's own auditor:** it set a pair count, not a strength of evidence. The frozen 8-of-10 bar equals p = {v['a3_p']}, about 14 times weaker than what was seen.",
             "**The PI's choice** among three options (stop only; relax the bar and issue verdicts; stop as the result plus a labelled deviation analysis): the third."],
            [f"{v['c6_used']} 對可評估配對中有 {v['c6_down']} 對在腫瘤較低（p = {v['c6_p']}）；兩對宣告配對低於 20 個細胞的下限。",
             f"**這道門檻是團隊自己的稽核者定錯的：**它訂的是配對數，而不是證據強度。凍結的「10 取 8」門檻相當於 p = {v['a3_p']}，約比實際觀察到的弱 14 倍。",
             "**PI 的選擇：**在三個選項（只停止；放寬門檻並發出判定；以停止為正式結果、另做標示過的偏離分析）中選了第三個。"]),
        footer="ctrl",
        say=(f"Look at the panel on the left. Each row is one usable patient. The blue dot is normal epithelium, the vermillion square is tumour, and in every one of the eight rows the tumour score is lower, as biology predicts. So direction was fine. What failed was usability: the frozen rule demanded nine usable pairs and the data supplied eight. The auditor who wrote that rule later recorded that it was wrong, since it counted pairs instead of measuring evidence. The auditor laid out three options and their costs, and the PI chose to let the stop stand as the formal result while allowing a separate, labelled deviation analysis.",
             f"請看左邊的面板。每一列是一位可評估的病人，藍點是正常上皮，橘紅方塊是腫瘤，八列裡的每一列腫瘤分數都比較低，和生物學預期相符。所以方向沒有問題；失敗的是可用性：凍結的規則要求九對可評估配對，資料只給了八對。寫下這條規則的稽核者，事後記錄說這個規則訂錯了，因為它數的是配對數，而不是衡量證據。稽核者列出三個選項與各自的代價，PI 選擇讓停止成為正式結果，同時允許另外一份標示過的偏離分析。"),
        q=(f"Terminal-colonocyte score = z-scored mean of 7 genes (CA1, CA2, MS4A12, AQP8, GUCA2A, GUCA2B, CEACAM7), z over the usable pairs only. Usable = both epithelial pseudobulks >= 20 cells. The two excluded pairs: SMC05-T (13 epithelial cells) and SMC08-N (18).\nSource: results/tables/c6_summary_SMC.tsv, c6_colonocyte_SMC.tsv; docs/stats-audit/c6-stop-assessment.md (sections 1-3); figures/legends.md.\nQ: Would 8 of 8 pass under any reasonable bar? A: Yes, 8 of 8 passes under every rule with minimum n_used <= 8; but that decision was made after seeing n_used = 8, which is why it is post hoc and labelled.\nQ: Why not lower the 20-cell minimum instead? A: It governs every expression target; a larger post-hoc change (rejected).",
           f"終末結腸細胞分數＝7 個基因（CA1、CA2、MS4A12、AQP8、GUCA2A、GUCA2B、CEACAM7）平均後的 z 分數，z 只在可評估配對內計算。可評估＝兩個上皮 pseudobulk 都 >= 20 個細胞。被排除的兩對：SMC05-T（13 個上皮細胞）與 SMC08-N（18 個）。\n來源：results/tables/c6_summary_SMC.tsv、c6_colonocyte_SMC.tsv；docs/stats-audit/c6-stop-assessment.md（第 1\u20133 節）；figures/legends.md。\n問：8 對全過，在任何合理門檻下都會通過嗎？答：是，只要最低 n_used <= 8，8 對全部同向就會通過；但這個決定是在看到 n_used = 8 之後才做的，所以是事後的並加以標示。\n問：為什麼不直接降低 20 細胞下限？答：那條下限也管所有表現量標的，是更大的事後改動（已否決）。"),
    ))

    # 8 ------------------------------------------------------------------ C2 and the rest
    sl.append(S(
        kind="image_side",
        title=("Other controls passed, but three only by a clause added before the outcomes",
               "其他對照通過了，但其中三項靠的是在結果之前才加入的條款"),
        image="f1_c2", img_w=6.6,
        alt=("Figure 1 panel C: C2 marker ranks per compartment; three should-be-absent markers passed only by the 10-fold clause.",
             "圖 1 面板 C：C2 各區間的標記排名；三個應該不存在的標記只靠 10 倍條款通過。"),
        bullets=(
            [f"C1 label join: 100 % one-to-one in both cohorts. C8 pair identity: {v['c8_bad']} of {v['c8_n']} pairs discordant (the superseded 1-UMI default had flagged {v['c8_old']}).",
             "C2 marker sanity passes in all six compartments, but **three should-be-absent markers passed only by the amendment-2 10-fold clause** (hatched): ambient RNA, not cell identity.",
             "Honest note: a same-sex mis-pairing is invisible to any sex-gene check."],
            [f"C1 標籤接合：兩個世代皆 100 % 一對一。C8 配對身分：{v['c8_n']} 對中 {v['c8_bad']} 對不一致（被取代的「1 UMI」預設值曾標出 {v['c8_old']} 對）。",
             "C2 標記合理性在六個區間全數通過，但**有三個「應該不存在」的標記只靠修訂 2 的 10 倍條款通過**（斜線）：來自環境 RNA，而不是細胞身分。",
             "誠實註記：任何性別基因檢查都看不出同性別的配對錯置。"]),
        footer="ctrl",
        say=("The other controls mostly passed, and the exceptions are worth seeing. C1 checked that every cell barcode joins one-to-one with its author label, in both cohorts. C8 checked pair identity using sex genes; zero of twenty-two pairs disagreed. C2 checks that marker genes rank where they should among the cell compartments. In this grid, dark cells are expected markers and light cells are markers that should be absent. The three hatched cells passed only through a ten-fold clause that amendment two had added, because ambient RNA makes myeloid cells carry epithelial transcripts. Under the literal old rule they would have failed.",
             "其他對照大多通過，但例外值得看。C1 檢查每個細胞條碼是否與作者標籤一對一接合，兩個世代都通過。C8 用性別基因檢查配對身分，22 對中沒有任何一對不一致。C2 檢查標記基因在各細胞區間中的排名是否合理：深色格子是應該出現的標記，淺色格子是應該不存在的標記。三個斜線格子只靠修訂二加入的 10 倍條款通過，因為環境 RNA 會讓骨髓系細胞帶有上皮轉錄本；如果照原本的字面規則，它們會失敗。"),
        q=("CP10K = counts per 10,000 UMI. Ambient RNA = free transcripts from lysed cells that contaminate other cells' libraries. The three hatched passes: T cells MS4A1 0.024 vs 0.727 CP10K in B cells; myeloid CD3D 0.21 vs 12.8; myeloid EPCAM 0.31 vs 13.9.\nSource: results/tables/c1_label_join_SMC.tsv, c8_summary.tsv, c2_marker_sanity_SMC.tsv; REPORT.md section 3.\nQ: Does this weaken the later SPP1 result? A: It is the artefact channel that matters for SPP1 (myeloid libraries carry epithelial transcripts), which is why SPP1 is direction only.\nQ: Did the literal rule fail? A: Synthetic runs: about 96 % failure on ambient RNA alone (indicative only).",
           "CP10K＝每一萬個 UMI 的計數。環境 RNA＝破裂細胞釋出、污染其他細胞文庫的游離轉錄本。三個斜線通過者：T 細胞 MS4A1 0.024 對 B 細胞 0.727 CP10K；骨髓系 CD3D 0.21 對 12.8；骨髓系 EPCAM 0.31 對 13.9。\n來源：results/tables/c1_label_join_SMC.tsv、c8_summary.tsv、c2_marker_sanity_SMC.tsv；REPORT.md 第 3 節。\n問：這會削弱後面的 SPP1 結果嗎？答：這正是 SPP1 的人為偏差管道（骨髓系文庫帶有上皮轉錄本），所以 SPP1 只談方向。\n問：字面規則會失敗嗎？答：合成資料中約 96 % 因環境 RNA 就失敗（僅供參考）。"),
    ))

    # 9 ------------------------------------------------------------------ C4 stress flag
    sl.append(S(
        kind="image_side",
        title=("The dissociation-stress flag points the reassuring way: stress is lower in tumour",
               "解離壓力的旗標偏向令人安心的方向：腫瘤中的壓力較低"),
        image="f1_d", img_w=6.2,
        alt=("Figure 1 panel D: C4 stress-score differences (tumour minus normal) per compartment in SMC and KUL3.",
             "圖 1 面板 D：SMC 與 KUL3 各區間的 C4 壓力分數差（腫瘤減正常）。"),
        bullets=(
            ["**C4** flags dissociation stress in four compartments (epithelial, stromal, T cells, all cells).",
             "But the stress score is **lower** in tumour (\u22120.62, \u22121.04 with 9 of 9 pairs one sign, \u22120.48, \u22120.64), so the flag cannot manufacture a tumour-high result.",
             "No equivalence of tissue handling is claimed."],
            ["**C4** 在四個區間（上皮、基質、T 細胞、全部細胞）標記了解離壓力。",
             "但壓力分數在腫瘤中**較低**（\u22120.62、\u22121.04 且 9 對全同號、\u22120.48、\u22120.64），所以這個旗標不可能製造出「腫瘤較高」的結果。",
             "本研究不宣稱組織處理條件等價。"]),
        footer="ctrl",
        say=("This panel shows the dissociation-stress control, C4. Tissue dissociation itself switches on stress genes, so if tumour samples were more stressed than normal ones, stress could masquerade as a tumour effect. The control was flagged in four compartments. But look at the direction: the filled squares, which are the discovery cohort, sit left of zero, meaning the stress score is lower in tumour, not higher. So the flag cannot create a tumour-high result. What we do not claim is that tissue handling was equivalent: with ten pairs, no interval could be tight enough to show that.",
             "這個面板是解離壓力對照 C4。組織解離本身就會啟動壓力基因，所以如果腫瘤樣本比正常樣本更受壓，壓力就可能偽裝成腫瘤效應。這個對照在四個區間被標記。但請看方向：實心方塊是探索世代，落在零的左邊，代表壓力分數在腫瘤中較低，而不是較高。所以這個旗標不可能製造出腫瘤較高的結果。我們不宣稱的是組織處理條件等價：只有十對時，沒有任何區間能窄到足以顯示這件事。"),
        q=("Dissociation stress = a gene score for artefacts of tissue dissociation (non-gating flag). Estimates are Hodges-Lehmann differences of z-scored stress scores; filled = SMC (8-10 pairs), open dotted = KUL3 core (4-6 pairs); exact intervals at attained levels 87.5-96.9 %. Myeloids are not flagged in SMC.\nSource: results/tables/c4_summary_SMC.tsv, c4_stress_per_pair_SMC.tsv; figures/legends.md (Figure 1 panel D); REPORT.md section 3.\nQ: Why is a flag that points the safe way still reported? A: Because the plan froze it as a control; the stress-adjusted expression models are on the expression slide.\nQ: Could stress hide a true effect? A: Possibly; at n = 10 no interval on a stress difference can sit inside +/-0.25 z.",
           "解離壓力＝代表組織解離人為偏差的基因分數（不具關卡效力的旗標）。估計值為 z 分數化壓力分數差的 Hodges-Lehmann 估計；實心＝SMC（8\u201310 對），空心虛線＝KUL3 核心（4\u20136 對）；精確區間達到的水準為 87.5\u201396.9 %。SMC 的骨髓系區間未被標記。\n來源：results/tables/c4_summary_SMC.tsv、c4_stress_per_pair_SMC.tsv；figures/legends.md（圖 1 面板 D）；REPORT.md 第 3 節。\n問：旗標偏向安全的一側，為什麼還要報告？答：因為計畫把它凍結為對照；校正壓力的表現量模型見表現量那一頁。\n問：壓力會不會掩蓋真實效應？答：有可能；n = 10 時，任何壓力差的區間都無法落在 \u00b10.25 z 之內。"),
    ))

    # 9b ----------------------------------------------------------------- C7, C3, tip-like EC
    sl.append(S(
        kind="image_side",
        title=("C7 behaved as expected; C3 and the tip-like endothelium control carry caveats",
               "C7 符合預期；C3 與 tip-like 內皮細胞對照附有保留條件"),
        image="f1_e", img_w=6.0,
        alt=("Figure 1 panel E: C7 arm-deviation pattern per tumour sample and the C3 myofibroblast note.",
             "圖 1 面板 E：每個腫瘤樣本的 C7 染色體臂偏離型態，以及 C3 肌纖維母細胞註記。"),
        bullets=(
            [f"**C7** (arm-scale expression surrogate, not copy-number calling): expected pattern in {v['c7_pat']} evaluable tumours.",
             "**C3:** Myofibroblasts failed in 1 of 8 evaluable samples; the only comparator was pericytes, which share contractile genes. A caveat on R1, R10, R11, not evidence against the label.",
             "Tip-like endothelium was lower in tumour: label semantics, **not** evidence of depletion."],
            [f"**C7**（染色體臂尺度表現量代理指標，不是拷貝數推論）：{v['c7_n']} 個可評估腫瘤中有 {v['c7_k']} 個呈預期型態。",
             "**C3：**Myofibroblasts 在 8 個可評估樣本中有 1 個失敗；唯一的比較對象是周細胞，與其共享收縮相關基因。這是 R1、R10、R11 的保留條件，不是反對該標籤的證據。",
             "tip-like 內皮細胞在腫瘤中較低：這是標籤語意，**不是**內皮細胞被耗竭的證據。"]),
        footer="ctrl",
        say=("Here are three more entries in the control record. C7 is a surrogate for chromosome-arm copy-number changes, built from pseudobulk expression. In seventeen of twenty-two evaluable tumours the expected arm pattern appears; each square is one tumour. C3, the ambient annex, failed for myofibroblasts in one of eight evaluable samples, but the only comparator was pericytes, which share contractile genes with myofibroblasts by construction, so this is a caveat on three targets and not evidence against the label. Finally, one descriptive control went backwards: tip-like endothelial cells were lower in tumour, which the domain expert reads as label semantics, not depletion.",
             "這裡是對照紀錄中的另外三項。C7 是以 pseudobulk 表現量建立、代替染色體臂拷貝數變化的代理指標；22 個可評估腫瘤中，有 17 個出現預期的染色體臂型態，每個方塊是一個腫瘤。C3 附錄中，肌纖維母細胞在八個可評估樣本裡有一個失敗，但唯一的比較對象是周細胞，周細胞依定義就與肌纖維母細胞共享收縮相關基因，所以這是對三個標的的保留條件，不是反對該標籤的證據。最後，有一個描述性對照的結果相反：tip-like 內皮細胞在腫瘤中較低，領域專家把它解讀為標籤語意，而不是耗竭。"),
        q=("C7 rule: same-compartment normal reference, autosomes only, reference CP10K >= 1.0, >= 20 genes per arm, |median| >= 0.2, strict majority of evaluable tumours; non-gating. C3 = ambient/purity annex (SPP1+ and Treg pass in 21 and 26 samples). Tip-like EC = tip-like endothelial cells: HL -1.40 logit, 6 of 6 usable pairs; the label is 58-92 % of endothelium in histologically normal mucosa, which no sprouting tip state can be.\nSource: results/tables/c7_summary_SMC.tsv, c3_summary_SMC.tsv, descriptive_positive_controls_SMC.tsv; docs/domain-review.md (A1); REPORT.md section 3.\nQ: Is C7 copy-number inference? A: No, an arm-scale expression surrogate; it cannot speak to focal events.\nQ: Are tip-like endothelial cells depleted in tumours? A: Never to be written; the label is not established as the angiogenic tip state.",
           "C7 規則：同區間的正常參考、只用體染色體、參考 CP10K >= 1.0、每個臂 >= 20 個基因、|中位數| >= 0.2、可評估腫瘤取嚴格多數；不具關卡效力。C3＝環境／純度附錄（SPP1+ 與 Treg 分別在 21 與 26 個樣本通過）。Tip-like EC＝tip-like 內皮細胞：HL \u22121.40 logit，6 對可評估配對全數同向；該標籤佔組織學正常黏膜內皮細胞的 58\u201392 %，任何發芽中的 tip 狀態都不可能如此。\n來源：results/tables/c7_summary_SMC.tsv、c3_summary_SMC.tsv、descriptive_positive_controls_SMC.tsv；docs/domain-review.md（A1）；REPORT.md 第 3 節。\n問：C7 是拷貝數推論嗎？答：不是，是染色體臂尺度的表現量代理指標；它無法說明局部事件。\n問：tip-like 內皮細胞在腫瘤中被耗竭了嗎？答：絕不能這樣寫；該標籤並未確立為血管新生的 tip 狀態。"),
    ))

    # 10 ----------------------------------------------------------------- composition
    sl.append(S(
        kind="image_side",
        title=("Composition (A3): R1 and R7 are higher in tumour; R4 is uninformative, not negative",
               "細胞組成（A3）：R1 與 R7 在腫瘤較高；R4 沒有資訊量，不是陰性"),
        image="f2_main", img_w=7.9,
        alt=("Figure 2 panels A to C: paired cell-type fractions and Hodges-Lehmann estimates for R1, R4 and R7 in SMC.",
             "圖 2 面板 A\u2013C：SMC 中 R1、R4、R7 的配對細胞比例與 Hodges-Lehmann 估計。"),
        bullets=(
            [f"**R1** myofibroblasts: {v['R1_est']} logit, {v['R1_n']} pairs (direction only: {v['R1_k_norm']} such cells per normal sample, zero in {v['R1_zero_norm']} of {v['R1_pairs']}).",
             f"**R4** SPP1+ myeloid: {v['R4_est']}, {v['R4_n']} pairs; uninformative, not negative.",
             f"**R7** regulatory T cells: {v['R7_est']}, higher in all {v['R7_n']} pairs. Reproduced (deviation analysis, A3)."],
            [f"**R1** 肌纖維母細胞：{v['R1_est']} logit，{v['R1_n']} 對（只談方向：每個正常樣本 {v['R1_k_norm']} 個此類細胞，{v['R1_pairs']} 個中有 {v['R1_zero_norm']} 個為零）。",
             f"**R4** SPP1+ 骨髓系細胞：{v['R4_est']}，{v['R4_n']} 對；沒有資訊量，不是陰性。",
             f"**R7** 調節性 T 細胞：{v['R7_est']}，{v['R7_n']} 對全部較高。再現（偏離分析 deviation analysis，A3）。"]),
        footer="a3",
        say=(f"Each column is one target, plotted as the fraction of cells in a parent compartment. Lines join the two samples of one patient. For R1, myofibroblasts, nine of nine pairs are higher in tumour, but the normal samples hold between zero and four such cells, so the size is set by a continuity correction. We state direction only. R7, regulatory T cells, is higher in all ten pairs and is the cleanest row. R4 shows no difference, and it would be wrong to read that as no enrichment, as the next slide explains. All of this is a deviation analysis, A3, not a pre-registered verdict.",
             f"每一欄是一個標的，畫的是母細胞區間內的細胞比例，連線連的是同一位病人的兩個樣本。R1 肌纖維母細胞，九對全部在腫瘤較高；但正常樣本裡只有零到四個這類細胞，所以大小是由連續性校正決定的，我們只談方向。R7 調節性 T 細胞在十對中全部較高，是最乾淨的一列。R4 看不出差異，但不能把它解讀成沒有富集，下一頁會說明原因。這一切都是偏離分析 A3，不是預先註冊的判定。"),
        q=(f"HL = Hodges-Lehmann pseudomedian of paired logit differences with exact Walsh-average interval (R1 96.1 %, R7 95.1 %). Logit uses a +0.5 continuity correction. q = BH-adjusted over the m = 8 family: R1 {v['R1_q']}, R4 {v['R4_q']}, R7 {v['R7_q']} (not shown on the slide; not stars).\nR1 per-arm numerators: normal {v['R1_k_norm']}, tumour {v['R1_k_tum']}; leave-one-out range {v['R1_loo']}. R1 pairs: 9 of 10 (SMC05 below the 20-cell parent minimum). R4: 8 pairs.\nCaveat: the R1 numerators were seen by the auditor before amendment 3 (blinding disclosure). Annotation circularity: labels were derived with tumour and normal clustered together.\nSource: results/tables/deviation_A3_scorecard.tsv; aim1_composition_estimates.tsv; aim1_composition_per_patient.tsv.\nQ: Can we say myofibroblasts increased in number? A: No; no fold change, no growth claim, no cells per tissue unit.",
           f"HL＝成對 logit 差的 Hodges-Lehmann 擬中位數，搭配精確 Walsh 平均區間（R1 為 96.1 %，R7 為 95.1 %）。logit 使用 +0.5 連續性校正。q＝在 m = 8 家族內以 BH 校正：R1 {v['R1_q']}、R4 {v['R4_q']}、R7 {v['R7_q']}（本頁未顯示；不使用星號）。\nR1 各組分子數：正常 {v['R1_k_norm']}，腫瘤 {v['R1_k_tum']}；留一法範圍 {v['R1_loo']}。R1 配對：10 對中的 9 對（SMC05 低於 20 細胞的母細胞下限）。R4：8 對。\n保留：R1 的分子數在修訂 3 之前已被稽核者看到（盲性揭露）。註解循環性：標籤是把腫瘤與正常細胞一起分群得到的。\n來源：results/tables/deviation_A3_scorecard.tsv；aim1_composition_estimates.tsv；aim1_composition_per_patient.tsv。\n問：能說肌纖維母細胞數量增加了嗎？答：不能；不引用倍數變化、不做增生宣稱、也不談單位組織內的細胞數。"),
    ))

    # 11 ----------------------------------------------------------------- R4 annex
    sl.append(S(
        kind="image_side",
        title=("R4 is uninformative: normal-arm SPP1+ cells carry no SPP1 transcript",
               "R4 沒有資訊量：正常組織中被標為 SPP1+ 的細胞幾乎沒有 SPP1 轉錄本"),
        image="f2_r4", img_w=7.0,
        alt=("Figure 2 panel B (R4 primary) beside panel D (post-hoc annex restricted to SPP1+ cells with at least one SPP1 UMI).",
             "圖 2 面板 B（R4 主要分析）與面板 D（事後附錄：只計至少帶一個 SPP1 UMI 的 SPP1+ 細胞）並排。"),
        bullets=(
            ["The domain review found why: normal samples do carry cells labelled SPP1+, yet their pseudobulks show no SPP1 signal in seven of ten. The label is a misassignment of resident macrophages to the nearest tumour-derived centroid.",
             f"**Post hoc, nominal, changes no verdict:** restricted to SPP1+ cells with at least one SPP1 UMI, {v['R4ph_est']}, {v['R4ph_conc']} of {v['R4ph_n']} pairs (nominal p = {v['R4ph_p']}). Shown beside the primary row, never instead of it.",
             "Never write: \u201cSPP1+ macrophages are not enriched in tumour\u201d."],
            ["領域審查找出了原因：正常樣本確實有被標為 SPP1+ 的細胞，但其 pseudobulk 在十個中有七個看不到 SPP1 訊號。這個標籤是把常駐巨噬細胞錯分到最近的腫瘤來源中心點。",
             f"**事後、名義上、不改變任何判定：**只計至少帶一個 SPP1 UMI 的 SPP1+ 細胞，{v['R4ph_est']}，{v['R4ph_n']} 對中 {v['R4ph_conc']} 對（名義 p = {v['R4ph_p']}）。放在主要列旁邊，絕不取代它。",
             "絕不能寫：「SPP1+ 巨噬細胞在腫瘤中沒有富集」。"]),
        footer="a3",
        say=(f"R4 is the row that looks like a negative result but is not one. On the left is the pre-registered definition: the paired difference sits near zero with an interval spanning zero. The domain expert noticed that the SPP1-positive cells in normal tissue have essentially no SPP1 transcript, so the label is mostly a misassignment there. On the right, a clearly post hoc re-tabulation keeps only cells with at least one SPP1 molecule, and the direction is the same in all ten pairs. We show it beside the primary row, never instead of it, and it changes no verdict.",
             f"R4 是看起來像陰性、其實不是的那一列。左邊是預先註冊的定義：成對差接近零，區間跨過零。領域專家注意到，正常組織中被標為 SPP1 陽性的細胞，其實幾乎沒有 SPP1 轉錄本，所以那裡的標籤多半是錯分。右邊是明確標示為事後的重新統計，只保留至少有一個 SPP1 分子的細胞，十對中方向全部一致。我們把它放在主要列的旁邊，絕不取代主要列，也不改變任何判定。"),
        q=(f"SPP1 = secreted phosphoprotein 1 (osteopontin). Centroid = cluster centre used to assign labels. Primary R4: HL {v['R4_est']}, q {v['R4_q']}, 8 pairs, 'inconclusive (underpowered by design)'. Annex: nominal p = {v['R4ph_p']} (smallest attainable at 10 pairs); evidence level 'post hoc (requested by reviewers after results were seen; nominal; changes no verdict)'.\nNormal-arm SPP1+ cell counts per sample: 35, 28, 30, 19, 17, 10, 8, 7, 2, 0; SPP1 log1p-CP10K is 0.00 in seven of ten.\nSource: results/tables/aim1_posthoc_r4_restricted.tsv; aim1_annotation_sanity_per_sample.tsv; docs/domain-review.md (B2).\nQ: Does KUL3 help? A: Core estimate is large (4.09), but R4 was not testable there (fewer pairs than eligible).",
           f"SPP1＝secreted phosphoprotein 1（osteopontin）。中心點（centroid）＝用來指派標籤的群集中心。主要 R4：HL {v['R4_est']}，q {v['R4_q']}，8 對，「inconclusive（設計上檢定力不足）」。附錄：名義 p = {v['R4ph_p']}（10 對時可達到的最小值）；證據等級為「post hoc（結果出來後由審查者要求；名義；不改變任何判定）」。\n各樣本正常組織中 SPP1+ 細胞數：35、28、30、19、17、10、8、7、2、0；十個中有七個 SPP1 log1p-CP10K 為 0.00。\n來源：results/tables/aim1_posthoc_r4_restricted.tsv；aim1_annotation_sanity_per_sample.tsv；docs/domain-review.md（B2）。\n問：KUL3 有幫助嗎？答：核心的估計值很大（4.09），但 R4 在那裡不可檢定（可用配對少於符合資格者）。"),
    ))

    # 12 ----------------------------------------------------------------- expression
    sl.append(S(
        kind="image_side",
        title=("Expression (A3): R3 and R9 genes are higher in tumour; SPP1 is direction only",
               "表現量（A3）：R3 與 R9 的基因在腫瘤較高；SPP1 只談方向"),
        image="f3_all", img_w=8.3,
        alt=("Figure 3: log2 fold change per gene with and without stress adjustment for R3, R5b and R9 in SMC; SPP1 drawn as a direction arrow.",
             "圖 3：SMC 中 R3、R5b、R9 每個基因在有無壓力校正下的 log2 倍數變化；SPP1 以方向箭頭表示。"),
        bullets=(
            [f"**R3** CAF-activation score HL {v['R3_est']}, {v['R3_pairs']} of {v['R3_pairs']} pairs; all five genes up. **R9** checkpoint score HL {v['R9_est']}, {v['R9_pairs']} of {v['R9_pairs']} pairs.",
             f"**R5b** SPP1: higher in tumour in {v['R5b_pairs']} of {v['R5b_pairs']} pairs; zero baseline, **no fold change quoted**.",
             f"Model-based p values (e.g. 10\u207b\u00b2\u2074 to 10\u207b\u00b3\u2074) reflect the dispersion model, not patient-level evidence; the distribution-free floor is {v['R3_pex']} at 9 pairs and {v['R9_pex']} at 10."],
            [f"**R3** CAF 活化分數 HL {v['R3_est']}，{v['R3_pairs']} 對中 {v['R3_pairs']} 對；五個基因全部上升。**R9** 檢查點分數 HL {v['R9_est']}，{v['R9_pairs']} 對中 {v['R9_pairs']} 對。",
             f"**R5b** SPP1：{v['R5b_pairs']} 對中 {v['R5b_pairs']} 對在腫瘤較高；基線為零，**不引用倍數變化**。",
             f"以模型為基礎的 p 值（例如 10\u207b\u00b2\u2074 到 10\u207b\u00b3\u2074）反映的是離散度模型，不是病人層級的證據；不依賴分布的下限在 9 對為 {v['R3_pex']}、10 對為 {v['R9_pex']}。"]),
        footer="a3",
        say=("This figure shows gene-level changes, tumour versus normal, as log2 fold change with and without adjusting for the dissociation-stress score. The solid squares are the main model. In the stromal compartment all five pre-specified CAF-activation genes are up. In CD8 T cells the checkpoint genes are up, although much of the all-T-cell change is composition rather than per-cell change. SPP1 is drawn as an arrow only, because normal myeloid samples have no SPP1 molecules, so any fold change would be an artefact of the model. The very small model-based p values must not be read as patient-level evidence.",
             "這張圖顯示腫瘤對正常的基因層級變化，用 log2 倍數變化表示，並比較有沒有校正解離壓力分數。實心方塊是主要模型。基質細胞中，五個預先指定的 CAF 活化基因全部上升。CD8 T 細胞的檢查點基因也上升，不過全部 T 細胞的變化有很大一部分是組成改變，而不是每個細胞的改變。SPP1 只畫成箭頭，因為正常骨髓系樣本中沒有 SPP1 分子，任何倍數變化都只是模型的人為產物。那些極小的模型 p 值，不能解讀成病人層級的證據。"),
        q=("CAF = cancer-associated fibroblast (genes FAP, POSTN, CTHRC1, INHBA, MMP11). Stress adjustment = adding the compartment's dissociation-stress score as a covariate. PyDESeq2 Wald intervals are 95 %, unadjusted across genes. Model p values (Simes/Wald): R3 1.45e-34 (driven by CTHRC1), R5b 4.15e-32, R9 2.96e-24 (driven by CTLA4); not shown on the slide as evidence.\nSPP1: 0 UMI in 6 of 9 normal myeloid pseudobulks (at most 9 in any); direction holds under leave-one-out, stress adjustment and a post-hoc pseudobulk without SPP1+ labels. POSTN loses clear separation from zero under stress adjustment.\nSource: results/tables/aim1_expression_targets.tsv, aim1_expression_per_gene.tsv, aim1_r9_decomposition.tsv.\nQ: Are CD8 cells more exhausted? A: Hypothesis only; within-CD8 decomposition is not computable.",
           "CAF＝癌相關纖維母細胞（基因 FAP、POSTN、CTHRC1、INHBA、MMP11）。壓力校正＝把該區間的解離壓力分數加入共變數。PyDESeq2 Wald 區間為 95 %，未跨基因校正。模型 p 值（Simes/Wald）：R3 1.45e-34（由 CTHRC1 主導）、R5b 4.15e-32、R9 2.96e-24（由 CTLA4 主導）；本頁不作為證據呈現。\nSPP1：9 個正常骨髓系 pseudobulk 中有 6 個 UMI 為 0（任一個最多 9）；方向在留一法、壓力校正與移除 SPP1+ 標籤的事後 pseudobulk 下皆成立。POSTN 在壓力校正下與零的分離變得不明確。\n來源：results/tables/aim1_expression_targets.tsv、aim1_expression_per_gene.tsv、aim1_r9_decomposition.tsv。\n問：CD8 細胞更耗竭嗎？答：僅為假說；CD8 內部的分解無法計算。"),
    ))

    # 13 ----------------------------------------------------------------- scorecard composition
    sl.append(S(
        kind="image_side",
        title=("Scorecard: \u201cnot issued\u201d is the pre-registered column; the A3 labels sit beside it",
               "計分卡：「未發出」是預先註冊的欄位；A3 標籤放在它旁邊"),
        image="f4_comp", img_w=8.7,
        alt=("Figure 4, composition rows: SMC deviation estimates beside KUL3 core and border consistency rows, with the pre-registered verdict band on top.",
             "圖 4 組成列：SMC 偏離分析估計與 KUL3 核心、邊界一致性列並排，上方為預先註冊判定橫幅。"),
        bullets=(
            ["KUL3 is a **consistency check, not replication**: no test, never pooled with SMC.",
             f"R1 core {v['K_R1_core']}: directionally consistent.",
             f"R4, R7: not testable in KUL3 (an inclusion outcome, not a null). R12: {v['K_R12']} of 3 sign agreements. Rows are not tallied."],
            ["KUL3 是**一致性檢查，不是複製研究（replication）**：不做檢定，也從不與 SMC 合併。",
             f"R1 核心 {v['K_R1_core']}：方向一致。",
             f"R4、R7 在 KUL3 不可檢定（是納入條件的結果，不是虛無結果）。R12：3 項中有 {v['K_R12']} 項方向相符。各列不加總。"]),
        footer="a3",
        say=("The black band at the top of this scorecard states the pre-registered verdict: not issued. Below it, every row is a post-data deviation analysis, with the discovery cohort first and the second cohort beside it. In the second cohort, core and border tissue are each compared with normal and never pooled. R1 is directionally consistent in both. R4 and R7 are greyed as not testable, because too few pairs passed the inclusion rule. That is an inclusion outcome, not a null. This is a consistency check, not a replication, and the two cohorts differ in country, centre, handling and batch all at once.",
             "計分卡頂端的黑色橫幅寫的是預先註冊的判定：未發出。橫幅之下的每一列都是事後偏離分析，探索世代在前，第二個世代並排在旁。第二個世代中，核心與邊界各自與正常組織比較，絕不合併。R1 在兩者都方向一致。R4 與 R7 因為通過納入規則的配對太少，被標成灰色的「不可檢定」；那是納入條件的結果，不是虛無結果。這是一致性檢查，不是複製研究（replication），而且兩個世代在國家、中心、處理方式與批次上同時不同。"),
        q=(f"HL = Hodges-Lehmann estimate; exact interval levels vary with n. Consistency label rule 7.5-consistent-A3. Not testable KUL3 rows: R4 ({v['K_R4_core_n']} core pairs; core estimate {v['K_R4_core']} shown for reference only), R7 (4), R5b (4), R9 (2 core).\nSMC n: R1 {v['R1_n']}, R4 {v['R4_n']}, R7 {v['R7_n']}.\nSource: results/tables/deviation_A3_scorecard.tsv, scorecard_KUL3.tsv, aim2_composition_estimates.tsv; figures/legends.md (Figure 4). results/tables/reproduction_scorecard.tsv (the pre-registered deliverable) carries only 'not issued (C6 STOP)'.\nQ: Why no p-values for KUL3? A: Plan rule: consistency check, no test, no verdict. Q: Can a cohort difference be biology? A: Never attributed to biology.",
           f"HL＝Hodges-Lehmann 估計值；精確區間的水準隨 n 而異。一致性標籤規則 7.5-consistent-A3。KUL3 不可檢定的列：R4（核心 {v['K_R4_core_n']} 對；核心估計值 {v['K_R4_core']} 僅供參考）、R7（4）、R5b（4）、R9（核心 2）。\nSMC 的 n：R1 {v['R1_n']}、R4 {v['R4_n']}、R7 {v['R7_n']}。\n來源：results/tables/deviation_A3_scorecard.tsv、scorecard_KUL3.tsv、aim2_composition_estimates.tsv；figures/legends.md（圖 4）。results/tables/reproduction_scorecard.tsv（預先註冊的交付檔）只寫「not issued (C6 STOP)」。\n問：KUL3 為什麼沒有 p 值？答：計畫規則：一致性檢查，不做檢定、不發判定。問：世代差異可能是生物學嗎？答：絕不歸因於生物學。"),
    ))

    # 14 ----------------------------------------------------------------- scorecard expression / correlation
    sl.append(S(
        kind="image_side",
        title=("Expression and correlation rows: R10 and R11 are inconclusive by design",
               "表現量與相關列：R10 與 R11 依設計為無結論"),
        image="f4_expr", img_w=8.0,
        alt=("Figure 4, expression and correlation rows for SMC and KUL3.",
             "圖 4 表現量與相關各列（SMC 與 KUL3）。"),
        bullets=(
            [f"R3 in KUL3: core {v['K_R3_core']}, border {v['K_R3_border']}; directionally consistent.",
             f"**R10** \u03c1 = {v['R10_rho']} ({v['R10_ci']}), **R11** \u03c1 = {v['R11_rho']} ({v['R11_ci']}); {v['R10_n']} of 23 tumours.",
             "One tumour short of the pre-set 20: inconclusive by design, irrespective of p."],
            [f"KUL3 的 R3：核心 {v['K_R3_core']}、邊界 {v['K_R3_border']}；方向一致。",
             f"**R10** \u03c1 = {v['R10_rho']}（{v['R10_ci_zh']}），**R11** \u03c1 = {v['R11_rho']}（{v['R11_ci_zh']}）；23 個腫瘤中的 {v['R10_n']} 個。",
             "差一個腫瘤才達預設的 20 個：依設計為無結論，不論 p 為何。"]),
        footer="a3",
        say=("The lower half of the scorecard covers expression and correlation. The expression rows for R3 are directionally consistent in the second cohort. For the correlation targets, R10 and R11, the plan had pre-set a minimum of twenty usable tumours. Four of the twenty-three tumours had too few stromal cells, which left nineteen, one short. The plan declares such rows inconclusive by design, regardless of how the p value looks. So the myofibroblast and regulatory T-cell correlation is neither support nor evidence against, and at nineteen tumours a correlation would need to be about 0.46 or larger just to pass a nominal test.",
             "計分卡的下半部是表現量與相關。R3 的表現量在第二個世代方向一致。相關型標的 R10 與 R11，計畫預先設定至少要有二十個可用腫瘤；二十三個腫瘤中有四個基質細胞太少，剩下十九個，差一個。計畫規定這類列依設計為無結論，不論 p 值看起來如何。所以肌纖維母細胞與調節性 T 細胞的相關，既不是支持也不是反對的證據；而在十九個腫瘤時，相關係數至少要約 0.46 才能通過名義檢定。"),
        q=(f"\u03c1 = Spearman rank correlation across tumours; interval = bootstrap. q (BH): R10 {v['R10_q']}, R11 {v['R11_q']} (not evidence here). R11's FAP gate was evaluable in only 6 of 23 tumours. R5b arrow = direction only. KUL3 R10/R11: descriptive \u03c1 on 4-5 core samples, no label.\nSource: results/tables/aim1_correlation_targets.tsv, aim1_r11_fap_gate.tsv, deviation_A3_scorecard.tsv.\nQ: Why not just run it anyway? A: It was run; the label 'inconclusive (underpowered by design)' is pre-declared and overrides p.\nQ: What does |\u03c1| >= 0.46 mean? A: At n = 19 a two-sided p < 0.05 needs at least that.",
           f"\u03c1＝跨腫瘤的 Spearman 等級相關；區間為 bootstrap。q（BH）：R10 {v['R10_q']}、R11 {v['R11_q']}（此處不作為證據）。R11 的 FAP 閘門只在 23 個腫瘤中的 6 個可評估。R5b 箭頭＝只談方向。KUL3 的 R10/R11：4\u20135 個核心樣本上的描述性 \u03c1，沒有標籤。\n來源：results/tables/aim1_correlation_targets.tsv、aim1_r11_fap_gate.tsv、deviation_A3_scorecard.tsv。\n問：為什麼不照跑？答：已經跑了；「inconclusive（設計上檢定力不足）」是事先宣告的標籤，優先於 p 值。\n問：|\u03c1| >= 0.46 是什麼意思？答：n = 19 時，雙尾 p < 0.05 至少需要這麼大。"),
    ))

    # 15 ----------------------------------------------------------------- Aim 3 a,b
    sl.append(S(
        kind="image_top",
        title=("Aim 3 is hypotheses only: co-variation and zone ordering are uninformative",
               "Aim 3 只提出假說：共變與區帶順序都沒有資訊量"),
        image="f5_ab", img_h=3.95,
        alt=("Figure 5 panels A and B: pairwise and partial correlations across SMC tumours, and normal-border-core ordering in KUL3.",
             "圖 5 面板 A、B：SMC 腫瘤間的成對與偏相關，以及 KUL3 正常\u2013邊界\u2013核心的順序。"),
        bullets=(
            [f"**3a** co-variation across tumours: \u201c{v['L_3a']}\u201d, with the audit's qualifier: uninformative about absence. All intervals span zero.",
             f"**3b** normal, border, core: \u201c{v['L_3b']}\u201d. Mechanism established: **no**."],
            [f"**3a** 腫瘤間共變：假說清單記為「{v['L_3a']}」，並附稽核的但書：對「不存在」沒有資訊量。所有區間都跨過零。",
             f"**3b** 正常、邊界、核心：「{v['L_3b']}」。機制已確立：**否**。"]),
        footer="aim3",
        say=("Aim three was a closed list of four exploratory analyses, each producing a hypothesis, never a finding. In panel A, the three cell fractions do not show a stable association across nineteen tumours: every interval spans zero, and the leave-one-out sign flips for two of three pairs. The ledger word is contradict, but that is the plan's wording for a leave-one-out instability, and the audit insisted it be paired with uninformative about absence. Panel B shows the ordering from normal to border to core within patients, which is inconclusive. Every ledger row states: mechanism established, no.",
             "Aim 3 是一份封閉清單，只有四項探索性分析，每一項只產生假說，絕不是發現。面板 A 中，十九個腫瘤裡三種細胞比例沒有穩定的關聯：每個區間都跨過零，三對中有兩對的留一法符號會翻轉。假說清單上的字是 contradict，但那是計畫對「留一法不穩定」的用語，稽核要求它必須和「對不存在沒有資訊量」一起寫。面板 B 呈現同一位病人從正常、邊界到核心的順序，結論是無結論。每一列都寫著：機制已確立，否。"),
        q=("Partial \u03c1 adjusts for the third fraction and 6-7 covariate columns (11-12 residual df). Myofibroblast\u2013Treg: \u03c1 0.55 unadjusted, 0.47 partial. 3a partial \u03c1 0.309 / 0.467 / \u22120.173. 3b: monotone in 4 of 5 (myofibroblasts), 1 of 4 (SPP1+), 3 of 3 (Tregs); Page's L is a summary statistic, not evidence.\nSource: results/tables/aim3_exploratory_3a_associations.tsv, aim3_exploratory_3b_trend.tsv, aim3_exploratory_hypothesis_ledger.tsv; docs/stats-audit/round-2.md.\nQ: Does 'contradict' mean the hypothesis is false? A: No; it is the plan's leave-one-out wording and the audit mandates the qualifier.",
           "偏相關 \u03c1 會校正第三種比例與 6\u20137 個共變數欄位（殘差自由度 11\u201312）。肌纖維母細胞\u2013Treg：未校正 \u03c1 0.55，偏相關 0.47。3a 偏相關 \u03c1 0.309 / 0.467 / \u22120.173。3b：肌纖維母細胞 5 位中 4 位單調、SPP1+ 4 位中 1 位、Treg 3 位中 3 位；Page's L 只是摘要統計量，不是證據。\n來源：results/tables/aim3_exploratory_3a_associations.tsv、aim3_exploratory_3b_trend.tsv、aim3_exploratory_hypothesis_ledger.tsv；docs/stats-audit/round-2.md。\n問：「contradict」是否代表假說是錯的？答：不是；那是計畫的留一法用語，稽核要求附上但書。"),
    ))

    # 16 ----------------------------------------------------------------- Aim 3 c,d
    sl.append(S(
        kind="image_top",
        title=("The Aim 3 caveats: zone cannot be separated from tumour content, and 3d reuses the same data",
               "Aim 3 的保留條件：區帶無法與腫瘤含量分開，且 3d 重用同一批資料"),
        image="f5_cd", img_h=3.75,
        alt=("Figure 5 panels C and D: tumour-content caveat for border samples and re-clustered versus author-label R1 differences.",
             "圖 5 面板 C、D：邊界樣本的腫瘤含量保留條件，以及重新分群與作者標籤的 R1 差異。"),
        bullets=(
            ["**3b caveat:** border samples carry tumour-like colonocyte scores, and the CMS share is 0 by annotation construction, so zone and tumour content move together.",
             f"**3c:** \u201c{v['L_3c']}\u201d, not evaluable as specified. **3d:** \u201c{v['L_3d']}\u201d: re-clustering keeps R1's direction, but it is a same-data robustness check, not independent evidence."],
            ["**3b 保留條件：**邊界樣本的結腸細胞分數呈腫瘤樣，且 CMS 比例因註解方式而恆為 0，所以區帶與腫瘤含量是一起變動的。",
             f"**3c：**「{v['L_3c']}」，依設計規格無法評估。**3d：**「{v['L_3d']}」：重新分群後 R1 的方向不變，但這只是同一批資料的穩健性檢查，不是獨立證據。"]),
        footer="aim3",
        say=("Two caveats decide how to read these panels. In panel C, the border samples already look tumour-like: their colonocyte score is low in most scored pieces, and the CMS share is zero in every border sample simply because those labels exist only in tumour samples. So the zone effect cannot be separated from how much tumour is in the piece. In panel D, re-clustering the cells gives the same direction for R1, but it uses the same data and a matching rule that is itself circular, so it is a robustness check, not independent evidence. The ligand-receptor analysis, 3c, could not be run as specified.",
             "有兩個保留條件決定了這些面板該怎麼讀。面板 C 中，邊界樣本本來就像腫瘤：大多數有評分的樣本，結腸細胞分數都偏低；而 CMS 比例在每個邊界樣本都是零，只因為這類標籤只存在於腫瘤樣本。所以區帶的效果，無法與樣本中腫瘤含量的多寡分開。面板 D 中，重新分群後 R1 方向相同，但用的是同一批資料，配對規則本身也是循環的，所以這是穩健性檢查，不是獨立證據。至於配體\u2013受體分析 3c，則無法依規格執行。"),
        q=("CMS = consensus molecular subtype (labels exist only in tumour samples). 3c = ligand-receptor co-occurrence: at most 2 scorable SMC pairs per row and 0 KUL3 core pairs; no myofibroblast row can ever be scored (0-4 such cells per normal sample). Its permutation p is blank by design (the null was on score levels, the statistic on differences).\n3d: 10 paired patients at both resolutions; 9 pairs after the plan's cell minimum; match purities 0.84 (res 0.4), 0.91 / 0.95 / 0.99 (res 0.8).\nSource: results/tables/aim3_exploratory_3b_border_tumour_content.tsv, 3c_pairs.tsv, 3d_r1_recomputed.tsv, 3d_label_match.tsv; docs/stats-audit/round-2.md (A1, A2, A4).\nQ: Why was an unpaired 3c not run? A: It would be a new post-data analysis and was declined.",
           "CMS＝consensus molecular subtype（標籤只存在於腫瘤樣本）。3c＝配體\u2013受體共現：每列最多 2 對可評分的 SMC 配對，KUL3 核心為 0 對；肌纖維母細胞列永遠無法評分（每個正常樣本 0\u20134 個此類細胞）。其置換 p 依設計留白（虛無分布抽的是分數水準，而統計量是差值）。\n3d：兩種解析度下都是 10 位配對病人；依計畫的細胞下限後剩 9 對；配對純度 0.84（解析度 0.4）、0.91 / 0.95 / 0.99（解析度 0.8）。\n來源：results/tables/aim3_exploratory_3b_border_tumour_content.tsv、3c_pairs.tsv、3d_r1_recomputed.tsv、3d_label_match.tsv；docs/stats-audit/round-2.md（A1、A2、A4）。\n問：為什麼不做非配對的 3c？答：那會是新的事後分析，所以婉拒。"),
    ))

    # 17 ----------------------------------------------------------------- ledger
    sl.append(S(
        kind="image_top",
        title=("The hypothesis ledger: nine rows, and in every row mechanism established is NO",
               "假說清單：九列，每一列的「機制已確立」都是「否」"),
        image="f5_e", img_h=4.25,
        alt=("Figure 5 panel E: the hypothesis ledger with status words and the experiment that would test each hypothesis.",
             "圖 5 面板 E：假說清單，含每列狀態用語與可檢驗它的實驗。"),
        bullets=(
            [f"Ledger wording: 3a {v['L_3a']}; 3b, 3c, 3d, H-4 {v['L_3b']}; H-1, H-2, H-3, H-5 {v['L_H-1']}. Each row names the experiment that would test it; none is a result."],
            [f"清單原文：3a {v['L_3a']}；3b、3c、3d、H-4 {v['L_3b']}；H-1、H-2、H-3、H-5 {v['L_H-1']}。每列寫明可檢驗它的實驗；都不是結果。"]),
        footer="aim3",
        say=("This is the hypothesis ledger, the only way Aim three results are allowed to appear. The first four rows are the closed list of exploratory analyses; the last five come from the domain review and are entered as not run, so each idea is on record together with the observation that would falsify it. Every row ends with the same statement, mechanism established: no. The right-hand column names the experiment that could test each hypothesis, such as spatial transcriptomics, multiplex staining or label transfer to an independent atlas. Nothing on this slide is a finding.",
             "這是假說清單，也是 Aim 3 的結果唯一被允許出現的形式。前四列是封閉的探索性分析清單；後五列來自領域審查，記為「未執行」，讓每個想法連同能推翻它的觀察一起留下紀錄。每一列都以同一句話結尾：機制已確立，否。右欄寫出能檢驗各假說的實驗，例如空間轉錄體、多重染色，或把標籤轉移到獨立圖譜。這一頁沒有任何一項是發現。"),
        q=(f"Ledger rows: {v['L_n']} (3a-3d, H-1 to H-5). H-1 fibroblast state replacement vs addition; H-2 SPP1+ as a continuum with a monocyte-derived state; H-3 CD8 composition vs per-cell exhaustion; H-4 author labels as condition-associated states; H-5 tissue architecture as part of the contrast. 'untested' in the figure = 'not run' in the ledger.\nSource: results/tables/aim3_exploratory_hypothesis_ledger.tsv (columns verdict, mechanism_established, what_would_falsify_it, required_validation_experiment); results/summary/aim-3.md.\nQ: Can a ledger row be cited as a result? A: No.",
           f"假說清單共 {v['L_n']} 列（3a\u20133d、H-1 至 H-5）。H-1 纖維母細胞狀態取代或新增；H-2 SPP1+ 為與單核球來源狀態連續的狀態；H-3 CD8 組成改變或每個細胞的耗竭；H-4 作者標籤是與條件相關的狀態；H-5 組織結構是對比的一部分。圖中的「untested」即清單中的「not run」。\n來源：results/tables/aim3_exploratory_hypothesis_ledger.tsv（欄位 verdict、mechanism_established、what_would_falsify_it、required_validation_experiment）；results/summary/aim-3.md。\n問：假說清單的某一列可以當作結果引用嗎？答：不行。"),
    ))

    # 18 ----------------------------------------------------------------- went wrong 1
    sl.append(S(
        kind="table_text",
        tsize=14,
        title=("What went wrong (1): gaps in the plan and in the literature step, found before any outcome",
               "哪裡出了錯（1）：計畫與文獻步驟的缺口，在任何結果之前被找出"),
        table=(
            [["What went wrong", "What caught it", "What changed"],
             ["The literature step never obtained the paper's full text", "Reported only at the end", "All targets are abstract-level; standing rule: ask the PI for the PDF before the planning gate"],
             ["A STOP control (C8) had no numeric detection rule", "Data engineer's first run: 1-UMI default flagged 7 of 22 pairs", "Amendment 1; superseded result kept"],
             ["18 plan gaps (e.g. C2 literal rule fails T cells in ~96 % of synthetic runs)", "Biostatistician's plan audit", "Amendment 2, before any real-data script ran"],
             ["20 code defects (9 Major, 11 Minor), e.g. a trap gate that ignored test failures", "Code audit before the first run", "Fixed; gate now checks exit status and code hash"]],
            [["哪裡出了錯", "誰抓到的", "改了什麼"],
             ["文獻步驟從未取得該論文的全文", "直到最後才被回報", "所有標的都是摘要層級；常設規則：規劃關卡之前先向 PI 索取 PDF"],
             ["一個 STOP 對照（C8）沒有數值偵測規則", "資料工程師第一次執行：「1 UMI」預設值標出 22 對中的 7 對", "修訂 1；保留被取代的結果"],
             ["18 處計畫缺口（例如 C2 字面規則在約 96 % 的合成資料中讓 T 細胞失敗）", "生物統計師的計畫稽核", "修訂 2，在任何腳本跑真實資料之前"],
             ["20 個程式缺陷（9 個 Major、11 個 Minor），例如忽略測試失敗的陷阱測試關卡", "第一次執行前的程式稽核", "已修正；關卡現在檢查結束碼與程式雜湊值"]],
            [3.6, 3.2, 3.9]),
        bullets=(
            ["Consequence of the first row: a target that \u201cfails\u201d is evidence about the data, the labels, or our reading of the paper."],
            ["第一列的後果：一個「失敗」的標的，說明的是資料、標籤，或我們對論文的解讀。"]),
        footer="id",
        say=("This is the point of the example, so it gets two slides. The first failure was in the literature step: the agent never obtained the paper's full text, and said so only at the end, after the plan had been built and audited on that basis. So every target is an abstract-level statement, and the standing rule is to ask the PI for the PDF before the planning gate. Then a stop control, C8, had no numeric rule. Then the audit found eighteen plan gaps and twenty code defects. All of these were found and fixed before any real outcome was read.",
             "這是這個示範的重點，所以用兩頁。第一個失誤出在文獻步驟：代理人從未取得這篇論文的全文，直到最後才說明，而那時計畫已經以此為基礎建立並稽核完畢。所以每個標的都只是摘要層級的陳述，常設規則是：在規劃關卡之前，先向 PI 索取 PDF。接著，一個停止對照 C8 沒有數值規則。再來，稽核找出十八處計畫缺口與二十個程式缺陷。這些全都在讀到任何真實結果之前被找出並修正。"),
        q=("Trap gate = a gate that refuses to write verdicts unless required trap tests pass; the defective version could be satisfied by a committed status file. Major/Minor = audit severity labels. Fail-open lookups = a control lookup that returns 'pass' when its table is missing.\nOther defects: family-p loop let an untested target move another's q across 0.05; sibling sets included Unknown pseudobulks. C7 literal rule could not detect a 1.5-fold arm gain.\nSource: REPORT.md section 6 items 1-4; docs/stats-audit/plan-amendment-1.md, plan-amendment-2.md; notebook/LAB-NOTEBOOK.md (full-text rule entry).\nQ: Were these found by the pipeline's own outputs? A: No; by audit and independent recomputation.",
           "陷阱測試關卡（trap gate）＝必要的陷阱測試未通過就拒絕寫出判定的關卡；有缺陷的版本可以被一個已提交的狀態檔騙過。Major/Minor＝稽核嚴重度標籤。Fail-open 查詢＝資料表缺失時反而回傳「通過」的對照查詢。\n其他缺陷：家族 p 迴圈讓未檢定的標的把另一個標的的 q 推過 0.05；手足集合納入了 Unknown pseudobulk。C7 的字面規則偵測不到 1.5 倍的染色體臂增益。\n來源：REPORT.md 第 6 節第 1\u20134 項；docs/stats-audit/plan-amendment-1.md、plan-amendment-2.md；notebook/LAB-NOTEBOOK.md（全文規則那一則）。\n問：這些是靠流程自己的輸出發現的嗎？答：不是；靠稽核與獨立重算。"),
    ))

    # 19 ----------------------------------------------------------------- went wrong 2
    sl.append(S(
        kind="table_text",
        tsize=14,
        title=("What went wrong (2): defects found only by independent checking, and our own slips",
               "哪裡出了錯（2）：只有獨立檢查才發現的缺陷，以及我們自己的疏失"),
        table=(
            [["What went wrong", "What caught it", "What changed"],
             ["Blinding breach: the C3 annex's n_cells column is an R1 numerator; the auditor saw it before proposing amendment 3", "The auditor's own disclosure", "Recorded in the amendment, scorecard notes, summaries and report"],
             ["Count-model intervals 5\u201330 times too narrow (wrong quasi-binomial scale)", "Independent recomputation", "Fixed and re-run; verdict-neutral"],
             ["Aim-3c permutation p on the wrong scale", "Round-2 audit", "Blanked; not reported"],
             ["One orchestrator commit swept in an agent's in-progress edits under a figures message", "Notebook review", "History not rewritten; rule: no commit while an agent edits"]],
            [["哪裡出了錯", "誰抓到的", "改了什麼"],
             ["盲性遭破壞：C3 附錄的 n_cells 欄位其實是 R1 的分子數；稽核者在提出修訂 3 之前就看到了", "稽核者自己的揭露", "已記錄在修訂、計分卡註記、摘要與報告中"],
             ["計數模型的區間窄了 5\u201330 倍（準二項尺度用錯）", "獨立重算", "已修正並重跑；不影響判定"],
             ["Aim 3c 的置換 p 用錯尺度", "第二輪稽核", "已留白；不報告"],
             ["協調者的一次提交，把代理人編輯到一半的內容，放在圖表的提交訊息之下", "筆記本檢視", "不改寫歷史；規則：代理人編輯時不提交"]],
            [4.0, 2.7, 4.0]),
        bullets=(
            ["None of the last three was visible from the pipeline's own outputs. The blinding breach is why every R1 row carries a disclosure."],
            ["後三項都無法從流程自己的輸出看出來。盲性遭破壞，正是每一列 R1 都帶有揭露註記的原因。"]),
        footer="id",
        say=("The second slide of failures is about things the pipeline could not see in its own outputs. A blinding breach: a table built for an ambient-RNA check contains, by construction, myofibroblast counts, which are the numerator of target R1. The auditor read it and saw partial outcome knowledge before proposing amendment three, and said so. The count-model intervals were five to thirty times too narrow, found only by recomputing independently. A permutation p-value was on the wrong scale and was blanked. And one orchestrator commit swept in half-finished edits, so history labels them wrongly. We record that, rather than rewrite history.",
             "第二頁的失誤，是流程從自己的輸出看不到的事。一是盲性遭破壞：為環境 RNA 檢查而建的表，依構造就含有肌纖維母細胞的計數，而那正是標的 R1 的分子數。稽核者在提出修訂三之前讀了它，等於知道了部分結果，並且主動說出來。二是計數模型的區間窄了五到三十倍，只有獨立重算才發現。三是有一個置換 p 值的尺度用錯，已被留白。四是協調者的一次提交，把做到一半的編輯一起帶了進去，所以歷史紀錄的標籤是錯的。我們選擇記錄下來，而不是改寫歷史。"),
        q=("Quasi-binomial scale = dispersion parameter of the co-primary count model; for R4 the wrong interval excluded zero. 3c permutation null drew score levels while the statistic is a tumour-minus-normal difference.\nThe orchestrator had not read the C3 table; the domain expert read it after the outcome. Commit ddbeb74 contains in-progress edits made with git add -A.\nSource: REPORT.md section 6 items 6-8; docs/stats-audit/c6-stop-assessment.md section 0; round-1.md (Major 2); round-2.md (A1); notebook/LAB-NOTEBOOK.md (figures-and-legends entry).\nQ: Did any of these change a verdict? A: No verdict, label or ledger outcome changed.",
           "準二項尺度（quasi-binomial scale）＝共同主要計數模型的離散度參數；錯誤的區間在 R4 上把零排除在外。3c 的置換虛無分布抽的是分數水準，而統計量是腫瘤減正常的差值。\n協調者沒有讀過 C3 的表；領域專家是在結果出來之後才讀。提交 ddbeb74 含有以 git add -A 帶入的編輯中內容。\n來源：REPORT.md 第 6 節第 6\u20138 項；docs/stats-audit/c6-stop-assessment.md 第 0 節；round-1.md（Major 2）；round-2.md（A1）；notebook/LAB-NOTEBOOK.md（圖表與圖說那一則）。\n問：其中有哪一項改變了判定嗎？答：沒有任何判定、標籤或假說清單結果被改變。"),
    ))

    # 20 ----------------------------------------------------------------- what held
    sl.append(S(
        kind="bullets_big",
        title=("What held up: independent recomputation matched, and the pre-registered file stayed clean",
               "什麼經得起檢驗：獨立重算完全吻合，預先註冊的檔案保持乾淨"),
        bullets=(
            ["Independent recomputation matched the pipeline: composition 0 of 39 fields mismatched; SPP1 log2 fold change exact; BH q values identical.",
             f"The plan's named deliverable, reproduction_scorecard.tsv, holds only \u201cnot issued (C6 STOP)\u201d in all {v['repro_rows']} rows; deviation labels live in their own file.",
             "Five of the domain brief's positive controls were recovered cleanly.",
             "The study did not fail. It stopped, by design, and says so."],
            ["獨立重算與流程完全吻合：組成分析 39 個欄位 0 個不符；SPP1 log2 倍數變化完全一致；BH q 值相同。",
             f"計畫指定的交付檔 reproduction_scorecard.tsv，全部 {v['repro_rows']} 列都只寫「not issued (C6 STOP)」；偏離標籤放在各自的檔案。",
             "領域簡報中的五個陽性對照乾淨地復現。",
             "這個研究沒有失敗。它依設計停止了，並且如實說明。"]),
        footer="id",
        say=("Against that list of failures, here is what held. When the audit recomputed the composition and expression results independently, they matched the pipeline: zero mismatches in thirty-nine composition fields, an exact match for the SPP1 fold change, and identical adjusted q values. The deliverable the plan had named, the reproduction scorecard, was kept free of post-data verdicts, with all thirty rows reading not issued. Five of the domain expert's positive controls came out cleanly. The study did not fail. It stopped by design, and it says so in plain words.",
             "對照前面那串失誤，這裡是經得起檢驗的部分。稽核獨立重算組成與表現量結果時，與流程完全吻合：三十九個組成欄位沒有任何不符，SPP1 倍數變化完全一致，校正後的 q 值也相同。計畫指定的交付檔，也就是預先註冊的計分卡（reproduction_scorecard），沒有被放進任何事後判定，三十列全都寫著「未發出」。領域專家的五個陽性對照乾淨地復現。這個研究沒有失敗；它依設計停止，並且用白話說清楚。"),
        q=("BH = Benjamini-Hochberg false-discovery-rate adjustment. 'Positive controls recovered' = domain-review controls 1, 3, 4, 6, 7 (control 8, tip-like EC, came out backwards; control 9 is at a ceiling).\nSource: REPORT.md section 6 closing paragraph; docs/stats-audit/round-1.md and round-2.md (independent recomputation logs under qc/stats-audit/); results/tables/reproduction_scorecard.tsv; docs/domain-review.md.\nQ: Why trust an audit by the same team? A: The auditor is a separate role with its own scripts that recompute from raw pseudobulks; the PI gates each stage.\nQ: Is 'did not fail' spin? A: The pre-registered control did fail its rule; what did not fail is the process.",
           "BH＝Benjamini-Hochberg 錯誤發現率校正。「陽性對照復現」＝領域審查的對照 1、3、4、6、7（對照 8 tip-like EC 結果相反；對照 9 已達天花板）。\n來源：REPORT.md 第 6 節結尾段；docs/stats-audit/round-1.md 與 round-2.md（獨立重算紀錄在 qc/stats-audit/）；results/tables/reproduction_scorecard.tsv；docs/domain-review.md。\n問：同一個團隊的稽核可信嗎？答：稽核者是獨立角色，用自己的腳本從原始 pseudobulk 重算；PI 把關每一階段。\n問：「沒有失敗」是不是粉飾？答：預先註冊的對照確實沒通過它的規則；沒有失敗的是流程。"),
    ))

    # 21 ----------------------------------------------------------------- may / may not
    sl.append(S(
        kind="two_col",
        title=("What may and may not be said, from the domain review",
               "可以說與不可以說的話（出自領域審查）"),
        left=("May be said (as a deviation analysis, A3)", "可以說（作為偏離分析 A3）",
              ["Terminal-colonocyte markers were lower in tumour in every usable pair (8 of 8).",
               "Tumour stroma showed higher expression of all five CAF-activation genes.",
               "Tumour stroma was dominated by a state essentially absent from matched normal (0\u20134 cells per sample).",
               "Regulatory T cells were a higher fraction of T cells in tumour in all ten pairs.",
               "Stress scores were lower, not higher, in tumour."],
              ["每一對可評估配對中，結腸細胞標記在腫瘤都較低（8 對全部）。",
               "腫瘤基質中，五個 CAF 活化基因全部表現較高。",
               "腫瘤基質由一個在配對正常組織中幾乎不存在的狀態主導（每個樣本 0\u20134 個細胞）。",
               "十對中，調節性 T 細胞在腫瘤中佔 T 細胞的比例全部較高。",
               "壓力分數在腫瘤中是較低，不是較高。"]),
        right=("Must not be written", "不可以寫",
               ["\u201cReproduced\u201d without \u201cdeviation analysis (A3)\u201d, or a count of reproduced targets.",
                "Any SPP1 fold-change magnitude; any claim that a cell population grew in number.",
                "\u201cSPP1+ macrophages are not enriched\u201d or \u201cR4 failed\u201d.",
                "\u201cTip-like endothelial cells are depleted\u201d; any M1/M2 phrasing.",
                "KUL3 as \u201creplication\u201d; any SMC\u2013KUL3 difference attributed to biology; any mechanism."],
               ["沒有附上「偏離分析（A3）」的「再現」，或「再現了幾項」的計數。",
                "任何 SPP1 倍數變化的大小；任何「某細胞族群數量增加了」的說法。",
                "「SPP1+ 巨噬細胞沒有富集」或「R4 失敗」。",
                "「tip-like 內皮細胞被耗竭」；任何 M1/M2 說法。",
                "把 KUL3 說成「複製研究（replication）」；把 SMC 與 KUL3 的差異歸因於生物學；任何機制。"]),
        footer="a3",
        say=("This slide is the most reusable one: plain sentences the report may say, and sentences it must not. On the left, supported statements, each carrying the deviation-analysis qualifier. For example, tumour stroma showed higher expression of all five pre-specified CAF-activation genes. On the right, the forbidden ones. Never say reproduced without the qualifier deviation analysis, A3, never quote an SPP1 fold change, never call R4 a failure, never call the second cohort a replication, and never state a mechanism. A few more are hypotheses only, such as CD8 cells being individually more exhausted.",
             "這是最能重複使用的一頁：報告可以說的白話句子，與絕對不可以說的句子。左邊是有支持的陳述，每一句都帶有偏離分析的限定。例如：腫瘤基質中，五個預先指定的 CAF 活化基因全部表現較高。右邊是禁止的說法：沒有 A3 限定就不能說「再現」、不能引用任何 SPP1 倍數變化、不能把 R4 說成失敗、不能把第二個世代稱為複製研究（replication）、也不能陳述任何機制。另有幾句只能當假說，例如 CD8 細胞個別更耗竭。"),
        q=("Source: docs/domain-review.md, 'What may and may not be said' (19 numbered sentences: nine may be said, three hypothesis only, seven must not be written); claims-to-evidence map in manuscript/claims.md.\nHypothesis only: myofibroblast, SPP1+ and Treg abundances co-vary; fibroblast state replacement vs addition; CD8 cells individually more exhausted.\nAlso forbidden: any claim about cell numbers per unit tissue, co-localisation or interaction, causal or prognostic statements, 'tissue handling did not differ'.\nQ: Why so strict? A: Because the pre-registered result is 'not issued'; no post-data result may read as a pre-registered one.",
           "來源：docs/domain-review.md「What may and may not be said」（共 19 句：9 句可說、3 句僅為假說、7 句不可寫）；主張與證據對照表 manuscript/claims.md。\n僅為假說：肌纖維母細胞、SPP1+ 與 Treg 的豐度共變；纖維母細胞狀態是取代或新增；CD8 細胞個別更耗竭。\n同樣禁止：任何關於單位組織內細胞數的宣稱、共定位或交互作用、因果或預後陳述，以及「組織處理沒有差異」。\n問：為什麼這麼嚴格？答：因為預先註冊的結果是「未發出判定」；任何事後的結果都不能讀起來像預先註冊的。"),
    ))

    # 22 ----------------------------------------------------------------- limitations
    sl.append(S(
        kind="bullets_big",
        title=("Limitations: abstract-level targets, circular labels, and small n",
               "限制：摘要層級的標的、循環的標籤，以及很小的 n"),
        bullets=(
            ["**Abstract-level targets:** the paper's full text was never obtained; R1\u2013R12 are our reading of its abstract.",
             "**Annotation circularity:** labels were derived with tumour and normal clustered together, so a condition-associated label yields a contrast by construction.",
             "**One-arm floors:** where a label or transcript is absent from one arm, the size is set by a correction, so only direction is stated.",
             f"**Small n:** {v['c6_decl']} discovery pairs; the smallest attainable exact p is {v['R7_pex']}. The cohorts differ in country, centre, handling and batch, so nothing is pooled.",
             "Fractions are of recovered cells, and unmeasured clinical confounders (stage, MSI, sex, age, how normal mucosa was sampled) are in neither table."],
            ["**摘要層級的標的：**從未取得論文全文；R1\u2013R12 是我們對其摘要的解讀。",
             "**註解循環性：**標籤是把腫瘤與正常細胞一起分群得到的，所以與條件相關的標籤，依構造就會產生對比。",
             "**單一組別的地板效應：**標籤或轉錄本在某一組完全缺席時，大小由校正項決定，因此只陳述方向。",
             f"**n 很小：**探索世代 {v['c6_decl']} 對；可達到的最小精確 p 為 {v['R7_pex']}。兩個世代在國家、中心、處理與批次上都不同，所以不合併。",
             "比例是回收到的細胞的比例；未測量的臨床干擾因子（分期、MSI、性別、年齡、正常黏膜如何取樣）不在任何一份註解表中。"]),
        footer="id",
        say=("The main limitations. The targets are abstract-level, because the full text was never obtained. The author labels were derived from these same cells with tumour and normal clustered together, so a condition-associated label produces a composition contrast by construction; myofibroblasts, nearly absent in normal tissue, are the clearest case. Where a label or transcript is absent from one arm, the size comes from a correction term, so we state direction only. There are only ten pairs in the discovery cohort. And clinical confounders such as stage, microsatellite status and how the normal mucosa was sampled are in neither annotation table.",
             "主要的限制如下。標的是摘要層級，因為從未取得全文。作者的標籤是由這批細胞、把腫瘤與正常一起分群得到的，所以與條件相關的標籤，依構造就會產生組成對比；在正常組織幾乎不存在的肌纖維母細胞是最明顯的例子。當某個標籤或轉錄本在其中一組完全缺席時，大小來自校正項，所以我們只陳述方向。探索世代只有十對。而分期、微衛星狀態，以及正常黏膜如何取樣這類臨床干擾因子，都不在任何一份註解表中。"),
        q=("MSI = microsatellite instability. Other limitations: inherited QC (cells filtered by the authors cannot reappear; no per-cell doublet scores); dissociation stress can be flagged but not excluded (at n = 10 no interval can sit inside +/-0.25 z); two frozen gene lists and three domain premises (endothelial taxonomy, pericryptal myofibroblasts, plasma-cell isotypes) rest on unverified references; C7 is an expression surrogate, not copy-number inference.\nWhat would change the conclusions: the full text; a third cohort with harmonised annotation or label transfer to an independent atlas; ambient correction on raw matrices; deeper myeloid recovery; protein or spatial confirmation. Nothing in these data changes the pre-registered result.\nSource: REPORT.md section 7.",
           "MSI＝微衛星不穩定。其他限制：繼承的品質管制（作者已濾掉的細胞無法重現；沒有逐細胞的雙細胞分數）；解離壓力只能標記、無法排除（n = 10 時，任何區間都無法落在 \u00b10.25 z 之內）；兩份凍結的基因清單與三項領域前提（內皮細胞分類、隱窩周圍肌纖維母細胞、漿細胞同型）依賴未經查證的參考文獻；C7 是表現量代理指標，不是拷貝數推論。\n什麼會改變結論：取得全文；具有一致註解的第三個世代，或把標籤轉移到獨立圖譜；在原始矩陣上做環境校正；更深的骨髓系回收；蛋白質或空間資料的確認。這些資料中沒有任何東西能改變預先註冊的結果。\n來源：REPORT.md 第 7 節。"),
    ))

    # 23 ----------------------------------------------------------------- reproduce
    sl.append(S(
        kind="code",
        title=("How to reproduce: five make targets, and one script that exits with code 4 by design",
               "如何重現：五個 make 目標，以及一支依設計以結束碼 4 結束的腳本"),
        code=["make verify-raw   # raw data vs manifest",
              "make data         # scripts 01-09",
              "make test         # tests + trap status",
              "make analysis     # scripts 10-39",
              "make figures      # figures/scripts",
              "make gates        # recompute G1-G5",
              "make slides       # this deck"],
        bullets=(
            ["**analysis/10_aim1_controls_c2_c6.py exits with code 4 by design:** \u201cpre-registered STOP at C6, deviation analysis permitted\u201d. The Makefile accepts that one code from that one script and labels every later output -A3; any other non-zero code aborts.",
             "Run make test before make analysis. One machine, 2 cores, about 8 GB RAM; Aims 1\u20132 take minutes."],
            ["**analysis/10_aim1_controls_c2_c6.py 依設計以結束碼 4 結束：**「預先註冊的 STOP 在 C6，允許偏離分析」。Makefile 只接受該腳本的這一個結束碼，並把之後所有輸出標為 -A3；其他非零結束碼一律中止。",
             "先跑 make test 再跑 make analysis。一台機器、2 核心、約 8 GB 記憶體；Aims 1\u20132 只需數分鐘。"]),
        footer="id",
        say=("Everything regenerates from the command line. Verify the raw data against its manifest, build the data, run the test suite, run the analysis, build the figures, and recompute the gates. One detail matters: the first Aim one script exits with code four, deliberately, meaning the pre-registered stop fired and a deviation analysis is permitted. The Makefile treats that single code from that single script as non-fatal, and labels every later output with the A3 suffix. Any other non-zero code aborts. Test must run before analysis, because the verdict scripts refuse to write anything unless the trap tests pass.",
             "所有東西都能從命令列重新產生：依清單核對原始資料、建立資料、跑測試套件、跑分析、產生圖表，再重新計算關卡。有一個細節很重要：Aim 1 的第一支腳本會刻意以結束碼 4 結束，意思是預先註冊的停止已觸發、允許做偏離分析。Makefile 只把「那一支腳本的這一個結束碼」視為非致命，並把之後所有輸出都標上 A3 後綴；其他任何非零結束碼都會中止。測試必須先於分析執行，因為若陷阱測試沒通過，判定腳本拒絕寫出任何東西。"),
        q=("Environment: environment.yml (conda, Python only). Seed 20240101 throughout. Exit code 3 = STOP under both rules and aborts. Peak memory 2.65 GB in the h5ad build (4 min 16 s); Aims 1-2 6.8 min; Aim 3 1.8 min.\nThis deck: make slides (runs slides/build_deck.py then slides/export.sh).\nSource: REPORT.md section 8; Makefile; analysis/10_aim1_controls_c2_c6.py.\nQ: Why is a non-zero exit acceptable? A: Because the stop is the designed, pre-registered outcome; swallowing every error would not be.\nQ: Does the Makefile need R? A: No, Python only.",
           "環境：environment.yml（conda，只用 Python）。全程種子 20240101。結束碼 3＝兩種規則下都停止，會中止。h5ad 建置的記憶體峰值 2.65 GB（4 分 16 秒）；Aims 1\u20132 約 6.8 分鐘；Aim 3 約 1.8 分鐘。\n本簡報：make slides（先執行 slides/build_deck.py，再執行 slides/export.sh）。\n來源：REPORT.md 第 8 節；Makefile；analysis/10_aim1_controls_c2_c6.py。\n問：為什麼接受非零結束碼？答：因為停止是設計好的、預先註冊的結果；吞掉所有錯誤才是不對的。\n問：Makefile 需要 R 嗎？答：不需要，只用 Python。"),
    ))

    # 24 ----------------------------------------------------------------- where everything is
    sl.append(S(
        kind="table_text",
        title=("Where everything is: report, figures, interactive page, audits",
               "所有東西在哪裡：報告、圖、互動頁面、稽核"),
        table=(
            [["What", "Where (relative to the repository root)"],
             ["Full report (English / Traditional Chinese)", "REPORT.md / REPORT.zh-TW.md"],
             ["Figures 1\u20135 and their legends", "figures/output/, figures/legends.md"],
             ["Interactive results page (download and open locally)", "interactive/crc-lee2020-results.html"],
             ["Statistical audits and the C6 stop assessment", "docs/stats-audit/ (round-1.md, round-2.md, c6-stop-assessment.md)"],
             ["Claim-to-evidence map; result tables", "manuscript/claims.md; results/tables/"]],
            [["內容", "位置（相對於儲存庫根目錄）"],
             ["完整報告（英文／繁體中文）", "REPORT.md / REPORT.zh-TW.md"],
             ["圖 1\u20135 與圖說", "figures/output/、figures/legends.md"],
             ["互動結果頁面（下載後在本機開啟）", "interactive/crc-lee2020-results.html"],
             ["統計稽核與 C6 停止評估", "docs/stats-audit/（round-1.md、round-2.md、c6-stop-assessment.md）"],
             ["主張與證據對照表；結果表格", "manuscript/claims.md；results/tables/"]],
            [4.6, 6.4]),
        bullets=(
            ["GitHub shows the interactive HTML as source text; download it and open it in a browser."],
            ["GitHub 會把互動 HTML 顯示成原始碼；請下載後用瀏覽器開啟。"]),
        footer="id",
        say=("Everything is in the repository. The full report exists in English and Traditional Chinese, and every claim sentence maps to a row in the claim-to-evidence file. The five figures and their legends are in the figures folder. The interactive page lets you browse the results; note that GitHub shows an HTML file as source, so download it and open it in a browser. The two audit rounds, and the assessment written when the stop fired, are in the stats-audit folder. Each number on these slides comes from a table under results, and the deck is rebuilt by one script.",
             "所有東西都在儲存庫裡。完整報告有英文與繁體中文兩個版本，報告中的每一句主張，都對應主張與證據對照檔中的一列。五張圖與圖說在 figures 資料夾。互動頁面讓你瀏覽結果；請注意 GitHub 會把 HTML 檔顯示成原始碼，所以請下載後用瀏覽器開啟。兩輪稽核，以及停止觸發時寫的評估，都在 stats-audit 資料夾。這些投影片上的每個數字，都來自 results 底下的表格，而整份簡報由一支腳本重建。"),
        q=("Other places: PROJECT.md (decision log, gates), notebook/LAB-NOTEBOOK.md (timeline), docs/study-plan.md (frozen plan), docs/domain-review.md, results/RESULTS-SUMMARY.md and results/summary/aim-1.md to aim-3.md (generated, no typed numbers).\nQ: How was this deck checked? A: Rendered to images in both languages and inspected; see slides/qc-log.md. The human visual check is pending.\nQ: Where is the code for the figures? A: figures/scripts/fig*.py.",
           "其他位置：PROJECT.md（決策紀錄、關卡）、notebook/LAB-NOTEBOOK.md（時間軸）、docs/study-plan.md（凍結計畫）、docs/domain-review.md、results/RESULTS-SUMMARY.md 與 results/summary/aim-1.md 至 aim-3.md（自動產生，沒有手打的數字）。\n問：這份簡報如何檢查？答：兩種語言都轉成圖片逐頁檢視；見 slides/qc-log.md。人工視覺檢查尚待進行。\n問：圖的程式碼在哪裡？答：figures/scripts/fig*.py。"),
    ))

    # 25 ----------------------------------------------------------------- closing
    sl.append(S(
        kind="closing",
        title=("Take-away: pre-registration, gates and honest negative results",
               "帶走的重點：預先註冊、關卡，與誠實的負面結果"),
        points=[("Pre-registration made the stop binding.", "預先註冊讓停止具有約束力。",
                 "A rule written before the data fired against the team's own expectation, and the result of record stayed \u201cno verdict\u201d.",
                 "一條在資料之前寫下的規則，對團隊自己的預期觸發了，而正式結果仍然是「未發出判定」。"),
                ("Gates and audits found the errors.", "關卡與稽核找出了錯誤。",
                 "Plan gaps, code defects, an interval bug and an invalid p were caught by independent checking, not by the pipeline.",
                 "計畫缺口、程式缺陷、區間錯誤與無效的 p 值，是由獨立檢查找出的，而不是流程本身。"),
                ("A negative result is still a result.", "負面結果仍然是結果。",
                 "Every later number carries its label: deviation analysis (A3), or exploratory, hypothesis only.",
                 "之後的每個數字都帶著它的標籤：偏離分析（A3），或探索性、僅為假說。")],
        callout=("Pre-registered result: STOPPED at positive control C6. No verdict issued.",
                 "預先註冊結果：在陽性對照 C6 處停止，未發出任何判定。"),
        footer="id",
        say=("What should a reader take away? First, pre-registration did its job. A rule written before the data fired against the team's own expectation, and nobody quietly rewrote it: the amendment that followed was made by the PI, tagged, and labelled post-data. Second, gates and independent audits found the real errors, such as plan gaps, code defects, an interval bug and an invalid p-value, none of which the pipeline's own outputs would have shown. Third, an honest negative result is still a result. Every later number carries its label, and the headline stays: stopped at control C6, no verdict issued.",
             "讀者該帶走什麼？第一，預先註冊發揮了作用：一條在資料之前寫下的規則，對團隊自己的預期觸發了，沒有人偷偷改寫它；之後的修訂由 PI 決定、打上標籤，並標示為事後。第二，關卡與獨立稽核找出了真正的錯誤，例如計畫缺口、程式缺陷、區間錯誤與無效的 p 值，這些都是流程自己的輸出看不出來的。第三，誠實的負面結果仍然是結果：之後的每個數字都帶著標籤，而標題結論不變：在對照 C6 處停止，未發出任何判定。"),
        q=("Source: REPORT.md sections 1, 6 and 7; docs/stats-audit/c6-stop-assessment.md.\nQ: What would a different team do? A: Many would quietly relax the bar and report a count of reproduced targets (at best a deviation analysis, A3); here that path was labelled, PI-approved and kept beside the result of record.\nQ: What is the one number to remember? A: 8 of 8 pairs in the right direction, but 9 were needed.\nThanks: the PI, and the audit and domain-review roles whose findings are quoted throughout.",
           "來源：REPORT.md 第 1、6、7 節；docs/stats-audit/c6-stop-assessment.md。\n問：換成別的團隊會怎麼做？答：很多團隊會默默放寬門檻，然後直接報告「再現」的數目（頂多只是偏離分析 A3）；這裡走的是有標籤、經 PI 核准、並與正式結果並列的路。\n問：只記一個數字的話？答：8 對全部方向正確，但需要 9 對。\n致謝：PI，以及稽核與領域審查角色，其發現貫穿全篇引用。"),
    ))
    return sl


# ---------------------------------------------------------------- renderers
def L(pair, i):
    return pair[i]


def new_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def add_title(slide, text, lang, dark=False):
    size = 28 if lang == "en" else 26
    textbox(slide, 0.5, 0.35, SW - 1.0, 1.15, text, size, WHITE if dark else INK, lang, bold=True,
            anchor=MSO_ANCHOR.TOP, space_after=0, name="Title", line=0.95)


def add_footer(slide, kind, lang, idx, total, dark=False):
    i = 0 if lang == "en" else 1
    c = RGBColor(0xC9, 0xD1, 0xD9) if dark else MUTED
    textbox(slide, 0.5, 6.98, SW - 2.0, 0.34, FOOT[kind][i], 12, c, lang, anchor=MSO_ANCHOR.MIDDLE, space_after=0, name="Footer")
    textbox(slide, SW - 1.4, 6.98, 0.9, 0.34, f"{idx} / {total}", 12, c, lang, align=PP_ALIGN.RIGHT,
            anchor=MSO_ANCHOR.MIDDLE, space_after=0, name="Slide number")


def render(slides, lang, outfile):
    i = 0 if lang == "en" else 1
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    cp = prs.core_properties
    cp.author = "bioinfo-research-team"
    cp.last_modified_by = "bioinfo-research-team"
    cp.title = "crc-lee2020 walkthrough (" + ("English" if lang == "en" else "Traditional Chinese") + ")"
    cp.subject = "Worked example of a multi-agent bioinformatics research team"
    cp.keywords = ""
    cp.comments = ""
    import datetime
    cp.created = cp.modified = datetime.datetime(2026, 12, 21, 12, 0, 0)
    cp.revision = 1
    total = len(slides)
    for n, s in enumerate(slides, 1):
        sd = new_slide(prs)
        kind = s["kind"]
        dark = kind in ("title",)
        if dark:
            bg = sd.background.fill
            bg.solid()
            bg.fore_color.rgb = DARK
        title = s["title"][i]
        if kind == "title":
            textbox(sd, 0.9, 1.5, 11.5, 1.7, title, 44, WHITE, lang, bold=True, anchor=MSO_ANCHOR.MIDDLE, name="Title", line=0.95)
            textbox(sd, 0.9, 3.3, 11.5, 1.0, s["sub"][i], 22, RGBColor(0xDD, 0xE3, 0xEA), lang, name="Subtitle")
            callout(sd, 0.9, 4.6, 11.5, 1.0, s["callout"][i], lang, 24, fill=WHITE, line=VERM, bold=True)
            textbox(sd, 0.9, 5.95, 11.5, 0.5, s["small"][i], 16, RGBColor(0xC9, 0xD1, 0xD9), lang, name="Cohorts")
        elif kind == "answer":
            add_title(sd, title, lang)
            tw = (SW - 1.0 - 0.6) / 3
            for k, (big_en, big_zh, sm) in enumerate(s["tiles"]):
                x = 0.5 + k * (tw + 0.3)
                fill = PALE_V if k == 0 else (PALE_B if k == 1 else PALE)
                lc = VERM if k == 0 else (BLUE if k == 1 else MUTED)
                box(sd, x, 1.75, tw, 3.0, fill, lc)
                textbox(sd, x + 0.2, 1.9, tw - 0.4, 1.0, (big_en, big_zh)[i], 40, lc, lang, bold=True, anchor=MSO_ANCHOR.MIDDLE, name="Tile number")
                textbox(sd, x + 0.2, 3.0, tw - 0.4, 1.7, sm[i], 18, INK, lang, name="Tile text")
            callout(sd, 0.5, 5.15, SW - 1.0, 1.35, s["callout"][i], lang, 20, fill=WHITE, line=INK)
        elif kind == "team":
            add_title(sd, title, lang)
            rw = (SW - 1.0 - 3 * 0.12) / 4
            for k, r in enumerate(s["roles"]):
                x = 0.5 + (k % 4) * (rw + 0.12)
                y = 1.55 + (k // 4) * 0.62
                box(sd, x, y, rw, 0.52, PALE_B if k < 7 else PALE_V, BLUE if k < 7 else VERM)
                textbox(sd, x + 0.02, y + 0.01, rw - 0.04, 0.5, r[i], 16, INK, lang, bold=True, align=PP_ALIGN.CENTER,
                        anchor=MSO_ANCHOR.MIDDLE, space_after=0, name="Role")
            gw = (SW - 1.0 - 4 * 0.15) / 5
            for k, (g, lab) in enumerate(s["gates"]):
                x = 0.5 + k * (gw + 0.15)
                passed = k < 2
                box(sd, x, 2.95, gw, 1.05, PALE_B if passed else WHITE, BLUE if passed else RULE)
                textbox(sd, x + 0.05, 2.98, gw - 0.1, 0.5, g + ((" passed" if lang == "en" else " 通過") if passed else ""), 20, BLUE if passed else MUTED, lang, bold=True,
                        align=PP_ALIGN.CENTER, space_after=0, name="Gate")
                textbox(sd, x + 0.05, 3.45, gw - 0.1, 0.5, lab[i], 14, INK, lang, align=PP_ALIGN.CENTER, space_after=0, name="Gate label")
            textbox(sd, 0.5, 4.3, SW - 1.0, 2.55, s["bullets"][i], 18, INK, lang, bullet=True, space_after=8, name="Body")
        elif kind in ("image_side", "image_top"):
            add_title(sd, title, lang)
            path = CROPS / f"{s['image']}.png"
            if kind == "image_side":
                iw = s["img_w"]
                add_picture_fit(sd, path, 0.5, 1.55, iw, 5.3, "left", s["alt"][i])
                tx = 0.5 + iw + 0.35
                textbox(sd, tx, 1.6, SW - 0.5 - tx, 5.2, s["bullets"][i], 18, INK, lang, bullet=True, space_after=10, name="Body")
            else:
                ih = s["img_h"]
                add_picture_fit(sd, path, 0.5, 1.5, SW - 1.0, ih, "center", s["alt"][i])
                textbox(sd, 0.5, 1.5 + ih + 0.12, SW - 1.0, 6.9 - (1.5 + ih + 0.12), s["bullets"][i], 18, INK, lang,
                        bullet=True, space_after=6, name="Body")
        elif kind == "table_text":
            add_title(sd, title, lang)
            rows = s["table"][i]
            col_w = s["table"][2]
            nrows = len(rows)
            gt = add_table(sd, 0.5, 1.6, SW - 1.0, rows, col_w, lang, size=s.get('tsize', 16))
            ty = 1.6 + gt.est_height + 0.35
            textbox(sd, 0.5, ty, SW - 1.0, 6.9 - ty, s["bullets"][i], 18, INK, lang, bullet=True, space_after=8, name="Body")
        elif kind == "bullets_big":
            add_title(sd, title, lang)
            textbox(sd, 0.7, 1.7, SW - 1.4, 5.1, s["bullets"][i], 20, INK, lang, bullet=True, space_after=14, name="Body")
        elif kind == "two_col":
            add_title(sd, title, lang)
            cw = (SW - 1.0 - 0.4) / 2
            for k, key in enumerate(("left", "right")):
                head = s[key][2 * 0 + i]
                items = s[key][2 + i]
                x = 0.5 + k * (cw + 0.4)
                fill, lc = (PALE_B, BLUE) if k == 0 else (PALE_V, VERM)
                box(sd, x, 1.6, cw, 5.2, fill, lc)
                textbox(sd, x + 0.2, 1.68, cw - 0.4, 0.5, head, 20, lc, lang, bold=True, space_after=0, name="Column head")
                textbox(sd, x + 0.2, 2.25, cw - 0.4, 4.5, items, 18, INK, lang, bullet=True, space_after=8, name="Column body")
        elif kind == "code":
            add_title(sd, title, lang)
            box(sd, 0.5, 1.6, 6.0, 3.6, DARK, None)
            tb = textbox(sd, 0.7, 1.75, 5.7, 3.3, s["code"], 16, WHITE, lang, space_after=6, name="Commands")
            for par in tb.text_frame.paragraphs:
                for r in par.runs:
                    r.font.name = "Courier New"
                    ea = r._r.get_or_add_rPr().find(qn("a:ea"))
                    ea.set("typeface", "Courier New")
            textbox(sd, 6.9, 1.6, SW - 7.4, 5.2, s["bullets"][i], 18, INK, lang, bullet=True, space_after=10, name="Body")
        elif kind == "closing":
            add_title(sd, title, lang)
            for k, (h_en, h_zh, b_en, b_zh) in enumerate(s["points"]):
                y = 1.55 + k * 1.4
                box(sd, 0.5, y, SW - 1.0, 1.28, PALE if k != 0 else PALE_V, RULE if k else VERM)
                textbox(sd, 0.7, y + 0.06, SW - 1.4, 0.45, (h_en, h_zh)[i], 20, INK, lang, bold=True, space_after=0, name="Point")
                textbox(sd, 0.7, y + 0.52, SW - 1.4, 0.72, (b_en, b_zh)[i], 18, INK, lang, space_after=0, name="Point text")
            callout(sd, 0.5, 5.85, SW - 1.0, 0.95, s["callout"][i], lang, 22, fill=WHITE, line=INK, bold=True)
        else:
            raise ValueError(kind)
        add_footer(sd, s["footer"], lang, n, total, dark)
        sd.notes_slide.notes_text_frame.text = s["say"][i] + "\n" + SEP + "\n" + s["q"][i]
    prs.save(outfile)
    return prs



# ---------------------------------------------------------------- README pages (same content structure)
def write_readmes(slides):
    n = len(slides)
    nn = len(str(n)) if n >= 10 else 1
    pad = max(2, len(str(n)))
    for lang, i, fname, other, imgdir, ext in (("en", 0, "README.md", "README.zh-TW.md", "en", "en"),
                                               ("zh", 1, "README.zh-TW.md", "README.md", "zh-TW", "zh-TW")):
        L = []
        if lang == "en":
            L += ["# crc-lee2020 walkthrough slides", "",
                  "*繁體中文版本：[README.zh-TW.md](README.zh-TW.md)*", "",
                  f"This page shows the {n}-slide walkthrough deck of the `crc-lee2020` worked example slide by slide. "
                  "The example is a patient-level re-analysis of a public colorectal-cancer single-cell study (Lee et al. 2020, "
                  "[PMID 32451460](https://pubmed.ncbi.nlm.nih.gov/32451460/); cohorts SMC = GSE132465 and KUL3 = GSE144735), "
                  "run end to end by a team of AI agents with defined roles under a pre-registered plan. "
                  "The point is the process, not the biology: what a pre-registered, audited pipeline does when its own rules fire against it. "
                  "Each slide below is followed by what the presenter says; the speaker notes of the .pptx also hold the material for questions.", "",
                  "> **Pre-registered result: STOPPED at positive control C6. No verdict issued.**  ",
                  f"> All {V['c6_used']} usable matched pairs went in the expected direction (exact one-sided sign test p = {V['c6_p']}), "
                  f"but the frozen rule required at least {V['c6_need']} usable pairs. "
                  "Everything else in the deck is a post-data deviation analysis (A3) chosen by the PI after the stop, or exploratory, and never replaces this result.", "",
                  "**Files**", "",
                  "- Slides: [English .pptx](crc-lee2020_walkthrough.en.pptx) \u00b7 [English .pdf](crc-lee2020_walkthrough.en.pdf) \u00b7 "
                  "[Traditional Chinese .pptx](crc-lee2020_walkthrough.zh-TW.pptx) \u00b7 [Traditional Chinese .pdf](crc-lee2020_walkthrough.zh-TW.pdf)",
                  "- Full report: [REPORT.md](../REPORT.md) (Traditional Chinese: [REPORT.zh-TW.md](../REPORT.zh-TW.md))",
                  "- Interactive results page: [interactive/crc-lee2020-results.html](../interactive/crc-lee2020-results.html) "
                  "(download the file and open it locally in a browser; GitHub shows HTML as source text)",
                  "- Figures: [figures/output/](../figures/output/) with [legends](../figures/legends.md)",
                  "- Audits: [round 1](../docs/stats-audit/round-1.md), [round 2](../docs/stats-audit/round-2.md), "
                  "[C6 stop assessment](../docs/stats-audit/c6-stop-assessment.md); claim-to-evidence map: [manuscript/claims.md](../manuscript/claims.md)",
                  "- Rebuild: `make slides` (runs `slides/build_deck.py` and `slides/export.sh`); visual QA record: [qc-log.md](qc-log.md)", "",
                  "---", ""]
        else:
            L += ["# crc-lee2020 簡報導覽", "",
                  "*English version: [README.md](README.md)*", "",
                  f"本頁逐張呈現 `crc-lee2020` 示範專案的 {n} 張導覽簡報。這個示範專案以病人為單位，重新分析一份公開的大腸癌單細胞研究"
                  "（Lee et al. 2020，[PMID 32451460](https://pubmed.ncbi.nlm.nih.gov/32451460/)；資料集 SMC = GSE132465、KUL3 = GSE144735），"
                  "由一支角色分明的 AI 代理人團隊，在預先註冊的計畫下從頭做到尾。重點在流程而不是生物學：一條預先註冊、經過稽核的分析流程，"
                  "當它自己的規則對自己觸發時，會發生什麼事。每張投影片下方是講者要說的話；.pptx 的備忘稿另有供答詢使用的補充資料。", "",
                  "> **預先註冊結果：在陽性對照 C6 處停止，未發出任何判定。**  ",
                  f"> {V['c6_used']} 對可評估配對全部方向正確（精確單尾符號檢定 p = {V['c6_p']}），"
                  f"但凍結的規則要求至少 {V['c6_need']} 對可評估配對。"
                  "簡報其餘內容，若非 PI 在停止後選擇的事後偏離分析（A3），就是探索性分析，絕不取代這個結果。", "",
                  "**檔案**", "",
                  "- 簡報：[繁體中文 .pptx](crc-lee2020_walkthrough.zh-TW.pptx) \u00b7 [繁體中文 .pdf](crc-lee2020_walkthrough.zh-TW.pdf) \u00b7 "
                  "[English .pptx](crc-lee2020_walkthrough.en.pptx) \u00b7 [English .pdf](crc-lee2020_walkthrough.en.pdf)",
                  "- 完整報告：[REPORT.zh-TW.md](../REPORT.zh-TW.md)（英文版：[REPORT.md](../REPORT.md)）",
                  "- 互動結果頁面：[interactive/crc-lee2020-results.html](../interactive/crc-lee2020-results.html)"
                  "（請下載後在本機用瀏覽器開啟；GitHub 會把 HTML 顯示成原始碼）",
                  "- 圖：[figures/output/](../figures/output/)，圖說見 [legends](../figures/legends.md)",
                  "- 稽核：[第 1 輪](../docs/stats-audit/round-1.md)、[第 2 輪](../docs/stats-audit/round-2.md)、"
                  "[C6 停止評估](../docs/stats-audit/c6-stop-assessment.md)；主張與證據對照表：[manuscript/claims.md](../manuscript/claims.md)",
                  "- 重建：`make slides`（執行 `slides/build_deck.py` 與 `slides/export.sh`）；視覺檢查紀錄：[qc-log.md](qc-log.md)", "",
                  "---", ""]
        for k, sd in enumerate(slides, 1):
            title = sd["title"][i]
            say = sd["say"][i].strip()
            L += [f"### {k}. {title}", "", f"![slide {k}](img/{imgdir}/slide-{k:0{pad}d}.png)", "", say, ""]
        L += ["---", "",
              "Each slide carries a footer stating that the pre-registered result is a stop at control C6 and that what is shown is a "
              "post-data deviation analysis (A3) or exploratory; speaker notes (what to say, then questions and sources) are inside the .pptx files."
              if lang == "en" else
              "每張結果頁的頁尾都標明：預先註冊的結果是在對照 C6 處停止，而本頁所示是事後偏離分析（A3）或探索性分析；備忘稿（先是講稿，再是答詢資料與來源）在 .pptx 檔內。", ""]
        (OUT / fname).write_text("\n".join(L), encoding="utf-8")

# ---------------------------------------------------------------- lints (wording rules, note lengths)
BANNED_EN = [r"\bconfirmed\b", r"\bvalidated\b", r"\bproved\b", r"\bsignifican", r"\bexpansion\b", r"\bexpand"]
BANNED_ZH = ["證實", "驗證", "證明", "顯著", "擴增", "擴張"]


def lint(slides):
    problems = []
    for n, s in enumerate(slides, 1):
        for i, lang in enumerate(("en", "zh")):
            texts = []

            def collect(x):
                if isinstance(x, str):
                    texts.append(x)
                elif isinstance(x, (list, tuple)):
                    for y in x:
                        collect(y)
                elif isinstance(x, dict):
                    for y in x.values():
                        collect(y)

            # collect language-specific strings: pairs are (en, zh)
            def pick(x):
                if isinstance(x, tuple) and len(x) == 2 and all(isinstance(y, (str, list)) for y in x):
                    collect(x[i])
                elif isinstance(x, tuple) and len(x) == 3 and isinstance(x[2], list) and isinstance(x[0], str):
                    # two_col: (head_en, head_zh, items_en, items_zh) has 4; handled below
                    collect(x)
                elif isinstance(x, (list, tuple)):
                    for y in x:
                        pick(y)
                elif isinstance(x, dict):
                    for k, y in x.items():
                        if k in ("kind", "image", "footer", "img_w", "img_h", "code", "roles", "gates"):
                            continue
                        pick(y)
                elif isinstance(x, str):
                    collect(x)

            for k in ("title", "sub", "callout", "small", "say", "q", "bullets", "alt"):
                if k in s:
                    pick(s[k])
            if s["kind"] == "table_text":
                collect(s["table"][i])
            if s["kind"] == "two_col":
                for key in ("left",):   # the right column quotes forbidden phrases on purpose
                    collect(s[key][i])
                    collect(s[key][2 + i])
            if s["kind"] == "answer":
                for t in s["tiles"]:
                    collect(t[i])
                    collect(t[2][i])
            if s["kind"] == "closing":
                for p in s["points"]:
                    collect(p[i])
                    collect(p[2 + i])
            blob_pars = [p for t in texts for p in t.split("\n")]
            for p in blob_pars:
                lo = p.lower()
                if lang == "en":
                    for pat in BANNED_EN:
                        if re.search(pat, lo):
                            problems.append((n, lang, "banned", pat, p[:80]))
                    if re.search(r"\breproduced\b", lo):
                        if "deviation analysis" not in lo or "a3" not in lo:
                            problems.append((n, lang, "reproduced without deviation analysis (A3)", "", p[:100]))
                    if "replicat" in lo and not re.search(r"\bnot\b|\bnever\b|\bno\b", lo):
                        problems.append((n, lang, "replication without negation", "", p[:100]))
                    if re.search(r"spp1[^.]*(?<![a-z])\d+(\.\d+)?\s*-?fold", lo):
                        problems.append((n, lang, "SPP1 fold change", "", p[:100]))
                else:
                    for w in BANNED_ZH:
                        if w in p:
                            problems.append((n, lang, "banned", w, p[:60]))
                    if "再現" in p and ("偏離分析" not in p or "A3" not in p):
                        problems.append((n, lang, "再現 without 偏離分析 (A3)", "", p[:80]))
                    if "重複驗證" in p and not re.search("不是|不能|絕不|不", p):
                        problems.append((n, lang, "replication without negation", "", p[:80]))
            say = s["say"][i]
            if lang == "en":
                nw = len(say.split())
                if not 60 <= nw <= 150:
                    problems.append((n, lang, "say length (words)", nw, ""))
            else:
                nc = len(re.findall(r"[\u4e00-\u9fff]", say))
                if not 100 <= nc <= 250:
                    problems.append((n, lang, "say length (CJK chars)", nc, ""))
    return problems


if __name__ == "__main__":
    make_crops()
    slides = build_slides()
    probs = lint(slides)
    for p in probs:
        print("LINT", p)
    if probs and "--strict" in sys.argv:
        sys.exit(1)
    render(slides, "en", OUT / "crc-lee2020_walkthrough.en.pptx")
    render(slides, "zh", OUT / "crc-lee2020_walkthrough.zh-TW.pptx")
    write_readmes(slides)
    print(f"built {len(slides)} slides x 2 languages; lint findings: {len(probs)}")
