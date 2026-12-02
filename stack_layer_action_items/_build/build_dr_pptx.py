import sys
from pptx_common import *
from pptx_common import prs, PAGE
import dr_data as D

MODE, OUT = sys.argv[1], sys.argv[2]
EX = MODE == "example"
W = D.CUR
UP, DOWN = rgb("C00000"), rgb("1E7B34")
TA_S, TA_D, TREL = 0.05, 0.03, 0.2
PAL = ["185FA5", "E46C0A", "1E7B34", "7F6084", "C00000", "4BACC6", "9E9E9E", "F2C14E", "0C447C"]

def judge(c, p, thr):
    d = c - p
    if d >= thr and (p == 0 or d / p >= TREL): return "▲ 상승"
    if d <= -thr and p and -d / p >= TREL: return "▼ 하락"
    return "- 유지"
ST = []
for code, name, own, tgt, ucl, defs in D.STEPS:
    dr = {w: D.step_dr(code, w) for w in range(1, W + 1)}
    dd = [(n, D.RATES[(code, n)][W - 1], D.RATES[(code, n)][W]) for n, *_ in defs]
    delta = dr[W] - dr[W - 1]
    top = max(dd, key=lambda x: (x[2] - x[1]) if delta >= 0 else -(x[2] - x[1]))
    iss = [i[0] for i in D.ISSUES if i[2] == code and i[12] != "Close"]
    ST.append(dict(code=code, name=name, tgt=tgt, ucl=ucl, dr=dr, dd=dd, delta=delta, j=judge(dr[W], dr[W - 1], TA_S),
                   top=top, iss=iss, defs=defs, own=own))
TOTAL = {w: round(sum(s["dr"][w] for s in ST), 3) for w in range(1, W + 1)}
tot_d = TOTAL[W] - TOTAL[W - 1]
n_up = sum(1 for s in ST if s["j"] == "▲ 상승"); n_ucl = sum(1 for s in ST if s["dr"][W] > s["ucl"])
alld = [(s["code"], n, p, c, c - p) for s in ST for (n, p, c) in s["dd"]]
top_up = sorted([x for x in alld if x[4] > 0], key=lambda x: -x[4])[:5]
top_dn = sorted([x for x in alld if x[4] < 0], key=lambda x: x[4])[:5]
iss_by = {(i[2], i[3]): i[0] for i in D.ISSUES if i[12] != "Close"}
open_iss = [i for i in D.ISSUES if i[12] != "Close"]
LX, RX, HW = Inches(0.4), Inches(0.4) + Inches(6.1) + Inches(0.33), Inches(6.1)
WK = f"W{W:02d}" if EX else "WOO"; PWK = f"W{W-1:02d}" if EX else "WOO"
def f2(v): return f"{v:.2f}"
def sd(v): return f"{v:+.2f}"

# 1 표지 ------------------------------------------------------------
s = prs.slides.add_slide(BL); PAGE[0] += 1
box(s, Inches(0), Inches(0), prs.slide_width, prs.slide_height, NAVY)
tf = textbox(s, Inches(1.0), Inches(2.3), Inches(11.33), Inches(1.6), MSO_ANCHOR.MIDDLE)
para(tf, f"{D.PRODUCT} {D.SITE} {D.LAYER}", 32, WHITE, bold=True, align=PP_ALIGN.CENTER, first=True)
para(tf, "DR 주간 Monitoring 보고", 32, WHITE, bold=True, align=PP_ALIGN.CENTER, space=4)
tf = textbox(s, Inches(1.0), Inches(4.3), Inches(11.33), Inches(1.0))
para(tf, f"{WK} ({D.wk_start(W):%m/%d}~{D.wk_start(W)+__import__('datetime').timedelta(days=6):%m/%d})" if EX else "WOO (MM/DD~MM/DD)", 16, rgb("CADCFC"), align=PP_ALIGN.CENTER, first=True)
para(tf, "Stack Layer 모듈  |  모듈장 OOO", 14, rgb("CADCFC"), align=PP_ALIGN.CENTER, space=6)

# 2 Summary ---------------------------------------------------------
s = new_slide([f"{WK} {D.LAYER} 총 DR {f2(TOTAL[W])}% ({sd(tot_d)}%p) —> SAT nonwet 급증 TCB #3 온도 offset 추정,",
               "Final foreign 계측 recipe 기인 원복"] if EX else [f"WOO {D.LAYER} 총 DR OO% (+O.OO%p) —> [주요 상승 step · 원인]", "[계측 기인 / 기타 변동]"],
              "요약 장표. 상단 숫자 4개 → 좌측 금주 변동 2건 → 우측 issue · 차주 계획. 수치는 Excel WoW_분석/Dashboard 기준.")
cards = [("총 DR", f"{f2(TOTAL[W])}%" if EX else "OO%", f"전주 {f2(TOTAL[W-1])}%" if EX else "전주 OO%", BLUE),
         ("Δ WoW", f"{sd(tot_d)}%p" if EX else "+O.OO%p", "금주 - 전주", UP),
         ("▲ 상승 step", f"{n_up}" if EX else "O", "판정 기준 : Δ≥0.05%p & ≥20%", UP),
         ("UCL 초과", f"{n_ucl}" if EX else "O", "step DR 기준", UP),
         ("Open issue", f"{len(open_iss)}" if EX else "O", "신규 2 · 지속 3" if EX else "신규 O · 지속 O", NAVY)]
cw = Inches(2.35); g = (Inches(12.53) - cw * 5) / 4
for j, (h, big, sub, col) in enumerate(cards):
    x = LX + (cw + g) * j
    b = box(s, x, Inches(1.5), cw, Inches(1.25), rgb("F7FAFD"), rgb("D6E4F0"), MSO_SHAPE.ROUNDED_RECTANGLE); b.adjustments[0] = 0.08
    para(b.text_frame, h, 11, GRAY, bold=True, align=PP_ALIGN.CENTER, first=True)
    para(b.text_frame, big, 26, col, bold=True, align=PP_ALIGN.CENTER)
    para(b.text_frame, sub, 9, GRAY, align=PP_ALIGN.CENTER)
heading(s, LX, Inches(3.0), HW, f"금주 주요 변동 (vs {PWK})")
heading(s, RX, Inches(3.0), HW, "issue 현황 및 차주 계획")
if EX:
    s6 = ST[5]; s9 = ST[8]; s2 = ST[1]
    L = [("1. MI06 SAT DR 0.91 → 1.33% (+0.43%p, UCL 초과)", "nonwet 0.33 → 0.71% (+0.38%p) : step 상승분의 89% 기여", "TCB #3 W21 PM 후 stage 온도 offset -4℃ 추정 (ISS-06)"),
         ("2. MI09 Final DR 0.42 → 0.51% (+0.09%p)", "foreign 0.09 → 0.21% : review 결과 real 18%", "insp recipe threshold 변경 overkill → 원복 완료 (ISS-07)"),
         ("3. 하락 : MI03 die_crack -0.05%p", "DOE feed speed 조건 적용 효과 (AI-03 연계)", "4주 평균 대비 감소 추세 유지")]
    R = [("1. 신규 issue 2건 등록 (ISS-06 · 07)", "SAT nonwet : #3 offset 보정 완료 · W21~22 lot 재검 (W23)", "계측 기인 foreign : recipe 변경 사전 overkill 검증 절차화"),
         ("2. 지속 F/U : MI02 residue 3주 연속 상승 (0.22%)", "debond laser 출력 저하 추정 : log 분석 중 (ISS-05)", "AI-06 MTBF 과제 연계 대책 (출력 interlock)"),
         ("3. 차주 계획", "nonwet #3 보정 효과 확인 / edge_cr 반등 원인 (평탄도)", "W23 보고 시 효과 확인 결과 보고")]
else:
    L = [(f"{k}. [step] DR OO → OO% (+O.OO%p)", "[세부 defect] OO → OO% : 기여 OO%", "[원인 / 추정 원인] (ISS-OO)") for k in (1, 2, 3)]
    R = [(f"{k}. [issue / 계획]", "[부연] : [부연]", "[결과 / 일정]") for k in (1, 2, 3)]
for q, (a, b_, c) in enumerate(L): sub3(s, LX, Inches(3.6) + Inches(1.15) * q, HW, a, b_, c)
for q, (a, b_, c) in enumerate(R): sub3(s, RX, Inches(3.6) + Inches(1.15) * q, HW, a, b_, c)

# 3 Step DR 총괄표 --------------------------------------------------
s = new_slide(f"step DR 총괄 ({WK} vs {PWK}) —> ▲ 상승 {n_up} step (MI06 SAT · MI09 Final), UCL 초과 {n_ucl} step" if EX else "step DR 총괄 (WOO vs WOO) —> ▲ 상승 O step, UCL 초과 O step",
              "step DR 총괄표. 빨간 칸 = UCL 초과, Δ 빨강 = 상승 / 초록 = 하락. 주요 기여 = step Δ 방향으로 가장 크게 변한 세부 defect.")
wks = list(range(W - 4, W + 1)) if EX else []
hd = ["Step", "MI 계측 step", "Target"] + ([f"W{w:02d}" for w in wks] if EX else ["W-4", "W-3", "W-2", "전주", "금주"]) + ["Δ (%p)", "판정", "주요 기여 defect (Δ)", "연계 Issue"]
rows = [hd]
if EX:
    for x in ST:
        rows.append([x["code"], x["name"], f2(x["tgt"])] + [f2(x["dr"][w]) for w in wks] + [sd(x["delta"]), x["j"],
                    f'{x["top"][0]} ({sd(x["top"][2]-x["top"][1])})', ", ".join(i[-2:] and i.replace("ISS-2027-", "ISS-") for i in x["iss"])])
    rows.append(["TOTAL", f"{D.LAYER} 총 DR", f2(sum(x["tgt"] for x in ST))] + [f2(TOTAL[w]) for w in wks] + [sd(tot_d), judge(TOTAL[W], TOTAL[W-1], TA_S), "", ""])
else:
    for x in ST: rows.append([x["code"], x["name"], "O.OO", "", "", "", "", "", "", "", "", ""])
    rows.append(["TOTAL", f"{D.LAYER} 총 DR", "", "", "", "", "", "", "", "", "", ""])
tb = table(s, LX, Inches(1.5), Inches(12.53), [0.7, 1.7, 0.7, 0.7, 0.7, 0.7, 0.7, 0.8, 0.8, 0.85, 1.9, 1.6], rows, row_h=0.46, font=10,
           aligns=["c", "l"] + ["c"] * 8 + ["c", "l"])
for i in range(1, len(rows)):
    last = i == len(rows) - 1
    if last:
        for j in range(len(hd)): set_cell(tb, i, j, fill=rgb("DDEBF7"), bold=True)
    if not EX: continue
    d = float(rows[i][8]); set_cell(tb, i, 8, color=UP if d > 0 else DOWN, bold=True)
    if rows[i][9] == "▲ 상승": set_cell(tb, i, 9, fill="F8D7DA", color="C00000", bold=True)
    if rows[i][9] == "▼ 하락": set_cell(tb, i, 9, fill="D4EDDA", color="1E7B34", bold=True)
    if not last and ST[i - 1]["dr"][W] > ST[i - 1]["ucl"]: set_cell(tb, i, 7, fill="F8D7DA", color="C00000", bold=True)
    if not last: set_cell(tb, i, 10, color=BLUE)
t = textbox(s, LX, Inches(6.85), Inches(12.5), Inches(0.3))
para(t, "※ DR = 세부 defect rate 합 (%) · 판정 : Δ ≥ 0.05%p & 전주 대비 ≥ 20% → ▲ 상승 · 빨간 칸 = UCL 초과 · 상세 = Excel WoW_분석", 9, GRAY, first=True)

# 4 총 DR 추이 ------------------------------------------------------
s = new_slide(f"{D.LAYER} 총 DR 추이 (step 별 누적) —> {WK} {f2(TOTAL[W])}%, SAT 기여 증가로 연중 최고 수준" if EX else f"{D.LAYER} 총 DR 추이 (step 별 누적) —> [요약 메시지]",
              "총 DR 누적 막대 : 색 = step. 차트 우클릭 → 데이터 편집으로 주차 추가 (Excel Weekly_DR 의 step DR 행 복사).")
cd = CategoryChartData()
weeks = list(range(1, W + 1)) if EX else list(range(1, 13))
cd.categories = [f"W{w:02d}" for w in weeks]
for x in ST:
    cd.add_series(x["code"], [x["dr"][w] for w in weeks] if EX else [x["tgt"] * (0.9 + 0.02 * (w % 4)) for w in weeks])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, LX, Inches(1.5), Inches(12.53), Inches(5.3), cd)
ch = gf.chart; style_chart(ch, 10); ch.legend.position = XL_LEGEND_POSITION.RIGHT
pl = ch.plots[0]; pl.gap_width = 40; pl.overlap = 100
for k, ser in enumerate(pl.series): ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(PAL[k])
va = ch.value_axis; va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = rgb("E5E5E5")
va.tick_labels.number_format = "0.0"; va.tick_labels.number_format_is_linked = False
if EX:
    t = textbox(s, Inches(8.3), Inches(1.45), Inches(3.3), Inches(0.35))
    para(t, f"{WK} 총 DR {f2(TOTAL[W])}% ({sd(tot_d)}%p)", 11, UP, bold=True, align=PP_ALIGN.RIGHT, first=True)

# 5 heat map --------------------------------------------------------
s = new_slide("최근 8주 step DR heat map —> MI06 SAT UCL 초과 진입, MI02 Debond 연속 상승 (target 초과)" if EX else "최근 8주 step DR heat map —> [요약 메시지]",
              "색 기준 : 초록 = target 이하 / 노랑 = target 초과~UCL 이하 / 빨강 = UCL 초과. 셀 색은 직접 수정 가능.")
hw = list(range(W - 7, W + 1)) if EX else []
rows = [["Step", "MI 계측 step", "Target", "UCL"] + ([f"W{w:02d}" for w in hw] if EX else [f"W-{k}" for k in range(7, 0, -1)] + ["금주"]) + ["8주 추세"]]
for x in ST:
    if EX:
        v = [x["dr"][w] for w in hw]
        tr = "↗ 상승" if v[-1] - v[-4] > 0.05 else ("↘ 하락" if v[-1] - v[-4] < -0.05 else "→ 유지")
        rows.append([x["code"], x["name"], f2(x["tgt"]), f2(x["ucl"])] + [f2(a) for a in v] + [tr])
    else:
        rows.append([x["code"], x["name"], "", ""] + [""] * 8 + [""])
tb = table(s, LX, Inches(1.5), Inches(12.53), [0.75, 1.9, 0.7, 0.7] + [0.75] * 8 + [0.95], rows, row_h=0.5, font=10, aligns=["c", "l"] + ["c"] * 11)
if EX:
    for i, x in enumerate(ST, start=1):
        for k, w in enumerate(hw):
            v = x["dr"][w]
            set_cell(tb, i, 4 + k, fill="D4EDDA" if v <= x["tgt"] else ("FFF3CD" if v <= x["ucl"] else "F8D7DA"),
                     color=rgb("C00000") if v > x["ucl"] else None, bold=v > x["ucl"])
        tr = rows[i][-1]
        set_cell(tb, i, 12, color=UP if "상승" in tr else (DOWN if "하락" in tr else GRAY), bold=True)
ly = Inches(6.75); lx = LX
for lab, c in [("target 이하", "D4EDDA"), ("target 초과 ~ UCL", "FFF3CD"), ("UCL 초과", "F8D7DA")]:
    box(s, lx, ly + Inches(0.07), Inches(0.3), Inches(0.18), rgb(c), LINE)
    t = textbox(s, lx + Inches(0.35), ly, Inches(1.8), Inches(0.3)); para(t, lab, 9, GRAY, first=True); lx += Inches(2.0)
t = textbox(s, lx, ly, Inches(6), Inches(0.3)); para(t, "8주 추세 : 금주 vs 3주 전 ±0.05%p 기준", 9, GRAY, first=True)

# 6 Top5 ------------------------------------------------------------
s = new_slide("세부 defect 전주 대비 Top 5 —> 상승 : SAT nonwet · Final foreign · edge_cr / 하락 : die_crack" if EX else "세부 defect 전주 대비 Top 5 —> [상승 / 하락 요약]",
              "세부 defect 단위 상승·하락 Top5. 연계 issue 없는 상승 항목은 차주 재확인 대상.")
heading(s, LX, Inches(1.5), HW, "▲ 상승 Top 5"); heading(s, RX, Inches(1.5), HW, "▼ 하락 Top 5")
for X, lst, col in [(LX, top_up, UP), (RX, top_dn, DOWN)]:
    rows = [["순위", "Step", "Defect", PWK, WK, "Δ (%p)", "연계 Issue"]]
    if EX:
        for k, (c, n, p, cur, d) in enumerate(lst):
            rows.append([k + 1, c, n, f2(p), f2(cur), sd(d), iss_by.get((c, n), "-").replace("ISS-2027-", "ISS-")])
    else:
        for k in range(5): rows.append([k + 1, "", "", "", "", "", ""])
    tb = table(s, X, Inches(2.1), HW, [0.6, 0.8, 1.3, 0.8, 0.8, 0.9, 1.0], rows, row_h=0.4, font=10)
    for i in range(1, len(rows)): set_cell(tb, i, 5, color=col, bold=True)
    cd = CategoryChartData()
    if EX:
        cd.categories = [f"{c} {n}" for c, n, *_ in lst]; cd.add_series("Δ (%p)", [round(d, 3) for *_, d in lst])
    else:
        cd.categories = [f"[defect {k}]" for k in range(1, 6)]; cd.add_series("Δ (%p)", [0.3, 0.2, 0.1, 0.05, 0.03] if col == UP else [-0.3, -0.2, -0.1, -0.05, -0.03])
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, X, Inches(4.7), HW, Inches(2.3), cd)
    ch = gf.chart; style_chart(ch, 9, legend=False); chart_title(ch, "Δ (%p)", 10)
    pl = ch.plots[0]; pl.gap_width = 50; pl.has_data_labels = True; pl.data_labels.font.size = Pt(9)
    pl.data_labels.number_format = "+0.00;-0.00"; pl.data_labels.number_format_is_linked = False
    pl.series[0].format.fill.solid(); pl.series[0].format.fill.fore_color.rgb = col
    ch.category_axis.reverse_order = True; ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False

# 7 deep dive SAT ---------------------------------------------------
x6 = ST[5]
if EX:
    s = new_slide(["MI06 SAT DR 1.33% UCL 초과 : nonwet 0.33 → 0.71% 급증 (TCB #3 편중 1.42%)",
                   "—> #3 stage 온도 offset 보정 완료, 해당 lot 재검 · PM 후 온도 검증 절차화"],
                  "상승 step deep-dive. 계측 이상 여부 먼저 확인(real 94%) → commonality 에서 #3 호기 편중 → 4M 에서 W21 PM 이력 → offset 확인 순서로 설명.")
    heading(s, LX, Inches(1.5), HW, "SAT DR 및 세부 defect 추이")
    heading(s, RX, Inches(1.5), HW, "원인 분석 (RCA) 및 대책")
    sub3(s, LX, Inches(2.05), HW, "1. SAT DR 0.91 → 1.33% (+0.43%p) : UCL 1.30% 초과",
         "nonwet +0.38%p : step 상승분의 89% 기여", "void · resi · crack 변동 미미 → nonwet 단일 요인")
    cd = CategoryChartData(); ws_ = list(range(W - 11, W + 1)); cd.categories = [f"W{w:02d}" for w in ws_]
    for n, *_ in x6["defs"]: cd.add_series(n, [D.RATES[("MI06", n)][w] for w in ws_])
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, LX, Inches(2.9), HW, Inches(2.25), cd)
    ch = gf.chart; style_chart(ch, 8); chart_title(ch, "SAT 세부 defect 구성 (최근 12주, %)", 9); ch.legend.position = XL_LEGEND_POSITION.RIGHT
    pl = ch.plots[0]; pl.gap_width = 45; pl.overlap = 100
    for k, ser in enumerate(pl.series): ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(["C00000", "185FA5", "9E9E9E", "F2C14E"][k])
    ch.value_axis.major_gridlines.format.line.color.rgb = rgb("E5E5E5")
    rows = [["Defect", PWK, WK, "Δ (%p)", "Target", "UCL"]]
    for (n, b_, tg, uc), (_, p, c) in zip(x6["defs"], x6["dd"]): rows.append([n, f2(p), f2(c), sd(c - p), f2(tg), f2(uc)])
    tb = table(s, LX, Inches(5.3), HW, [1.2, 0.9, 0.9, 0.9, 0.9, 0.9], rows, row_h=0.33, font=9)
    for i in range(1, len(rows)):
        d = float(rows[i][3]); set_cell(tb, i, 3, color=UP if d > 0 else DOWN, bold=True)
        if float(rows[i][2]) > float(rows[i][5]): set_cell(tb, i, 2, fill="F8D7DA", color="C00000", bold=True)
    sub3(s, RX, Inches(2.05), HW, "1. 계측 이상 아님 : review real 94% · 재검 재현율 96%",
         "commonality : TCB #3 호기 nonwet 1.42% (타 호기 0.3% 수준)", "#3 W21 stage heater 교체 PM 후 온도 offset -4℃ 확인")
    cd = CategoryChartData(); cd.categories = [e for e, *_ in D.RCA["eq"]]
    cd.add_series("nonwet (%)", [round(n / q * 100, 2) for _, q, n in D.RCA["eq"]])
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, RX, Inches(2.9), Inches(2.95), Inches(2.25), cd)
    ch = gf.chart; style_chart(ch, 8, legend=False); chart_title(ch, "TCB 호기별 nonwet (%)", 9)
    pl = ch.plots[0]; pl.gap_width = 70; pl.has_data_labels = True; pl.data_labels.font.size = Pt(8); pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    pl.vary_by_categories = False; ser = pl.series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb("9E9E9E")
    p = ser.points[2]; p.format.fill.solid(); p.format.fill.fore_color.rgb = UP
    ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False
    cd = CategoryChartData(); cd.categories = [l for l, *_ in D.RCA["layer"]]
    cd.add_series("nonwet (%)", [round(n / q * 100, 2) for _, q, n in D.RCA["layer"]])
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, RX + Inches(3.15), Inches(2.9), Inches(2.95), Inches(2.25), cd)
    ch = gf.chart; style_chart(ch, 8, legend=False); chart_title(ch, "적층 층별 nonwet (%)", 9)
    pl = ch.plots[0]; pl.gap_width = 50; pl.series[0].format.fill.solid(); pl.series[0].format.fill.fore_color.rgb = BLUE
    ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False
    rows = [["구분", "대책", "담당", "일정", "상태"]] + [[a, b_, c, d_, e] for a, b_, c, d_, e in D.RCA["act"]]
    tb = table(s, RX, Inches(5.3), HW, [0.9, 3.0, 0.7, 0.9, 0.6], rows, row_h=0.33, font=9, aligns=["c", "l", "c", "c", "c"])
    for i in range(1, len(rows)):
        st_ = rows[i][4]; set_cell(tb, i, 4, fill={"완료": "D6E4F0", "진행": "D4EDDA", "예정": "FFFFFF"}[st_], bold=True)
else:
    s = new_slide(["[step] DR OO% [UCL 초과] : [defect] OO → OO% 급증 ([집중 인자])", "—> [원인] 확인, [대책]"], "상승 step deep-dive 템플릿 (Excel RCA 시트 결과 반영)")
    heading(s, LX, Inches(1.5), HW, "[step] DR 및 세부 defect 추이"); heading(s, RX, Inches(1.5), HW, "원인 분석 (RCA) 및 대책")
    for X, pairs in [(LX, [("1. [step] DR OO → OO% (+O.OO%p)", "[defect] +O.OO%p : 기여 OO%", "[다른 defect 변동]", "세부 defect stacked 추이 (Excel Step_Trend 복사)"),
                           ("2. 세부 defect WoW", "", "", "defect / 전주 / 금주 / Δ / target / UCL 표")]),
                     (RX, [("1. 계측 이상 여부 : review real OO%", "commonality : [설비/층/lot] 편중", "[4M 변경점]", "설비별 / 층별 rate 그래프"),
                           ("2. 대책", "", "", "단기 / 장기 / 수평전개 표")])]:
        for q, (a, b_, c, v) in enumerate(pairs):
            y = Inches(2.05) + Inches(2.5) * q
            sub3(s, X, y, HW, a, b_ or None, c or None)
            vbox(s, X, y + Inches(0.85), HW, Inches(1.5) if q else Inches(1.55), v)

# 8 Issue tracker ---------------------------------------------------
s = new_slide(f"DR issue 현황 —> open {len(open_iss)}건 (신규 2 · 분석중 2 · 대책중 1 · 모니터링 2), close 2건" if EX else "DR issue 현황 —> open O건 (신규 O), close O건",
              "Excel Issue_Log 기준. 4주 이상 지속 / 원인 공정 개선 필요 issue 는 Action Item 과제로 승격 (AI 연계 칸).")
rows = [["Issue ID", "Step · Defect", "등록", "등록→현재 (%)", "원인 구분", "원인 (확정/추정)", "대책", "상태", "AI"]]
if EX:
    for x in D.ISSUES:
        iid, wk, st_, df, ph, ct, cause, proc, o, sb, sh, lg, stt, due, cw, ai, rca, upd = x
        reg = D.RATES[(st_, df)][wk]; cur = D.RATES[(st_, df)][W]
        rows.append([iid.replace("ISS-2027-", "ISS-"), f"{st_} {df}", f"W{wk:02d}", f"{f2(reg)} → {f2(cur)}", ct, cause, sh, stt, ai])
else:
    rows.append(["ISS-OO", "[step] [defect]", "WOO", "O.OO → O.OO", "[구분]", "[원인]", "[대책]", "분석중", "AI-OO"])
    for k in range(6): rows.append([""] * 9)
tb = table(s, LX, Inches(1.5), Inches(12.53), [0.8, 1.3, 0.6, 1.2, 0.85, 3.6, 2.3, 0.8, 0.6], rows, row_h=0.6, font=9,
           aligns=["c", "c", "c", "c", "c", "l", "l", "c", "c"])
SC = {"Close": "D9D9D9", "분석중": "FFF3CD", "Open": "F8D7DA", "대책중": "FCE4D6", "모니터링": "D6E4F0"}
for i in range(1, len(rows)):
    if rows[i][7] in SC: set_cell(tb, i, 7, fill=SC[rows[i][7]], bold=True)
    if rows[i][4] == "계측 기인": set_cell(tb, i, 4, color=rgb("7F6084"), bold=True)
    if EX and rows[i][7] == "Close":
        for j in (0, 1, 2, 3, 5, 6): set_cell(tb, i, j, color=GRAY)

# 9 appendix small multiples ---------------------------------------
s = new_slide("[Appendix] step 별 세부 defect 구성 추이 (최근 12주)" if EX else "[Appendix] step 별 세부 defect 구성 추이",
              "step 별 stacked 추이. Excel Step_Trend 시트와 동일 (52주 전체는 Excel 참조).")
cw, chh = Inches(4.05), Inches(1.75)
ws_ = list(range(W - 11, W + 1)) if EX else list(range(1, 13))
for i, x in enumerate(ST):
    cd = CategoryChartData(); cd.categories = [f"W{w:02d}" for w in ws_]
    for n, b_, *_ in x["defs"]:
        cd.add_series(n, [D.RATES[(x["code"], n)][w] for w in ws_] if EX else [b_] * 12)
    X = LX + (cw + Inches(0.19)) * (i % 3); Y = Inches(1.45) + (chh + Inches(0.08)) * (i // 3)
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, X, Y, cw, chh, cd)
    ch = gf.chart; style_chart(ch, 7); chart_title(ch, f'{x["code"]} {x["name"]}', 8); ch.legend.position = XL_LEGEND_POSITION.RIGHT
    pl = ch.plots[0]; pl.gap_width = 40; pl.overlap = 100
    for k, ser in enumerate(pl.series): ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(PAL[k])
    ch.value_axis.major_gridlines.format.line.color.rgb = rgb("EEEEEE"); ch.value_axis.tick_labels.font.size = Pt(7)
    ch.category_axis.tick_labels.font.size = Pt(7); tick_skip(ch, 3)

# 10 appendix rule --------------------------------------------------
s = new_slide("[Appendix] DR 정의 · 판정 기준 · 주간 운영 rule", "운영 rule. 판정 기준 수치는 Excel 설정 시트에서 조정.")
heading(s, LX, Inches(1.5), HW, "DR 정의 및 판정 기준")
heading(s, RX, Inches(1.5), HW, "주간 운영 rule")
rows = [["항목", "정의 / 기준"],
        ["DR (step)", "해당 MI 계측 step 세부 defect rate 합 (%)"],
        ["총 DR", "stack layer 9개 step DR 합"],
        ["▲ 상승 / ▼ 하락", "step Δ ≥ 0.05%p (defect 0.03%p) & 전주 대비 ≥ 20%"],
        ["UCL 초과", "금주 rate > step / defect 별 UCL"],
        ["연속 상승", "전주 대비 상승 3주 연속 → 경고"],
        ["주요 기여 defect", "step Δ 방향으로 가장 크게 변한 defect · 기여율 = defect Δ ÷ step Δ"],
        ["issue close", "3주 연속 target 이하 확인 후 close"]]
tb = table(s, LX, Inches(2.1), HW, [1.7, 4.4], rows, row_h=0.5, font=10, aligns=["c", "l"])
subs = [("1. 입력 : 각 step 담당 매주 목요일까지", "Weekly_DR 세부 defect rate 입력 (system 추출 값)", "기준 주차 변경 → WoW · Dashboard 자동 갱신"),
        ("2. 이상 시 : 계측 이상 여부 먼저 확인", "recipe 변경 · 장비 PM · review real 비율 · 재검", "real 확인 후 issue 등록 + RCA 시트 작성"),
        ("3. 보고 : WoW 자동 요약 문구 → 원인 보완", "Weekly_Comment 누적 → PPT · Word 주간보고 갱신", "4주 이상 지속 issue → Action Item 과제 승격")]
for q, (a, b_, c) in enumerate(subs): sub3(s, RX, Inches(2.1) + Inches(0.95) * q, HW, a, b_, c)
fy = Inches(5.2); flow = ["DR 입력", "WoW 판정\n(자동)", "계측 이상\n확인", "issue 등록\nRCA", "AI 과제\n승격"]
fw, fg = Inches(1.05), Inches(0.21)
for q, t_ in enumerate(flow):
    x = RX + (fw + fg) * q
    b = box(s, x, fy, fw, Inches(0.8), LIGHT if q < 4 else rgb("FFF3CD"), BLUE if q < 4 else rgb("E0A800"), MSO_SHAPE.ROUNDED_RECTANGLE)
    for z, line in enumerate(t_.split("\n")): para(b.text_frame, line, 9, NAVY, bold=(z == 0), align=PP_ALIGN.CENTER, first=(z == 0))
    if q < 4:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x + fw + Inches(0.02), fy + Inches(0.3), fg - Inches(0.04), Inches(0.2))
        a.fill.solid(); a.fill.fore_color.rgb = LINE; a.line.fill.background()
save(OUT); print("saved", OUT)
