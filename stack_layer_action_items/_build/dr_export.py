import json, sys, datetime as dt
import dr_data as D
W = D.CUR
TA_S, TREL = 0.05, 0.2
def judge(c, p, thr=TA_S):
    d = c - p
    if d >= thr and (p == 0 or d / p >= TREL): return "▲ 상승"
    if d <= -thr and p and -d / p >= TREL: return "▼ 하락"
    return "- 유지"
steps = []
for code, name, own, tgt, ucl, defs in D.STEPS:
    cur, prev = D.step_dr(code, W), D.step_dr(code, W - 1)
    dd = [(n, D.RATES[(code, n)][W - 1], D.RATES[(code, n)][W]) for n, *_ in defs]
    delta = cur - prev
    top = max(dd, key=lambda x: (x[2] - x[1]) if delta >= 0 else -(x[2] - x[1]))
    steps.append(dict(code=code, name=name, tgt=tgt, ucl=ucl, prev=prev, cur=cur, delta=delta, j=judge(cur, prev),
                      ucl_over=cur > ucl, top=f"{top[0]} ({top[2]-top[1]:+.2f})"))
tot_c = sum(s["cur"] for s in steps); tot_p = sum(s["prev"] for s in steps)
issues = []
for x in D.ISSUES:
    iid, wk, st, df, ph, ct, cause, proc, o, sb, sh, lg, stt, due, cw, ai, rca, upd = x
    issues.append(dict(id=iid, step=st, defect=df, wk=wk, reg=D.RATES[(st, df)][wk], cur=D.RATES[(st, df)][W], ctype=ct, cause=cause,
                       short=sh, long=lg, status=stt, owner=o, ai=ai, upd=upd))
r = D.RCA
out = dict(product=D.PRODUCT, site=D.SITE, layer=D.LAYER, week=W, wlabel=D.lbl(W), wstart=str(D.wk_start(W)), wend=str(D.wk_start(W) + dt.timedelta(days=6)),
           steps=steps, tot_c=tot_c, tot_p=tot_p, n_up=sum(s["j"] == "▲ 상승" for s in steps), n_ucl=sum(s["ucl_over"] for s in steps),
           issues=issues, comments=[dict(w=c[0], step=c[1], kind=c[2], text=c[3], cause=c[4], iss=c[5]) for c in D.COMMENTS],
           rca=dict(r, eq=[list(e) for e in r["eq"]], layer=[list(e) for e in r["layer"]],
                    prev=D.RATES[(r["step"], r["defect"])][r["week"] - 1], cur=D.RATES[(r["step"], r["defect"])][r["week"]], target=0.25))
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("ok")
