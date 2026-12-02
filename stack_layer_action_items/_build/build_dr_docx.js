// usage: node build_dr_docx.js <data.json> <weekly|rca> <example|blank> <out.docx>
const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType,
        BorderStyle, LevelFormat, HeadingLevel, Header, Footer, PageNumber, VerticalAlign } = require("docx");
const [,, dataPath, kind, mode, out] = process.argv;
const D = JSON.parse(fs.readFileSync(dataPath, "utf-8"));
const EX = mode === "example";
const FONT = "맑은 고딕", NAVY = "0C447C", BLUE = "185FA5", GRAY = "5F5E5A", RED = "C00000", GREEN = "1E7B34";
const CW = 9638; // A4 width 11906 - margins 2*1134
const f2 = v => (v === null || v === undefined || v === "") ? "" : Number(v).toFixed(2);
const sd = v => (v >= 0 ? "+" : "") + Number(v).toFixed(2);
const W = EX ? `W${String(D.week).padStart(2, "0")}` : "WOO";
const PW = EX ? `W${String(D.week - 1).padStart(2, "0")}` : "WOO";

const run = (t, o = {}) => new TextRun({ text: String(t), font: FONT, size: o.size || 20, bold: o.bold, color: o.color, italics: o.italics });
const P = (t, o = {}) => new Paragraph({ children: Array.isArray(t) ? t : [run(t, o)], alignment: o.align, spacing: { before: o.before || 0, after: o.after ?? 80 }, keepNext: o.keepNext });
const H1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT })] });
const H2 = t => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: FONT })] });
const B = (t, lvl = 0) => new Paragraph({ numbering: { reference: "bul", level: lvl }, children: Array.isArray(t) ? t : [run(t)], spacing: { after: 40 } });
const border = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
const borders = { top: border, bottom: border, left: border, right: border };
function cell(t, w, o = {}) {
  const lines = String(t ?? "").split("\n");
  return new TableCell({
    borders, width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 80, right: 80 }, columnSpan: o.span,
    children: lines.map(l => new Paragraph({ alignment: o.align ?? AlignmentType.CENTER, children: [run(l, { size: o.size || 18, bold: o.bold, color: o.color })] })),
  });
}
function table(head, rows, ratio, o = {}) {
  const tot = ratio.reduce((a, b) => a + b, 0);
  const ws = ratio.map(r => Math.floor(CW * r / tot)); ws[ws.length - 1] += CW - ws.reduce((a, b) => a + b, 0);
  const trs = [];
  if (head) trs.push(new TableRow({ tableHeader: true, children: head.map((h, j) => cell(h, ws[j], { fill: NAVY, color: "FFFFFF", bold: true })) }));
  rows.forEach((r, i) => trs.push(new TableRow({ children: r.map((v, j) => {
    const st = (o.style && o.style(i, j, v)) || {};
    return cell(v, ws[j], { align: (o.left || []).includes(j) ? AlignmentType.LEFT : AlignmentType.CENTER, ...st });
  }) })));
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: ws, rows: trs });
}
const kv = (pairs) => table(null, pairs.map(([a, b, c, d]) => [a, b, c, d]), [1.2, 2.3, 1.2, 2.3],
  { left: [1, 3], style: (i, j) => (j % 2 === 0 ? { fill: "E6F1FB", bold: true, color: NAVY } : {}) });
const gap = (n = 120) => new Paragraph({ children: [], spacing: { after: n } });
const placeholder = (t) => new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [CW],
  rows: [new TableRow({ height: { value: 2600, rule: "atLeast" }, children: [cell(`[그림] ${t} 붙여넣기`, CW, { color: "A6A6A6", fill: "FAFAFA" })] })] });
function block(t, pairs) {
  const w0 = Math.floor(CW * 0.13), w1 = CW - w0;
  const rows = [new TableRow({ cantSplit: true, children: [cell(t, CW, { span: 2, fill: "E6F1FB", bold: true, color: NAVY, align: AlignmentType.LEFT, size: 20 })] })];
  pairs.forEach(([a, b]) => rows.push(new TableRow({ cantSplit: true, children: [cell(a, w0, { bold: true, color: GRAY }), cell(b, w1, { align: AlignmentType.LEFT })] })));
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [w0, w1], rows });
}
const SIG = (v) => v === "▲ 상승" ? { fill: "F8D7DA", color: RED, bold: true } : v === "▼ 하락" ? { fill: "D4EDDA", color: GREEN, bold: true } : {};
const STS = { "Close": "D9D9D9", "분석중": "FFF3CD", "Open": "F8D7DA", "대책중": "FCE4D6", "모니터링": "D6E4F0" };

function titleBlock(t1, t2) {
  return [new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [new TextRun({ text: t1, font: FONT, size: 34, bold: true, color: NAVY })] }),
          new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: NAVY, space: 6 } },
                          children: [new TextRun({ text: t2, font: FONT, size: 22, color: GRAY })] })];
}

// ================= weekly report =================
function weekly() {
  const c = [];
  c.push(...titleBlock(`${D.product} ${D.site} ${D.layer} DR 주간 보고`, EX ? `${W} (${D.wstart.slice(5).replace("-", "/")} ~ ${D.wend.slice(5).replace("-", "/")})` : "WOO (MM/DD ~ MM/DD)"));
  c.push(kv([["보고일", EX ? "2027-06-04 (금)" : "20OO-OO-OO", "작성", "Stack Layer 모듈 OOO"],
             ["기준 주차", W, "배포", "팀장님 / 모듈 담당자 / 유관부서"]]));
  c.push(gap());
  c.push(H1("1. 금주 요약"));
  c.push(table(["총 DR (금주)", "전주", "Δ (%p)", "▲ 상승 step", "UCL 초과 step", "Open issue"],
    [EX ? [`${f2(D.tot_c)}%`, `${f2(D.tot_p)}%`, sd(D.tot_c - D.tot_p), `${D.n_up}`, `${D.n_ucl}`, `${D.issues.filter(i => i.status !== "Close").length}`]
        : ["OO%", "OO%", "+O.OO", "O", "O", "O"]], [1, 1, 1, 1, 1, 1],
    { style: (i, j) => ({ size: 24, bold: true, color: j === 2 || j === 3 || j === 4 ? RED : NAVY }) }));
  c.push(gap(80));
  const sum = EX ? [
    "총 DR 4.96% (전주 대비 +0.53%p) : MI06 SAT · MI09 Final 2개 step 상승, SAT UCL 초과",
    "MI06 SAT nonwet 0.33 → 0.71% 급증 : TCB #3 W21 PM 후 stage 온도 offset -4℃ 추정 → offset 보정 완료, 해당 lot 재검 진행",
    "MI09 Final foreign 0.09 → 0.21% : insp recipe threshold 변경 overkill (review real 18%) → recipe 원복 완료",
    "지속 F/U : MI02 residue 3주 연속 상승 (debond laser 출력 저하 추정, AI-06 연계) / MI03 die_crack 하락 (AI-03 DOE 효과)"]
    : ["총 DR OO% (전주 대비 +O.OO%p) : [상승 step] 상승, [UCL 초과 step]", "[step] [defect] OO → OO% : [원인 / 조치]", "[계측 기인 / 기타 변동]", "[지속 F/U 항목]"];
  sum.forEach(t => c.push(B(t)));
  c.push(H1("2. Step DR 현황"));
  const rows = EX ? D.steps.map(s => [s.code, s.name, f2(s.tgt), f2(s.prev), f2(s.cur), sd(s.delta), s.j, s.top])
                  : D.steps.map(s => [s.code, s.name, "", "", "", "", "", ""]);
  rows.push(EX ? ["TOTAL", `${D.layer} 총 DR`, f2(D.steps.reduce((a, s) => a + s.tgt, 0)), f2(D.tot_p), f2(D.tot_c), sd(D.tot_c - D.tot_p), "", ""] : ["TOTAL", `${D.layer} 총 DR`, "", "", "", "", "", ""]);
  c.push(table(["Step", "MI 계측 step", "Target", PW, W, "Δ (%p)", "판정", "주요 기여 defect (Δ)"], rows, [0.8, 1.9, 0.8, 0.8, 0.8, 0.9, 1.0, 2.0],
    { left: [1], style: (i, j, v) => {
        if (i === rows.length - 1) return { fill: "DDEBF7", bold: true };
        if (j === 6) return SIG(v);
        if (j === 5 && v) return { color: v.startsWith("+") && v !== "+0.00" ? RED : GREEN, bold: true };
        if (j === 4 && EX && D.steps[i].ucl_over) return { fill: "F8D7DA", color: RED, bold: true };
        if (j === 7) return { color: BLUE };
      } }));
  c.push(P("※ DR = 세부 defect rate 합 (%) · 판정 : Δ ≥ 0.05%p & 전주 대비 ≥ 20% · 빨간 칸 = UCL 초과", { size: 16, color: GRAY, before: 40 }));
  c.push(H1("3. 주요 변동 및 원인"));
  const blocks = EX ? [
    ["3.1 상승", [
      ["MI06 SAT DR 0.91 → 1.33% (+0.43%p, UCL 초과)", "nonwet 0.33 → 0.71% (+0.38%p) : step 상승분의 89% 기여 · 상위 적층(5~8단) 집중",
       "계측 이상 아님 (review real 94%) → TCB #3 호기 1.42% 편중 (타 호기 0.3%) → W21 stage heater 교체 PM 후 온도 offset -4℃ 확인",
       "#3 offset 보정 완료 (W22) · W21~22 진행 lot hold 및 SAT 재검 (W23) · PM 후 온도 mapping 검증 SOP 반영 (W25)", "ISS-2027-06"],
      ["MI02 Debond residue 3주 연속 상승 (0.13 → 0.22%)", "step DR 0.45% : target 0.40% 초과",
       "debond laser 출력 저하 추정 : laser module 출력 log 분석 중", "laser 출력 일 1회 확인 · 출력 monitoring interlock (AI-06 연계)", "ISS-2027-05"]]],
    ["3.2 계측 기인", [
      ["MI09 Final foreign 0.09 → 0.21% (+0.12%p)", "W22 insp recipe threshold 변경 직후 상승", "review 결과 real 18% : threshold 변경에 의한 overkill",
       "recipe 원복 + 해당 lot 재검 완료 · recipe 변경 시 사전 overkill 검증 절차 추가", "ISS-2027-07"]]],
    ["3.3 하락", [
      ["MI03 Dicing die_crack 0.20 → 0.15% (-0.05%p)", "W14 이후 감소 추세 지속", "DOE 1차 feed speed 조건 적용 효과", "냉각수 유량 2차 DOE 진행 (AI-03)", "ISS-2027-02"]]]]
    : [["3.1 상승", [["[step] DR OO → OO% (+O.OO%p)", "[세부 defect 변동 · 기여율]", "[원인 : 계측 이상 여부 → commonality → 4M]", "[단기 / 장기 대책]", "ISS-OO"]]],
       ["3.2 계측 기인", [["[step] [defect] OO → OO%", "[현상]", "[review real 비율 / 재검]", "[조치]", "ISS-OO"]]],
       ["3.3 하락", [["[step] [defect] OO → OO%", "[현상]", "[개선 요인]", "[유지 방안]", "ISS-OO"]]]];
  for (const [h, items] of blocks) {
    c.push(H2(h));
    for (const [t, ph, ca, ac, iss] of items) {
      c.push(block(t, [["현상", ph], ["원인", ca], ["조치", ac], ["연계 issue", iss]]));
      c.push(gap(100));
    }
  }
  c.push(H1("4. Issue 현황"));
  const iss = EX ? D.issues.map(i => [i.id.replace("ISS-2027-", "ISS-"), `${i.step} ${i.defect}`, `W${String(i.wk).padStart(2, "0")}`, `${f2(i.reg)} → ${f2(i.cur)}`, i.ctype, i.short, i.status, i.ai])
                 : [["ISS-OO", "[step] [defect]", "WOO", "O.OO → O.OO", "[원인 구분]", "[대책]", "분석중", "AI-OO"], ["", "", "", "", "", "", "", ""], ["", "", "", "", "", "", "", ""]];
  c.push(table(["ID", "Step · Defect", "등록", "등록→현재 (%)", "원인 구분", "대책", "상태", "AI"], iss, [0.9, 1.5, 0.7, 1.3, 1.0, 2.8, 0.9, 0.7],
    { left: [5], style: (i, j, v) => j === 6 && STS[v] ? { fill: STS[v], bold: true } : (j === 4 && v === "계측 기인" ? { color: "7F6084", bold: true } : {}) }));
  c.push(H1("5. 차주 계획 및 요청 사항"));
  (EX ? ["MI06 nonwet : #3 offset 보정 후 효과 확인 (W23 SAT 결과) · W21~22 lot 재검 결과 보고",
         "MI02 residue : laser 출력 log 분석 결과 → 원인 확정 및 interlock 적용 일정 확정",
         "MI05 edge_cr 반등 (+0.06%p) : #3 호기 head 평탄도 측정 결과 연계 분석 (AI-01)",
         "요청 : TCB 전 호기 heater 교체 이력·offset 점검 (설비기술팀 협조, W24)"]
       : ["[차주 계획 1]", "[차주 계획 2]", "요청 : [유관부서 협조 사항]"]).forEach(t => c.push(B(t)));
  c.push(P("※ 상세 수치 · 그래프 : Stack Layer DR Tracker (Excel) Dashboard / WoW_분석 / Step_Trend 시트 참조", { size: 16, color: GRAY, before: 120 }));
  return c;
}

// ================= RCA report =================
function rca() {
  const r = D.rca, c = [];
  c.push(...titleBlock("DR Issue 원인분석 보고서", EX ? `${r.id} : ${r.title}` : "ISS-20OO-OO : [step] [defect] 상승 [원인 요약]"));
  c.push(kv([["Issue ID", EX ? r.id : "ISS-20OO-OO", "제품 / Layer", `${D.product} ${D.site} / ${D.layer}`],
             ["Step / Defect", EX ? `${r.step} SAT / ${r.defect}` : "[step] / [defect]", "발생 주차", EX ? `W${r.week}` : "WOO"],
             ["담당 (정 / 부)", EX ? `${r.owner} / ${r.sub}` : "OO / OO", "상태", EX ? "분석중 (대책 진행)" : "[Open / 분석중 / 대책중 / 모니터링 / Close]"]]));
  c.push(gap());
  c.push(H1("1. 현상"));
  c.push(P(EX ? r.phenomenon : "[언제부터 / 어디서 / 얼마나 / 어떤 형태로 발생했는지]"));
  c.push(table(["전주 rate", "발생 주차 rate", "Δ (%p)", "Target", "UCL"], [EX ? [f2(r.prev), f2(r.cur), sd(r.cur - r.prev), f2(r.target), "0.45"] : ["", "", "", "", ""]], [1, 1, 1, 1, 1],
    { style: (i, j) => j === 1 || j === 2 ? { bold: true, color: RED } : {} }));
  c.push(gap(80)); c.push(placeholder("defect map / SAT image / 주차별 trend"));
  c.push(H1("2. 계측 이상 여부 (real defect 확인)"));
  const meas = EX ? r.meas : [["계측 recipe 변경 이력", "", ""], ["계측 장비 PM / 교정", "", ""], ["review 결과 real defect 비율", "", ""], ["동일 lot 재검 결과", "", ""]];
  c.push(table(["확인 항목", "확인 내용", "결과"], meas, [2.5, 5.5, 1.2], { left: [1] }));
  c.push(P([run("판정 : ", { bold: true }), run(EX ? r.meas_judge : "[real defect / 계측 기인]", { bold: true, color: BLUE })], { before: 60 }));
  c.push(H1("3. 4M 변경점 확인"));
  const m4 = EX ? r.m4 : ["Machine", "Material", "Method", "Man", "Measurement", "Environment"].map(g => [g, "", "", "", ""]);
  c.push(table(["구분", "확인 항목", "확인 내용", "결과", "근거"], m4, [1.3, 2.4, 3.3, 0.9, 1.5], { left: [1, 2],
    style: (i, j, v) => j === 3 && v === "이상" ? { fill: "F8D7DA", color: RED, bold: true } : {} }));
  c.push(H1("4. Commonality 분석"));
  const rowsEq = EX ? r.eq.map(([a, q, n]) => [a, q.toLocaleString(), n, (n / q * 100).toFixed(2)]) : [["#1", "", "", ""], ["#2", "", "", ""], ["#3", "", "", ""], ["#4", "", "", ""]];
  const rowsLy = EX ? r.layer.map(([a, q, n]) => [a, q.toLocaleString(), n, (n / q * 100).toFixed(2)]) : ["1단", "2단", "…", "8단"].map(a => [a, "", "", ""]);
  c.push(H2("4.1 설비 / 호기별"));
  c.push(table(["설비", "투입 die", "불량 die", "rate (%)"], rowsEq, [1, 1, 1, 1], { style: (i, j, v) => j === 3 && EX && Number(v) > 1 ? { fill: "F8D7DA", color: RED, bold: true } : {} }));
  c.push(H2("4.2 적층 층별 (core die)"));
  c.push(table(["층", "투입 die", "불량 die", "rate (%)"], rowsLy, [1, 1, 1, 1], { style: (i, j, v) => j === 3 && EX && Number(v) > 0.9 ? { fill: "F8D7DA", color: RED, bold: true } : {} }));
  c.push(P(EX ? "→ TCB #3 호기 1.42% (타 호기 0.3% 수준, 4.6배) · 상위 적층 5~8단 집중 : 접합 온도 부족 시 상위 층 열 전달 저하와 일치" : "→ [집중 인자 및 해석]", { before: 60, color: BLUE, bold: true }));
  c.push(H1("5. 가설 및 검증"));
  const hyp = EX ? r.hyp.map((h, i) => [i + 1, ...h]) : [[1, "", "", "", ""], [2, "", "", "", ""], [3, "", "", "", ""]];
  c.push(table(["No", "가설", "검증 방법", "결과", "판정"], hyp, [0.5, 3, 2.4, 2.6, 0.8], { left: [1, 2, 3],
    style: (i, j, v) => j === 4 ? (v === "채택" ? { fill: "D4EDDA", color: GREEN, bold: true } : { bold: true }) : {} }));
  c.push(H1("6. 원인 결론"));
  c.push(table(null, [["Root cause", EX ? r.root : "[root cause]"], ["원인 구분", EX ? r.cause_type : "[계측 / 공정 / 설비 / 자재]"], ["원인 공정", EX ? r.cause_proc : "[공정]"]], [1.4, 8.2],
    { left: [1], style: (i, j) => j === 0 ? { fill: "E6F1FB", bold: true, color: NAVY } : (i === 0 ? { bold: true } : {}) }));
  c.push(H1("7. 대책"));
  const act = EX ? r.act : [["단기", "", "", "", ""], ["장기", "", "", "", ""], ["수평전개", "", "", "", ""]];
  c.push(table(["구분", "대책 내용", "담당", "일정", "상태"], act, [1, 5, 1, 1.2, 0.9], { left: [1],
    style: (i, j, v) => j === 4 ? ({ "완료": { fill: "D6E4F0", bold: true }, "진행": { fill: "D4EDDA", bold: true } }[v] || {}) : {} }));
  c.push(H1("8. 효과 확인"));
  c.push(table(["구분", EX ? `W${r.week}` : "발생 주차", "+1주", "+2주", "+3주", "+4주", "Target", "판정"],
    [["rate (%)", EX ? f2(r.cur) : "", "", "", "", "", EX ? f2(r.target) : "", EX ? "확인 대기" : ""]], [1.2, 1, 1, 1, 1, 1, 1, 1.2]));
  c.push(P("※ close 조건 : 3주 연속 target 이하 · 효과 확인 후 Issue_Log 상태 변경 및 SOP 반영 여부 기록", { size: 16, color: GRAY, before: 60 }));
  c.push(H1("9. 표준화 · 수평전개"));
  (EX ? ["PM 후 TCB stage 온도 mapping 검증 절차 SOP 반영 (S5 Die Stacking, W25)", "TCB 전 호기 heater 교체 이력 · 온도 offset 점검 (W24)", "PM checklist 에 '온도 offset 보정 확인' 항목 추가"]
      : ["[SOP / 관리 기준 반영 사항]", "[타 설비 · 타 step 수평전개]"]).forEach(t => c.push(B(t)));
  return c;
}

const children = kind === "weekly" ? weekly() : rca();
const doc = new Document({
  creator: "Stack Layer 모듈", title: kind === "weekly" ? "DR 주간 보고" : "DR Issue 원인분석 보고서",
  styles: {
    default: { document: { run: { font: FONT, size: 20 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: NAVY }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 22, bold: true, color: BLUE }, paragraph: { spacing: { before: 160, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [
    { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 260 } } } },
    { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 800, hanging: 260 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [run(`${D.product} ${D.site} ${D.layer} · ${kind === "weekly" ? "DR 주간 보고" : "DR 원인분석"}`, { size: 16, color: GRAY })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: GRAY })] })] }) },
    children,
  }],
});
Packer.toBuffer(doc).then(b => { fs.writeFileSync(out, b); console.log("saved", out); });
