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
from openpyxl.worksheet.properties import Outline
from openpyxl.drawing.spreadsheet_drawing import TwoCellAnchor, AnchorMarker
import dr_data as D

MODE, OUT = sys.argv[1], sys.argv[2]
EX = MODE == "example"
CAP = 25                                   # step slot 수 (최대 25 step)
USED = len(D.STEPS)                        # 현재 사용 step 수 → 나머지 slot 은 접어서(그룹) 숨김
STEPS_X = D.STEPS + [None] * (CAP - len(D.STEPS))
FONT = "맑은 고딕"; NAVY, BLUE, LIGHT = "0C447C", "185FA5", "E6F1FB"
def F(**k): b = dict(name=FONT, size=10); b.update(k); return Font(**b)
thin = Side(style="thin", color="BFBFBF"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
HDR = PatternFill("solid", fgColor=NAVY); GH = PatternFill("solid", fgColor="5F5E5A")
CALC = PatternFill("solid", fgColor="F2F2F2"); SUBF = PatternFill("solid", fgColor=LIGHT)
DRF = PatternFill("solid", fgColor="DDEBF7"); YEL = PatternFill("solid", fgColor="FFF2CC")
INP, CAL, LNK = F(color="0000FF"), F(color="000000"), F(color="008000")
CEN = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
NUM = "0.00"
SIGF = {"▲ 상승": ("F8D7DA", "C00000"), "▼ 하락": ("D4EDDA", "1E7B34")}
STS = {"Close": "D9D9D9", "분석중": "FFF3CD", "Open": "F8D7DA", "대책중": "FCE4D6", "모니터링": "D6E4F0"}

wb = Workbook()
def sheet(n, first=False):
    ws = wb.active if first else wb.create_sheet(n); ws.title = n; ws.sheet_view.showGridLines = False; return ws
def title(ws, t, sub=None):
    ws["A1"] = t; ws["A1"].font = F(size=16, bold=True, color=NAVY); ws.row_dimensions[1].height = 26
    if sub: ws["A2"] = sub; ws["A2"].font = F(size=9, color="5F5E5A")
def hdr(ws, r, c, t, w=None, calc=False, fill=None):
    x = ws.cell(row=r, column=c, value=t); x.font = F(bold=True, color="FFFFFF"); x.fill = fill or (GH if calc else HDR)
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
def fold(ws, r1, r2):     # 안 쓰는 step slot 행 접기 (왼쪽 + 버튼으로 펼침)
    if r2 < r1: return
    ws.sheet_properties.outlinePr = Outline(summaryBelow=False, summaryRight=True)
    ws.row_dimensions.group(r1, r2, outline_level=1, hidden=True)
def merge(ws, r, c1, c2, r2=None):
    ws.merge_cells(start_row=r, start_column=c1, end_row=r2 or r, end_column=c2)
    for rr in range(r, (r2 or r) + 1):
        for cc in range(c1, c2 + 1): ws.cell(row=rr, column=cc).border = BOX

GUIDE = sheet("사용법", True); DASH = sheet("Dashboard"); PB = sheet("PPT_보고자료"); WD = sheet("Weekly_DR"); SM = sheet("Step_Master")
SDW = sheet("Step_DR_주간"); WOW = sheet("WoW_분석"); DW = sheet("Defect_WoW")
CAND = sheet("Issue_후보"); IL = sheet("Issue_Log"); CM = sheet("Weekly_Comment"); TR = sheet("Step_Trend"); RC = sheet("RCA_계산기"); S = sheet("설정")

# ============================ 설정 ============================
title(S, "설정", "판정 기준 · 드롭다운 목록. 보고 주차는 Dashboard 맨 위 노란 칸에서 지정 (비우면 최근 입력 주차 자동).")
hdr(S, 4, 1, "항목", 34); hdr(S, 4, 2, "값", 16)
NW = D.NCOL; LBLR = f"'설정'!$L$5:$L${4+NW}"; DTR = f"'설정'!$K$5:$K${4+NW}"
_auto = f'MAX(1,IFERROR(LOOKUP(2,1/(Step_DR_주간!$E${6+CAP}:${CL(4+NW)}${6+CAP}<>""),COLUMN(Step_DR_주간!$E${6+CAP}:${CL(4+NW)}${6+CAP})-4),1))'
params = [("적용 보고 주차 (자동 · 열 번호)", f'=IF(Dashboard!$C$3<>"",IFERROR(MATCH(Dashboard!$C$3,{LBLR},0),{_auto}),{_auto})', "0", True),
          ("첫 열 시작일 (WW 규칙의 시작 요일)", D.START, "yyyy-mm-dd", False),
          ("보고 주차 표기", f'=INDEX({LBLR},B5)&" ("&TEXT(INDEX({DTR},B5),"mm/dd")&"~"&TEXT(INDEX({DTR},B5)+6,"mm/dd")&")"', None, True),
          ("상승/하락 판정 : step DR Δ 기준 (%p)", 0.05, "0.00", False),
          ("상승/하락 판정 : 세부 defect Δ 기준 (%p)", 0.03, "0.00", False),
          ("상승/하락 판정 : 전주 대비 변화율 기준", 0.2, "0%", False),
          ("연속 상승 경고 주수", 3, "0", False),
          ("제품", D.PRODUCT, None, False), ("Site", D.SITE, None, False), ("Layer", D.LAYER, None, False),
          ("RCA 보고서 폴더 (Tracker 기준 상대 경로)", r"..\04_RCA_원인분석\\", None, False),
          ("WW 규칙", "ISO", None, False), ("보고 주차 WW (자동)", f"=INDEX({LBLR},B5)", None, True)]
for j, (a, v, fm, calc) in enumerate(params):
    r = 5 + j
    put(S, r, 1, a, CAL, al=LEFT); put(S, r, 2, v, CAL if calc else INP, fm, CALC if calc else None)
S["B15"].value = "..\\04_RCA_원인분석\\"
S["B8"].comment = Comment("Δ ≥ 기준(%p) 이고 변화율 ≥ 기준(%) 이면 '▲ 상승'. 가정값 : 실제 산포 보고 조정", "tracker")
WK, W01C = "'설정'!$B$5", "'설정'!$B$6"
TA_S, TA_D, TREL, TCONS = "'설정'!$B$8", "'설정'!$B$9", "'설정'!$B$10", "'설정'!$B$11"
LAYER = "'설정'!$B$14"
lists = [("Issue 상태", D.ISSUE_STATUS), ("원인 구분", D.CAUSE_TYPE), ("코멘트 구분", ["상승", "하락", "신규 issue", "계측 이상", "유지", "기타"])]
LREF = {}
for j, (nm, vals) in enumerate(lists):
    c = 4 + j; hdr(S, 4, c, nm, 13)
    for i in range(12): put(S, 5 + i, c, vals[i] if i < len(vals) else None)
    LREF[nm] = f"='설정'!${CL(c)}$5:${CL(c)}$16"
hdr(S, 4, 8, "Step code (자동)", 15)
dv(S, '"ISO,1월1일주(월),1월1일주(일)"', "B16")
S["B16"].comment = Comment("ISO = 월요일 시작, 1/4 포함 주가 W01 / 1월1일주(월) = 1/1 포함 주가 WW01, 월요일 시작 / 1월1일주(일) = 1/1 포함 주가 WW01, 일요일 시작. 첫 열 시작일(B6)도 같은 요일로 맞출 것", "tracker")
for j, h_ in enumerate(["열 n", "주 시작일", "WW (자동)"]): hdr(S, 4, 10 + j, h_, [6, 11, 9][j], calc=True)
rule = "'설정'!$B$16"
for n in range(1, NW + 1):
    r = 4 + n; d = f"K{r}"
    Y = f'IF({rule}="ISO",YEAR({d}+3),YEAR({d}+6))'
    w01 = (f'IF({rule}="ISO",DATE({Y},1,4)-WEEKDAY(DATE({Y},1,4),3),IF({rule}="1월1일주(월)",DATE({Y},1,1)-WEEKDAY(DATE({Y},1,1),3),DATE({Y},1,1)-WEEKDAY(DATE({Y},1,1),1)+1))')
    put(S, r, 10, n, CAL, fill=CALC); put(S, r, 11, f"=$B$6+7*{n-1}", CAL, "yyyy-mm-dd", CALC)
    put(S, r, 12, f'=RIGHT({Y},2)&"W"&TEXT(INT(({d}-{w01})/7)+1,"00")', F(bold=True), fill=CALC)
WKL = "'설정'!$B$17"
def wlab(k): return f'IF({WK}-{k}<1,"-",INDEX({LBLR},{WK}-{k}))' if k else f'INDEX({LBLR},{WK})'
def T2(x): return f'IF({x}="","",TEXT({x},"0.00"))'
def TD(x): return f'IF({x}="","",TEXT({x},"+0.00;-0.00;0.00"))'

# ============================ Step_Master ============================
NST = CAP; SM0 = 6; SML = SM0 + NST - 1
title(SM, f"Step Master (MI 계측 step · 최대 {CAP}개)", f"step 추가 = 빈 행에 code · 이름 · 담당 · DR Target/UCL 입력 → 전 시트 자동 반영 · 6~{SML}행 사용 (행 삽입 대신 빈 행 사용, 순서 변경 가능)")
for j, (h, w) in enumerate([("Step code", 10), ("MI 계측 step", 22), ("담당", 9), ("DR Target", 10), ("DR UCL", 10), ("defect 수 (자동)", 12)]): hdr(SM, 5, j + 1, h, w, calc=(j == 5))
for i, stx in enumerate(STEPS_X):
    r = SM0 + i
    code, name, own, tgt, ucl = stx[:5] if stx else (None,) * 5
    for c, v, fm in [(1, code, None), (2, name, None), (3, own, None), (4, tgt, NUM), (5, ucl, NUM)]: put(SM, r, c, v, F(bold=(c == 1), color="0000FF"), fm, al=LEFT if c == 2 else CEN)
    put(SM, r, 6, f'=IF(A{r}="","",COUNTIFS(Weekly_DR!$A:$A,A{r},Weekly_DR!$B:$B,"<>"))', CAL, "0", CALC)
SM[f"A{SML+2}"] = "※ step 이름·Target·UCL 수정은 여기서. Weekly_DR 의 Step 칸에는 이 code 를 그대로 입력 (드롭다운)"; SM[f"A{SML+2}"].font = F(size=9, color="5F5E5A")
SM.freeze_panes = "A6"
fold(SM, SM0 + USED + 3, SML)
SM[f"A{SML+3}"] = f"※ 빈 행 3개만 보이고 나머지(최대 {CAP} step)는 접혀 있음 → 왼쪽 + 버튼으로 펼쳐서 추가"; SM[f"A{SML+3}"].font = F(size=9, color="C00000")
for i in range(NST): put(S, 5 + i, 8, f"=INDEX(Step_Master!$A:$A,ROW()+1)", LNK)
STEPLIST = f"=Step_Master!$A${SM0}:$A${SML}"

# ============================ Weekly_DR (값만 · 수식 없음) ============================
title(WD, f"Weekly DR 입력 : {D.PRODUCT} {D.SITE} {D.LAYER}",
      "★ 매주 여기만 입력 · 1행 = defect 1개 · defect 추가 = 아무 곳에 행 삽입 후 Step·Defect 입력 / 삭제 = 행 삭제 / 순서 변경 OK (수식이 없어서 깨지지 않음) · 1~5행(머리글)은 건드리지 말 것")
C0 = 6; CLAST = CL(C0 + NW - 1)
WD0 = 6; NCAP = 400; WDL = WD0 + NCAP - 1     # 분석 용량 400 행
heads = [("Step", 8), ("Defect", 16), ("담당", 8), ("Target", 7), ("UCL", 7)]
for j, (h, w) in enumerate(heads):
    hdr(WD, 5, j + 1, h, w); hdr(WD, 3, j + 1, None); hdr(WD, 4, j + 1, None)
for n in range(1, NW + 1):
    c = C0 + n - 1; L = CL(c)
    put(WD, 3, c, f'=IF(MONTH({L}4)<>MONTH({L}4-7),MONTH({L}4)&"월","")' if n > 1 else f'=MONTH({L}4)&"월"', F(bold=True, color=NAVY, size=9), fill=SUBF)
    put(WD, 4, c, f"=INDEX({DTR},{n})", F(size=8), "m/d", CALC)
    hdr(WD, 5, c, f"=INDEX({LBLR},{n})", 7.5)
r = WD0
for code, name, own, tgt, ucl, defs in D.STEPS:
    for (dn, base, dt_, du) in defs:
        put(WD, r, 1, code, F(bold=True, color="0000FF")); put(WD, r, 2, dn, INP, al=LEFT); put(WD, r, 3, None)
        put(WD, r, 4, dt_, INP, NUM); put(WD, r, 5, du, INP, NUM)
        for n in range(1, NW + 1):
            v = D.RATES[(code, dn)].get(n - D.OFF) if EX else None
            if not EX: v = None
            put(WD, r, C0 + n - 1, v, INP, NUM)
        r += 1
WD_USED = r - 1
for rr in range(r, WD0 + 60):
    for c in range(1, C0 + NW): put(WD, rr, c, None, INP, NUM if c >= 4 else None)
WD.freeze_panes = WD.cell(row=WD0, column=C0)
CFR = f"A{WD0}:{CLAST}2000"
WD.conditional_formatting.add(CFR, FormulaRule(formula=[f'AND($A{WD0}<>"",$A{WD0}<>$A{WD0-1})'], border=Border(top=Side(style="medium", color=NAVY))))
WD.conditional_formatting.add(CFR, FormulaRule(formula=[f'AND($A{WD0}<>"",ISODD(IFERROR(MATCH($A{WD0},Step_Master!$A:$A,0),0)))'], fill=PatternFill("solid", fgColor="F3F8FD")))
WD.conditional_formatting.add(f"{CL(C0)}{WD0}:{CLAST}2000", FormulaRule(formula=[f'AND(ISNUMBER({CL(C0)}{WD0}),ISNUMBER($E{WD0}),{CL(C0)}{WD0}>$E{WD0})'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
WD.conditional_formatting.add(f"A{WD0}:A2000", FormulaRule(formula=[f'AND($A{WD0}<>"",ISNA(MATCH($A{WD0},Step_Master!$A:$A,0)))'], fill=PatternFill("solid", fgColor="FF9999")))
WD.conditional_formatting.add(f"B{WD0}:B2000", FormulaRule(formula=[f'AND($B{WD0}<>"",COUNTIFS($A:$A,$A{WD0},$B:$B,$B{WD0})>1)'], fill=PatternFill("solid", fgColor="FFC000")))
WD.conditional_formatting.add(f"{CL(C0)}3:{CLAST}2000", FormulaRule(formula=[f"COLUMN()-{C0-1}={WK}"], border=Border(left=Side(style="medium", color="E46C0A"), right=Side(style="medium", color="E46C0A"))))
dv(WD, STEPLIST, f"A{WD0}:A2000")
WD["G1"] = ("※ 남색 굵은 선 = step 경계 · 빨간 칸 = UCL 초과 · 주황 테두리 = 보고 주차 · Step 칸 빨강 = Step_Master 에 없는 code · Defect 칸 주황 = 같은 step 에 중복 defect"); WD["G1"].font = F(size=9, color="C00000")

# ============================ Defect_WoW (Weekly_DR 행 1:1 미러 · 자동) ============================
title(DW, "세부 defect WoW (자동) : Weekly_DR 각 행을 같은 행 번호로 그대로 분석", None)
DW["A2"] = f'="보고 주차 : "&\'설정\'!B7&"  ·  Weekly_DR 에 행을 넣거나 빼면 이 시트도 자동으로 따라감 (최대 {NCAP}행)"'; DW["A2"].font = F(size=9, color="5F5E5A")
SB0, SBL = WD0, WDL
bh = ["Step", "Defect", "Target", "UCL"] + [None] * 6 + ["Δ (%p)", "Δ %", "4주 평균", "판정", "UCL", "연속\n상승", "rank key", "연계 Issue (open)", "key", "Issue 후보", "후보 사유", "h_cand", "h_rank", "h_contrib", "h_cur", "MI 계측 step"]
for j, h_ in enumerate(bh): hdr(DW, 5, j + 1, h_, calc=True)
for k in range(6):
    off = 5 - k; DW.cell(row=5, column=5 + k, value=f"={wlab(off)}")
for c, w in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [7, 14, 7, 7, 7, 7, 7, 7, 7, 7, 8, 7, 8, 8, 6, 6, 6, 14, 12, 10, 14, 5, 5, 5, 5, 16]): DW.column_dimensions[c].width = w
DW.row_dimensions[5].height = 30
def VAL(wk): return f'IF(OR(({wk})<1,({wk})>{NW}),"",IF(INDEX(Weekly_DR!${CL(C0)}:${CLAST},ROW(),{wk})="","",INDEX(Weekly_DR!${CL(C0)}:${CLAST},ROW(),{wk})))'
for r in range(SB0, SBL + 1):
    g = lambda col: f"INDEX(Weekly_DR!${col}:${col},ROW())"
    put(DW, r, 1, f'=IF(OR({g("A")}="",{g("B")}=""),"",{g("A")})', LNK); put(DW, r, 2, f'=IF(A{r}="","",{g("B")})', LNK, al=LEFT)
    put(DW, r, 3, f'=IF(OR(A{r}="",{g("D")}=""),"",{g("D")})', LNK, NUM); put(DW, r, 4, f'=IF(OR(A{r}="",{g("E")}=""),"",{g("E")})', LNK, NUM)
    for k in range(6):
        off = 5 - k
        put(DW, r, 5 + k, f'=IF($A{r}="","",{VAL(WK + (f"-{off}" if off else ""))})', CAL, NUM)
    put(DW, r, 11, f'=IF(OR(J{r}="",I{r}=""),"",J{r}-I{r})', F(bold=True), "+0.00;-0.00;0.00")
    put(DW, r, 12, f'=IF(OR(K{r}="",N(I{r})=0),"",K{r}/I{r})', CAL, "+0%;-0%;0%")
    put(DW, r, 13, f'=IF(A{r}="","",IFERROR(AVERAGE(F{r}:I{r}),""))', CAL, NUM)
    put(DW, r, 14, f'=IF(K{r}="","",IF(AND(K{r}>={TA_D},OR(N(I{r})=0,K{r}/I{r}>={TREL})),"▲ 상승",IF(AND(K{r}<=-{TA_D},N(I{r})<>0,-K{r}/I{r}>={TREL}),"▼ 하락","- 유지")))', F(bold=True))
    put(DW, r, 15, f'=IF(OR(J{r}="",D{r}=""),"",IF(J{r}>D{r},"초과",""))', F(bold=True, color="C00000"))
    put(DW, r, 16, f'=IF(OR(J{r}="",I{r}=""),"",IF(J{r}>I{r},1+IF(AND(H{r}<>"",I{r}>H{r}),1+IF(AND(G{r}<>"",H{r}>G{r}),1+IF(AND(F{r}<>"",G{r}>F{r}),1+IF(AND(E{r}<>"",F{r}>E{r}),1,0),0),0),0),0))', CAL, "0")
    put(DW, r, 17, f'=IF(K{r}="","",K{r}+ROW()/1E9)', F(color="A6A6A6", size=8), "0.0000", CALC)
    put(DW, r, 19, f'=IF(A{r}="","",A{r}&"|"&B{r})', F(size=8, color="A6A6A6"), fill=CALC)
    reason = f'IF(N{r}="▲ 상승","상승 ","")&IF(O{r}="초과","UCL초과 ","")&IF(N(P{r})>={TCONS},P{r}&"주연속상승","")'
    put(DW, r, 21, f'=IF(OR(A{r}="",J{r}=""),"",TRIM({reason}))', CAL)
    put(DW, r, 22, f'=IF(T{r}="등록 필요",ROW(),"")', F(size=8, color="A6A6A6"), fill=CALC)
    put(DW, r, 25, f'=IF(OR(A{r}="",J{r}=""),"",J{r}+ROW()/1E9)', F(size=8, color="A6A6A6"), "0.000", CALC)
    put(DW, r, 23, f'=IF(Y{r}="","",A{r}&"#"&(COUNTIFS($A${SB0}:$A${SBL},A{r},$Y${SB0}:$Y${SBL},">"&Y{r})+1))', F(size=8, color="A6A6A6"), fill=CALC)
    put(DW, r, 24, f'=IF(K{r}="","",A{r}&"|"&TEXT(K{r},"0.000000"))', F(size=8, color="A6A6A6"), fill=CALC)
    put(DW, r, 26, f'=IF(A{r}="","",IFERROR(INDEX(Step_Master!$B:$B,MATCH(A{r},Step_Master!$A:$A,0)),"(미등록 step)"))', LNK, al=LEFT)
for c in ("V", "W", "X", "Y"): DW.column_dimensions[c].hidden = True
DW.freeze_panes = "C6"
DWR = lambda col: f"Defect_WoW!${col}${SB0}:${col}${SBL}"
def rate_at(key, wk):
    m = f"MATCH({key},Defect_WoW!$S:$S,0)"
    return f'IFERROR(IF(OR(({wk})<1,({wk})>{NW}),"",IF(INDEX(Weekly_DR!${CL(C0)}:${CLAST},{m},{wk})="","",INDEX(Weekly_DR!${CL(C0)}:${CLAST},{m},{wk}))),"")'

# ============================ Step_DR_주간 (자동) ============================
title(SDW, "Step DR 주간 (자동) : step DR = Weekly_DR 에서 같은 Step code 를 가진 defect rate 합 (SUMIFS)", "+ 아래쪽 : step 별 상위 5 defect + 기타 (Step_Trend 그래프 · PPT 용) · 이 시트는 입력하지 않음")
for j, (h, w) in enumerate([("Step", 7), ("MI 계측 step", 18), ("Target", 7), ("UCL", 7)]): hdr(SDW, 5, j + 1, h, w, calc=True)
for n in range(1, NW + 1): hdr(SDW, 5, 4 + n, f"=INDEX({LBLR},{n})", 7.5, calc=True)
DRROW = [6 + i for i in range(NST)]; TOT = 6 + NST
SDC0 = 5; SDLAST = CL(SDC0 + NW - 1)   # E..BD
for i in range(NST):
    r = DRROW[i]
    put(SDW, r, 1, f'=IF(INDEX(Step_Master!$A:$A,ROW())="","",INDEX(Step_Master!$A:$A,ROW()))', F(bold=True))
    put(SDW, r, 2, f'=IF(A{r}="","",INDEX(Step_Master!$B:$B,ROW()))', LNK, al=LEFT)
    put(SDW, r, 3, f'=IF(A{r}="","",INDEX(Step_Master!$D:$D,ROW()))', LNK, NUM); put(SDW, r, 4, f'=IF(A{r}="","",INDEX(Step_Master!$E:$E,ROW()))', LNK, NUM)
    for n in range(1, NW + 1):
        col = f"INDEX(Weekly_DR!${CL(C0)}:${CLAST},0,{n})"
        put(SDW, r, 4 + n, f'=IF($A{r}="","",IF(COUNTIFS(Weekly_DR!$A:$A,$A{r},{col},"<>")=0,"",SUMIFS({col},Weekly_DR!$A:$A,$A{r})))', CAL, NUM)
put(SDW, TOT, 1, "TOTAL", F(bold=True, color="FFFFFF"), fill=PatternFill("solid", fgColor=BLUE))
put(SDW, TOT, 2, f"{D.LAYER} 총 DR", F(bold=True), fill=DRF); put(SDW, TOT, 3, f"=SUM(C6:C{TOT-1})", F(bold=True), NUM, DRF); put(SDW, TOT, 4, f"=SUM(D6:D{TOT-1})", F(bold=True), NUM, DRF)
for n in range(1, NW + 1):
    L = CL(4 + n); put(SDW, TOT, 4 + n, f'=IF(COUNT({L}6:{L}{TOT-1})=0,"",SUM({L}6:{L}{TOT-1}))', F(bold=True), NUM, DRF)
SDW.conditional_formatting.add(f"E6:{SDLAST}{TOT-1}", FormulaRule(formula=['AND(ISNUMBER(E6),ISNUMBER($D6),E6>$D6)'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
SDW.conditional_formatting.add(f"E3:{SDLAST}{TOT}", FormulaRule(formula=[f"COLUMN()-4={WK}"], border=Border(left=Side(style="medium", color="E46C0A"), right=Side(style="medium", color="E46C0A"))))
SDW.freeze_panes = "E6"
# top5 + 기타 blocks
TOPN = 5; TB0 = TOT + 3
SDW[f"A{TB0-1}"] = "▼ step 별 세부 defect 상위 5 (보고 주차 rate 기준) + 기타 = Step_Trend 그래프 원본"; SDW[f"A{TB0-1}"].font = F(bold=True, color=NAVY, size=11)
TBLK = {}
for i in range(NST):
    r0 = TB0 + i * (TOPN + 2)
    hdr(SDW, r0, 1, f"=A{DRROW[i]}", calc=True); hdr(SDW, r0, 2, f'=B{DRROW[i]}&" 구성"', calc=True)
    rows = []
    for k in range(TOPN):
        r = r0 + 1 + k; rows.append(r)
        mrow = f'MATCH($A${r0}&"#{k+1}",Defect_WoW!$W:$W,0)'
        put(SDW, r, 1, f"=A{r0}", F(color="A6A6A6")); put(SDW, r, 2, f'=IFERROR(INDEX(Defect_WoW!$B:$B,{mrow}),"")', CAL, al=LEFT)
        for n in range(1, NW + 1):
            put(SDW, r, 4 + n, f'=IF($B{r}="","",IFERROR(IF(INDEX(Weekly_DR!${CL(C0)}:${CLAST},{mrow},{n})="","",INDEX(Weekly_DR!${CL(C0)}:${CLAST},{mrow},{n})),""))', CAL, NUM)
    r = r0 + 1 + TOPN; rows.append(r)
    put(SDW, r, 1, f"=A{r0}", F(color="A6A6A6")); put(SDW, r, 2, "기타", F(color="5F5E5A"))
    for n in range(1, NW + 1):
        L = CL(4 + n)
        put(SDW, r, 4 + n, f'=IF({L}{DRROW[i]}="","",MAX(0,{L}{DRROW[i]}-SUM({L}{r0+1}:{L}{r0+TOPN})))', CAL, NUM)
    TBLK[i] = (r0, rows)
fold(SDW, 6 + USED, TOT - 1)
for i in range(USED, NST):
    r0_, rows_ = TBLK[i]; fold(SDW, r0_, rows_[-1])
def at_row(r, wk):
    rg = f"Step_DR_주간!${CL(SDC0)}${r}:${SDLAST}${r}"
    return f'IF(OR(({wk})<1,({wk})>{NW}),"",IF(INDEX({rg},1,{wk})="","",INDEX({rg},1,{wk})))'
KR = "Defect_WoW!$S:$S"
def step_rate(stepx, wk):
    m = f"MATCH({stepx},Step_DR_주간!$A$6:$A${TOT-1},0)+5"
    return f'IFERROR(IF(OR(({wk})<1,({wk})>{NW}),"",IF(INDEX(Step_DR_주간!$E:${SDLAST},{m},{wk})="","",INDEX(Step_DR_주간!$E:${SDLAST},{m},{wk}))),"")'
def rate2(stepx, defx, wk):
    return f'IF(OR({defx}="",{defx}="DR"),{step_rate(stepx, wk)},{rate_at(stepx + "&\"|\"&" + defx, wk)})'
WLAST = 2000

# ============================ Issue_Log ============================
title(IL, "Issue Log (DR issue 등록 양식 · 1행 = issue 1건)", "등록 : Issue_후보 시트에 뜬 항목 확인 → 맨 아래 빈 행에 ① 입력 (ID 는 우측 '다음 Issue ID' 사용) · 분석하면서 ② RCA 요약 · ③ 대책/F·U 를 채움 · 상세 RCA(그림 포함)는 Word 보고서로 작성 후 파일명 기입")
groups = [("① 등록 (issue 발생 시)", 1, 9, "185FA5"), ("② 원인분석 요약 (RCA)", 10, 15, "7F6084"), ("③ 대책 · F/U (매주 갱신)", 16, 29, "1E7B34")]
ih = [("Issue ID", 12, 0), ("등록 주차\n(WW)", 8, 0), ("Step", 7, 0), ("Defect\n(DR=step 전체)", 11, 0), ("현상 요약", 28, 0), ("등록 시\nrate", 8, 1), ("현재\nrate", 8, 1),
      ("변화\n(%p)", 7, 1), ("Target", 7, 1),
      ("계측 확인 결과\n(real / 계측 기인)", 22, 0), ("집중 인자\n(commonality)", 22, 0), ("4M 변경점", 22, 0), ("원인 구분", 10, 0), ("Root cause\n(확정/추정)", 32, 0), ("원인 공정", 12, 0),
      ("담당(정)", 8, 0), ("담당(부)", 8, 0), ("단기 대책", 24, 0), ("장기 대책", 24, 0), ("차주 계획", 24, 0), ("상태", 9, 0), ("Close 판단\n(자동)", 11, 1),
      ("목표일", 11, 0), ("Close\n주차(WW)", 8, 0), ("경과\n주수", 6, 1), ("Action Item\n연계", 9, 0), ("RCA 보고서 파일명 (Word)", 30, 0), ("RCA\n열기", 7, 1), ("최근 업데이트", 26, 0)]
for t, c1, c2, col in groups:
    merge(IL, 3, c1, c2); x = IL.cell(row=3, column=c1, value=t); x.font = F(bold=True, color="FFFFFF"); x.fill = PatternFill("solid", fgColor=col); x.alignment = CEN
for j, (h, w, c) in enumerate(ih): hdr(IL, 4, j + 1, h, w, calc=bool(c))
HC = len(ih) + 1   # helper start (AD)
for k, h in enumerate(["h_step", "h_key", "h_new", "h_open", "h_close", "h_sort"]): hdr(IL, 4, HC + k, h, 6, calc=True)
IL.row_dimensions[4].height = 32
issues = D.ISSUES if EX else D.ISSUES[5:6]
RCAF = {"ISS-2027-06": "ISS-2027-06_RCA_SAT_nonwet_v1.docx"}
EXTRA = {  # 계측 확인, 집중 인자, 4M, 차주 계획
 "ISS-2027-01": ("real (review 기준)", "#3 호기 14/24건 편중", "head 평탄도 차이 추정", "#3 평탄도 측정 결과 vs edge_cr 상관"),
 "ISS-2027-02": ("real", "edge 영역 집중", "blade 수명 / 조건", "냉각수 유량 2차 DOE"),
 "ISS-2027-03": ("real", "BG #2 호기", "wheel 수명 초과", "-"),
 "ISS-2027-04": ("real", "EMC lot A2741", "자재 lot 변경", "-"),
 "ISS-2027-05": ("real (review 91%)", "debond #1 호기 편중 추정", "laser module 사용 시간 증가", "laser 출력 log 분석 → 원인 확정"),
 "ISS-2027-06": ("real (review 94% · 재검 96%)", "TCB #3 1.42% (타 0.3%) · 상위 5~8단", "#3 W21 stage heater 교체 PM", "#3 보정 후 SAT 결과 확인 · lot 재검"),
 "ISS-2027-07": ("계측 기인 (review real 18%)", "W22 recipe 변경 이후 전 설비", "insp recipe threshold 변경", "원복 후 2주 monitoring"),
}
NI = 60; IL0 = 5; ILL = IL0 + NI - 1
for i in range(NI):
    r = IL0 + i; x = issues[i] if i < len(issues) else None
    vals = {}
    if x:
        (iid, wk, st, df, ph, ct, cause, proc, o, sb, sh, lg, stt, due, cw, ai, rca, upd) = x
        e = EXTRA.get(iid, ("", "", "", ""))
        vals = {1: iid, 2: D.lbl(wk), 3: st, 4: df, 5: ph, 10: e[0], 11: e[1], 12: e[2], 13: ct, 14: cause, 15: proc, 16: o, 17: sb, 18: sh, 19: lg, 20: e[3],
                21: stt, 23: due, 24: (D.lbl(cw) if cw else None), 26: ai, 27: RCAF.get(iid), 29: upd}
    key = f'C{r}&"|"&IF(D{r}="","DR",D{r})'
    yr = f'YEAR({W01C})'
    short = f'"ISS-"&RIGHT(A{r},2)&" "&C{r}&" "&D{r}'
    prev = f"{CL(HC+2)}{r-1}" if i else '""'
    IB = f"IFERROR(MATCH(B{r},{LBLR},0),0)"
    calc = {6: f'=IF(OR(C{r}="",B{r}=""),"",{rate2(f"C{r}", f"D{r}", IB)})',
            7: f'=IF(C{r}="","",{rate2(f"C{r}", f"D{r}", WK)})',
            8: f'=IF(OR(F{r}="",G{r}=""),"",G{r}-F{r})',
            9: f'=IF(C{r}="","",IFERROR(INDEX(Defect_WoW!$C:$C,MATCH({key},{KR},0)),IFERROR(INDEX(Step_DR_주간!$C:$C,MATCH(C{r},Step_DR_주간!$A$6:$A${TOT-1},0)+5),"")))',
            22: (f'=IF(A{r}="","",IF(U{r}="Close","Close",IF(AND(ISNUMBER(I{r}),ISNUMBER(G{r}),'
                 f'N({rate2(f"C{r}", f"D{r}", WK+"-1")})>0,N({rate2(f"C{r}", f"D{r}", WK+"-2")})>0,G{r}<=I{r},N({rate2(f"C{r}", f"D{r}", WK+"-1")})<=I{r},N({rate2(f"C{r}", f"D{r}", WK+"-2")})<=I{r}),"Close 가능","")))'),
            25: f'=IF(OR(A{r}="",B{r}=""),"",IFERROR(IF(X{r}<>"",MATCH(X{r},{LBLR},0),{WK})-MATCH(B{r},{LBLR},0),""))',
            28: f'=IF(AA{r}="","",HYPERLINK(\'설정\'!$B$15&AA{r},"열기"))'}
    for c in range(1, HC):
        if c in calc:
            put(IL, r, c, calc[c], CAL if c != 28 else F(color="0563C1", bold=True), NUM if c in (6, 7, 8, 9) else ("0" if c == 25 else None), CALC)
        else:
            put(IL, r, c, vals.get(c), INP, "yyyy-mm-dd" if c == 23 else None, al=LEFT if c in (5, 10, 11, 12, 14, 18, 19, 20, 27, 29) else CEN)
    hc = {0: f'=IF(OR(A{r}="",U{r}="Close"),"",C{r})', 1: f'=IF(OR(A{r}="",U{r}="Close"),"",C{r}&"|"&D{r})'}
    for k, cond in [(2, f'AND(A{r}<>"",B{r}={WKL})'), (3, f'AND(A{r}<>"",U{r}<>"Close")'), (4, f'V{r}="Close 가능"')]:
        p = f"{CL(HC+k)}{r-1}" if i else '""'
        hc[k] = f'=IF({cond},IF({p}="","",{p}&" · ")&{short},{p})'
    hc[5] = f'=IF(A{r}="","",IF(U{r}="Close",100000,0)+ROW())'
    for k, f in hc.items(): put(IL, r, HC + k, f, F(size=8, color="A6A6A6"), fill=CALC)
    IL.row_dimensions[r].height = 32
for k in range(6): IL.column_dimensions[CL(HC + k)].hidden = True
dv(IL, STEPLIST, f"C{IL0}:C{ILL}"); dv(IL, "=" + LBLR, f"B{IL0}:B{ILL}"); dv(IL, "=" + LBLR, f"X{IL0}:X{ILL}"); dv(IL, LREF["Issue 상태"], f"U{IL0}:U{ILL}"); dv(IL, LREF["원인 구분"], f"M{IL0}:M{ILL}")
for t, col in STS.items():
    IL.conditional_formatting.add(f"U{IL0}:U{ILL}", FormulaRule(formula=[f'U{IL0}="{t}"'], fill=PatternFill("solid", fgColor=col), font=Font(bold=True)))
IL.conditional_formatting.add(f"V{IL0}:V{ILL}", FormulaRule(formula=[f'V{IL0}="Close 가능"'], fill=PatternFill("solid", fgColor="D4EDDA"), font=Font(bold=True, color="1E7B34")))
IL.conditional_formatting.add(f"H{IL0}:H{ILL}", FormulaRule(formula=[f'AND(ISNUMBER(H{IL0}),H{IL0}>0)'], font=Font(bold=True, color="C00000")))
IL.freeze_panes = "F5"; IL.auto_filter.ref = f"A4:{CL(HC-1)}{ILL}"
merge(IL, 2, 30, 32) if False else None
IL["J1"] = "▶ 다음 Issue ID :"; IL["J1"].font = F(bold=True, color=NAVY, size=11); IL["J1"].alignment = Alignment(horizontal="right", vertical="center")
IL["K1"] = f'="ISS-"&YEAR({W01C})&"-"&TEXT(COUNTA(A{IL0}:A{ILL})+1,"00")'; IL["K1"].font = F(bold=True, color="C00000", size=12); IL["K1"].fill = YEL; IL["K1"].border = BOX
ILR = lambda c: f"Issue_Log!${c}${IL0}:${c}${ILL}"
H = lambda k: CL(HC + k)
NEWL, OPENL, CLOSEL = f"Issue_Log!${H(2)}${ILL}", f"Issue_Log!${H(3)}${ILL}", f"Issue_Log!${H(4)}${ILL}"
N_NEW = f'COUNTIFS({ILR("A")},"<>",{ILR("B")},{WKL})'
N_OPEN = f'COUNTIFS({ILR("A")},"<>",{ILR("U")},"<>Close")'
N_CLOSEOK = f'COUNTIF({ILR("V")},"Close 가능")'
def N_ST(s): return f'COUNTIFS({ILR("A")},"<>",{ILR("U")},"{s}")'
def il_by_key(keyexpr, col):
    return f'IFERROR(INDEX({ILR(col)},MATCH({keyexpr},{ILR(H(1))},0)),"")'
def il_by_id(idexpr, col):
    return f'IFERROR(INDEX({ILR(col)},MATCH({idexpr},{ILR("A")},0)),"")'

# ============================ Defect_WoW : issue 연계 칸 (Issue_Log 정의 후) ============================
for r in range(SB0, SBL + 1):
    put(DW, r, 18, f'=IF(B{r}="","",{il_by_key(f"A{r}&\"|\"&B{r}", "A")})', LNK)
    put(DW, r, 20, f'=IF(AND(U{r}<>"",R{r}=""),"등록 필요","")', F(bold=True, color="C00000"))
for rng in (f"N{SB0}:N{SBL}",):
    for t, (bg, fg) in SIGF.items():
        DW.conditional_formatting.add(rng, FormulaRule(formula=[f'N{SB0}="{t}"'], fill=PatternFill("solid", fgColor=bg), font=Font(bold=True, color=fg)))
DW.conditional_formatting.add(f"P{SB0}:P{SBL}", FormulaRule(formula=[f'N(P{SB0})>={TCONS}'], fill=PatternFill("solid", fgColor="FFF3CD"), font=Font(bold=True, color="9C6500")))
DW.conditional_formatting.add(f"K{SB0}:K{SBL}", FormulaRule(formula=[f'AND(ISNUMBER(K{SB0}),K{SB0}>0)'], font=Font(bold=True, color="C00000")))
DW.conditional_formatting.add(f"K{SB0}:K{SBL}", FormulaRule(formula=[f'AND(ISNUMBER(K{SB0}),K{SB0}<0)'], font=Font(bold=True, color="1E7B34")))
DW.conditional_formatting.add(f"A{SB0}:Z{SBL}", FormulaRule(formula=[f'AND($A{SB0}<>"",$A{SB0}<>$A{SB0-1})'], border=Border(top=Side(style="medium", color=NAVY))))

# ============================ WoW_분석 ============================
title(WOW, "WoW 분석 (금주 vs 전주) : 전부 자동", None)
WOW["A2"] = f'="보고 주차 : "&\'설정\'!B7&"   |   판정 : step Δ ≥ "&TEXT({TA_S},"0.00")&"%p · defect Δ ≥ "&TEXT({TA_D},"0.00")&"%p 이면서 변화율 ≥ "&TEXT({TREL},"0%")&"  →  ▲ 상승 / ▼ 하락   |   세부 defect 전체 = Defect_WoW 시트"'
WOW["A2"].font = F(size=9, color="5F5E5A")
WOW["A4"] = "① Step DR 요약"; WOW["A4"].font = F(bold=True, size=12, color=NAVY)
ah = [("Step", 7), ("MI 계측 step", 17), ("Target", 7), ("UCL", 7)] + [(None, 7)] * 6 + [("Δ (%p)", 8), ("Δ %", 7), ("4주 평균", 8), ("판정", 8), ("UCL", 6),
      ("연속\n상승", 6), ("주요 기여 defect", 13), ("기여 Δ\n(%p)", 8), ("기여율", 7), ("연계 Issue (open)", 17), ("자동 요약 문구 (주간보고용)", 70), ("Issue 후보", 10)]
for j, (h, w) in enumerate(ah): hdr(WOW, 5, j + 1, h, w, calc=True)
for k in range(6):
    off = 5 - k; WOW.cell(row=5, column=5 + k, value=f"={wlab(off)}")
WOW.cell(row=5, column=9).value = f'="전주 "&{wlab(1)}'; WOW.cell(row=5, column=10).value = f'="금주 "&{wlab(0)}'
WOW.row_dimensions[5].height = 30
def week_cols(r, src_row):
    for k in range(6):
        off = 5 - k
        put(WOW, r, 5 + k, f"={at_row(src_row, WK + (f'-{off}' if off else ''))}", CAL, NUM, CALC if k < 4 else None)
    WOW.cell(row=r, column=10).font = F(bold=True)
def judge_cols(r, thr):
    put(WOW, r, 11, f'=IF(OR(J{r}="",I{r}=""),"",J{r}-I{r})', F(bold=True), "+0.00;-0.00;0.00")
    put(WOW, r, 12, f'=IF(OR(K{r}="",N(I{r})=0),"",K{r}/I{r})', CAL, "+0%;-0%;0%")
    put(WOW, r, 13, f'=IFERROR(AVERAGE(F{r}:I{r}),"")', CAL, NUM)
    put(WOW, r, 14, f'=IF(K{r}="","",IF(AND(K{r}>={thr},OR(N(I{r})=0,K{r}/I{r}>={TREL})),"▲ 상승",IF(AND(K{r}<=-{thr},N(I{r})<>0,-K{r}/I{r}>={TREL}),"▼ 하락","- 유지")))', F(bold=True))
    put(WOW, r, 15, f'=IF(OR(J{r}="",D{r}=""),"",IF(J{r}>D{r},"초과",""))', F(bold=True, color="C00000"))
    put(WOW, r, 16, f'=IF(OR(J{r}="",I{r}=""),"",IF(J{r}>I{r},1+IF(AND(H{r}<>"",I{r}>H{r}),1+IF(AND(G{r}<>"",H{r}>G{r}),1+IF(AND(F{r}<>"",G{r}>F{r}),1+IF(AND(E{r}<>"",F{r}>E{r}),1,0),0),0),0),0))', CAL, "0")
SA0 = 6
for i in range(CAP + 1):
    st = i < CAP
    r = SA0 + i; src = DRROW[i] if st else TOT
    put(WOW, r, 1, f"=Step_DR_주간!A{src}", LNK); put(WOW, r, 2, f"=Step_DR_주간!B{src}", LNK, al=LEFT)
    put(WOW, r, 3, f"=Step_DR_주간!C{src}", LNK, NUM); put(WOW, r, 4, f"=Step_DR_주간!D{src}", LNK, NUM)
    week_cols(r, src); judge_cols(r, TA_S)
    if st:
        put(WOW, r, 18, f'=IF(K{r}="","",IF(K{r}>=0,_xlfn.MAXIFS({DWR("K")},{DWR("A")},A{r}),_xlfn.MINIFS({DWR("K")},{DWR("A")},A{r})))', F(bold=True), "+0.00;-0.00;0.00")
        put(WOW, r, 17, f'=IF(R{r}="","",IFERROR(INDEX({DWR("B")},MATCH(A{r}&"|"&TEXT(R{r},"0.000000"),{DWR("X")},0)),""))', F(bold=True, color=BLUE))
        put(WOW, r, 19, f'=IF(OR(R{r}="",N(K{r})=0),"",R{r}/K{r})', CAL, "0%")
        put(WOW, r, 20, f'=IF(A{r}="","",IFERROR(INDEX({ILR("A")},MATCH(A{r},{ILR(H(0))},0))&IF(COUNTIF({ILR(H(0))},A{r})>1," 외 "&(COUNTIF({ILR(H(0))},A{r})-1)&"건",""),""))', LNK)
        put(WOW, r, 21, (f'=IF(J{r}="","",A{r}&" "&B{r}&" DR "&TEXT(J{r},"0.00")&"% (전주 "&TEXT(I{r},"0.00")&"%, "&TEXT(K{r},"+0.00;-0.00;0.00")&"%p, "'
                         f'&MID(N{r},3,5)&") : "&IF(Q{r}="","",Q{r}&" "&TEXT(R{r},"+0.00;-0.00;0.00")&"%p 기여")&IF(O{r}="초과"," · UCL 초과","")'
                         f'&IF(N(P{r})>={TCONS}," · "&P{r}&"주 연속 상승","")&IF(T{r}<>""," · "&T{r},""))'), CAL, al=LEFT)
        put(WOW, r, 22, f'=IF(AND(T{r}="",OR(N{r}="▲ 상승",O{r}="초과")),"등록 필요","")', F(bold=True, color="C00000"))
        pv = lambda c: f"{c}{r-1}" if i else '""'
        lst = lambda cond, c: f'=IF({cond},IF({pv(c)}="","",{pv(c)}&" · ")&A{r}&" "&B{r},{pv(c)})'
        put(WOW, r, 23, lst(f'N{r}="▲ 상승"', "W"), F(size=8, color="A6A6A6"))
        put(WOW, r, 24, lst(f'O{r}="초과"', "X"), F(size=8, color="A6A6A6"))
        put(WOW, r, 25, lst(f'AND(J{r}<>"",O{r}<>"초과",J{r}>C{r})', "Y"), F(size=8, color="A6A6A6"))
        put(WOW, r, 26, f'=IF(K{r}="","",K{r}+ROW()/1E9)', F(size=8, color="A6A6A6"))
    else:
        for c in (17, 18, 19, 20, 22): put(WOW, r, c, None, CAL, fill=DRF)
        put(WOW, r, 21, f'=IF(J{r}="","","총 DR "&TEXT(J{r},"0.00")&"% (전주 "&TEXT(I{r},"0.00")&"%, "&TEXT(K{r},"+0.00;-0.00;0.00")&"%p) : 상승 "&COUNTIF(N{SA0}:N{SA0+CAP-1},"▲ 상승")&" step / 하락 "&COUNTIF(N{SA0}:N{SA0+CAP-1},"▼ 하락")&" step / UCL 초과 "&COUNTIF(O{SA0}:O{SA0+CAP-1},"초과")&" step")', F(bold=True), al=LEFT)
        for c in range(1, 23): WOW.cell(row=r, column=c).fill = DRF
    WOW.row_dimensions[r].height = 30
for c in ("W", "X", "Y", "Z"): WOW.column_dimensions[c].hidden = True
SAL = SA0 + CAP
for i in range(CAP):   # 채워진 step 순번 (PPT 블록용)
    r = SA0 + i; put(WOW, r, 27, f'=IF(A{r}="","",COUNTIF($A${SA0}:A{r},"?*"))', F(size=8, color="A6A6A6"))
WOW.column_dimensions["AA"].hidden = True
NSTEP = f'COUNTIF(WoW_분석!$A${SA0}:$A${SAL-1},"?*")'
SEQ = f"WoW_분석!$AA${SA0}:$AA${SAL-1}"
TU0 = SAL + 4; TD0 = TU0 + 7
fold(WOW, SA0 + USED, SAL - 1)
def kth(k):      # k 번째 채워진 step 의 WoW_분석 행 번호 (WoW 행 = Step_DR_주간 행)
    return f"(MATCH({k},{SEQ},0)+{SA0-1})"
def at_rowx(rexpr, wk):
    return f'IFERROR(IF(OR(({wk})<1,({wk})>{NW}),"",IF(INDEX(Step_DR_주간!$E:${SDLAST},{rexpr},{wk})="","",INDEX(Step_DR_주간!$E:${SDLAST},{rexpr},{wk}))),"")'
UPL, UCLL, TGTL = f"WoW_분석!$W${SAL-1}", f"WoW_분석!$X${SAL-1}", f"WoW_분석!$Y${SAL-1}"
WOW[f"A{TU0-1}"] = "② 세부 defect Top 5 (전주 대비)"; WOW[f"A{TU0-1}"].font = F(bold=True, size=12, color=NAVY)
for blk, (lab, fn, cmp, r0) in enumerate([("▲ 상승", "LARGE", ">0", TU0), ("▼ 하락", "SMALL", "<0", TD0)]):
    for j, h in enumerate([lab, "Step · Defect", "전주", "금주", "Δ (%p)", "연계 Issue"]): hdr(WOW, r0, 1 + j, h, calc=True)
    for cc in (7, 8): hdr(WOW, r0, cc, None, calc=True)
    WOW.merge_cells(start_row=r0, start_column=6, end_row=r0, end_column=8)
    for k in range(5):
        r = r0 + 1 + k
        key = f"{fn}({DWR('Q')},{k+1})"; m = f"MATCH({key},{DWR('Q')},0)"; ok = f'IFERROR({key}{cmp},FALSE)'
        put(WOW, r, 1, k + 1, CAL)
        put(WOW, r, 2, f'=IF({ok},INDEX({DWR("A")},{m})&" "&INDEX({DWR("B")},{m}),"")', F(bold=True), al=LEFT)
        for j, col in enumerate(["I", "J", "K"]):
            put(WOW, r, 3 + j, f'=IF({ok},INDEX({DWR(col)},{m}),"")', F(bold=(col == "K"), color=("C00000" if blk == 0 else "1E7B34") if col == "K" else "000000"), NUM if col != "K" else "+0.00;-0.00;0.00")
        put(WOW, r, 6, f'=IF({ok},INDEX({DWR("R")},{m}),"")', LNK)
        for cc in (7, 8): WOW.cell(row=r, column=cc).border = BOX
        WOW.merge_cells(start_row=r, start_column=6, end_row=r, end_column=8)
for t, (bg, fg) in SIGF.items():
    WOW.conditional_formatting.add(f"N{SA0}:N{SAL}", FormulaRule(formula=[f'N{SA0}="{t}"'], fill=PatternFill("solid", fgColor=bg), font=Font(bold=True, color=fg)))
WOW.conditional_formatting.add(f"P{SA0}:P{SAL}", FormulaRule(formula=[f'N(P{SA0})>={TCONS}'], fill=PatternFill("solid", fgColor="FFF3CD"), font=Font(bold=True, color="9C6500")))
WOW.conditional_formatting.add(f"K{SA0}:K{SAL}", FormulaRule(formula=[f'AND(ISNUMBER(K{SA0}),K{SA0}>0)'], font=Font(bold=True, color="C00000")))
WOW.conditional_formatting.add(f"K{SA0}:K{SAL}", FormulaRule(formula=[f'AND(ISNUMBER(K{SA0}),K{SA0}<0)'], font=Font(bold=True, color="1E7B34")))
WOW.freeze_panes = "C6"

# ============================ Issue_후보 ============================
title(CAND, "Issue 후보 (자동) : 이번 주 확인이 필요한 세부 defect", None)
box_txt = ["이 목록이 뜨는 조건 : 세부 defect 가 ▲ 상승 / UCL 초과 / 3주 연속 상승 중인데, 열려 있는 issue 가 없음",
           "할 일 ① 계측 이상 여부 확인 (recipe 변경 · 장비 PM · review real 비율)  ② real 이면 Issue_Log 맨 아래 빈 행에 등록 (아래 '제안 Issue ID' 사용)",
           "     ③ 계측 기인이어도 등록 (원인 구분 = 계측 기인) → 원복·monitoring 후 close  ④ 일시적 변동으로 판단되면 등록하지 않고 Weekly_Comment 에 사유만 기록",
           "등록하면 이 목록에서 자동으로 사라집니다 (Issue_Log 의 Step·Defect 가 일치하는 open issue 가 생기면 '연계됨' 처리)"]
for k, t in enumerate(box_txt):
    merge(CAND, 3 + k, 1, 10); c = CAND.cell(row=3 + k, column=1, value=t); c.font = F(color=NAVY, bold=(k == 0)); c.fill = SUBF; c.alignment = LEFT
ch_ = [("No", 5), ("Step", 8), ("MI 계측 step", 16), ("Defect", 13), ("후보 사유", 18), ("전주", 8), ("금주", 8), ("Δ (%p)", 8), ("UCL", 7), ("제안 Issue ID", 14)]
for j, (h, w) in enumerate(ch_): hdr(CAND, 8, j + 1, h, w, calc=True)
for k in range(15):
    r = 9 + k
    rn = f'SMALL(Defect_WoW!$V${SB0}:$V${SBL},{k+1})'
    g = lambda col: f'=IFERROR(INDEX(Defect_WoW!${col}:${col},{rn}),"")'
    put(CAND, r, 1, f'=IF(B{r}="","",{k+1})', CAL)
    put(CAND, r, 2, g("A"), F(bold=True)); put(CAND, r, 3, f'=IF(B{r}="","",IFERROR(INDEX(Step_Master!$B:$B,MATCH(B{r},Step_Master!$A:$A,0)),""))', CAL, al=LEFT)
    put(CAND, r, 4, g("B"), F(bold=True)); put(CAND, r, 5, g("U"), F(color="C00000"))
    put(CAND, r, 6, g("I"), CAL, NUM); put(CAND, r, 7, g("J"), F(bold=True), NUM); put(CAND, r, 8, g("K"), F(bold=True, color="C00000"), "+0.00;-0.00;0.00")
    put(CAND, r, 9, g("D"), CAL, NUM)
    put(CAND, r, 10, f'=IF(B{r}="","","ISS-"&YEAR({W01C})&"-"&TEXT(COUNTA({ILR("A")})+{k+1},"00"))', F(bold=True, color="C00000"), fill=YEL)
CAND["A25"] = '=IF(COUNT(Defect_WoW!$V$' + str(SB0) + ':$V$' + str(SBL) + ')=0,"✔ 이번 주 신규 issue 후보 없음","※ 후보 "&COUNT(Defect_WoW!$V$' + str(SB0) + ':$V$' + str(SBL) + ')&"건 : 확인 후 Issue_Log 에 등록 또는 Weekly_Comment 에 미등록 사유 기록")'
CAND["A25"].font = F(bold=True, color=BLUE)
N_CAND = f'COUNT(Defect_WoW!$V${SB0}:$V${SBL})'
CANDL = "Issue_후보!$L$23"
for k in range(15):
    r = 9 + k
    p = f"L{r-1}" if k else '""'
    put(CAND, r, 12, f'=IF(B{r}="",{p},IF({p}="","",{p}&" · ")&B{r}&" "&D{r})', F(size=8, color="A6A6A6"))
CAND.column_dimensions["L"].hidden = True

# ============================ Weekly_Comment ============================
title(CM, "주간 코멘트 Log", "주요 변동 / issue 미등록 사유 등을 주차별로 누적 (WoW_분석 자동 요약 문구를 붙여넣고 원인 보완) · 필터로 이력 조회")
cmh = [("주차 (WW)", 9), ("기간 (자동)", 12), ("Step", 7), ("MI 계측 step(자동)", 16), ("구분", 10), ("변동 내용 (금주 vs 전주)", 48), ("원인 / 조치", 40), ("연계 Issue", 13), ("작성자", 8)]
for j, (h, w) in enumerate(cmh): hdr(CM, 4, j + 1, h, w, calc=j in (1, 3))
cms = D.COMMENTS if EX else D.COMMENTS[2:3]
for i in range(150):
    r = 5 + i; x = cms[i] if i < len(cms) else None
    put(CM, r, 1, D.lbl(x[0]) if x else None); put(CM, r, 2, f'=IF(A{r}="","",IFERROR(TEXT(INDEX({DTR},MATCH(A{r},{LBLR},0)),"mm/dd")&"~"&TEXT(INDEX({DTR},MATCH(A{r},{LBLR},0))+6,"mm/dd"),"WW 확인"))', CAL, fill=CALC)
    put(CM, r, 3, x[1] if x else None)
    put(CM, r, 4, f'=IF(C{r}="","",IFERROR(INDEX(Step_Master!$B:$B,MATCH(C{r},Step_Master!$A:$A,0)),""))', LNK, al=LEFT)
    put(CM, r, 5, x[2] if x else None); put(CM, r, 6, x[3] if x else None, al=LEFT); put(CM, r, 7, x[4] if x else None, al=LEFT)
    put(CM, r, 8, x[5] if x else None); put(CM, r, 9, "조OO" if x else None)
    CM.row_dimensions[r].height = 28
dv(CM, LREF["코멘트 구분"], "E5:E154"); dv(CM, "=" + LBLR, "A5:A154"); dv(CM, "='설정'!$H$5:$H$13", "C5:C154")
CM.freeze_panes = "D5"; CM.auto_filter.ref = "A4:I154"

# ============================ Step_Trend ============================
title(TR, "Step 별 세부 defect 구성 추이 (stacked : 보고 주차 상위 5 + 기타)", "막대 높이 = step DR · defect 수가 늘어도 상위 5개 + 기타로 자동 정리 · PPT 9번 장표 : 그래프 9개를 Ctrl+클릭으로 모두 선택 → 복사 → PPT 붙여넣기")
for i in range(CAP):
    code, name = (D.STEPS[i][0], D.STEPS[i][1]) if i < len(D.STEPS) else ("", "(빈 slot : step 추가 시 표시)")
    r0, rows = TBLK[i]
    TR.cell(row=3 + i, column=40, value=f'=Step_DR_주간!A{DRROW[i]}&" "&Step_DR_주간!B{DRROW[i]}&" (%) : 상위 5 + 기타"').font = F(color="FFFFFF")
    bc = BarChart(); bc.type = "col"; bc.grouping = "stacked"; bc.overlap = 100; bc.gapWidth = 35
    for k, rr in enumerate(rows):
        sr = Series(Reference(SDW, min_col=SDC0, max_col=SDC0 + NW - 1, min_row=rr), title=None)
        sr.tx = SeriesLabel(strRef=StrRef(f"'Step_DR_주간'!$B${rr}", strCache=StrData(ptCount=1, pt=[StrVal(idx=0, v=(f"top{k+1}" if k < TOPN else "기타"))])))
        bc.series.append(sr)
    bc.set_categories(Reference(SDW, min_col=SDC0, max_col=SDC0 + NW - 1, min_row=5))
    bc.title = Title(tx=Text(strRef=StrRef(f"'Step_Trend'!$AN${3+i}", strCache=StrData(ptCount=1, pt=[StrVal(idx=0, v=f"{code} {name} (%)")]))), overlay=False)
    bc.height = 7.2; bc.width = 17; bc.legend.position = "r"; bc.legend.overlay = False
    bc.x_axis.tickLblSkip = 6; bc.x_axis.delete = False; bc.y_axis.delete = False; bc.y_axis.number_format = "0.0"
    NS0 = len(D.STEPS)
    if i < NS0:
        TR.add_chart(bc, f"{'A' if i % 2 == 0 else 'K'}{4 + (i // 2) * 16}")
    else:
        j = i - NS0; base = 4 + ((NS0 + 1) // 2) * 16 + 3
        rr0 = base + (j // 2) * 16 - 1; cc0 = 0 if j % 2 == 0 else 10
        bc.anchor = TwoCellAnchor(editAs="twoCell", _from=AnchorMarker(col=cc0, row=rr0), to=AnchorMarker(col=cc0 + 9, row=rr0 + 15))
        TR.add_chart(bc)
NS0 = len(D.STEPS); _hr = 4 + ((NS0 + 1) // 2) * 16 + 1
TR[f"A{_hr}"] = "▼ 추가 step 용 그래프 : Step_Master 빈 행에 step 을 추가하면 아래 그래프에 자동 표시 (PPT 9번 장표에는 위쪽 그래프만 사용)"
TR[f"A{_hr}"].font = F(bold=True, color="C00000", size=11)
TR[f"A{_hr}"].value = "▼ 추가 step 용 그래프 (접혀 있음 → 왼쪽 + 버튼으로 펼침) : Step_Master 에 step 을 추가하면 여기 자동 표시"
fold(TR, _hr + 1, _hr + 2 + ((CAP - NS0 + 1) // 2) * 16)
TR.column_dimensions["AN"].hidden = True

# ============================ RCA_계산기 ============================
title(RC, "RCA 계산기 : commonality (어디에 몰려 있나?) · 재사용 시트",
      "issue 분석할 때마다 덮어쓰기 해서 재사용 → 그래프는 Word RCA 보고서에 붙여넣기 · 결론 한 줄은 Issue_Log '② 집중 인자' 칸에 기입 (issue 마다 시트를 복사하지 않음)")
RC["A3"] = "분석 중 Issue"; RC["A3"].font = F(bold=True, color=NAVY); put(RC, 3, 2, "ISS-2027-06" if EX else None, F(bold=True, color="0000FF"))
put(RC, 3, 3, '=IFERROR(INDEX(' + ILR("C") + ',MATCH(B3,' + ILR("A") + ',0))&" "&INDEX(' + ILR("D") + ',MATCH(B3,' + ILR("A") + ',0)),"")', LNK)
dv(RC, f"={ILR('A')}", "B3")
tables = [("설비 / 호기", D.RCA["eq"] if EX else [(f"#{k}", None, None) for k in range(1, 9)], 1),
          ("적층 층 (core die)", D.RCA["layer"] if EX else [(f"{k}단", None, None) for k in range(1, 9)], 7),
          ("기타 인자 (lot · shift · 위치)", [("shift A", 13000, 72), ("shift B", 13050, 77), ("shift C", 12950, 79), ("shift D", 13000, 78)] if EX else [(None, None, None)] * 8, 13)]
for lab, rows, c0 in tables:
    for j, (h, w) in enumerate([(lab, 14), ("투입 die", 9), ("불량 die", 9), ("rate (%)", 8), ("전체 대비", 8)]): hdr(RC, 5, c0 + j, h, w)
    RC.column_dimensions[CL(c0 + 5)].width = 3
    n = 8
    for k in range(n):
        rr = 6 + k; a, q, dd = rows[k] if k < len(rows) else (None, None, None)
        put(RC, rr, c0, a); put(RC, rr, c0 + 1, q, fmt="#,##0"); put(RC, rr, c0 + 2, dd, fmt="#,##0")
        L1, L2, L3 = CL(c0 + 1), CL(c0 + 2), CL(c0 + 3)
        put(RC, rr, c0 + 3, f'=IF(OR({L1}{rr}="",N({L1}{rr})=0),"",{L2}{rr}/{L1}{rr}*100)', F(bold=True), NUM, CALC)
        put(RC, rr, c0 + 4, f'=IF(OR({L3}{rr}="",N({L3}$14)=0),"",{L3}{rr}/{L3}$14)', CAL, '0.0"배"', CALC)
    L1, L2, L3, L4 = CL(c0 + 1), CL(c0 + 2), CL(c0 + 3), CL(c0 + 4)
    put(RC, 14, c0, "전체", F(bold=True), fill=SUBF)
    put(RC, 14, c0 + 1, f"=SUM({L1}6:{L1}13)", F(bold=True), "#,##0", SUBF); put(RC, 14, c0 + 2, f"=SUM({L2}6:{L2}13)", F(bold=True), "#,##0", SUBF)
    put(RC, 14, c0 + 3, f'=IF(N({L1}14)=0,"",{L2}14/{L1}14*100)', F(bold=True), NUM, SUBF); put(RC, 14, c0 + 4, None, fill=SUBF)
    RC.conditional_formatting.add(f"{L4}6:{L4}13", FormulaRule(formula=[f'AND(ISNUMBER({L4}6),{L4}6>=1.5)'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
    ch = BarChart(); ch.type = "col"; ch.height = 6; ch.width = 10; ch.legend = None
    ch.add_data(Reference(RC, min_col=c0 + 3, min_row=5, max_row=13), titles_from_data=True)
    ch.set_categories(Reference(RC, min_col=c0, min_row=6, max_row=13))
    ch.title = f"{lab}별 rate (%)"; ch.series[0].graphicalProperties.solidFill = BLUE
    ch.x_axis.delete = False; ch.y_axis.delete = False
    RC.add_chart(ch, f"{CL(c0)}17")
RC["A16"] = "※ 전체 대비 1.5배 이상 = 빨강 (집중 인자 후보) · 결론 예 : 'TCB #3 1.42% (타 0.3%) · 상위 5~8단 집중' → Issue_Log ② 칸"; RC["A16"].font = F(size=9, color="5F5E5A")
RC["A30"] = "▶ RCA 진행 순서 (상세는 Word 원인분석 보고서 양식)"; RC["A30"].font = F(bold=True, color=NAVY, size=11)
steps_rca = [("1. 계측 이상 여부", "recipe 변경 · 계측 장비 PM · review real 비율 · 재검 재현율", "Issue_Log ② 계측 확인 결과"),
             ("2. 집중 인자", "이 시트로 설비/층/lot/shift 별 rate 비교", "Issue_Log ② 집중 인자"),
             ("3. 4M 변경점", "Machine(PM·부품) / Material(lot) / Method(recipe) / Man / Measurement / Env", "Issue_Log ② 4M 변경점"),
             ("4. 가설 검증 → 원인", "가설별 검증 결과 → 채택 가설 = root cause", "Issue_Log ② Root cause · 원인 구분"),
             ("5. 대책 · 효과 확인", "단기 / 장기 / 수평전개 → 3주 연속 target 이하 시 close", "Issue_Log ③ (Close 판단 자동)")]
for j, h in enumerate(["단계", "내용", "Excel 기록 위치"]): hdr(RC, 31, [1, 2, 7][j], h)
merge(RC, 31, 2, 6); merge(RC, 31, 7, 11)
for k, (a, b, c) in enumerate(steps_rca):
    rr = 32 + k
    put(RC, rr, 1, a, F(bold=True), al=LEFT); merge(RC, rr, 2, 6); put(RC, rr, 2, b, CAL, al=LEFT); merge(RC, rr, 7, 11); put(RC, rr, 7, c, LNK, al=LEFT)
    RC.row_dimensions[rr].height = 22

# ============================ Dashboard ============================
title(DASH, f"{D.PRODUCT} {D.SITE} {D.LAYER} DR Dashboard", None)
merge(DASH, 3, 1, 2); c = DASH.cell(row=3, column=1, value="▶ 보고 주차 지정 (WW)"); c.font = F(bold=True, color="C00000"); c.fill = YEL; c.alignment = CEN
put(DASH, 3, 3, None, F(bold=True, size=12, color="0000FF"), fill=YEL)
DASH["C3"].comment = Comment("비워두면 '데이터가 들어있는 마지막 주차' 가 자동 적용. 지난 주차를 다시 보고 싶을 때만 WW 선택 (예: 27W21)", "tracker")
dv(DASH, "=" + LBLR, "C3")
merge(DASH, 3, 4, 11); c = DASH.cell(row=3, column=4, value='="← 비우면 최근 입력 주차 자동   |   적용 : "&\'설정\'!B7'); c.font = F(bold=True, color=NAVY); c.alignment = LEFT
cards = [("총 DR 금주 (%)", f"=WoW_분석!J{SAL}", NUM, LIGHT), ("전주 (%)", f"=WoW_분석!I{SAL}", NUM, LIGHT),
         ("Δ (%p)", f"=WoW_분석!K{SAL}", "+0.00;-0.00;0.00", LIGHT), ("▲ 상승 step", f'=COUNTIF(WoW_분석!N{SA0}:N{SAL-1},"▲ 상승")', "0", "F8D7DA"),
         ("UCL 초과 step", f'=COUNTIF(WoW_분석!O{SA0}:O{SAL-1},"초과")', "0", "F8D7DA"),
         ("Issue 후보", f"={N_CAND}", "0", "FFF3CD"), ("Open issue", f"={N_OPEN}", "0", "FFF3CD")]
for j, (lab_, f, fm, col) in enumerate(cards):
    c0 = 1 + j * 2
    merge(DASH, 5, c0, c0 + 1); merge(DASH, 6, c0, c0 + 1)
    a = DASH.cell(row=5, column=c0, value=lab_); a.font = F(bold=True, color="FFFFFF"); a.fill = HDR; a.alignment = CEN
    b = DASH.cell(row=6, column=c0, value=f); b.font = F(bold=True, size=20, color=NAVY); b.alignment = CEN; b.number_format = fm; b.fill = PatternFill("solid", fgColor=col)
DASH.row_dimensions[6].height = 40
dh = [("Step", 7), ("MI 계측 step", 17), ("Target", 7), ("전주", 7), ("금주", 7), ("Δ (%p)", 8), ("판정", 8), ("UCL", 6), ("주요 기여", 12), ("기여 Δ", 7), ("연계 Issue", 16)]
for j, (h, w) in enumerate(dh): hdr(DASH, 8, j + 1, h, w)
for k in range(1, CAP + 2):
    r = 8 + k
    for j, col in enumerate(["A", "B", "C", "I", "J", "K", "N", "O", "Q", "R", "T"]):
        fm = {"C": NUM, "I": NUM, "J": NUM, "K": "+0.00;-0.00;0.00", "R": "+0.00;-0.00;0.00"}.get(col)
        stepv = f'IFERROR(IF(INDEX(WoW_분석!${col}:${col},{kth(k)})="","",INDEX(WoW_분석!${col}:${col},{kth(k)})),"")'
        totv = f'IF(WoW_분석!{col}{SAL}="","",WoW_분석!{col}{SAL})' if col not in ("Q", "R", "T") else '""'
        put(DASH, r, j + 1, f'=IF({k}<={NSTEP},{stepv},IF({k}={NSTEP}+1,{totv},""))', LNK, fm, al=LEFT if col in ("B", "T") else CEN)
    DASH.row_dimensions[r].height = 20
DASH.conditional_formatting.add(f"A9:K{9+CAP}", FormulaRule(formula=['$A9="TOTAL"'], fill=PatternFill("solid", fgColor="DDEBF7"), font=Font(bold=True, color="000000")))
DASH.conditional_formatting.add(f"A9:K{9+CAP}", FormulaRule(formula=['$A9=""'], font=Font(color="FFFFFF"), border=Border()))
DL = 9 + CAP
fold(DASH, 8 + USED + 3, 8 + CAP + 1)
for t, (bg, fg) in SIGF.items():
    DASH.conditional_formatting.add(f"G9:G{DL}", FormulaRule(formula=[f'G9="{t}"'], fill=PatternFill("solid", fgColor=bg), font=Font(bold=True, color=fg)))
DASH.conditional_formatting.add(f"F9:F{DL}", FormulaRule(formula=['AND(ISNUMBER(F9),F9>0)'], font=Font(bold=True, color="C00000")))
DASH.conditional_formatting.add(f"F9:F{DL}", FormulaRule(formula=['AND(ISNUMBER(F9),F9<0)'], font=Font(bold=True, color="1E7B34")))
DASH.conditional_formatting.add(f"H9:H{DL}", FormulaRule(formula=['H9="초과"'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
hc0 = 13
merge(DASH, 7, hc0, hc0 + 8); DASH.cell(row=7, column=hc0, value="최근 8주 step DR heat map (step 별 : 초록 낮음 → 빨강 높음)").font = F(bold=True, color=NAVY)
hdr(DASH, 8, hc0, "Step", 7)
for k in range(8):
    off = 7 - k; hdr(DASH, 8, hc0 + 1 + k, f"={wlab(off)}", 7)
for i in range(CAP):
    r = 9 + i; kk = i + 1
    put(DASH, r, hc0, f'=IF({kk}<={NSTEP},IFERROR(INDEX(WoW_분석!$A:$A,{kth(kk)}),""),"")', LNK)
    for k in range(8):
        off = 7 - k; put(DASH, r, hc0 + 1 + k, f'=IF({kk}<={NSTEP},{at_rowx(kth(kk), WK + (f"-{off}" if off else ""))},"")', CAL, NUM)
    DASH.conditional_formatting.add(f"{CL(hc0)}{r}:{CL(hc0+8)}{r}", FormulaRule(formula=[f'${CL(hc0)}{r}=""'], border=Border()))
    DASH.conditional_formatting.add(f"{CL(hc0+1)}{r}:{CL(hc0+8)}{r}", ColorScaleRule(start_type="min", start_color="C6EFCE", mid_type="percentile", mid_value=50, mid_color="FFEB9C", end_type="max", end_color="F4A6A6"))
bc = BarChart(); bc.type = "col"; bc.grouping = "stacked"; bc.overlap = 100; bc.gapWidth = 40
for i in range(CAP):
    code = D.STEPS[i][0] if i < len(D.STEPS) else ""
    s = Series(Reference(SDW, min_col=SDC0, max_col=SDC0 + NW - 1, min_row=DRROW[i]), title=None)
    s.tx = SeriesLabel(strRef=StrRef(f"'Step_DR_주간'!$A${DRROW[i]}", strCache=StrData(ptCount=1, pt=[StrVal(idx=0, v=code)])))
    bc.series.append(s)
bc.set_categories(Reference(SDW, min_col=SDC0, max_col=SDC0 + NW - 1, min_row=5))
bc.title = f"{D.LAYER} 총 DR 추이 (step 별 누적, %)"; bc.height = 9; bc.width = 26; bc.legend.position = "r"
bc.x_axis.tickLblSkip = 4; bc.x_axis.delete = False; bc.y_axis.delete = False; bc.y_axis.number_format = "0.0"
DASH.add_chart(bc, f"A{DL+2}")
DASH.freeze_panes = "A8"

# ============================ PPT_보고자료 ============================
PB.sheet_view.zoomScale = 90
title(PB, "PPT · Word 보고자료 (전부 자동) : 장표 번호별 '제목' 과 '표' 를 그대로 복사 → 붙여넣기",
      "표 : 표시된 범위(헤더 포함) 복사 → PPT 해당 장표의 표 전체 셀을 드래그 선택 → Ctrl+V   |   제목 : 노란 칸 복사 → PPT 제목 클릭 → Ctrl+Shift+V (텍스트만)   |   차트 데이터 : PPT 차트 우클릭 → 데이터 편집 → A1 선택 → Ctrl+V")
for c, w in zip("ABCDEFGHIJKLMN", [7, 15, 22, 18, 18, 9, 9, 9, 9, 9, 9, 18, 18, 14]): PB.column_dimensions[c].width = w
PB.column_dimensions["A"].width = 3
row = [4]
RANGES = {}
def bar(no, text, rng=None):
    r = row[0]; merge(PB, r, 2, 14)
    c = PB.cell(row=r, column=2, value=f"장표 {no}  {text}" + (f"     ▶ 복사 범위 : {rng}" if rng else "")); c.font = F(bold=True, color="FFFFFF", size=11); c.fill = HDR; c.alignment = LEFT
    PB.row_dimensions[r].height = 22; row[0] += 1
def title_cell(label, f, key):
    r = row[0]; put(PB, r, 2, label, F(bold=True, color=NAVY), fill=SUBF); merge(PB, r, 3, 14)
    put(PB, r, 3, f, F(bold=True, size=11), fill=YEL, al=LEFT); PB.row_dimensions[r].height = 24
    RANGES[key] = f"C{r}"; row[0] += 1
def table_block(key, header, rows_f, c0=2, widths=None, styles=None, h=20):
    r0 = row[0]
    for j, hh in enumerate(header): hdr(PB, r0, c0 + j, hh)
    for i, rf in enumerate(rows_f):
        for j, f in enumerate(rf):
            put(PB, r0 + 1 + i, c0 + j, f, CAL, al=LEFT if (styles and j in styles.get("left", [])) else CEN)
        PB.row_dimensions[r0 + 1 + i].height = h
    rng = f"{CL(c0)}{r0}:{CL(c0+len(header)-1)}{r0+len(rows_f)}"
    RANGES[key] = rng; row[0] = r0 + len(rows_f) + 1
    return r0, rng
def note(t):
    r = row[0]; merge(PB, r, 2, 14); c = PB.cell(row=r, column=2, value=t); c.font = F(size=9, color="5F5E5A"); row[0] += 1
def sp(n=1): row[0] += n
SIGR = lambda rng: [PB.conditional_formatting.add(rng, FormulaRule(formula=[f'{rng.split(":")[0]}="{t}"'], fill=PatternFill("solid", fgColor=bg), font=Font(bold=True, color=fg))) for t, (bg, fg) in SIGF.items()]
def DCOL(rng):
    a = rng.split(":")[0]
    PB.conditional_formatting.add(rng, FormulaRule(formula=[f'AND(LEFT({a},1)="+",{a}<>"+0.00")'], font=Font(bold=True, color="C00000")))
    PB.conditional_formatting.add(rng, FormulaRule(formula=[f'LEFT({a},1)="-"'], font=Font(bold=True, color="1E7B34")))
WKS, PWS = wlab(0), wlab(1)
TOTR = SAL
# ---- 장표 1
bar("①", "표지 : 주차 문구")
title_cell("표지 주차", f"='설정'!B7", "t1")
sp()
# ---- 장표 2
bar("②", "요약 : 제목 + 카드표 + 금주 주요 변동표 + issue/차주 계획표")
title_cell("제목", f'={WKS}&" "&{LAYER}&" 총 DR "&TEXT(WoW_분석!J{TOTR},"0.00")&"% ("&TEXT(WoW_분석!K{TOTR},"+0.00;-0.00;0.00")&"%p) —> "&IF({UPL}="","상승 step 없음","▲ "&{UPL})&IF({UCLL}="",""," · UCL 초과 "&{UCLL})', "t2")
c_up = f'COUNTIF(WoW_분석!N{SA0}:N{SAL-1},"▲ 상승")'; c_ucl = f'COUNTIF(WoW_분석!O{SA0}:O{SAL-1},"초과")'
table_block("cards", ["총 DR", "Δ WoW", "▲ 상승 step", "UCL 초과 step", "Open issue"],
            [[f'=TEXT(WoW_분석!J{TOTR},"0.00")&"%"', f'=TEXT(WoW_분석!K{TOTR},"+0.00;-0.00;0.00")&"%p"', f'={c_up}&" step"', f'={c_ucl}&" step"', f'={N_OPEN}&" 건"'],
             [f'="전주 "&TEXT(WoW_분석!I{TOTR},"0.00")&"%"', '="금주 - 전주"', f'=IF({UPL}="","-",{UPL})', f'=IF({UCLL}="","-",{UCLL})', f'="신규 "&{N_NEW}&" · 후보 "&{N_CAND}']])
note("※ 2행 = 큰 숫자, 3행 = 보조 설명 (PPT 카드표 3행 x 5열)")
# 주요 변동 3행 : Δ 1위, 2위, 최저
rk = f"WoW_분석!$Z${SA0}:$Z${SAL-1}"
mv_rows = []
for k, fn in [(1, "LARGE"), (2, "LARGE"), (1, "SMALL")]:
    rr = f"MATCH({fn}({rk},{k}),{rk},0)+{SA0-1}"
    g = lambda col: f"INDEX(WoW_분석!${col}:${col},{rr})"
    dkey = f'{g("A")}&"|"&{g("Q")}'
    dp = f"INDEX(Defect_WoW!$I:$I,MATCH({dkey},Defect_WoW!$S:$S,0))"; dc = f"INDEX(Defect_WoW!$J:$J,MATCH({dkey},Defect_WoW!$S:$S,0))"
    cause = f'IFERROR(IF({il_by_key(dkey, "N")}<>"",{il_by_key(dkey, "N")}&" ("&{il_by_key(dkey, "A")}&")",IF({g("T")}<>"","step issue : "&{g("T")},"issue 미등록 → 확인 필요")),"")'
    mv_rows.append([f'=IFERROR({g("N")},"")',
                    f'=IFERROR({g("A")}&" "&{g("B")}&" "&TEXT({g("I")},"0.00")&" → "&TEXT({g("J")},"0.00")&"% ("&TEXT({g("K")},"+0.00;-0.00;0.00")&"%p)"&IF({g("O")}="초과",", UCL 초과",""),"")',
                    f'=IFERROR({g("Q")}&" "&TEXT({dp},"0.00")&" → "&TEXT({dc},"0.00")&"% ("&TEXT({g("R")},"+0.00;-0.00;0.00")&"%p, 기여 "&TEXT({g("S")},"0%")&")","")',
                    f"={cause}"])
r0, rng = table_block("moves", ["구분", "Step DR (전주 → 금주)", "주요 기여 defect", "원인 / 연계 issue"], mv_rows, styles={"left": [1, 2, 3]}, h=36)
SIGR(f"B{r0+1}:B{r0+3}")
PB.merge_cells(start_row=r0, start_column=5, end_row=r0, end_column=5)
note("※ 금주 주요 변동 = Δ 1위 · 2위 step + Δ 최저(하락) step 자동 선택")
iss_rows = [["신규 issue (금주 등록)", f"={N_NEW}&\" 건\"", f'=IF({NEWL}="","-",{NEWL})'],
            ["지속 issue (open)", f"={N_OPEN}&\" 건\"", f'=IF({OPENL}="","-",{OPENL})'],
            ["Close 가능 (3주 target 이하)", f"={N_CLOSEOK}&\" 건\"", f'=IF({CLOSEL}="","-",{CLOSEL})'],
            ["Issue 후보 (미등록)", f"={N_CAND}&\" 건\"", f'=IF({CANDL}="","-",{CANDL})'],
            ["차주 계획 (직접 입력)", "-", ("#3 보정 후 SAT 결과 확인 · residue laser log 원인 확정 · edge_cr 평탄도 상관 분석" if EX else "[차주 계획 입력]")]]
r0, rng = table_block("issues2", ["구분", "건수", "내용"], iss_rows, styles={"left": [0, 2]}, h=34)
PB.cell(row=r0 + 5, column=4).font = F(color="0000FF"); PB.cell(row=r0 + 5, column=4).fill = YEL
note("※ '차주 계획' 만 직접 입력 (노란 칸) · 나머지 자동")
sp()
# ---- 장표 3
def rngnote(r0, c1, c2, extra_rows):  # step 수에 따라 변하는 복사 범위 표시
    r = row[0]; merge(PB, r, 2, 14)
    c = PB.cell(row=r, column=2, value=f'="▶ 실제 복사 범위 : {c1}{r0}:{c2}"&({r0}+{NSTEP}+{extra_rows})&"   (step "&{NSTEP}&"개 기준 · step 이 늘면 범위·PPT 표 행이 같이 늘어남)"')
    c.font = F(bold=True, color="C00000", size=9); row[0] += 1
bar("③", "step DR 총괄표 (채워진 step → TOTAL 순, 빈 slot 은 아래로)")
title_cell("제목", f'={WKS}&" step DR 총괄 ("&{WKS}&" vs "&{PWS}&") —> ▲ 상승 "&{c_up}&" step"&IF({UPL}="",""," ("&{UPL}&")")&", UCL 초과 "&{c_ucl}&" step"', "t3")
s3 = []
COLS3 = [("A", None), ("B", None), ("C", "T2"), ("D", "T2"), ("G", "T2"), ("H", "T2"), ("I", "T2"), ("J", "T2"), ("K", "TD"), ("N", None), ("QR", None), ("T", None)]
for k in range(1, CAP + 2):
    rowf = []
    for col, fm in COLS3:
        def gv(c, rr): return f"INDEX(WoW_분석!${c}:${c},{rr})"
        if col == "QR":
            stepv = f'IF({gv("Q", kth(k))}="","",{gv("Q", kth(k))}&" ("&{TD(gv("R", kth(k)))}&")")'; totv = '""'
        else:
            base = gv(col, kth(k)); tot = f"WoW_분석!{col}{SAL}"
            wrap = (lambda x: T2(x)) if fm == "T2" else ((lambda x: TD(x)) if fm == "TD" else (lambda x: f'IF({x}="","",{x})'))
            stepv = wrap(base); totv = wrap(tot) if col not in ("T",) else '""'
        rowf.append(f'=IF({k}<={NSTEP},IFERROR({stepv},""),IF({k}={NSTEP}+1,{totv},""))')
    s3.append(rowf)
r0, rng = table_block("s3", [None] * 12, s3, styles={"left": [1]})
for j, hh in enumerate(["Step", "MI 계측 step", "Target", "UCL", f"={wlab(3)}", f"={wlab(2)}", f'={wlab(1)}&" (전주)"', f'={wlab(0)}&" (금주)"', "Δ (%p)", "판정", "주요 기여 defect (Δ)", "연계 Issue"]):
    PB.cell(row=r0, column=2 + j).value = hh
rl = r0 + CAP + 1
SIGR(f"K{r0+1}:K{rl}"); DCOL(f"J{r0+1}:J{rl}")
PB.conditional_formatting.add(f"I{r0+1}:I{rl}", FormulaRule(formula=[f'AND($B{r0+1}<>"TOTAL",I{r0+1}<>"",E{r0+1}<>"",VALUE(I{r0+1})>VALUE(E{r0+1}))'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
PB.conditional_formatting.add(f"B{r0+1}:M{rl}", FormulaRule(formula=[f'$B{r0+1}="TOTAL"'], fill=PatternFill("solid", fgColor="DDEBF7"), font=Font(bold=True)))
PB.conditional_formatting.add(f"B{r0+1}:M{rl}", FormulaRule(formula=[f'$B{r0+1}=""'], font=Font(color="FFFFFF"), border=Border()))
rngnote(r0, "B", "M", 1)
fold(PB, r0 + USED + 3, r0 + CAP + 1)
sp()
# ---- 장표 4
bar("④", "총 DR 추이 차트 데이터 (26주 창 · step 별 누적)")
title_cell("제목", f'={LAYER}&" 총 DR 추이 (step 별 누적) —> "&{WKS}&" "&TEXT(WoW_분석!J{TOTR},"0.00")&"% ("&TEXT(WoW_분석!K{TOTR},"+0.00;-0.00;0.00")&"%p) · 직전 4주 평균 "&TEXT(WoW_분석!M{TOTR},"0.00")&"%"', "t4")
r0 = row[0]
hdr(PB, r0, 2, "주차")
for k in range(1, CAP + 1):
    hdr(PB, r0, 2 + k, f'=IF({k}<={NSTEP},IFERROR(INDEX(WoW_분석!$A:$A,{kth(k)}),""),"")')
for j in range(26):
    rr = r0 + 1 + j; wk_ = f"(MAX(1,{WK}-25)+{j})"
    put(PB, rr, 2, f'=INDEX({LBLR},{wk_})', CAL)
    for k in range(1, CAP + 1):
        put(PB, rr, 2 + k, f'=IF({k}<={NSTEP},{at_rowx(kth(k), wk_)},"")', CAL, NUM)
    PB.row_dimensions[rr].height = 15
RANGES["c4"] = f"B{r0}:{CL(2+CAP)}{r0+26}"; row[0] = r0 + 27
r = row[0]; merge(PB, r, 2, 14)
c = PB.cell(row=r, column=2, value=f'="▶ 실제 복사 범위 : B{r0}:"&SUBSTITUTE(ADDRESS(1,2+{NSTEP},4),"1","")&"{r0+26}   (주차 + step "&{NSTEP}&"개 열) → PPT 4번 차트 우클릭 → 데이터 편집 → A1 → Ctrl+V"')
c.font = F(bold=True, color="C00000", size=9); row[0] += 1
sp()
# ---- 장표 5
bar("⑤", "최근 8주 step DR heat map (채워진 step 만 위에서부터)")
title_cell("제목", f'="최근 8주 step DR heat map —> UCL 초과 : "&IF({UCLL}="","없음",{UCLL})&" / target 초과 : "&IF({TGTL}="","없음",{TGTL})', "t5")
s5 = []
for k in range(1, CAP + 1):
    rr_ = kth(k); ok = f"{k}<={NSTEP}"
    gv = lambda c: f"INDEX(WoW_분석!${c}:${c},{rr_})"
    vals = [f'=IF({ok},{T2(at_rowx(rr_, WK + (f"-{7-j}" if 7 - j else "")))},"")' for j in range(8)]
    a_, b_ = at_rowx(rr_, WK), at_rowx(rr_, WK + "-3")
    trend = f'=IF(NOT({ok}),"",IF(OR({a_}="",{b_}=""),"",IF({a_}-{b_}>0.05,"↗ 상승",IF({a_}-{b_}<-0.05,"↘ 하락","→ 유지"))))'
    s5.append([f'=IF({ok},IFERROR({gv("A")},""),"")', f'=IF({ok},IFERROR({gv("B")},""),"")', f'=IF({ok},IFERROR({T2(gv("C"))},""),"")', f'=IF({ok},IFERROR({T2(gv("D"))},""),"")'] + vals + [trend])
r0, rng = table_block("s5", [None] * 13, s5, styles={"left": [1]})
for j, hh in enumerate(["Step", "MI 계측 step", "Target", "UCL"] + [f"={wlab(7-k)}" for k in range(8)] + ["8주 추세"]):
    PB.cell(row=r0, column=2 + j).value = hh
rl = r0 + CAP
hm = f"F{r0+1}:M{rl}"
PB.conditional_formatting.add(hm, FormulaRule(formula=[f'AND(F{r0+1}<>"",VALUE(F{r0+1})>VALUE($E{r0+1}))'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000"), stopIfTrue=True))
PB.conditional_formatting.add(hm, FormulaRule(formula=[f'AND(F{r0+1}<>"",VALUE(F{r0+1})>VALUE($D{r0+1}))'], fill=PatternFill("solid", fgColor="FFF3CD"), stopIfTrue=True))
PB.conditional_formatting.add(hm, FormulaRule(formula=[f'F{r0+1}<>""'], fill=PatternFill("solid", fgColor="D4EDDA")))
PB.conditional_formatting.add(f"N{r0+1}:N{rl}", FormulaRule(formula=[f'LEFT(N{r0+1},1)="↗"'], font=Font(bold=True, color="C00000")))
PB.conditional_formatting.add(f"N{r0+1}:N{rl}", FormulaRule(formula=[f'LEFT(N{r0+1},1)="↘"'], font=Font(bold=True, color="1E7B34")))
PB.conditional_formatting.add(f"B{r0+1}:N{rl}", FormulaRule(formula=[f'$B{r0+1}=""'], font=Font(color="FFFFFF"), border=Border()))
rngnote(r0, "B", "N", 0)
fold(PB, r0 + USED + 3, r0 + CAP)
note("※ 색 : 초록 = target 이하 / 노랑 = target 초과~UCL / 빨강 = UCL 초과 · 추세 = 금주 vs 3주 전 ±0.05%p")
sp()
# ---- 장표 6
bar("⑥", "세부 defect Top 5 (상승 표 / 하락 표 / 차트 데이터 2개)")
U1, U2, U3, D1, D2 = [f"WoW_분석!B{TU0+1}", f"WoW_분석!B{TU0+2}", f"WoW_분석!B{TU0+3}", f"WoW_분석!B{TD0+1}", f"WoW_분석!B{TD0+2}"]
title_cell("제목", f'="세부 defect 전주 대비 Top 5 —> 상승 : "&IF({U1}="","없음",{U1}&IF({U2}="",""," · "&{U2})&IF({U3}="",""," · "&{U3}))&" / 하락 : "&IF({D1}="","없음",{D1}&IF({D2}="",""," · "&{D2}))', "t6")
for lab, base, key, c0 in [("▲ 상승", TU0 + 1, "s6u", 2), ("▼ 하락", TD0 + 1, "s6d", 9)]:
    r0 = row[0]
    hh = ["순위", "Step · Defect", f"={wlab(1)}", f"={wlab(0)}", "Δ (%p)", "연계 Issue"]
    for j, h_ in enumerate(hh): hdr(PB, r0, c0 + j, h_)
    for k in range(5):
        w = base + k; rr = r0 + 1 + k
        put(PB, rr, c0, f'=IF(WoW_분석!B{w}="","",{k+1})', CAL); put(PB, rr, c0 + 1, f"=WoW_분석!B{w}", CAL, al=LEFT)
        put(PB, rr, c0 + 2, f"={T2(f'WoW_분석!C{w}')}", CAL); put(PB, rr, c0 + 3, f"={T2(f'WoW_분석!D{w}')}", CAL)
        put(PB, rr, c0 + 4, f"={TD(f'WoW_분석!E{w}')}", F(bold=True, color="C00000" if c0 == 2 else "1E7B34")); put(PB, rr, c0 + 5, f'=IF(WoW_분석!F{w}="","-",WoW_분석!F{w})', CAL)
    RANGES[key] = f"{CL(c0)}{r0}:{CL(c0+5)}{r0+5}"
row[0] = r0 + 7
r0 = row[0]
for lab, base, key, c0 in [("▲", TU0 + 1, "c6u", 2), ("▼", TD0 + 1, "c6d", 9)]:
    hdr(PB, r0, c0, "항목"); hdr(PB, r0, c0 + 1, "Δ (%p)")
    for k in range(5):
        w = base + k
        put(PB, r0 + 1 + k, c0, f"=WoW_분석!B{w}", CAL, al=LEFT); put(PB, r0 + 1 + k, c0 + 1, f'=IF(WoW_분석!E{w}="","",WoW_분석!E{w})', CAL, "+0.00;-0.00")
    RANGES[key] = f"{CL(c0)}{r0}:{CL(c0+1)}{r0+5}"
row[0] = r0 + 6
note("※ 위 2개 표 → PPT 6번 상단 표 / 아래 2개 (항목·Δ) → PPT 6번 하단 막대차트 데이터 편집에 붙여넣기")
sp()
# ---- 장표 7
bar("⑦", "issue deep-dive (Issue ID 선택 → 제목 · 세부 defect 표 · 차트 데이터 · RCA 요약표)")
r = row[0]; put(PB, r, 2, "Issue 선택", F(bold=True, color="C00000"), fill=YEL)
put(PB, r, 3, "ISS-2027-06" if EX else None, F(bold=True, size=11, color="0000FF"), fill=YEL)
dv(PB, f"={ILR('A')}", f"C{r}")
merge(PB, r, 4, 14); PB.cell(row=r, column=4, value='="← 드롭다운 선택 (비우면 금주 신규 issue → 없으면 첫 open issue 자동)  |  적용 : "&C' + str(r + 1)).font = F(color=NAVY)
autoid = f'IF({NEWL}<>"",INDEX({ILR("A")},MATCH({WKL},{ILR("B")},0)),IFERROR(INDEX({ILR("A")},MATCH("*",{ILR(H(0))},0)),""))'
put(PB, r + 1, 2, "적용 ID", CAL, fill=CALC); put(PB, r + 1, 3, f'=IF(C{r}<>"",C{r},IFERROR({autoid},""))', F(bold=True), fill=CALC)
SEL = f"$C${r+1}"; row[0] = r + 2
g7 = lambda col: il_by_id(SEL, col)
stp, dft = g7("C"), g7("D")
stidx = f"MATCH({stp},WoW_분석!$A${SA0}:$A${SAL-1},0)"
wr = lambda col: f"INDEX(WoW_분석!${col}${SA0}:${col}${SAL-1},{stidx})"
dkey7 = f'{stp}&"|"&{dft}'
dfx = lambda col: f"INDEX(Defect_WoW!${col}:${col},MATCH({dkey7},Defect_WoW!$S:$S,0))"
title_cell("제목 1줄", f'=IFERROR({stp}&" "&{wr("B")}&" DR "&TEXT({wr("J")},"0.00")&"%"&IF({wr("O")}="초과"," UCL 초과","")&" : "&{dft}&" "&TEXT({dfx("I")},"0.00")&" → "&TEXT({dfx("J")},"0.00")&"% ("&TEXT({dfx("K")},"+0.00;-0.00;0.00")&"%p)","")', "t7a")
title_cell("제목 2줄", f'=IFERROR("—> "&{g7("N")},"")', "t7b")
r0 = row[0]
hh = ["Defect", f"={wlab(3)}", f"={wlab(2)}", f"={wlab(1)}", f"={wlab(0)}", "Δ (%p)", "Target", "UCL"]
for j, h_ in enumerate(hh): hdr(PB, r0, 2 + j, h_)
for k in range(6):
    rr = r0 + 1 + k
    mrow = f'MATCH({stp}&"#{k+1}",Defect_WoW!$W:$W,0)'
    gb = lambda col: f"INDEX(Defect_WoW!${col}:${col},{mrow})"
    put(PB, rr, 2, f'=IFERROR(IF({gb("B")}="","",{gb("B")}),"")', F(bold=True))
    for j, col in enumerate(["G", "H", "I", "J"]): put(PB, rr, 3 + j, f'=IFERROR({T2(gb(col))},"")', CAL)
    put(PB, rr, 7, f'=IFERROR({TD(gb("K"))},"")', F(bold=True)); put(PB, rr, 8, f'=IFERROR({T2(gb("C"))},"")', CAL); put(PB, rr, 9, f'=IFERROR({T2(gb("D"))},"")', CAL)
RANGES["s7"] = f"B{r0}:I{r0+6}"; DCOL(f"H{r0+1}:H{r0+6}")
PB.conditional_formatting.add(f"F{r0+1}:F{r0+6}", FormulaRule(formula=[f'AND(F{r0+1}<>"",I{r0+1}<>"",VALUE(F{r0+1})>VALUE(I{r0+1}))'], fill=PatternFill("solid", fgColor="F8D7DA"), font=Font(bold=True, color="C00000")))
# RCA 요약 table (right side K..N)
items = [("Issue", f'=IFERROR({SEL}&" · "&{g7("U")}&" · 담당 "&{g7("P")}&"/"&{g7("Q")},"")'), ("현상", f'={g7("E")}'), ("계측 이상 여부", f'={g7("J")}'),
         ("집중 인자", f'={g7("K")}'), ("4M 변경점", f'={g7("L")}'), ("Root cause", f'=IFERROR({g7("N")}&" ["&{g7("M")}&"]","")'),
         ("단기 대책", f'={g7("R")}'), ("장기 대책", f'={g7("S")}'), ("차주 계획", f'={g7("T")}')]
hdr(PB, r0, 11, "항목"); hdr(PB, r0, 12, "내용"); merge(PB, r0, 12, 14)
PB.cell(row=r0, column=12).fill = HDR
for k, (a, f) in enumerate(items):
    rr = r0 + 1 + k
    put(PB, rr, 11, a, F(bold=True, color=NAVY), fill=SUBF); merge(PB, rr, 12, 14); put(PB, rr, 12, f, CAL, al=LEFT)
    PB.row_dimensions[rr].height = 30
RANGES["r7"] = f"K{r0}:N{r0+9}"
row[0] = r0 + 11
r0 = row[0]
hdr(PB, r0, 2, "주차")
for k in range(6):
    hdr(PB, r0, 3 + k, f'=IFERROR(INDEX(Defect_WoW!$B:$B,MATCH({stp}&"#{k+1}",Defect_WoW!$W:$W,0)),"")')
for j in range(12):
    off = 11 - j; rr = r0 + 1 + j
    put(PB, rr, 2, f"={wlab(off)}", CAL)
    for k in range(6):
        hcell = f"{CL(3+k)}${r0}"
        put(PB, rr, 3 + k, f'=IF({hcell}="","",{rate_at(f"{stp}&\"|\"&{hcell}", WK + (f"-{off}" if off else ""))})', CAL, NUM)
    PB.row_dimensions[rr].height = 15
RANGES["c7"] = f"B{r0}:H{r0+12}"; row[0] = r0 + 13
note("※ 세부 defect 는 보고 주차 rate 상위 6개 · 표(세부 defect WoW) → PPT 7번 좌측 표 · 차트 데이터(12주) → 좌측 stacked 차트 · RCA 요약표 → 우측 표 · RCA 요약 내용은 Issue_Log ② ③ 칸에서 옴")
sp()
# ---- 장표 8
bar("⑧", "Issue 현황표 (open 먼저, 최대 10건)")
title_cell("제목", f'="DR issue 현황 —> open "&{N_OPEN}&"건 (신규 "&{N_NEW}&" · 분석중 "&{N_ST("분석중")}&" · 대책중 "&{N_ST("대책중")}&" · 모니터링 "&{N_ST("모니터링")}&"), close 가능 "&{N_CLOSEOK}&"건"', "t8")
s8 = []
for k in range(10):
    rn = f'MOD(SMALL({ILR(H(5))},{k+1}),100000)'
    gi = lambda col: f'INDEX(Issue_Log!${col}:${col},{rn})'
    s8.append([f'=IFERROR("ISS-"&RIGHT({gi("A")},2),"")', f'=IFERROR({gi("C")}&" "&{gi("D")},"")', f'=IFERROR({gi("B")}&"","")',
               f'=IFERROR(TEXT({gi("F")},"0.00")&" → "&TEXT({gi("G")},"0.00"),"")', f'=IFERROR({gi("M")}&"","")', f'=IFERROR({gi("N")}&"","")',
               f'=IFERROR({gi("R")}&"","")', f'=IFERROR({gi("U")}&"","")', f'=IFERROR(IF({gi("Z")}="","-",{gi("Z")}&""),"")'])
r0, rng = table_block("s8", ["ID", "Step · Defect", "등록", "등록→현재 (%)", "원인 구분", "Root cause (확정/추정)", "단기 대책", "상태", "AI"], s8, styles={"left": [5, 6]}, h=32)
for t, col in STS.items():
    PB.conditional_formatting.add(f"I{r0+1}:I{r0+10}", FormulaRule(formula=[f'I{r0+1}="{t}"'], fill=PatternFill("solid", fgColor=col), font=Font(bold=True)))
PB.conditional_formatting.add(f"F{r0+1}:F{r0+10}", FormulaRule(formula=[f'F{r0+1}="계측 기인"'], font=Font(bold=True, color="7F6084")))
sp()
bar("⑨", "Appendix : Step_Trend 시트 그래프 9개 Ctrl+클릭 선택 → 복사 → PPT 9번에 붙여넣기 (표 없음)")
bar("⑩", "Appendix : 운영 rule (고정 내용, 매주 수정 없음)")
# write ranges into bars
for rr in range(4, row[0]):
    v = PB.cell(row=rr, column=2).value
    if isinstance(v, str) and v.startswith("장표 "):
        no = v.split()[1]
        m = {"①": ["t1"], "②": ["t2", "cards", "moves", "issues2"], "③": ["t3", "s3"], "④": ["t4", "c4"], "⑤": ["t5", "s5"], "⑥": ["t6", "s6u", "s6d", "c6u", "c6d"],
             "⑦": ["t7a", "t7b", "s7", "c7", "r7"], "⑧": ["t8", "s8"]}.get(no, [])
        if m:
            star = any(x in ("s3", "s5", "c4") for x in m)
            PB.cell(row=rr, column=2).value = v + "     ▶ " + " / ".join(RANGES[x] + ("*" if x in ("s3", "s5", "c4") else "") for x in m) + ("   (* step 수에 따라 변동 → 블록 아래 빨간 '실제 복사 범위' 사용)" if star else "")
PB.freeze_panes = "A4"

# ============================ 사용법 ============================
G = GUIDE
for c, w in zip("ABCDEFGHIJKLMNOP", [2, 16, 16, 4, 16, 16, 4, 16, 16, 4, 16, 16, 2, 2, 2, 2]): G.column_dimensions[c].width = w
G["B1"] = f"{D.PRODUCT} {D.SITE} {D.LAYER} DR Tracker 사용법"; G["B1"].font = F(size=18, bold=True, color=NAVY)
G["B2"] = ("[예시 파일] 2027 가상 데이터 · 보고 주차 W22 (자동) · step/defect 명칭과 수치는 예시" if EX else
           "[빈 템플릿] Weekly_DR 좌측의 step·defect 명칭(예시)을 실제로 바꾼 뒤 사용 · Issue_Log 첫 행은 예시 (덮어쓰기)")
G["B2"].font = F(size=10, bold=True, color="C00000")
G["B4"] = "■ 한눈에 보기 : 매주 이 4단계만 반복"; G["B4"].font = F(size=13, bold=True, color=NAVY)
flow = [("① 입력", "Weekly_DR", "defect 1행씩 rate 입력\n(행 삽입·삭제 자유)", "예) 27W22 열\nMI06 nonwet = 0.71", "BDD7EE", "월 오전 · step 담당"),
        ("② 자동 분석", "Dashboard\nWoW_분석", "보고 주차 자동 적용\n상승/UCL/연속 판정", "예) MI06 SAT\n▲상승 · UCL 초과", "C6E0B4", "월 오후 · 모듈장 확인"),
        ("③ Issue · 분석", "Issue_후보 →\nIssue_Log", "후보 확인 → 등록\n원인 분석 · RCA 요약", "예) ISS-2027-06\nTCB #3 온도 offset", "FFE699", "월 오후 ~ 화 · 담당"),
        ("④ 보고", "PPT_보고자료 →\nPPT · Word", "제목·표 그대로\n복사 → 붙여넣기", "예) ③ 블록 →\n3번 장표 표", "F8CBAD", "수 · 모듈장 제출")]
for k, (a, sh, t1, t2, col, who) in enumerate(flow):
    c0 = 2 + k * 3
    fill = PatternFill("solid", fgColor=col)
    for rr, (txt, sz, b) in enumerate([(a, 14, True), (sh, 10, True), (t1, 10, False), (t2, 9, False), (who, 9, True)]):
        merge(G, 6 + rr, c0, c0 + 1)
        cc = G.cell(row=6 + rr, column=c0, value=txt); cc.font = F(size=sz, bold=b, color=NAVY if rr != 3 else "5F5E5A"); cc.fill = fill; cc.alignment = CEN
    if k < 3:
        merge(G, 6, c0 + 2, c0 + 2, 10); a_ = G.cell(row=6, column=c0 + 2, value="▶"); a_.font = F(size=20, bold=True, color="A6A6A6"); a_.alignment = CEN
        for rr in range(6, 11):
            for cc_ in [c0 + 2]: G.cell(row=rr, column=cc_).border = Border()
for rr, h_ in zip(range(6, 11), [26, 34, 38, 34, 20]): G.row_dimensions[rr].height = h_
G["B13"] = "■ 매주 순서 : 월 data 입력 → 월~화 분석 → 수 업무보고 (예 : 27W22 data = 6/7(월) 입력, 6/9(수) 보고)"; G["B13"].font = F(size=13, bold=True, color=NAVY)
hh = [("단계", 2, 2), ("시트", 3, 3), ("할 일", 5, 8), ("W22 예시", 9, 12)]
for t, c1, c2 in hh:
    merge(G, 14, c1, c2); hdr(G, 14, c1, t)
proc = [("① 월 오전 입력", "Weekly_DR", "system 에서 뽑은 전주(27W22) 세부 defect rate 를 해당 열에 입력 (step 담당 각자). 1행 = defect 1개 · 새 defect 는 행 삽입 후 Step code·Defect 입력, 없어진 defect 는 행 삭제", "MI06 SAT 행들 W22 열 : nonwet 0.71 / void 0.41 / resi 0.16 / crack 0.05 / delam 0.04"),
        ("② 월 주차 확인", "Dashboard", "맨 위 '적용 : 27W22' 확인 (data 가 들어간 마지막 주차 자동). 노란 칸은 비워두면 데이터가 있는 마지막 주차가 자동 적용 (과거 주차를 다시 볼 때만 번호 입력)", "적용 : 27W22 (05/31~06/06)"),
        ("③ 월 변동 확인", "Dashboard / WoW_분석", "▲상승 · UCL 초과 · 연속 상승 step 과 '주요 기여 defect' 확인. 자동 요약 문구 = 한 줄 보고 문장", "MI06 SAT 1.33% ▲ · UCL 초과 · nonwet +0.38%p 기여"),
        ("④ 월 issue 판단", "Issue_후보", "열린 issue 없는 상승 defect 가 자동으로 뜸 → 계측 이상 여부 먼저 확인 → real 이면 등록", "(등록 전) MI06 nonwet 상승·UCL초과 → 제안 ID ISS-2027-06 → 담당 배정"),
        ("⑤ 월~화 분석", "Issue_Log", "맨 아래 빈 행에 ① 등록 칸 입력 → 분석하면서 ② RCA 요약 → ③ 대책·상태·차주 계획 매주 갱신", "ISS-2027-06 · MI06 · nonwet · 분석중 · TCB #3 offset 보정"),
        ("⑥ 화 상세 RCA", "RCA_계산기 + Word", "설비/층별 rate 계산 → 그래프를 Word 원인분석 보고서에 붙여넣기 · Word 파일명을 Issue_Log 에 기입하면 '열기' 링크 생성", "ISS-2027-06_RCA_SAT_nonwet_v1.docx"),
        ("⑦ 수 업무보고", "PPT_보고자료", "장표 번호별 노란 제목 칸 · 표 범위를 복사 → PPT / Word 같은 번호 위치에 붙여넣기. '차주 계획' 칸만 직접 입력", "③ 블록 B?:M? 복사 → PPT 3번 표 전체 선택 → Ctrl+V")]
for k, (a, b, c, d) in enumerate(proc):
    rr = 15 + k
    for (v, c1, c2, f_) in [(a, 2, 2, F(bold=True, color=NAVY)), (b, 3, 3, LNK), (c, 5, 8, CAL), (d, 9, 12, F(color="5F5E5A"))]:
        merge(G, rr, c1, c2); cc = G.cell(row=rr, column=c1, value=v); cc.font = f_; cc.alignment = LEFT if c1 > 3 else CEN
    G.cell(row=rr, column=4).border = Border()
    G.row_dimensions[rr].height = 44
G["B23"] = "■ 자주 묻는 것"; G["B23"].font = F(size=13, bold=True, color=NAVY)
faq = [("defect 를 늘리고 줄이려면?", "Weekly_DR 에서 자유롭게 행 삽입 · 삭제 · 정렬. 입력 시트에는 수식이 없고, 모든 계산이 Step code 로 SUMIFS / key 로 찾아가므로 깨지지 않음. step 당 defect 개수 제한 없음 (전체 400행까지 분석)"),
       ("보고 주차는 어디서?", "Dashboard 맨 위 노란 칸. 비워두면 '데이터가 있는 마지막 주차' 자동. 지난주를 다시 보고 싶으면 번호(예 21) 입력 후 다시 비우기"),
       ("issue 는 언제 만드나?", "Issue_후보 시트에 뜨는 항목(상승·UCL 초과·3주 연속 상승 & 열린 issue 없음) 을 확인해서 판단. 계측 기인도 등록(원인 구분=계측 기인), 일시 변동이면 Weekly_Comment 에 사유만"),
       ("RCA 는 뭘 하는 건가?", "DR 이 오른 진짜 원인 찾기 : 계측 이상인지 → 어디 몰렸는지(설비·층·lot) → 무엇이 바뀌었는지(4M) → 원인 → 대책. Excel 엔 한 줄 요약(Issue_Log ②)만, 그림 들어가는 상세는 issue 별 Word 파일"),
       ("RCA 시트가 계속 늘어나나?", "아님. Excel 은 RCA_계산기 1장을 덮어쓰며 재사용 → 파일이 커지지 않음. 그림·상세는 15_DR_Monitoring/04_RCA_원인분석 폴더에 issue 별 Word 로 저장"),
       ("PPT 표 붙여넣기가 이상하면?", "PPT 표의 모든 셀을 드래그로 선택한 뒤 Ctrl+V (표 테두리만 클릭하면 새 표가 생김). 행·열 수는 Excel 범위와 PPT 표가 동일하게 맞춰져 있음"),
       ("Action Item 과의 관계?", "4주 이상 지속 / 공정 개선이 필요한 issue 는 Action Item tracker 에 과제로 등록하고 Issue_Log 'Action Item 연계' 칸에 AI 번호 기입"),
       ("계측 step 이 늘어나면?", "Step_Master 빈 행(최대 25 step, 접힌 행은 + 로 펼침)에 code·이름·담당·Target·UCL 입력 → Weekly_DR 에 그 code 로 defect 행 입력. 분석·Dashboard·그래프 자동 반영. PPT 는 ③⑤ 표에 행 1개, ④ 차트에 열 1개 추가 (블록 아래 빨간 '실제 복사 범위' 참고)"),
       ("주차(WW)는 어떻게 정해지나?", "설정 B6 = 첫 열 시작일(지금 2026-11-30 = 26W49), B16 = WW 규칙(ISO / 1월1일주). 모든 머리글·입력은 '27W22' 같은 WW 로 표시 · 60주 연속 (26W49 ~ 28W03, 연도 넘어가도 이어짐)")]
for k, (q, a) in enumerate(faq):
    rr = 24 + k
    merge(G, rr, 2, 3); cc = G.cell(row=rr, column=2, value=q); cc.font = F(bold=True, color=NAVY); cc.fill = SUBF; cc.alignment = LEFT
    merge(G, rr, 4, 12); cc = G.cell(row=rr, column=4, value=a); cc.font = CAL; cc.alignment = LEFT
    G.row_dimensions[rr].height = 36
G["B34"] = "■ 시트 구분 (탭 색)"; G["B34"].font = F(size=13, bold=True, color=NAVY)
legend = [("입력", "Weekly_DR (rate) · Step_Master (step 이름·Target) · Issue_Log (issue) · Weekly_Comment · RCA_계산기 · Dashboard 노란 칸 · PPT_보고자료 '차주 계획' 칸", "0000FF"),
          ("자동", "Dashboard · Step_DR_주간 · WoW_분석 · Defect_WoW · Issue_후보 · PPT_보고자료 · Step_Trend (수정 금지)", "185FA5"),
          ("설정", "설정 (판정 기준 %p · 드롭다운 목록 · RCA 폴더 경로)", "5F5E5A")]
for k, (a, b, col) in enumerate(legend):
    rr = 35 + k
    merge(G, rr, 2, 3); cc = G.cell(row=rr, column=2, value=a); cc.font = F(bold=True, color="FFFFFF"); cc.fill = PatternFill("solid", fgColor=col); cc.alignment = CEN
    merge(G, rr, 4, 12); cc = G.cell(row=rr, column=4, value=b); cc.font = CAL; cc.alignment = LEFT
    G.row_dimensions[rr].height = 22
G["B39"] = "※ 파란 글씨 = 입력 칸 · 검정/회색 바탕 = 자동 계산 · 초록 글씨 = 다른 시트에서 가져온 값"; G["B39"].font = F(size=9, color="5F5E5A")

tabc = {"사용법": "C00000", "Weekly_DR": "0000FF", "Step_Master": "0000FF", "Issue_Log": "0000FF", "Weekly_Comment": "0000FF", "RCA_계산기": "0000FF", "설정": "5F5E5A"}
for ws in wb.worksheets: ws.sheet_properties.tabColor = tabc.get(ws.title, BLUE)
wb.active = 0
wb.save(OUT); print("saved", OUT)
import json; json.dump(RANGES, open(OUT + ".ranges.json", "w"), ensure_ascii=False)
