# Excel PPT_보고자료 블록 → JSON (Word 보고서용)
import sys, json, re
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string as CI
MODE, XL, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
EX = MODE == "example"
R = json.load(open(XL + ".ranges.json")); P = load_workbook(XL, data_only=True)["PPT_보고자료"]
def sv(v): return "" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))
def grid(k, cols=None, keep=()):
    a, b = R[k].split(":"); m1, m2 = re.match(r"([A-Z]+)(\d+)", a), re.match(r"([A-Z]+)(\d+)", b)
    cs = cols or list(range(CI(m1[1]), CI(m2[1]) + 1))
    rows = [[sv(P.cell(r, c).value) for c in cs] for r in range(int(m1[2]), int(m2[2]) + 1)]
    if k in ("s3", "s5"): rows = [x for i, x in enumerate(rows) if i == 0 or x[0]]
    if not EX: rows = [rows[0]] + [[v if j in keep else "" for j, v in enumerate(r)] for r in rows[1:]]
    return rows
def t(k, ph): return sv(P[R[k]].value) if EX else f"[Excel PPT_보고자료 {ph} 제목]"
out = dict(ex=EX, week=sv(P[R["t1"]].value) if EX else "WOO (MM/DD~MM/DD)",
           titles={k: t(k, ph) for k, ph in [("t2", "②"), ("t3", "③"), ("t6", "⑥"), ("t7a", "⑦"), ("t7b", "⑦-2"), ("t8", "⑧")]},
           cards=grid("cards"), moves=grid("moves"), issues2=grid("issues2", cols=[2, 3, 4], keep=(0,)),
           s3=grid("s3", keep=(0, 1, 2, 3)), s6u=grid("s6u"), s6d=grid("s6d"), s7=grid("s7"), r7=grid("r7", cols=[11, 12], keep=(0,)), s8=grid("s8"))
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("ok")
