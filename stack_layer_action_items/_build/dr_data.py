"""HBM4 8Hi 이천 Stack Layer DR monitoring 공용 예시 데이터 (모든 수치·명칭 예시)."""
import random, datetime as dt
import data as Dt

PRODUCT, SITE, LAYER = "HBM4 8Hi", "이천", "Stack Layer"
YEAR, W01 = Dt.YEAR, Dt.W01
CUR = 22                      # 기준 주차 (2027 W22)
START = dt.date(2026, 11, 16)  # tracker 첫 열 (26W47) → WW47 부터 작성
OFF = (W01 - START).days // 7  # 2027 W01 = 열 index OFF+1
def lbl(n): return f"27W{n:02d}"
NCOL = 60
def wk_start(n): return Dt.wk_start(n)

# step code, name, 담당, defects[(name, base)] → target/UCL 자동 산출 (story defect 는 override)
_RAW = [
 ("MI01", "BG 후 Insp", "박OO", [("chipping", .18), ("crack", .06), ("scratch", .09), ("particle", .12), ("stain", .03), ("edge_chip", .04)]),
 ("MI02", "Debond 후 Insp", "강OO", [("residue", .14), ("crack", .05), ("particle", .11), ("edge_chip", .07), ("bubble", .03)]),
 ("MI03", "Dicing 후 Insp", "정OO", [("die_crack", .30), ("chipping", .14), ("particle", .08), ("kerf_shift", .04), ("burr", .03), ("contamination", .02)]),
 ("MI04", "Bump Insp", "이OO", [("bump_missing", .08), ("bump_deform", .10), ("coplanarity", .09), ("particle", .06), ("bump_bridge", .03)]),
 ("MI05", "TCB 후 Stack Insp", "김OO", [("misalign", .14), ("edge_cr", .52), ("particle", .10), ("tilt", .06), ("void", .05), ("fillet", .04), ("ncf_overflow", .05),
                                       ("bump_crack", .03), ("stain", .02), ("chipping", .03), ("scratch", .02), ("foreign", .02), ("warpage", .03), ("delam", .02)]),
 ("MI06", "SAT", "조OO", [("nonwet", .30), ("void", .40), ("resi", .15), ("crack", .05), ("delam", .04)]),
 ("MI07", "MUF 후 Insp", "장OO", [("mold_void", .16), ("flash", .09), ("warpage", .14), ("crack", .04), ("incomplete_fill", .03), ("foreign", .02)]),
 ("MI08", "X-ray", "윤OO", [("bridge", .09), ("open", .07), ("bump_void", .13), ("misalign", .06), ("short", .02)]),
 ("MI09", "Final Insp", "임OO", [("edge_cr", .14), ("chipping", .10), ("foreign", .09), ("scratch", .07), ("crack", .03), ("stain", .03), ("mark", .02),
                                ("dent", .02), ("particle", .04), ("delam", .02), ("warpage", .03), ("discolor", .02)]),
]
_OVR = {("MI05", "edge_cr"): (.30, .70), ("MI03", "die_crack"): (.15, .40), ("MI06", "nonwet"): (.25, .45),
        ("MI02", "residue"): (.10, .22), ("MI09", "foreign"): (.08, .16), ("MI07", "mold_void"): (.12, .25), ("MI01", "crack"): (.05, .12)}
STEPS = []
for code, name, own, defs in _RAW:
    dd = []
    for n, b in defs:
        t, u = _OVR.get((code, n), (round(max(.01, b * .85), 2), round(b * 1.6, 2)))
        dd.append((n, b, t, u))
    base = sum(b for _, b in defs)
    STEPS.append((code, name, own, round(base * 1.05, 2), round(base * 1.35, 2), dd))
QTY_BASE = 52000   # 주간 검사 die 수 (예시)

def _gen():
    rnd = random.Random(2027)
    data = {}
    for code, _, _, _, _, defs in STEPS:
        for name, base, tgt, ucl in defs:
            v = base; arr = {}
            for w in range(1, CUR + 1):
                v = max(0.005, base + (v - base) * 0.6 + rnd.gauss(0, base * 0.07))
                arr[w] = v
            data[(code, name)] = arr
    # ---- story ----
    for w in range(1, CUR + 1):
        f = min(1, max(0, (w - 6) / 16))
        data[("MI05", "edge_cr")][w] = 0.52 - 0.16 * f + rnd.gauss(0, 0.015)          # AI-01 개선 진행
        if w >= 14: data[("MI03", "die_crack")][w] = 0.30 - 0.012 * (w - 13) + rnd.gauss(0, 0.008)  # AI-03 DOE
    data[("MI05", "edge_cr")][22] = data[("MI05", "edge_cr")][21] + 0.06
    data[("MI03", "die_crack")][22] = data[("MI03", "die_crack")][21] - 0.05
    data[("MI06", "nonwet")][21] = 0.33; data[("MI06", "nonwet")][22] = 0.71                     # 신규 급증
    data[("MI09", "foreign")][21] = 0.09; data[("MI09", "foreign")][22] = 0.21                   # 계측 recipe 기인
    for w, v in [(19, .13), (20, .16), (21, .19), (22, .22)]: data[("MI02", "residue")][w] = v  # 연속 상승
    data[("MI01", "crack")][8] = 0.19; data[("MI01", "crack")][9] = 0.12                         # 과거 spike (close)
    data[("MI07", "mold_void")][15] = 0.34; data[("MI07", "mold_void")][16] = 0.22
    for k in data:
        for w in data[k]: data[k][w] = round(data[k][w], 3)
    return data
RATES = _gen()
QTY = {code: {w: QTY_BASE + random.Random(code + str(w)).randint(-3500, 3500) for w in range(1, CUR + 1)} for code, *_ in STEPS}

def step_dr(code, w):
    defs = [d for c, *_x, ds in STEPS if c == code for d in ds]
    return round(sum(RATES[(code, d[0])][w] for d in defs), 3)

# Issue log : id, 등록주차, step, defect, 현상, 원인구분, 원인, 원인공정, 정, 부, 단기, 장기, 상태, 목표일, close주차, AI, RCA, 최근
ISSUES = [
 ("ISS-2027-01", 3, "MI05", "edge_cr", "edge_cr 0.5% 수준 지속 (target 0.30%)", "공정 기인", "stack torque 산포 추정 → 불량 lot 87.5% torque 규격 내 : 추가 인자(head 평탄도) 검증", "TCB (Stack)", "김OO", "이OO",
  "torque 관리 기준 운영", "head 평탄도 관리 항목 편입 검토", "대책중", Dt.D(2027, 9, 24), None, "AI-01", "-", "#3 호기 평탄도 측정 진행 (W22)"),
 ("ISS-2027-02", 5, "MI03", "die_crack", "die_crack 0.30% : edge 영역 집중", "공정 기인", "blade feed speed / 냉각수 유량 조건", "Dicing", "정OO", "강OO",
  "blade 수명 관리 강화", "DOE 조건 최적화 (AI-03)", "모니터링", Dt.D(2027, 10, 29), None, "AI-03", "-", "DOE 1차 조건 적용 후 감소 추세"),
 ("ISS-2027-03", 8, "MI01", "crack", "W08 crack 0.19% spike", "설비 기인", "BG wheel 수명 초과 사용", "Back Grinding", "박OO", "최OO",
  "wheel 교체", "wheel 수명 interlock", "Close", Dt.D(2027, 3, 26), 12, "-", "-", "3주 연속 target 이하 확인 후 close"),
 ("ISS-2027-04", 15, "MI07", "mold_void", "W15 mold_void 0.34% spike", "자재 기인", "EMC 특정 lot 수분 흡습", "Molding(MUF)", "장OO", "임OO",
  "해당 EMC lot 사용 중지", "EMC 보관 조건 점검 항목 추가", "Close", Dt.D(2027, 5, 7), 19, "AI-05", "-", "자재 lot 교체 후 정상화"),
 ("ISS-2027-05", 20, "MI02", "residue", "residue 3주 연속 상승 (0.13→0.22%)", "설비 기인", "debond laser 출력 저하 추정 (MTBF 과제 연계)", "Carrier Debonding", "강OO", "박OO",
  "laser 출력 일 1회 확인", "출력 monitoring interlock (AI-06)", "분석중", Dt.D(2027, 6, 25), None, "AI-06", "-", "laser module 출력 log 분석 중"),
 ("ISS-2027-06", 22, "MI06", "nonwet", "SAT nonwet 0.33 → 0.71% 급증 (W22)", "설비 기인", "TCB #3 W21 PM 후 stage 온도 offset -4℃ 추정", "TCB (Stack)", "조OO", "윤OO",
  "#3 온도 offset 보정 + 해당 lot hold·재검", "PM 후 온도 mapping 검증 절차 SOP 반영", "분석중", Dt.D(2027, 6, 18), None, "-", "RCA_ISS-2027-06", "#3 호기 nonwet 1.42% 편중 확인"),
 ("ISS-2027-07", 22, "MI09", "foreign", "Final foreign 0.09 → 0.21% (W22)", "계측 기인", "W22 insp recipe threshold 변경 → overkill (review real 18%)", "Final Insp", "임OO", "장OO",
  "recipe 원복 + 재검", "recipe 변경 시 사전 overkill 검증 절차", "모니터링", Dt.D(2027, 6, 11), None, "-", "-", "recipe 원복 완료 (W22 금)"),
]
ISSUE_STATUS = ["Open", "분석중", "대책중", "모니터링", "Close"]
CAUSE_TYPE = ["계측 기인", "공정 기인", "설비 기인", "자재 기인", "미확인"]

COMMENTS = [
 (21, "MI02", "상승", "residue 0.16 → 0.19% : 2주 연속 상승", "debond laser 출력 저하 추정", "ISS-2027-05"),
 (21, "MI05", "하락", "edge_cr 0.38% : 4주 평균 대비 감소 유지", "torque 관리 기준 운영 효과", "ISS-2027-01"),
 (22, "MI06", "신규 issue", "SAT DR 급증 : nonwet 0.33 → 0.71% (+0.38%p, 기여 80% 이상)", "TCB #3 W21 PM 후 stage 온도 offset 추정", "ISS-2027-06"),
 (22, "MI09", "계측 이상", "foreign 0.09 → 0.21% : review 결과 real 18%", "insp recipe threshold 변경 overkill → 원복", "ISS-2027-07"),
 (22, "MI02", "상승", "residue 3주 연속 상승 (0.22%)", "laser 출력 log 분석 중", "ISS-2027-05"),
 (22, "MI05", "상승", "edge_cr +0.06%p 반등", "#3 호기 평탄도 측정 결과 대기", "ISS-2027-01"),
 (22, "MI03", "하락", "die_crack -0.05%p : DOE 조건 적용 효과", "feed speed 조건 변경 (AI-03)", "ISS-2027-02"),
]

# RCA example (ISS-2027-06)
RCA = dict(
 id="ISS-2027-06", title="SAT nonwet 급증 (W22) : TCB #3 stage 온도 offset 추정", step="MI06", defect="nonwet", week=22, owner="조OO", sub="윤OO",
 phenomenon="W22 SAT nonwet 0.33 → 0.71% (+0.38%p) : step DR 상승분의 80% 이상 기여. nonwet 위치 die edge 측 집중, 상위 적층(5~8단) 비중 증가.",
 meas=[("계측 recipe 변경 이력", "W20 이후 변경 없음", "정상"), ("계측 장비 PM / 교정", "W21 정기 교정 정상 완료", "정상"),
       ("review 결과 real defect 비율", "nonwet sample 50ea review : real 94%", "정상"), ("동일 lot 재검 결과", "3 lot 재검 : 재현율 96%", "정상")],
 meas_judge="real defect (계측 기인 아님)",
 m4=[("Machine", "TCB 설비 PM·부품 교체 이력", "#3 호기 W21 stage heater 교체 PM", "이상", "PM 이력"),
     ("Machine", "bonding 온도 / force log", "#3 stage 실측 온도 설정 대비 -4℃", "이상", "온도 mapping"),
     ("Material", "NCF / flux lot 변경", "W22 신규 lot 투입 없음", "정상", "자재 이력"),
     ("Material", "core die (stack 前) incoming 품질", "MI04 bump insp 변동 없음", "정상", "MI04 DR"),
     ("Method", "recipe / 조건 변경", "bonding recipe 변경 없음", "정상", "recipe 이력"),
     ("Man", "작업자 / shift 변경", "shift 간 차이 없음", "정상", "shift 별 rate"),
     ("Measurement", "SAT 계측 이상", "위 계측 확인 결과 정상", "정상", "2번 항목"),
     ("Environment", "clean room 온습도", "관리 범위 내", "정상", "FMCS")],
 eq=[("TCB #1", 13200, 41), ("TCB #2", 12900, 37), ("TCB #3", 13100, 186), ("TCB #4", 12800, 42)],
 layer=[(f"{k}단", 6500, n) for k, n in zip(range(1, 9), [12, 14, 15, 18, 34, 48, 63, 72])],
 hyp=[("TCB #3 PM 후 stage 온도 저하 → 접합 온도 부족", "#3 온도 mapping + 설비별 nonwet 비교", "#3 -4℃, nonwet 1.42% (타 설비 0.3%)", "채택"),
      ("NCF lot 변경에 따른 wetting 저하", "자재 lot 별 nonwet 비교", "lot 간 차이 없음", "기각"),
      ("SAT 계측 overkill", "review / 재검", "real 94%, 재현율 96%", "기각")],
 root="TCB #3 W21 stage heater 교체 PM 후 온도 offset 미보정 → 접합 온도 부족 → 상위 적층 nonwet 증가",
 cause_type="설비 기인", cause_proc="TCB (Stack)",
 act=[("단기", "#3 stage 온도 offset 보정 (+4℃)", "윤OO", "W22 (완료)", "완료"),
      ("단기", "#3 W21~W22 진행 lot hold · SAT 재검", "조OO", "W23", "진행"),
      ("장기", "PM 후 온도 mapping 검증 절차 SOP 반영", "윤OO", "W25", "예정"),
      ("수평전개", "TCB 전 호기 heater 교체 이력·offset 점검", "윤OO", "W24", "예정")],
)
