# usage: python3 build_dr_pptx.py <example|blank> <recalculated tracker.xlsx> <out.pptx>
import sys, json, re
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string as CI
from pptx_common import *
from pptx_common import prs, PAGE
import dr_data as D

MODE, XL, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
EX = MODE == "example"
RNG = json.load(open(XL + ".ranges.json"))
wb = load_workbook(XL, data_only=True); P = wb["PPT_보고자료"]
UP, DOWN = rgb("C00000"), rgb("1E7B34")
PAL = ["185FA5", "E46C0A", "1E7B34", "7F6084", "C00000", "4BACC6", "9E9E9E", "F2C14E", "0C447C", "A9D18E"]
SIGC = {"▲ 상승": ("F8D7DA", "C00000"), "▼ 하락": ("D4EDDA", "1E7B34")}
STS = {"Close": "D9D9D9", "분석중": "FFF3CD", "Open": "F8D7DA", "대책중": "FCE4D6", "모니터링": "D6E4F0"}
LX, RX, HW = Inches(0.4), Inches(0.4) + Inches(6.1) + Inches(0.33), Inches(6.1)

def sval(v):
    if v is None: return ""
    if isinstance(v, float): return f"{v:.2f}"
    return str(v)
def grid(key, cols=None, raw=False):
    a, b = RNG[key].split(":")
    m1, m2 = re.match(r"([A-Z]+)(\d+)", a), re.match(r"([A-Z]+)(\d+)", b)
    c1, r1, c2, r2 = CI(m1[1]), int(m1[2]), CI(m2[1]), int(m2[2])
    cs = cols or list(range(c1, c2 + 1))
    return [[(P.cell(r, c).value if raw else sval(P.cell(r, c).value)) for c in cs] for r in range(r1, r2 + 1)]
def cellv(key):
    v = P[RNG[key]].value
    return "" if v is None else str(v)
def T(key, ph):
    return cellv(key) if EX else f"(Excel PPT_보고자료 {ph} 제목 붙여넣기)"
def blankify(rows, keep_cols=()):
    if EX: return rows
    return [rows[0]] + [[(v if j in keep_cols else "") for j, v in enumerate(r)] for r in rows[1:]]
def num(s):
    try: return float(s)
    except: return None
def note(no): return f"Excel 'PPT_보고자료' 장표 {no} 블록 : 노란 제목 칸 복사 → 제목에 Ctrl+Shift+V / 표 범위 복사 → 이 장표 표의 모든 셀 드래그 선택 → Ctrl+V / 차트 : 우클릭 → 데이터 편집 → A1 → Ctrl+V"

# 1 표지 ---------------------------------------------------------------
s = prs.slides.add_slide(BL); PAGE[0] += 1
box(s, Inches(0), Inches(0), prs.slide_width, prs.slide_height, NAVY)
tf = textbox(s, Inches(1.0), Inches(2.3), Inches(11.33), Inches(1.6), MSO_ANCHOR.MIDDLE)
para(tf, f"{D.PRODUCT} {D.SITE} {D.LAYER}", 32, WHITE, bold=True, align=PP_ALIGN.CENTER, first=True)
para(tf, "DR 주간 Monitoring 보고", 32, WHITE, bold=True, align=PP_ALIGN.CENTER, space=4)
tf = textbox(s, Inches(1.0), Inches(4.3), Inches(11.33), Inches(1.0))
para(tf, cellv("t1") if EX else "WOO (MM/DD~MM/DD)", 16, rgb("CADCFC"), align=PP_ALIGN.CENTER, first=True)
para(tf, "Stack Layer 모듈  |  모듈장 OOO", 14, rgb("CADCFC"), align=PP_ALIGN.CENTER, space=6)
s.notes_slide.notes_text_frame.text = note("①")

# 2 요약 ---------------------------------------------------------------
s = new_slide(T("t2", "②"), note("②"))
cards = grid("cards")
if not EX: cards = [cards[0], ["OO%", "+O.OO%p", "O step", "O step", "O 건"], ["", "", "", "", ""]]
tb = table(s, LX, Inches(1.45), Inches(12.53), [1] * 5, cards, row_h=0.42, font=11)
tb.rows[1].height = Inches(0.62)
for j in range(5):
    set_cell(tb, 1, j, fill="F7FAFD", color=UP if j in (1, 2, 3) else BLUE, bold=True, size=22)
    set_cell(tb, 2, j, fill="F7FAFD", color=GRAY, size=10)
heading(s, LX, Inches(3.05), HW, "금주 주요 변동 (vs 전주)")
heading(s, RX, Inches(3.05), HW, "issue 현황 및 차주 계획")
mv = blankify(grid("moves"))
tb = table(s, LX, Inches(3.6), HW, [0.75, 1.9, 1.75, 1.7], mv, row_h=0.82, font=9, aligns=["c", "l", "l", "l"])
tb.rows[0].height = Inches(0.36)
for i in range(1, len(mv)):
    if mv[i][0] in SIGC: set_cell(tb, i, 0, fill=SIGC[mv[i][0]][0], color=SIGC[mv[i][0]][1], bold=True)
    set_cell(tb, i, 1, bold=True)
iss = blankify(grid("issues2", cols=[2, 3, 4]), keep_cols=(0,))
tb = table(s, RX, Inches(3.6), HW, [1.55, 0.6, 3.95], iss, row_h=0.55, font=9, aligns=["l", "c", "l"])
tb.rows[0].height = Inches(0.36)
for i in range(1, len(iss)): set_cell(tb, i, 0, bold=True, color=NAVY, fill="E6F1FB")
if len(iss) > 5: set_cell(tb, 5, 2, color=BLUE)

# 3 step DR 총괄 -------------------------------------------------------
s = new_slide(T("t3", "③"), note("③"))
r3 = [x for i, x in enumerate(grid("s3")) if i == 0 or x[0]]; r3 = blankify(r3, keep_cols=(0, 1, 2, 3)) if not EX else r3
tb = table(s, LX, Inches(1.5), Inches(12.53), [0.65, 1.75, 0.65, 0.65, 0.7, 0.7, 0.85, 0.85, 0.75, 0.8, 1.75, 1.45], r3, row_h=0.46, font=10,
           aligns=["c", "l"] + ["c"] * 8 + ["c", "c"])
for i in range(1, len(r3)):
    if i == len(r3) - 1:
        for j in range(12): set_cell(tb, i, j, fill="DDEBF7", bold=True)
    v = r3[i][8]
    if v: set_cell(tb, i, 8, color=UP if v.startswith("+") and v != "+0.00" else (DOWN if v.startswith("-") else None), bold=True)
    if r3[i][9] in SIGC: set_cell(tb, i, 9, fill=SIGC[r3[i][9]][0], color=SIGC[r3[i][9]][1], bold=True)
    cur, ucl = num(r3[i][7]), num(r3[i][3])
    if cur is not None and ucl is not None and cur > ucl and i < len(r3) - 1: set_cell(tb, i, 7, fill="F8D7DA", color=UP, bold=True)
    if i < len(r3) - 1: set_cell(tb, i, 10, color=BLUE)
t = textbox(s, LX, Inches(6.85), Inches(12.5), Inches(0.3))
para(t, "※ DR = 세부 defect rate 합 (%) · 판정 : Δ ≥ 0.05%p & 전주 대비 ≥ 20% → ▲ 상승 · 빨간 칸 = UCL 초과", 9, GRAY, first=True)

# 4 총 DR 추이 ---------------------------------------------------------
s = new_slide(T("t4", "④"), note("④"))
c4 = grid("c4", raw=True)
keep = [j for j, h in enumerate(c4[0]) if j == 0 or h]
c4 = [[r[j] for j in keep] for r in c4]
cd = CategoryChartData(); cd.categories = [str(r[0]) for r in c4[1:]]
for j in range(1, len(c4[0])):
    cd.add_series(str(c4[0][j]), [(r[j] if isinstance(r[j], (int, float)) else None) for r in c4[1:]] if EX else [None] * (len(c4) - 1))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, LX, Inches(1.5), Inches(12.53), Inches(5.4), cd)
ch = gf.chart; style_chart(ch, 10); ch.legend.position = XL_LEGEND_POSITION.RIGHT
pl = ch.plots[0]; pl.gap_width = 40; pl.overlap = 100
for k, ser in enumerate(pl.series): ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(PAL[k])
va = ch.value_axis; va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = rgb("E5E5E5")
va.tick_labels.number_format = "0.0"; va.tick_labels.number_format_is_linked = False

# 5 heat map -----------------------------------------------------------
s = new_slide(T("t5", "⑤"), note("⑤"))
r5 = [x for i, x in enumerate(grid("s5")) if i == 0 or x[0]]; r5 = blankify(r5, keep_cols=(0, 1, 2, 3)) if not EX else r5
tb = table(s, LX, Inches(1.5), Inches(12.53), [0.7, 1.85, 0.7, 0.7] + [0.75] * 8 + [0.95], r5, row_h=0.5, font=10, aligns=["c", "l"] + ["c"] * 11)
for i in range(1, len(r5)):
    tg, uc = num(r5[i][2]), num(r5[i][3])
    for j in range(4, 12):
        v = num(r5[i][j])
        if v is None or tg is None: continue
        set_cell(tb, i, j, fill="F8D7DA" if v > uc else ("FFF3CD" if v > tg else "D4EDDA"), color=UP if v > uc else None, bold=v > uc)
    tr = r5[i][12]
    if tr: set_cell(tb, i, 12, color=UP if "상승" in tr else (DOWN if "하락" in tr else GRAY), bold=True)
ly = Inches(6.75); lx = LX
for lab, c in [("target 이하", "D4EDDA"), ("target 초과 ~ UCL", "FFF3CD"), ("UCL 초과", "F8D7DA")]:
    box(s, lx, ly + Inches(0.07), Inches(0.3), Inches(0.18), rgb(c), LINE)
    t = textbox(s, lx + Inches(0.35), ly, Inches(1.8), Inches(0.3)); para(t, lab, 9, GRAY, first=True); lx += Inches(2.0)
t = textbox(s, lx, ly, Inches(6), Inches(0.3)); para(t, "8주 추세 : 금주 vs 3주 전 ±0.05%p 기준", 9, GRAY, first=True)

# 6 Top5 ---------------------------------------------------------------
s = new_slide(T("t6", "⑥"), note("⑥"))
heading(s, LX, Inches(1.5), HW, "▲ 상승 Top 5"); heading(s, RX, Inches(1.5), HW, "▼ 하락 Top 5")
for X, tk, ck, col in [(LX, "s6u", "c6u", UP), (RX, "s6d", "c6d", DOWN)]:
    rows = blankify(grid(tk))
    tb = table(s, X, Inches(2.1), HW, [0.55, 1.75, 0.75, 0.75, 0.85, 1.45], rows, row_h=0.4, font=10, aligns=["c", "l", "c", "c", "c", "c"])
    for i in range(1, len(rows)): set_cell(tb, i, 4, color=col, bold=True)
    cr = grid(ck, raw=True)
    cd = CategoryChartData(); cd.categories = [str(r[0] or "") for r in cr[1:]]
    cd.add_series("Δ (%p)", [(r[1] if isinstance(r[1], (int, float)) else None) for r in cr[1:]] if EX else [None] * 5)
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, X, Inches(4.7), HW, Inches(2.3), cd)
    ch = gf.chart; style_chart(ch, 9, legend=False); chart_title(ch, "Δ (%p)", 10)
    pl = ch.plots[0]; pl.gap_width = 50; pl.has_data_labels = True; pl.data_labels.font.size = Pt(9)
    pl.data_labels.number_format = "+0.00;-0.00"; pl.data_labels.number_format_is_linked = False
    pl.series[0].format.fill.solid(); pl.series[0].format.fill.fore_color.rgb = col
    ch.category_axis.reverse_order = True; ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False

# 7 deep-dive ----------------------------------------------------------
s = new_slide([cellv("t7a"), cellv("t7b")] if EX else ["(Excel PPT_보고자료 ⑦ 제목 1줄 붙여넣기)", "(제목 2줄 붙여넣기)"], note("⑦") + " · Issue 선택은 Excel ⑦ 블록 노란 칸 드롭다운")
heading(s, LX, Inches(1.5), HW, "세부 defect WoW 및 추이")
heading(s, RX, Inches(1.5), HW, "원인 분석 (RCA) 요약")
r7 = blankify(grid("s7"))
tb = table(s, LX, Inches(2.05), HW, [1.3, 0.7, 0.7, 0.7, 0.7, 0.75, 0.65, 0.6], r7, row_h=0.33, font=9)
for i in range(1, len(r7)):
    v = r7[i][5]
    if v: set_cell(tb, i, 5, color=UP if v.startswith("+") and v != "+0.00" else (DOWN if v.startswith("-") else None), bold=True)
    cur, ucl = num(r7[i][4]), num(r7[i][7])
    if cur is not None and ucl is not None and cur > ucl: set_cell(tb, i, 4, fill="F8D7DA", color=UP, bold=True)
c7 = grid("c7", raw=True)
cd = CategoryChartData(); cd.categories = [str(r[0]) for r in c7[1:]]
nser = 0
for j in range(1, len(c7[0])):
    if c7[0][j] or not EX:
        cd.add_series(str(c7[0][j] or f"[defect {j}]"), [(r[j] if isinstance(r[j], (int, float)) else None) for r in c7[1:]] if EX else [None] * 12); nser += 1
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, LX, Inches(4.5), HW, Inches(2.5), cd)
ch = gf.chart; style_chart(ch, 8); chart_title(ch, "세부 defect 구성 (최근 12주, %)", 9); ch.legend.position = XL_LEGEND_POSITION.RIGHT
pl = ch.plots[0]; pl.gap_width = 45; pl.overlap = 100
for k, ser in enumerate(pl.series): ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(["C00000", "185FA5", "9E9E9E", "F2C14E", "1E7B34", "7F6084"][k % 6])
ch.value_axis.major_gridlines.format.line.color.rgb = rgb("E5E5E5")
rr = grid("r7", cols=[11, 12]); rr = blankify(rr, keep_cols=(0,))
tb = table(s, RX, Inches(2.05), HW, [1.35, 4.75], rr, row_h=0.49, font=9, aligns=["c", "l"])
for i in range(1, len(rr)):
    set_cell(tb, i, 0, fill="E6F1FB", color=NAVY, bold=True)
    if rr[i][0] == "Root cause": set_cell(tb, i, 1, bold=True, color=UP)

# 8 issue 현황 ---------------------------------------------------------
s = new_slide(T("t8", "⑧"), note("⑧"))
r8 = blankify(grid("s8"))
tb = table(s, LX, Inches(1.5), Inches(12.53), [0.75, 1.3, 0.6, 1.1, 0.85, 3.6, 2.4, 0.8, 0.6], r8, row_h=0.48, font=9, aligns=["c", "c", "c", "c", "c", "l", "l", "c", "c"])
for i in range(1, len(r8)):
    if r8[i][7] in STS: set_cell(tb, i, 7, fill=STS[r8[i][7]], bold=True)
    if r8[i][4] == "계측 기인": set_cell(tb, i, 4, color=rgb("7F6084"), bold=True)
    if r8[i][7] == "Close":
        for j in (0, 1, 2, 3, 5, 6): set_cell(tb, i, j, color=GRAY)

# 9 appendix -----------------------------------------------------------
s = new_slide("[Appendix] step 별 세부 defect 구성 추이 (보고 주차 상위 5 + 기타)", "Excel Step_Trend 시트 : 그래프 9개를 Ctrl+클릭으로 모두 선택 → Ctrl+C → 이 장표에 Ctrl+V (기존 그래프 삭제 후)")
if EX:
    W = D.CUR; ws_ = list(range(W - 11, W + 1)); cw, chh = Inches(4.05), Inches(1.75)
    for i, (code, name, own, tgt, ucl, defs) in enumerate(D.STEPS):
        cd = CategoryChartData(); cd.categories = [D.lbl(w) for w in ws_]
        top = sorted([n for n, *_ in defs], key=lambda n: -D.RATES[(code, n)][W])[:5]
        for n in top: cd.add_series(n, [D.RATES[(code, n)][w] for w in ws_])
        cd.add_series("기타", [round(max(0, D.step_dr(code, w) - sum(D.RATES[(code, n)][w] for n in top)), 3) for w in ws_])
        X = LX + (cw + Inches(0.19)) * (i % 3); Y = Inches(1.45) + (chh + Inches(0.08)) * (i // 3)
        gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, X, Y, cw, chh, cd)
        ch = gf.chart; style_chart(ch, 7); chart_title(ch, f"{code} {name}", 8); ch.legend.position = XL_LEGEND_POSITION.RIGHT
        pl = ch.plots[0]; pl.gap_width = 40; pl.overlap = 100
        for k, ser in enumerate(pl.series): ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(PAL[k] if k < 5 else "BFBFBF")
        ch.value_axis.major_gridlines.format.line.color.rgb = rgb("EEEEEE"); ch.value_axis.tick_labels.font.size = Pt(7)
        ch.category_axis.tick_labels.font.size = Pt(7); tick_skip(ch, 3)
else:
    vbox(s, LX, Inches(1.5), Inches(12.53), Inches(5.4), "Excel Step_Trend 그래프 9개 (Ctrl+클릭 선택 → 복사 → 붙여넣기)")

# 10 rule --------------------------------------------------------------
s = new_slide("[Appendix] DR 정의 · 판정 기준 · 주간 운영 rule", "운영 rule (고정). 판정 기준 수치는 Excel 설정 시트에서 조정.")
heading(s, LX, Inches(1.5), HW, "DR 정의 및 판정 기준"); heading(s, RX, Inches(1.5), HW, "주간 운영 rule")
rows = [["항목", "정의 / 기준"], ["DR (step)", "해당 MI 계측 step 세부 defect rate 합 (%)"], ["총 DR", "stack layer 9개 step DR 합"],
        ["▲ 상승 / ▼ 하락", "step Δ ≥ 0.05%p (defect 0.03%p) & 전주 대비 ≥ 20%"], ["UCL 초과", "금주 rate > step / defect 별 UCL"],
        ["연속 상승", "전주 대비 상승 3주 연속 → issue 후보"], ["주요 기여 defect", "step Δ 방향으로 가장 크게 변한 defect · 기여율 = defect Δ ÷ step Δ"],
        ["issue close", "3주 연속 target 이하 확인 후 close"]]
table(s, LX, Inches(2.1), HW, [1.7, 4.4], rows, row_h=0.5, font=10, aligns=["c", "l"])
subs = [("1. 월 오전 : 전주 data 입력 (step 담당)", "Weekly_DR 세부 defect rate 입력 → 보고 주차 자동 적용", "월 오후 모듈장 WoW · Issue 후보 확인 → 담당 배정"),
        ("2. 월~화 : 상승 defect 분석 (계측 이상 먼저)", "real 이면 Issue_Log 등록 · RCA 요약 기록", "상세 RCA 는 issue 별 Word 보고서"),
        ("3. 수 : 업무보고 제출", "PPT_보고자료 제목 · 표 · 차트 데이터 그대로 붙여넣기", "4주 이상 지속 issue → Action Item 과제 승격")]
for q, (a, b_, c) in enumerate(subs): sub3(s, RX, Inches(2.1) + Inches(0.95) * q, HW, a, b_, c)
fy = Inches(5.2); flow = ["월 오전\nDR 입력", "월 오후\nWoW·후보 확인", "월~화\n원인 분석", "화\nIssue·RCA 갱신", "수\n업무보고"]
fw, fg = Inches(1.05), Inches(0.21)
for q, t_ in enumerate(flow):
    x = RX + (fw + fg) * q
    b = box(s, x, fy, fw, Inches(0.8), LIGHT if q < 4 else rgb("FFF3CD"), BLUE if q < 4 else rgb("E0A800"), MSO_SHAPE.ROUNDED_RECTANGLE)
    for z, line in enumerate(t_.split("\n")): para(b.text_frame, line, 9, NAVY, bold=(z == 0), align=PP_ALIGN.CENTER, first=(z == 0))
    if q < 4:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x + fw + Inches(0.02), fy + Inches(0.3), fg - Inches(0.04), Inches(0.2))
        a.fill.solid(); a.fill.fore_color.rgb = LINE; a.line.fill.background()
save(OUT); print("saved", OUT)
