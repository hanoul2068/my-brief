import sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.formatting.rule import FormulaRule, ColorScaleRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.chart import BarChart, Reference, Series
from openpyxl.chart.series import SeriesLabel
from openpyxl.chart.title import Title
from openpyxl.chart.text import Text
from openpyxl.chart.data_source import StrRef, StrData, StrVal
from openpyxl.comments import Comment
import dr_data as D

MODE, OUT = sys.argv[1], sys.argv[2]
EX = MODE == "example"
FONT = "맑은 고딕"; NAVY, BLUE, LIGHT = "0C447C", "185FA5", "E6F1FB"
def F(**k): b = dict(name=FONT, size=10); b.update(k); return Font(**b)
thin = Side(style="thin", color="BFBFBF"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
HDR = PatternFill("solid", fgColor=NAVY); GH = PatternFill("solid", fgColor="5F5E5A")
CALC = PatternFill("solid", fgColor="F2F2F2"); SUBF = PatternFill("solid", fgColor=LIGHT)
DRF = PatternFill("solid", fgColor="DDEBF7")
INP, CAL, LNK = F(color="0000FF"), F(color="000000"), F(color="008000")
CEN = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
NUM = "0.00"
SIGF = {"▲ 상승": ("F8D7DA", "C00000"), "▼ 하락": ("D4EDDA", "1E7B34")}

wb = Workbook()
def sheet(n, first=False):
    ws = wb.active if first else wb.create_sheet(n); ws.title = n; ws.sheet_view.showGridLines = False; return ws
def title(ws, t, sub=None):
    ws["A1"] = t; ws["A1"].font = F(size=16, bold=True, color=NAVY); ws.row_dimensions[1].height = 26
    if sub: ws["A2"] = sub; ws["A2"].font = F(size=9, color="5F5E5A")
def hdr(ws, r, c, t, w=None, calc=False):
    x = ws.cell(row=r, column=c, value=t); x.font = F(bold=True, color="FFFFFF"); x.fill = GH if calc else HDR
    x.alignment = CEN; x.border = BOX
    if w: ws.column_dimensions[CL(c)].width = w
    return x
def put(ws, r, c, v, font=None, fmt=None, fill=None, al=CEN):
    x = ws.cell(row=r, column=c, value=v); x.font = font or INP; x.border = BOX; x.alignment = al
    if fmt: x.number_format = fmt
    if fill: x.fill = fill
    return x
def dv(ws, ref, rng):
    d = DataValidation(type="list", formula1=ref, allow_blank=True, showErrorMessage=False); ws.add_data_validation(d); d.add(rng)

README = sheet("README", True); DASH = sheet("Dashboard"); WOW = sheet("WoW_분석"); WD = sheet("Weekly_DR")
TR = sheet("Step_Trend"); IL = sheet("Issue_Log"); CM = sheet("Weekly_Comment")
RCA_EX = sheet("RCA_ISS-2027-06") if EX else None
RCAF = sheet("RCA_Form"); S = sheet("설정")

# ============================ 설정 ============================
title(S, "설정", "파란 글씨 = 입력. 기준 주차를 바꾸면 WoW_분석 · Dashboard · Issue_Log 가 해당 주차 기준으로 다시 계산됩니다.")
hdr(S, 4, 1, "항목", 30); hdr(S, 4, 2, "값", 16)
params = [("기준 주차 (번호)", D.CUR if EX else '=MAX(2,MIN(52,INT((TODAY()-B6)/7)+1))', "0"),
          ("W01 시작일 (월)", D.W01, "yyyy-mm-dd"),
          ("기준 주차 표기", '="W"&TEXT(B5,"00")&" ("&TEXT(B6+7*(B5-1),"mm/dd")&"~"&TEXT(B6+7*(B5-1)+6,"mm/dd")&")"', None),
          ("상승/하락 판정 : step DR Δ 기준 (%p)", 0.05, "0.00"),
          ("상승/하락 판정 : 세부 defect Δ 기준 (%p)", 0.03, "0.00"),
          ("상승/하락 판정 : 전주 대비 변화율 기준", 0.2, "0%"),
          ("연속 상승 경고 주수", 3, "0"),
          ("제품", D.PRODUCT, None), ("Site", D.SITE, None), ("Layer", D.LAYER, None), ("단위", "% (defect die / 검사 die)", None)]
for j, (a, v, fm) in enumerate(params):
    r = 5 + j
    put(S, r, 1, a, CAL, al=LEFT)
    put(S, r, 2, v, CAL if (isinstance(v, str) and v.startswith("=") and j == 2) else INP, fm, CALC if j == 2 else None)
S["B5"].comment = Comment("보고할 주차 번호. 매주 이 값만 바꾸면 전체 분석이 갱신됨.", "tracker")
S["B8"].comment = Comment("Δ ≥ 기준(%p) 이고 변화율 ≥ 기준(%) 이면 '▲ 상승'. 가정값 : 실제 산포 보고 조정", "tracker")
WK, W01C = "'설정'!$B$5", "'설정'!$B$6"
TA_S, TA_D, TREL, TCONS = "'설정'!$B$8", "'설정'!$B$9", "'설정'!$B$10", "'설정'!$B$11"
lists = [("Issue 상태", D.ISSUE_STATUS), ("원인 구분", D.CAUSE_TYPE), ("코멘트 구분", ["상승", "하락", "신규 issue", "계측 이상", "유지", "기타"]),
         ("RCA 결과", ["이상", "정상", "확인중"]), ("가설 판정", ["채택", "기각", "진행"]), ("대책 상태", ["완료", "진행", "예정"])]
LREF = {}
for j, (nm, vals) in enumerate(lists):
    c = 4 + j; hdr(S, 4, c, nm, 13)
    for i in range(12): put(S, 5 + i, c, vals[i] if i < len(vals) else None)
    LREF[nm] = f"='설정'!${CL(c)}$5:${CL(c)}$16"
hdr(S, 4, 11, "Step code (자동)", 15)

# ============================ Weekly_DR ============================
title(WD, f"Weekly DR 입력 : {D.PRODUCT} {D.SITE} {D.LAYER}",
      "세부 defect rate(%) 를 주차별로 입력 → step DR(= 세부 defect 합) · 총 DR 자동. step·defect 명칭/담당/Target/UCL 도 이 시트 좌측에서 수정. 빈 slot 에 defect 추가 가능 (step 당 6개)")
NW = 52; C0 = 8; CLAST = CL(C0 + NW - 1); KEYC = C0 + NW   # BH
heads = [("Step", 7), ("MI 계측 step", 18), ("구분", 7), ("Defect", 14), ("담당", 8), ("Target", 7), ("UCL", 7)]
for j, (h, w) in enumerate(heads):
    hdr(WD, 5, j + 1, h, w); hdr(WD, 3, j + 1, None); hdr(WD, 4, j + 1, None)
for n in range(1, NW + 1):
    c = C0 + n - 1; L = CL(c)
    put(WD, 3, c, f'=IF(MONTH({L}4)<>MONTH({L}4-7),MONTH({L}4)&"월","")' if n > 1 else f'=MONTH({L}4)&"월"', F(bold=True, color=NAVY, size=9), fill=SUBF)
    put(WD, 4, c, f"={W01C}+7*{n-1}", F(size=8), "m/d", CALC)
    hdr(WD, 5, c, f"W{n:02d}", 6.5)
hdr(WD, 5, KEYC, "key(자동)", 14, calc=True)
BR0, BLK = 7, 2 + D.NSLOT
DRROW = [BR0 + BLK * i for i in range(len(D.STEPS))]
TOT = 6
put(WD, TOT, 1, "TOTAL", F(bold=True, color="FFFFFF"), fill=PatternFill("solid", fgColor=BLUE))
WD.merge_cells(start_row=TOT, start_column=2, end_row=TOT, end_column=5)
put(WD, TOT, 2, f"{D.LAYER} 총 DR (Σ step DR)", F(bold=True, color="FFFFFF"), fill=PatternFill("solid", fgColor=BLUE))
for c in range(3, 6): WD.cell(row=TOT, column=c).border = BOX
put(WD, TOT, 6, "=SUM(" + ",".join(f"F{r}" for r in DRROW) + ")", F(bold=True), NUM, CALC)
put(WD, TOT, 7, "=SUM(" + ",".join(f"G{r}" for r in DRROW) + ")", F(bold=True), NUM, CALC)
for n in range(1, NW + 1):
    L = CL(C0 + n - 1)
    cells = ",".join(f"{L}{r}" for r in DRROW)
    put(WD, TOT, C0 + n - 1, f'=IF(COUNT({cells})=0,"",SUM({cells}))', F(bold=True), NUM, PatternFill("solid", fgColor="BDD7EE"))
put(WD, TOT, KEYC, "TOTAL|DR", CAL, fill=CALC)
for i, (code, name, own, tgt, ucl, defs) in enumerate(D.STEPS):
    r0 = DRROW[i]
    put(WD, r0, 1, code, F(bold=True, color="0000FF"), fill=DRF); put(WD, r0, 2, name, F(bold=True, color="0000FF"), fill=DRF, al=LEFT)
    put(WD, r0, 3, "DR", F(bold=True), fill=DRF); put(WD, r0, 4, "Σ defect", CAL, fill=DRF)
    put(WD, r0, 5, own, INP, fill=DRF); put(WD, r0, 6, tgt, INP, NUM, DRF); put(WD, r0, 7, ucl, INP, NUM, DRF)
    put(WD, r0 + 1, 1, f"=A{r0}", F(color="A6A6A6")); put(WD, r0 + 1, 2, None); put(WD, r0 + 1, 3, "수량", CAL)
    put(WD, r0 + 1, 4, "검사 die 수", F(color="5F5E5A")); put(WD, r0 + 1, 5, None); put(WD, r0 + 1, 6, None); put(WD, r0 + 1, 7, None)
    for k in range(D.NSLOT):
        r = r0 + 2 + k; d = defs[k] if k < len(defs) else None
        put(WD, r, 1, f"=A{r0}", F(color="A6A6A6")); put(WD, r, 2, None); put(WD, r, 3, "defect", CAL)
        put(WD, r, 4, d[0] if d else None, INP, al=LEFT); put(WD, r, 5, None)
        put(WD, r, 6, d[2] if d else None, INP, NUM); put(WD, r, 7, d[3] if d else None, INP, NUM)
        put(WD, r, KEYC, f'=IF(D{r}="","",A{r}&"|"&D{r})', CAL, fill=CALC)
    put(WD, r0, KEYC, f'=A{r0}&"|DR"', CAL, fill=DRF)
    put(WD, r0 + 1, KEYC, f'=A{r0}&"|QTY"', CAL, fill=CALC)
    for n in range(1, NW + 1):
        c = C0 + n - 1; L = CL(c)
        rng = f"{L}{r0+2}:{L}{r0+1+D.NSLOT}"
        put(WD, r0, c, f'=IF(COUNT({rng})=0,"",SUM({rng}))', F(bold=True), NUM, DRF)
        q = D.QTY[code].get(n) if EX else None
        put(WD, r0 + 1, c, q, F(color="0000FF", size=8), "#,##0")
        for k in range(D.NSLOT):
            d = defs[k] if k < len(defs) else None
            v = D.RATES[(code, d[0])].get(n) if (EX and d) else None
            put(WD, r0 + 2 + k, c, v, INP, NUM)
    WD.row_dimensions[r0 + 1].height = 13
    for c in range(1, KEYC + 1):
        WD.cell(row=r0, column=c).border = Border(left=thin, right=thin, bottom=thin, top=Side(style="medium", color=NAVY))
    put(S, 5 + i, 11, f"=Weekly_DR!A{r0}", LNK)
WLAST = DRROW[-1] + BLK - 1
WD.freeze_panes = WD.cell(row=6, column=C0)
# UCL 초과 강조 / 기준 주차 테두리
WD.conditional_formatting.add(f"{CL(C0)}7:{CLAST}{WLAST}", FormulaRule(formula=[f'AND(ISNUMBER({CL(C0)}7),$G7<>"",$C7<>"수량",{CL(C0)}7>$G7)'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
WD.conditional_formatting.add(f"{CL(C0)}3:{CLAST}{WLAST}", FormulaRule(formula=[f"COLUMN()-{C0-1}={WK}"], border=Border(left=Side(style="medium", color="E46C0A"), right=Side(style="medium", color="E46C0A"))))
WD[f"B{WLAST+2}"] = "※ 빨간 칸 = UCL 초과 · 주황 테두리 = 기준 주차 · DR = 세부 defect rate 합 (같은 die 중복 불량이 있으면 실제 DR 과 차이 → 시스템 DR 을 별도 행으로 관리 가능)"
WD[f"B{WLAST+2}"].font = F(size=9, color="5F5E5A")
KR = f"Weekly_DR!${CL(KEYC)}$1:${CL(KEYC)}${WLAST}"
VR = f"Weekly_DR!${CL(C0)}$1:${CLAST}${WLAST}"
def rate_at(key, wk):
    m = f"MATCH({key},{KR},0)"
    return f'IFERROR(IF(OR(({wk})<1,({wk})>52),"",IF(INDEX({VR},{m},{wk})="","",INDEX({VR},{m},{wk}))),"")'
def at_row(r, wk):
    rg = f"Weekly_DR!${CL(C0)}${r}:${CLAST}${r}"
    return f'IF(OR(({wk})<1,({wk})>52),"",IF(INDEX({rg},1,{wk})="","",INDEX({rg},1,{wk})))'
for c in range(1, 8): WD.cell(row=WLAST + 0, column=c)

# ============================ Issue_Log ============================
title(IL, "Issue Log (DR 상승 이슈 관리)", "DR 상승 / UCL 초과 / 연속 상승 시 등록 → 원인·대책·상태 F/U. rate 는 Weekly_DR 에서 자동. Close 조건 : 최근 3주 연속 target 이하 → 'Close 가능' 표시")
ih = [("Issue ID", 12, 0), ("등록\n주차", 6, 0), ("Step", 7, 0), ("Defect\n(DR=step 전체)", 11, 0), ("현상 요약", 30, 0), ("등록 시\nrate", 8, 1), ("현재\nrate", 8, 1),
      ("변화\n(%p)", 7, 1), ("Target", 7, 1), ("원인 구분", 10, 0), ("원인 (확정/추정)", 34, 0), ("원인 공정", 13, 0), ("담당(정)", 8, 0), ("담당(부)", 8, 0),
      ("단기 대책", 24, 0), ("장기 대책", 24, 0), ("상태", 9, 0), ("Close 판단\n(자동)", 13, 1), ("목표일", 11, 0), ("Close\n주차", 6, 0), ("경과\n주수", 6, 1),
      ("Action Item\n연계", 9, 0), ("RCA sheet", 16, 0), ("최근 업데이트", 28, 0), ("h_step", 6, 1), ("h_key", 6, 1)]
for j, (h, w, c) in enumerate(ih): hdr(IL, 4, j + 1, h, w, calc=bool(c))
IL.row_dimensions[4].height = 30
issues = D.ISSUES if EX else D.ISSUES[5:6]
NI = 60
for i in range(NI):
    r = 5 + i; x = issues[i] if i < len(issues) else None
    vals = {}
    if x:
        (iid, wk, st, df, ph, ct, cause, proc, o, sb, sh, lg, stt, due, cw, ai, rca, upd) = x
        vals = {1: iid, 2: wk, 3: st, 4: df, 5: ph, 10: ct, 11: cause, 12: proc, 13: o, 14: sb, 15: sh, 16: lg, 17: stt, 19: due, 20: cw, 22: ai, 23: rca, 24: upd}
    key = f'C{r}&"|"&IF(D{r}="","DR",D{r})'
    calc = {6: f'=IF(OR(C{r}="",B{r}=""),"",{rate_at(key, f"B{r}")})',
            7: f'=IF(C{r}="","",{rate_at(key, WK)})',
            8: f'=IF(OR(F{r}="",G{r}=""),"",G{r}-F{r})',
            9: f'=IF(C{r}="","",IFERROR(INDEX(Weekly_DR!$F$1:$F${WLAST},MATCH({key},{KR},0)),""))',
            18: (f'=IF(A{r}="","",IF(Q{r}="Close","Close",IF(AND(ISNUMBER(I{r}),ISNUMBER(G{r}),'
                 f'N({rate_at(key, WK+"-1")})>0,N({rate_at(key, WK+"-2")})>0,G{r}<=I{r},N({rate_at(key, WK+"-1")})<=I{r},N({rate_at(key, WK+"-2")})<=I{r}),"Close 가능","")))'),
            21: f'=IF(OR(A{r}="",B{r}=""),"",IF(T{r}<>"",T{r}-B{r},{WK}-B{r}))',
            25: f'=IF(OR(A{r}="",Q{r}="Close"),"",C{r})', 26: f'=IF(OR(A{r}="",Q{r}="Close"),"",C{r}&"|"&D{r})'}
    for c in range(1, 27):
        if c in calc:
            put(IL, r, c, calc[c], CAL, NUM if c in (6, 7, 8, 9) else ("0" if c == 21 else None), CALC)
        else:
            put(IL, r, c, vals.get(c), INP, "yyyy-mm-dd" if c == 19 else None, al=LEFT if c in (5, 11, 15, 16, 24) else CEN)
    IL.row_dimensions[r].height = 32
IL.column_dimensions["Y"].hidden = True; IL.column_dimensions["Z"].hidden = True
dv(IL, "='설정'!$K$5:$K$13", f"C5:C{4+NI}"); dv(IL, LREF["Issue 상태"], f"Q5:Q{4+NI}"); dv(IL, LREF["원인 구분"], f"J5:J{4+NI}")
for t, col in [("Close", "D9D9D9"), ("분석중", "FFF3CD"), ("Open", "F8D7DA"), ("대책중", "FCE4D6"), ("모니터링", "D6E4F0")]:
    IL.conditional_formatting.add(f"Q5:Q{4+NI}", FormulaRule(formula=[f'Q5="{t}"'], fill=PatternFill("solid", fgColor=col), font=Font(bold=True)))
IL.conditional_formatting.add(f"R5:R{4+NI}", FormulaRule(formula=['R5="Close 가능"'], fill=PatternFill("solid", fgColor="D4EDDA"), font=Font(bold=True, color="1E7B34")))
IL.conditional_formatting.add(f"H5:H{4+NI}", FormulaRule(formula=['AND(ISNUMBER(H5),H5>0)'], font=Font(bold=True, color="C00000")))
IL.freeze_panes = "F5"; IL.auto_filter.ref = f"A4:X{4+NI}"
ILR = lambda c: f"Issue_Log!${c}$5:${c}${4+NI}"

# ============================ WoW_분석 ============================
title(WOW, "WoW 분석 (금주 vs 전주) : 자동", None)
WOW["A2"] = f'="기준 : "&\'설정\'!B7&"   |   판정 : step Δ ≥ "&TEXT({TA_S},"0.00")&"%p · defect Δ ≥ "&TEXT({TA_D},"0.00")&"%p 이면서 변화율 ≥ "&TEXT({TREL},"0%")&"  →  ▲ 상승 / ▼ 하락"'
WOW["A2"].font = F(size=9, color="5F5E5A")
WOW["A4"] = "① Step DR 요약"; WOW["A4"].font = F(bold=True, size=12, color=NAVY)
ah = [("Step", 7), ("MI 계측 step", 17), ("Target", 7), ("UCL", 7)] + [(None, 7)] * 6 + [("Δ (%p)", 8), ("Δ %", 7), ("4주 평균", 8), ("판정", 8), ("UCL", 6),
      ("연속\n상승", 6), ("주요 기여 defect", 13), ("기여 Δ\n(%p)", 8), ("기여율", 7), ("연계 Issue (open)", 17), ("자동 요약 문구 (주간보고용)", 80)]
for j, (h, w) in enumerate(ah):
    x = hdr(WOW, 5, j + 1, h, w, calc=True)
for k in range(6):
    off = 5 - k
    WOW.cell(row=5, column=5 + k, value=(f'="W"&TEXT({WK}-{off},"00")' if off > 0 else f'="금주 W"&TEXT({WK},"00")'))
WOW.cell(row=5, column=9).value = f'="전주 W"&TEXT({WK}-1,"00")'
WOW.row_dimensions[5].height = 30
# section B first (rows needed for contributions)
SB_H = 35; SB0 = SB_H + 1
sbrow = {}
r = SB0
for i, st in enumerate(D.STEPS):
    for k in range(D.NSLOT):
        sbrow[(i, k)] = r; r += 1
SBL = r - 1
def week_cols(ws, r, src_row):
    for k in range(6):
        off = 5 - k
        put(ws, r, 5 + k, f"={at_row(src_row, WK + (f'-{off}' if off else ''))}", CAL, NUM, CALC if k < 4 else None)
    ws.cell(row=r, column=10).font = F(bold=True)
def judge_cols(ws, r, thr):
    put(ws, r, 11, f'=IF(OR(J{r}="",I{r}=""),"",J{r}-I{r})', F(bold=True), "+0.00;-0.00;0.00")
    put(ws, r, 12, f'=IF(OR(K{r}="",N(I{r})=0),"",K{r}/I{r})', CAL, "+0%;-0%;0%")
    put(ws, r, 13, f'=IFERROR(AVERAGE(F{r}:I{r}),"")', CAL, NUM)
    put(ws, r, 14, f'=IF(K{r}="","",IF(AND(K{r}>={thr},OR(N(I{r})=0,K{r}/I{r}>={TREL})),"▲ 상승",IF(AND(K{r}<=-{thr},N(I{r})<>0,-K{r}/I{r}>={TREL}),"▼ 하락","- 유지")))', F(bold=True))
    put(ws, r, 15, f'=IF(OR(J{r}="",D{r}=""),"",IF(J{r}>D{r},"초과",""))', F(bold=True, color="C00000"))
    put(ws, r, 16, f'=IF(OR(J{r}="",I{r}=""),"",IF(J{r}>I{r},1+IF(AND(H{r}<>"",I{r}>H{r}),1+IF(AND(G{r}<>"",H{r}>G{r}),1+IF(AND(F{r}<>"",G{r}>F{r}),1+IF(AND(E{r}<>"",F{r}>E{r}),1,0),0),0),0),0))', CAL, "0")
# section B
WOW[f"A{SB_H-1}"] = "③ 세부 defect WoW (step 별)"; WOW[f"A{SB_H-1}"].font = F(bold=True, size=12, color=NAVY)
bh = [("Step", None), ("Defect", None), ("Target", None), ("UCL", None)] + [(None, None)] * 6 + [("Δ (%p)", None), ("Δ %", None), ("4주 평균", None), ("판정", None), ("UCL", None),
      ("연속\n상승", None), ("rank key", None), ("연계 Issue (open)", None)]
for j, (h, _) in enumerate(bh): hdr(WOW, SB_H, j + 1, h, calc=True)
for k in range(6):
    off = 5 - k
    WOW.cell(row=SB_H, column=5 + k, value=(f'="W"&TEXT({WK}-{off},"00")' if off > 0 else f'="금주 W"&TEXT({WK},"00")'))
WOW.row_dimensions[SB_H].height = 30
for (i, k), r in sbrow.items():
    src = DRROW[i] + 2 + k
    put(WOW, r, 1, f"=Weekly_DR!A{src}", LNK); put(WOW, r, 2, f'=IF(Weekly_DR!D{src}="","",Weekly_DR!D{src})', LNK, al=LEFT)
    put(WOW, r, 3, f'=IF(Weekly_DR!F{src}="","",Weekly_DR!F{src})', LNK, NUM); put(WOW, r, 4, f'=IF(Weekly_DR!G{src}="","",Weekly_DR!G{src})', LNK, NUM)
    week_cols(WOW, r, src); judge_cols(WOW, r, TA_D)
    put(WOW, r, 17, f'=IF(K{r}="","",K{r}+ROW()/1E9)', F(color="A6A6A6", size=8), "0.0000", CALC)
    put(WOW, r, 18, f'=IF(B{r}="","",IFERROR(INDEX({ILR("A")},MATCH(A{r}&"|"&B{r},{ILR("Z")},0)),""))', LNK)
    if k == 0:
        for c in range(1, 19): WOW.cell(row=r, column=c).border = Border(left=thin, right=thin, bottom=thin, top=Side(style="medium", color=NAVY))
# section A
SA0 = 6
for i, st in enumerate(D.STEPS + [None]):
    r = SA0 + i
    src = DRROW[i] if st else TOT
    put(WOW, r, 1, f"=Weekly_DR!A{src}", LNK, fill=DRF if not st else None)
    put(WOW, r, 2, f"=Weekly_DR!B{src}", LNK, al=LEFT)
    put(WOW, r, 3, f"=Weekly_DR!F{src}", LNK, NUM); put(WOW, r, 4, f"=Weekly_DR!G{src}", LNK, NUM)
    week_cols(WOW, r, src); judge_cols(WOW, r, TA_S)
    if st:
        a, b = sbrow[(i, 0)], sbrow[(i, D.NSLOT - 1)]
        kr, nr = f"$K${a}:$K${b}", f"$B${a}:$B${b}"
        put(WOW, r, 18, f'=IF(K{r}="","",IF(K{r}>=0,MAX({kr}),MIN({kr})))', F(bold=True), "+0.00;-0.00;0.00")
        put(WOW, r, 17, f'=IF(R{r}="","",IFERROR(INDEX({nr},MATCH(R{r},{kr},0)),""))', F(bold=True, color=BLUE))
        put(WOW, r, 19, f'=IF(OR(R{r}="",N(K{r})=0),"",R{r}/K{r})', CAL, "0%")
        put(WOW, r, 20, f'=IFERROR(INDEX({ILR("A")},MATCH(A{r},{ILR("Y")},0))&IF(COUNTIF({ILR("Y")},A{r})>1," 외 "&(COUNTIF({ILR("Y")},A{r})-1)&"건",""),"")', LNK)
        put(WOW, r, 21, (f'=IF(J{r}="","",A{r}&" "&B{r}&" DR "&TEXT(J{r},"0.00")&"% (전주 "&TEXT(I{r},"0.00")&"%, "&TEXT(K{r},"+0.00;-0.00;0.00")&"%p, "'
                         f'&MID(N{r},3,5)&") : "&IF(Q{r}="","",Q{r}&" "&TEXT(R{r},"+0.00;-0.00;0.00")&"%p 기여")&IF(O{r}="초과"," · UCL 초과","")'
                         f'&IF(N(P{r})>={TCONS}," · "&P{r}&"주 연속 상승","")&IF(T{r}<>""," · "&T{r},""))'), CAL, al=LEFT)
    else:
        for c in (17, 18, 19, 20): put(WOW, r, c, None, CAL, fill=DRF)
        put(WOW, r, 21, f'=IF(J{r}="","","총 DR "&TEXT(J{r},"0.00")&"% (전주 "&TEXT(I{r},"0.00")&"%, "&TEXT(K{r},"+0.00;-0.00;0.00")&"%p) : 상승 "&COUNTIF(N6:N14,"▲ 상승")&" step / 하락 "&COUNTIF(N6:N14,"▼ 하락")&" step / UCL 초과 "&COUNTIF(O6:O14,"초과")&" step")', F(bold=True), al=LEFT)
        for c in range(1, 22): WOW.cell(row=r, column=c).fill = DRF
    WOW.row_dimensions[r].height = 30
SAL = SA0 + len(D.STEPS)
# section C : top5
WOW["A18"] = "② 세부 defect Top 5 (전주 대비)"; WOW["A18"].font = F(bold=True, size=12, color=NAVY)
for blk, (lab, fn, cmp, r0) in enumerate([("▲ 상승", "LARGE", ">0", 19), ("▼ 하락", "SMALL", "<0", 26)]):
    for j, h in enumerate([lab, "Step · Defect", "전주", "금주", "Δ (%p)", "연계 Issue"]):
        hdr(WOW, r0, 1 + j, h, calc=True)
    for cc in (7, 8): hdr(WOW, r0, cc, None, calc=True)
    WOW.merge_cells(start_row=r0, start_column=6, end_row=r0, end_column=8)
    for k in range(5):
        r = r0 + 1 + k
        key = f"{fn}($Q${SB0}:$Q${SBL},{k+1})"
        m = f"MATCH({key},$Q${SB0}:$Q${SBL},0)"
        ok = f'IFERROR({key}{cmp},FALSE)'
        put(WOW, r, 1, k + 1, CAL)
        put(WOW, r, 2, f'=IF({ok},INDEX($A${SB0}:$A${SBL},{m})&"  "&INDEX($B${SB0}:$B${SBL},{m}),"")', F(bold=True), al=LEFT)
        for j, col in enumerate(["I", "J", "K"]):
            fm = NUM if col != "K" else "+0.00;-0.00;0.00"
            put(WOW, r, 3 + j, f'=IF({ok},INDEX(${col}${SB0}:${col}${SBL},{m}),"")', F(bold=(col == "K"), color=("C00000" if blk == 0 else "1E7B34") if col == "K" else "000000"), fm)
        put(WOW, r, 6, f'=IF({ok},INDEX($R${SB0}:$R${SBL},{m}),"")', LNK)
        for cc in (7, 8): WOW.cell(row=r, column=cc).border = BOX
        WOW.merge_cells(start_row=r, start_column=6, end_row=r, end_column=8)
# CF
for rng in (f"N{SA0}:N{SAL}", f"N{SB0}:N{SBL}"):
    for t, (bg, fg) in SIGF.items():
        WOW.conditional_formatting.add(rng, FormulaRule(formula=[f'{rng.split(":")[0]}="{t}"'], fill=PatternFill("solid", fgColor=bg), font=Font(bold=True, color=fg)))
for rng in (f"P{SA0}:P{SAL}", f"P{SB0}:P{SBL}"):
    WOW.conditional_formatting.add(rng, FormulaRule(formula=[f'N({rng.split(":")[0]})>={TCONS}'], fill=PatternFill("solid", fgColor="FFF3CD"), font=Font(bold=True, color="9C6500")))
for rng in (f"K{SA0}:K{SAL}", f"K{SB0}:K{SBL}"):
    a = rng.split(":")[0]
    WOW.conditional_formatting.add(rng, FormulaRule(formula=[f'AND(ISNUMBER({a}),{a}>0)'], font=Font(bold=True, color="C00000")))
    WOW.conditional_formatting.add(rng, FormulaRule(formula=[f'AND(ISNUMBER({a}),{a}<0)'], font=Font(bold=True, color="1E7B34")))
WOW.freeze_panes = "C6"
WOW.column_dimensions["Q"].width = 13

# ============================ Weekly_Comment ============================
title(CM, "주간 코멘트 Log", "보고 때마다 주요 변동 step 별 1행 누적 (WoW_분석 자동 요약 문구를 붙여넣고 원인 보완) · 필터로 주차/step 별 이력 조회")
ch_ = [("주차(번호)", 9), ("주차", 8), ("Step", 7), ("MI 계측 step(자동)", 16), ("구분", 10), ("변동 내용 (금주 vs 전주)", 48), ("원인 / 조치", 40), ("연계 Issue", 13), ("작성자", 8)]
for j, (h, w) in enumerate(ch_): hdr(CM, 4, j + 1, h, w, calc=j in (1, 3))
cms = D.COMMENTS if EX else D.COMMENTS[2:3]
for i in range(150):
    r = 5 + i; x = cms[i] if i < len(cms) else None
    put(CM, r, 1, x[0] if x else None)
    put(CM, r, 2, f'=IF(A{r}="","","W"&TEXT(A{r},"00"))', CAL, fill=CALC)
    put(CM, r, 3, x[1] if x else None)
    put(CM, r, 4, f'=IF(C{r}="","",IFERROR(INDEX(Weekly_DR!$B$1:$B${WLAST},MATCH(C{r}&"|DR",{KR},0)),""))', LNK, al=LEFT)
    put(CM, r, 5, x[2] if x else None)
    put(CM, r, 6, x[3] if x else None, al=LEFT); put(CM, r, 7, x[4] if x else None, al=LEFT)
    put(CM, r, 8, x[5] if x else None); put(CM, r, 9, ("조OO" if x else None))
    CM.row_dimensions[r].height = 28
dv(CM, LREF["코멘트 구분"], "E5:E154"); dv(CM, "='설정'!$K$5:$K$13", "C5:C154")
for t, col in [("상승", "F8D7DA"), ("신규 issue", "F4B6B6"), ("하락", "D4EDDA"), ("계측 이상", "E4DFEC")]:
    CM.conditional_formatting.add("E5:E154", FormulaRule(formula=[f'E5="{t}"'], fill=PatternFill("solid", fgColor=col), font=Font(bold=True)))
CM.freeze_panes = "D5"; CM.auto_filter.ref = "A4:I154"

# ============================ RCA form ============================
def rca_sheet(ws, x):
    widths = [16, 22, 26, 14, 14, 14, 14, 14]
    for j, w in enumerate(widths): ws.column_dimensions[CL(j + 1)].width = w
    title(ws, "DR 상승 원인분석 (RCA)" + (f" : {x['id']}" if x else ""), "Issue 1건 = 시트 1장 (시트 탭 우클릭 → 이동/복사 → 복사본 만들기). 파란 글씨 입력 · 회색 자동")
    def sec(r, t):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
        c = ws.cell(row=r, column=1, value=t); c.font = F(bold=True, color="FFFFFF", size=11); c.fill = HDR; c.alignment = LEFT
        ws.row_dimensions[r].height = 20
    def lab(r, c, t): put(ws, r, c, t, F(bold=True, color=NAVY), fill=SUBF)
    # header
    lab(4, 1, "Issue ID"); put(ws, 4, 2, x["id"] if x else "ISS-20OO-OO")
    lab(4, 3, "제목"); ws.merge_cells("D4:H4"); put(ws, 4, 4, x["title"] if x else "[step] [defect] 상승 : [원인 요약]", al=LEFT)
    for c in range(5, 9): ws.cell(row=4, column=c).border = BOX
    lab(5, 1, "Step"); put(ws, 5, 2, x["step"] if x else None)
    lab(5, 3, "Defect"); put(ws, 5, 4, x["defect"] if x else None)
    lab(5, 5, "발생 주차"); put(ws, 5, 6, x["week"] if x else None, fmt='"W"00')
    lab(5, 7, "담당 정/부"); put(ws, 5, 8, f'{x["owner"]} / {x["sub"]}' if x else None)
    key = 'B5&"|"&IF(D5="","DR",D5)'
    lab(6, 1, "전주 rate"); put(ws, 6, 2, f'=IF(F5="","",{rate_at(key, "F5-1")})', CAL, NUM, CALC)
    lab(6, 3, "발생 주차 rate"); put(ws, 6, 4, f'=IF(F5="","",{rate_at(key, "F5")})', F(bold=True), NUM, CALC)
    lab(6, 5, "Δ (%p)"); put(ws, 6, 6, '=IF(OR(B6="",D6=""),"",D6-B6)', F(bold=True, color="C00000"), "+0.00;-0.00;0.00", CALC)
    lab(6, 7, "Target"); put(ws, 6, 8, f'=IFERROR(INDEX(Weekly_DR!$F$1:$F${WLAST},MATCH({key},{KR},0)),"")', CAL, NUM, CALC)
    r = 8; sec(r, "1. 현상 (map · image · trend 붙여넣기)")
    ws.merge_cells(start_row=r + 1, start_column=1, end_row=r + 1, end_column=8)
    put(ws, r + 1, 1, x["phenomenon"] if x else "[현상 설명 : 언제부터 / 어디서 / 얼마나 / 어떤 형태]", al=LEFT); ws.row_dimensions[r + 1].height = 36
    ws.merge_cells(start_row=r + 2, start_column=1, end_row=r + 7, end_column=8)
    c = ws.cell(row=r + 2, column=1, value="[ 이 영역에 defect map / SAT image / 주차별 trend 캡처 붙여넣기 ]"); c.font = F(color="A6A6A6"); c.alignment = CEN
    for rr in range(r + 2, r + 8):
        for cc in range(1, 9): ws.cell(row=rr, column=cc).border = Border(left=Side(style="dashed", color="BFBFBF") if cc == 1 else None, right=Side(style="dashed", color="BFBFBF") if cc == 8 else None,
                                                                          top=Side(style="dashed", color="BFBFBF") if rr == r + 2 else None, bottom=Side(style="dashed", color="BFBFBF") if rr == r + 7 else None)
    r = 17; sec(r, "2. 계측 이상 여부 (1차 확인 : real defect 인가?)")
    for j, h in enumerate(["확인 항목", "확인 내용", None, None, "결과"]): 
        if h: hdr(ws, r + 1, [1, 2, 0, 0, 6][j], h)
    ws.merge_cells(start_row=r + 1, start_column=2, end_row=r + 1, end_column=5)
    meas = x["meas"] if x else [("계측 recipe 변경 이력", "", ""), ("계측 장비 PM / 교정", "", ""), ("review 결과 real defect 비율", "", ""), ("동일 lot 재검 결과", "", "")]
    for k, (a, b, c3) in enumerate(meas):
        rr = r + 2 + k
        put(ws, rr, 1, a, CAL, al=LEFT); ws.merge_cells(start_row=rr, start_column=2, end_row=rr, end_column=5)
        put(ws, rr, 2, b or None, al=LEFT); [setattr(ws.cell(row=rr, column=cc), "border", BOX) for cc in range(3, 6)]
        put(ws, rr, 6, c3 or None)
    rr = r + 2 + len(meas); lab(rr, 1, "판정"); ws.merge_cells(start_row=rr, start_column=2, end_row=rr, end_column=5)
    put(ws, rr, 2, x["meas_judge"] if x else "[real defect / 계측 기인]", F(bold=True, color="0000FF"), al=LEFT)
    dv(ws, LREF["RCA 결과"], f"F{r+2}:F{r+1+len(meas)}")
    r = 25; sec(r, "3. 4M 변경점 checklist")
    for j, h in enumerate(["구분", "확인 항목", "확인 내용", None, None, "결과", "근거"]):
        if h: hdr(ws, r + 1, j + 1, h)
    ws.merge_cells(start_row=r + 1, start_column=3, end_row=r + 1, end_column=5)
    m4 = x["m4"] if x else [(g, "", "", "", "") for g in ["Machine", "Machine", "Material", "Material", "Method", "Man", "Measurement", "Environment"]]
    for k, (g, a, b, res, ev) in enumerate(m4):
        rr = r + 2 + k
        put(ws, rr, 1, g, F(bold=True)); put(ws, rr, 2, a or None, al=LEFT)
        ws.merge_cells(start_row=rr, start_column=3, end_row=rr, end_column=5); put(ws, rr, 3, b or None, al=LEFT)
        for cc in (4, 5): ws.cell(row=rr, column=cc).border = BOX
        put(ws, rr, 6, res or None); put(ws, rr, 7, ev or None)
        ws.merge_cells(start_row=rr, start_column=7, end_row=rr, end_column=8); ws.cell(row=rr, column=8).border = BOX
    rres = f"F{r+2}:F{r+1+len(m4)}"; dv(ws, LREF["RCA 결과"], rres)
    for rg in (rres, f"F19:F{18+len(meas)}"):
        ws.conditional_formatting.add(rg, FormulaRule(formula=[f'{rg.split(":")[0]}="이상"'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
    r = 36; sec(r, "4. Commonality 분석 (어디에 몰려 있나?)")
    for blk, (lab_, rows, c0) in enumerate([("설비 / 호기", x["eq"] if x else [("#1", None, None), ("#2", None, None), ("#3", None, None), ("#4", None, None)], 1),
                                            ("적층 층 (core die)", x["layer"] if x else [(f"{k}단", None, None) for k in range(1, 9)], 5)]):
        for j, h in enumerate([lab_, "투입 die", "불량 die", "rate (%)"]): hdr(ws, r + 1, c0 + j, h)
        n = len(rows)
        for k, (a, q, d) in enumerate(rows):
            rr = r + 2 + k
            put(ws, rr, c0, a); put(ws, rr, c0 + 1, q, fmt="#,##0"); put(ws, rr, c0 + 2, d, fmt="#,##0")
            L1, L2 = CL(c0 + 1), CL(c0 + 2)
            put(ws, rr, c0 + 3, f'=IF(OR({L1}{rr}="",N({L1}{rr})=0),"",{L2}{rr}/{L1}{rr}*100)', F(bold=True), NUM, CALC)
        rr = r + 2 + n
        put(ws, rr, c0, "전체", F(bold=True), fill=SUBF)
        L1, L2 = CL(c0 + 1), CL(c0 + 2)
        put(ws, rr, c0 + 1, f"=SUM({L1}{r+2}:{L1}{rr-1})", F(bold=True), "#,##0", SUBF); put(ws, rr, c0 + 2, f"=SUM({L2}{r+2}:{L2}{rr-1})", F(bold=True), "#,##0", SUBF)
        put(ws, rr, c0 + 3, f'=IF(N({L1}{rr})=0,"",{L2}{rr}/{L1}{rr}*100)', F(bold=True), NUM, SUBF)
        rc = f"{CL(c0+3)}{r+2}:{CL(c0+3)}{rr-1}"
        ws.conditional_formatting.add(rc, FormulaRule(formula=[f'AND(ISNUMBER({CL(c0+3)}{r+2}),{CL(c0+3)}{r+2}>=1.5*{CL(c0+3)}${rr})'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
        ch = BarChart(); ch.type = "col"; ch.height = 5.2; ch.width = 9.5; ch.legend = None
        ch.add_data(Reference(ws, min_col=c0 + 3, min_row=r + 1, max_row=r + 1 + n), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=c0, min_row=r + 2, max_row=r + 1 + n))
        ch.title = f"{lab_}별 rate (%)"; ch.series[0].graphicalProperties.solidFill = BLUE
        ch.x_axis.delete = False; ch.y_axis.delete = False
        ws.add_chart(ch, f"{CL(c0)}{r+13}")
    ws[f"A{r+11}"] = "※ 전체 대비 1.5배 이상 = 빨강 (집중 인자 후보). 다른 인자(lot, wafer, die 위치, shift)는 표를 복사해서 추가"
    ws[f"A{r+11}"].font = F(size=9, color="5F5E5A")
    r = 62; sec(r, "5. 가설 및 검증")
    for j, h in enumerate(["No", "가설", None, "검증 방법", None, "결과", None, "판정"]):
        if h: hdr(ws, r + 1, j + 1, h)
    ws.merge_cells(start_row=r + 1, start_column=2, end_row=r + 1, end_column=3); ws.merge_cells(start_row=r + 1, start_column=4, end_row=r + 1, end_column=5); ws.merge_cells(start_row=r + 1, start_column=6, end_row=r + 1, end_column=7)
    hyp = x["hyp"] if x else [("", "", "", "")] * 3
    for k, (a, b, c3, d4) in enumerate(hyp):
        rr = r + 2 + k
        put(ws, rr, 1, k + 1, CAL)
        for (c1, c2, v) in [(2, 3, a), (4, 5, b), (6, 7, c3)]:
            ws.merge_cells(start_row=rr, start_column=c1, end_row=rr, end_column=c2); put(ws, rr, c1, v or None, al=LEFT); ws.cell(row=rr, column=c2).border = BOX
        put(ws, rr, 8, d4 or None, F(bold=True, color="0000FF")); ws.row_dimensions[rr].height = 30
    dv(ws, LREF["가설 판정"], f"H{r+2}:H{r+1+len(hyp)}")
    ws.conditional_formatting.add(f"H{r+2}:H{r+1+len(hyp)}", FormulaRule(formula=[f'H{r+2}="채택"'], fill=PatternFill("solid", fgColor="D4EDDA"), font=Font(bold=True, color="1E7B34")))
    r = 68; sec(r, "6. 원인 결론")
    for k, (a, v) in enumerate([("Root cause", x["root"] if x else None), ("원인 구분", x["cause_type"] if x else None), ("원인 공정", x["cause_proc"] if x else None)]):
        rr = r + 1 + k; lab(rr, 1, a); ws.merge_cells(start_row=rr, start_column=2, end_row=rr, end_column=8)
        put(ws, rr, 2, v, F(bold=(k == 0), color="0000FF"), al=LEFT); [setattr(ws.cell(row=rr, column=cc), "border", BOX) for cc in range(3, 9)]
    ws.row_dimensions[r + 1].height = 30
    dv(ws, LREF["원인 구분"], f"B{r+2}")
    r = 73; sec(r, "7. 대책")
    for j, h in enumerate(["구분", "대책 내용", None, None, None, "담당", "일정", "상태"]):
        if h: hdr(ws, r + 1, j + 1, h)
    ws.merge_cells(start_row=r + 1, start_column=2, end_row=r + 1, end_column=5)
    act = x["act"] if x else [("단기", "", "", "", ""), ("장기", "", "", "", ""), ("수평전개", "", "", "", "")]
    for k, (g, a, o, d_, s_) in enumerate(act):
        rr = r + 2 + k
        put(ws, rr, 1, g, F(bold=True)); ws.merge_cells(start_row=rr, start_column=2, end_row=rr, end_column=5)
        put(ws, rr, 2, a or None, al=LEFT); [setattr(ws.cell(row=rr, column=cc), "border", BOX) for cc in range(3, 6)]
        put(ws, rr, 6, o or None); put(ws, rr, 7, d_ or None); put(ws, rr, 8, s_ or None)
    dv(ws, LREF["대책 상태"], f"H{r+2}:H{r+1+len(act)}")
    r = 80; sec(r, "8. 효과 확인 (발생 주차 이후 자동)")
    for j, h in enumerate(["구분", "발생 주차", "+1주", "+2주", "+3주", "+4주", "Target", "판정"]): hdr(ws, r + 1, j + 1, h)
    put(ws, r + 2, 1, "rate (%)", F(bold=True))
    for k in range(5):
        put(ws, r + 2, 2 + k, f'=IF($F$5="","",{rate_at(key, f"$F$5+{k}")})', F(bold=(k == 0)), NUM, CALC)
    put(ws, r + 2, 7, "=H6", CAL, NUM, CALC)
    put(ws, r + 2, 8, f'=IF(COUNT(C{r+2}:F{r+2})=0,"확인 대기",IF(COUNTIF(C{r+2}:F{r+2},">"&G{r+2})=0,"효과 확인","미달 / 진행"))', F(bold=True), fill=CALC)
    for rr in list(range(19, 24)) + list(range(27, 35)): ws.row_dimensions[rr].height = 28
    for rr in range(37, 48): ws.row_dimensions[rr].height = 18
    ws.freeze_panes = "A7"
if EX: rca_sheet(RCA_EX, D.RCA)
rca_sheet(RCAF, None)

# ============================ Step_Trend ============================
title(TR, "Step 별 세부 defect 구성 추이 (stacked)", "Weekly_DR 연동 자동 그래프 · 막대 높이 = step DR · 색 = 세부 defect · 그래프 복사 → PPT 붙여넣기")
for i, (code, name, *_r, defs) in enumerate(D.STEPS):
    r0 = DRROW[i]
    TR.cell(row=3 + i, column=40, value=f'=Weekly_DR!A{r0}&" "&Weekly_DR!B{r0}&" : 세부 defect 구성 (%)"').font = F(color="FFFFFF")
    bc = BarChart(); bc.type = "col"; bc.grouping = "stacked"; bc.overlap = 100; bc.gapWidth = 40
    for k in range(len(defs)):
        rr = r0 + 2 + k
        s = Series(Reference(WD, min_col=C0, max_col=C0 + NW - 1, min_row=rr), title=None)
        s.tx = SeriesLabel(strRef=StrRef(f"'Weekly_DR'!$D${rr}", strCache=StrData(ptCount=1, pt=[StrVal(idx=0, v=defs[k][0])])))
        bc.series.append(s)
    bc.set_categories(Reference(WD, min_col=C0, max_col=C0 + NW - 1, min_row=5))
    bc.title = Title(tx=Text(strRef=StrRef(f"'Step_Trend'!$AN${3+i}", strCache=StrData(ptCount=1, pt=[StrVal(idx=0, v=f"{code} {name} : 세부 defect 구성 (%)")]))), overlay=False)
    bc.height = 7; bc.width = 15.5; bc.legend.position = "b"
    bc.x_axis.tickLblSkip = 4; bc.x_axis.delete = False; bc.y_axis.delete = False; bc.y_axis.number_format = "0.0"
    TR.add_chart(bc, f"{'A' if i % 2 == 0 else 'J'}{4 + (i // 2) * 15}")
TR.column_dimensions["AN"].hidden = True

# ============================ Dashboard ============================
title(DASH, f"{D.PRODUCT} {D.SITE} {D.LAYER} DR Dashboard", None)
DASH["A2"] = "='설정'!B7&\"  기준   |   상승/하락 판정 기준은 설정 시트\""; DASH["A2"].font = F(size=10, color="5F5E5A")
cards = [("총 DR 금주 (%)", f"=WoW_분석!J{SAL}", NUM, LIGHT), ("전주 (%)", f"=WoW_분석!I{SAL}", NUM, LIGHT),
         ("Δ (%p)", f"=WoW_분석!K{SAL}", "+0.00;-0.00;0.00", LIGHT), ("▲ 상승 step", f'=COUNTIF(WoW_분석!N{SA0}:N{SAL-1},"▲ 상승")', "0", "F8D7DA"),
         ("UCL 초과 step", f'=COUNTIF(WoW_분석!O{SA0}:O{SAL-1},"초과")', "0", "F8D7DA"),
         ("연속 상승 defect", f'=COUNTIF(WoW_분석!P{SB0}:P{SBL},">="&{TCONS})', "0", "FFF3CD"),
         ("Open issue", f'=COUNTIFS({ILR("A")},"<>",{ILR("Q")},"<>Close")', "0", "FFF3CD")]
for j, (lab_, f, fm, col) in enumerate(cards):
    c0 = 1 + j * 2
    DASH.merge_cells(start_row=4, start_column=c0, end_row=4, end_column=c0 + 1); DASH.merge_cells(start_row=5, start_column=c0, end_row=5, end_column=c0 + 1)
    a = DASH.cell(row=4, column=c0, value=lab_); a.font = F(bold=True, color="FFFFFF"); a.fill = HDR; a.alignment = CEN
    b = DASH.cell(row=5, column=c0, value=f); b.font = F(bold=True, size=20, color=NAVY); b.alignment = CEN; b.number_format = fm
    b.fill = PatternFill("solid", fgColor=col)
    for cc in (c0, c0 + 1): DASH.cell(row=4, column=cc).border = BOX; DASH.cell(row=5, column=cc).border = BOX
DASH.row_dimensions[5].height = 40
dh = [("Step", 7), ("MI 계측 step", 17), ("Target", 7), ("전주", 7), ("금주", 7), ("Δ (%p)", 8), ("판정", 8), ("UCL", 6), ("주요 기여", 12), ("기여 Δ", 7), ("연계 Issue", 16)]
for j, (h, w) in enumerate(dh): hdr(DASH, 7, j + 1, h, w)
for i in range(len(D.STEPS) + 1):
    r = 8 + i; s = SA0 + i
    for j, col in enumerate(["A", "B", "C", "I", "J", "K", "N", "O", "Q", "R", "T"]):
        fm = {"C": NUM, "I": NUM, "J": NUM, "K": "+0.00;-0.00;0.00", "R": "+0.00;-0.00;0.00"}.get(col)
        put(DASH, r, j + 1, f'=IF(WoW_분석!{col}{s}="","",WoW_분석!{col}{s})', LNK if i < len(D.STEPS) else F(bold=True), fm, DRF if i == len(D.STEPS) else None, al=LEFT if col in ("B", "T") else CEN)
    DASH.row_dimensions[r].height = 20
DL = 8 + len(D.STEPS)
for t, (bg, fg) in SIGF.items():
    DASH.conditional_formatting.add(f"G8:G{DL}", FormulaRule(formula=[f'G8="{t}"'], fill=PatternFill("solid", fgColor=bg), font=Font(bold=True, color=fg)))
DASH.conditional_formatting.add(f"F8:F{DL}", FormulaRule(formula=['AND(ISNUMBER(F8),F8>0)'], font=Font(bold=True, color="C00000")))
DASH.conditional_formatting.add(f"F8:F{DL}", FormulaRule(formula=['AND(ISNUMBER(F8),F8<0)'], font=Font(bold=True, color="1E7B34")))
DASH.conditional_formatting.add(f"H8:H{DL}", FormulaRule(formula=['H8="초과"'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
# heatmap
hc0 = 13
hdr(DASH, 7, hc0, "Step", 7)
for k in range(8):
    off = 7 - k
    hdr(DASH, 7, hc0 + 1 + k, f'="W"&TEXT({WK}-{off},"00")' if off else f'="W"&TEXT({WK},"00")', 7)
hdr(DASH, 6, hc0, None); DASH.merge_cells(start_row=6, start_column=hc0, end_row=6, end_column=hc0 + 8)
DASH.cell(row=6, column=hc0).value = "최근 8주 step DR heat map (step 별 색 비교 : 초록 낮음 → 빨강 높음)"
for i in range(len(D.STEPS)):
    r = 8 + i
    put(DASH, r, hc0, f"=Weekly_DR!A{DRROW[i]}", LNK)
    for k in range(8):
        off = 7 - k
        put(DASH, r, hc0 + 1 + k, f"={at_row(DRROW[i], WK + (f'-{off}' if off else ''))}", CAL, NUM)
    rg = f"{CL(hc0+1)}{r}:{CL(hc0+8)}{r}"
    DASH.conditional_formatting.add(rg, ColorScaleRule(start_type="min", start_color="C6EFCE", mid_type="percentile", mid_value=50, mid_color="FFEB9C", end_type="max", end_color="F4A6A6"))
# Top5 copy
DASH[f"A{DL+2}"] = "세부 defect 상승 Top 5"; DASH[f"A{DL+2}"].font = F(bold=True, color=NAVY, size=11)
for j, h in enumerate(["순위", "Step · Defect", "전주", "금주", "Δ (%p)", "연계 Issue"]): hdr(DASH, DL + 3, 1 + j, h)
for cc in (7, 8): hdr(DASH, DL + 3, cc, None)
DASH.merge_cells(start_row=DL + 3, start_column=6, end_row=DL + 3, end_column=8)
for k in range(5):
    r = DL + 4 + k
    for j, col in enumerate(["A", "B", "C", "D", "E", "F"]):
        fm = NUM if j in (2, 3) else ("+0.00;-0.00;0.00" if j == 4 else None)
        put(DASH, r, 1 + j, f'=IF(WoW_분석!{col}{20+k}="","",WoW_분석!{col}{20+k})', F(bold=(j in (1, 4)), color="C00000" if j == 4 else "008000"), fm, al=LEFT if j == 1 else CEN)
    for cc in (7, 8): DASH.cell(row=r, column=cc).border = BOX
    DASH.merge_cells(start_row=r, start_column=6, end_row=r, end_column=8)
# total chart
bc = BarChart(); bc.type = "col"; bc.grouping = "stacked"; bc.overlap = 100; bc.gapWidth = 40
for i, (code, *_r) in enumerate(D.STEPS):
    s = Series(Reference(WD, min_col=C0, max_col=C0 + NW - 1, min_row=DRROW[i]), title=None)
    s.tx = SeriesLabel(strRef=StrRef(f"'Weekly_DR'!$A${DRROW[i]}", strCache=StrData(ptCount=1, pt=[StrVal(idx=0, v=code)])))
    bc.series.append(s)
bc.set_categories(Reference(WD, min_col=C0, max_col=C0 + NW - 1, min_row=5))
bc.title = f"{D.LAYER} 총 DR 추이 (step 별 누적, %)"; bc.height = 9; bc.width = 24; bc.legend.position = "b"
bc.x_axis.tickLblSkip = 4; bc.x_axis.delete = False; bc.y_axis.delete = False; bc.y_axis.number_format = "0.0"
DASH.add_chart(bc, f"I{DL+2}")
DASH.freeze_panes = "A7"

# ============================ README ============================
README.column_dimensions["A"].width = 3; README.column_dimensions["B"].width = 20; README.column_dimensions["C"].width = 100
README["B1"] = f"{D.PRODUCT} {D.SITE} {D.LAYER} DR Weekly Monitoring"; README["B1"].font = F(size=18, bold=True, color=NAVY)
README["B2"] = ("[예시 파일] 2027 가상 데이터 · 기준 W22 · step/defect 명칭과 수치는 모두 예시" if EX else
                "[빈 템플릿] step·defect 명칭은 예시 → Weekly_DR 좌측에서 실제 명칭으로 수정. Issue/Comment 첫 행은 예시 행 (덮어쓰거나 삭제)")
README["B2"].font = F(size=10, bold=True, color="C00000")
rows = [("시트", "용도"),
        ("Dashboard", "총 DR · 상승 step · UCL 초과 · 연속 상승 · open issue 카드 + step 표 + 최근 8주 heat map + 상승 Top5 + 총 DR 누적 그래프 (전부 자동)"),
        ("WoW_분석", "① step DR 금주 vs 전주 (Δ, 판정, UCL, 연속 상승, 주요 기여 defect, 기여율, 연계 issue, ★자동 요약 문구) ② 세부 defect 상승/하락 Top5 ③ 세부 defect 전체 WoW"),
        ("Weekly_DR", "★ 유일한 수치 입력 시트. 9 step × defect 6 slot. 세부 defect rate(%) 입력 → step DR · 총 DR 자동. 검사 die 수는 참고 입력"),
        ("Step_Trend", "step 별 세부 defect stacked 추이 그래프 9개 (PPT 복사용)"),
        ("Issue_Log", "DR 상승 이슈 등록·F/U. 등록 시/현재 rate 자동, 3주 연속 target 이하 시 'Close 가능' 자동, Action Item 연계 칸"),
        ("Weekly_Comment", "주차별 변동 코멘트 누적 (WoW 자동 문구 붙여넣고 원인 보완) → 주간보고서 · PPT 문구 원본"),
        ("RCA_Form", "DR 상승 원인분석 양식 (계측 이상 확인 → 4M → commonality → 가설 검증 → 원인 → 대책 → 효과 확인 자동). Issue 1건 = 시트 복사 1장"),
        ("설정", "기준 주차, 판정 기준(%p, %), 연속 상승 주수, 드롭다운 목록"),
        ("", ""),
        ("매주 순서", "① Weekly_DR 에 금주 세부 defect rate 입력 → ② 설정 기준 주차 변경 → ③ WoW_분석 · Dashboard 확인"),
        ("", "④ ▲상승 / UCL 초과 / 연속 상승 step → 계측 이상 여부 먼저 확인 → 필요시 Issue_Log 등록 + RCA 시트 복사 작성"),
        ("", "⑤ WoW 자동 요약 문구 → Weekly_Comment 에 붙여넣고 원인 보완 → PPT · Word 주간보고 갱신"),
        ("", "⑥ 4주 이상 지속 / 원인 공정 개선 필요 issue → Action Item tracker 에 과제로 등록 (Issue_Log 'Action Item 연계' 칸에 AI 번호)"),
        ("", ""),
        ("판정 규칙", "▲ 상승 : Δ ≥ 기준(%p) AND 전주 대비 ≥ 20% · ▼ 하락 : 반대 · UCL 초과 : 금주 > UCL · 연속 상승 : 전주 대비 상승이 n주 연속"),
        ("기여 defect", "step DR 이 올랐으면 가장 많이 오른 defect, 내렸으면 가장 많이 내린 defect · 기여율 = defect Δ ÷ step Δ"),
        ("Action Item 과 관계", "DR tracker = 매주 상시 monitoring (이슈 발견) · Action Item tracker = 연간 개선 과제 (근본 개선). 이슈가 커지면 과제로 승격, 번호로 상호 연결"),
        ("주의", "Weekly_DR 의 행 구조(step 8행 block)는 유지하세요. defect 추가는 빈 slot 에 이름 입력 · step 추가는 block 복사 대신 연락 (수식 범위 연동)")]
for j, (a, b) in enumerate(rows):
    r = 4 + j
    ca, cb = README.cell(row=r, column=2, value=a), README.cell(row=r, column=3, value=b)
    if j == 0:
        for c in (ca, cb): c.font = F(bold=True, color="FFFFFF"); c.fill = HDR; c.alignment = CEN
    elif a or b:
        ca.font = F(bold=True, color=NAVY); cb.font = F(); cb.alignment = LEFT; ca.border = BOX; cb.border = BOX
    README.row_dimensions[r].height = 22
for ws in wb.worksheets:
    ws.sheet_properties.tabColor = {"README": "5F5E5A", "설정": "5F5E5A", "Dashboard": NAVY, "Weekly_DR": "0000FF"}.get(ws.title, "C00000" if ws.title.startswith("RCA") else BLUE)
wb.active = 1
wb.save(OUT); print("saved", OUT)
