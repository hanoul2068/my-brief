// usage: node build_dr_guide.js <shots_dir> <ranges.json> <out.docx>
const fs = require("fs"), path = require("path");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType, BorderStyle,
        LevelFormat, HeadingLevel, Header, Footer, PageNumber, VerticalAlign, ImageRun, PageBreak } = require("docx");
const [,, SHOTS, RJ, OUT] = process.argv;
const R = JSON.parse(fs.readFileSync(RJ, "utf-8"));
const FONT = "맑은 고딕", NAVY = "0C447C", BLUE = "185FA5", GRAY = "5F5E5A", RED = "C00000";
const CW = 9638;
const run = (t, o = {}) => new TextRun({ text: String(t), font: FONT, size: o.size || 20, bold: o.bold, color: o.color });
const P = (t, o = {}) => new Paragraph({ children: Array.isArray(t) ? t : [run(t, o)], alignment: o.align, spacing: { before: o.before || 0, after: o.after ?? 80 }, keepNext: o.keepNext });
const H1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t, font: FONT })] });
const H2 = t => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t, font: FONT })] });
const B = (t, lvl = 0) => new Paragraph({ numbering: { reference: "bul", level: lvl }, children: Array.isArray(t) ? t : [run(t)], spacing: { after: 40 } });
const N = (t) => new Paragraph({ numbering: { reference: "num", level: 0 }, children: Array.isArray(t) ? t : [run(t)], spacing: { after: 50 } });
const border = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" }, borders = { top: border, bottom: border, left: border, right: border };
function cell(t, w, o = {}) {
  return new TableCell({ borders, width: { size: w, type: WidthType.DXA }, verticalAlign: VerticalAlign.CENTER,
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: "auto" } : undefined, margins: { top: 50, bottom: 50, left: 90, right: 90 },
    children: String(t ?? "").split("\n").map(l => new Paragraph({ alignment: o.align ?? AlignmentType.LEFT, children: [run(l, { size: o.size || 18, bold: o.bold, color: o.color })] })) });
}
function table(head, rows, ratio, o = {}) {
  const tot = ratio.reduce((a, b) => a + b, 0); const ws = ratio.map(r => Math.floor(CW * r / tot)); ws[ws.length - 1] += CW - ws.reduce((a, b) => a + b, 0);
  const trs = [];
  if (head) trs.push(new TableRow({ tableHeader: true, children: head.map((h, j) => cell(h, ws[j], { fill: NAVY, color: "FFFFFF", bold: true, align: AlignmentType.CENTER })) }));
  rows.forEach(r => trs.push(new TableRow({ cantSplit: true, children: r.map((v, j) => cell(v, ws[j], j === 0 && o.firstBold ? { bold: true, color: NAVY, fill: "E6F1FB" } : {})) })));
  return new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: ws, rows: trs });
}
function img(name, maxw = 640) {
  const buf = fs.readFileSync(path.join(SHOTS, name));
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const W = Math.min(maxw, w), H = Math.round(h * W / w);
  return new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 60, after: 40 }, children: [new ImageRun({ type: "png", data: buf, transformation: { width: W, height: H } })] });
}
const cap = t => P(t, { size: 16, color: GRAY, align: AlignmentType.CENTER, after: 160 });
const tip = (label, t) => new Table({ width: { size: CW, type: WidthType.DXA }, columnWidths: [1300, CW - 1300],
  rows: [new TableRow({ children: [cell(label, 1300, { fill: "FFF2CC", bold: true, color: RED, align: AlignmentType.CENTER }), cell(t, CW - 1300, { fill: "FFFBEA" })] })] });
const gap = (n = 120) => new Paragraph({ children: [], spacing: { after: n } });
const ex = (t) => P([run("예시  ", { bold: true, color: BLUE }), run(t, { color: GRAY })], { after: 100 });

const c = [];
c.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 }, children: [new TextRun({ text: "HBM4 8Hi 이천 Stack Layer DR Tracker 사용설명서", font: FONT, size: 34, bold: true, color: NAVY })] }));
c.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: NAVY, space: 6 } },
  children: [new TextRun({ text: "월 data 입력 → 월~화 분석 → 수 업무보고 · 예시 : 27W22 data (6/7 월 입력 · 6/9 수 보고)", font: FONT, size: 22, color: GRAY })] }));

c.push(H1("0. 파일 구성 : 무엇을 어디에 쓰나"));
c.push(table(["파일", "역할", "언제"], [
  ["DR_Tracker.xlsx", "유일한 원본. 수치 입력 → 자동 분석 → issue 관리 → 보고자료(제목·표) 자동 생성", "매주"],
  ["DR_주간보고장표.pptx", "팀장 보고 장표. Excel 'PPT_보고자료' 시트의 장표 번호별 블록을 그대로 붙여넣음", "매주"],
  ["DR_주간보고서.docx", "문서형 주간보고. 표 구성이 PPT 와 동일 (같은 블록 붙여넣기)", "필요 시"],
  ["DR_원인분석보고서.docx", "issue 1건 = 파일 1개. 그림·data 를 넣는 상세 RCA (Excel 에는 요약만)", "issue 발생 시"]], [2.2, 5.6, 1.2], { firstBold: true }));
c.push(gap());
c.push(tip("핵심", "사람이 직접 하는 일은 ① Weekly_DR 에 rate 입력 ② issue 판단·기록 ③ 복사·붙여넣기 세 가지뿐. 나머지(전주 비교, 판정, 기여 defect, 제목 문장, 표)는 Excel 이 자동으로 만듦."));

c.push(H1("1. 한눈에 보기"));
c.push(img("01_flow.png")); c.push(cap("[그림 1] 매주 반복하는 4단계 (Excel '사용법' 시트 상단)"));
c.push(B("① 입력 : Weekly_DR 시트에 이번 주 세부 defect rate 입력 (1행 = defect 1개, 행 삽입·삭제 자유 · step 담당자 각자, 목요일까지)"));
c.push(B("② 자동 분석 : 데이터가 들어간 마지막 주차가 '보고 주차' 로 자동 적용 → Dashboard · WoW_분석 갱신"));
c.push(B("③ Issue : Issue_후보 시트에 뜬 항목 확인 → Issue_Log 에 등록 · 갱신 (상세 RCA 는 Word)"));
c.push(B("④ 보고 : PPT_보고자료 시트에서 장표 번호별 제목·표를 복사 → PPT / Word 에 붙여넣기"));
c.push(H2("주간 일정 (수요일 업무보고 기준)"));
c.push(table(["요일", "누가", "할 일", "시트"], [
  ["월 오전", "step 담당 (정/부)", "전주(예 27W22) 세부 defect rate 입력. 새/없어진 defect 는 행 삽입·삭제", "Weekly_DR"],
  ["월 오후", "모듈장", "보고 주차 자동 적용 확인 → ▲상승 · UCL 초과 · 연속 상승 확인 → Issue_후보 검토 · 담당 배정", "Dashboard · WoW_분석 · Issue_후보"],
  ["월 오후 ~ 화", "issue 담당", "계측 이상 여부 → 집중 인자 → 4M → 원인 추정 · 대책. 결과를 Issue_Log ②③ 에 기록, 상세는 Word RCA", "Issue_Log · RCA_계산기"],
  ["화 퇴근 전", "issue 담당", "Issue_Log 상태 · 차주 계획 갱신 (보고 문장이 이 칸에서 자동 생성됨)", "Issue_Log"],
  ["수 오전", "모듈장", "PPT_보고자료 '차주 계획' 입력 → 제목 · 표 복사 → PPT / Word 붙여넣기 → 제출 · Tracker 백업 (_W22)", "PPT_보고자료"]], [1.2, 1.6, 4.8, 2.0], { firstBold: true }));
c.push(gap(80));
c.push(tip("보고 주차", "월요일에 전주 data 를 넣으면 그 주가 자동으로 '보고 주차' 가 됨 (data 가 들어간 마지막 주차). 수요일 보고는 항상 '전주' 기준 · 이번 주 data 는 다음 월요일에 입력."));

c.push(H1("2. 처음 1회 세팅"));
c.push(N("Step_Master : MI 계측 step 9개의 code · 이름 · 담당 · step DR Target/UCL 입력 (예시 덮어쓰기)"));
c.push(img("14_stepmaster.png", 480)); c.push(cap("[그림 2] Step_Master : step 정보 · defect 수는 Weekly_DR 행 수로 자동 집계"));
c.push(N("Weekly_DR : 1행 = defect 1개. Step 칸(드롭다운으로 code 선택) · Defect 이름 · 담당 · Target · UCL 을 입력"));
c.push(N("defect 개수 제한 없음 : 같은 step 의 defect 를 몇 개든 행으로 추가. 순서도 상관없음 (step 별로 모아두면 보기 좋음)"));
c.push(N("설정 시트 : 상승 판정 기준 (step 0.05%p · defect 0.03%p · 변화율 20%) 과 연속 상승 주수(3) 확인 · 필요 시 조정"));
c.push(N("빈 템플릿의 Issue_Log · Weekly_Comment 첫 행(예시 행) 삭제"));
c.push(N("파일 위치 : Tracker 원본 = 15_DR_Monitoring/01_DR_Tracker_원본 · RCA Word = 15_DR_Monitoring/04_RCA_원인분석"));
c.push(N("주차(WW) : 설정 B6 = 첫 열 시작일 (기본 2026-11-16 = 26W47 → WW47 부터 작성) · B16 = WW 규칙 (ISO / 1월1일주(월) / 1월1일주(일)). 머리글은 26W47 … 26W53, 27W01 … 처럼 연도가 넘어가도 이어짐 (60주)"));
c.push(img("02_weekly_dr.png", 470)); c.push(cap("[그림 3] Weekly_DR : 값만 입력하는 시트 (남색 선 = step 경계, 빨강 = UCL 초과, 주황 테두리 = 보고 주차). 중간 주차 열은 캡처 위해 숨김"));
c.push(H2("defect 추가 · 삭제 (행 삽입 · 삭제 자유)"));
c.push(table(["하고 싶은 것", "방법", "결과"], [
  ["defect 추가", "원하는 위치에서 행 삽입 → Step code · Defect · Target · UCL 입력 → rate 입력", "step DR · 분석 · 그래프 · PPT 에 자동 포함"],
  ["defect 삭제", "해당 행 삭제 (또는 그 주부터 rate 비워두기)", "step DR 에서 자동 제외"],
  ["순서 변경 · 정렬", "행 잘라내기/붙여넣기 또는 데이터 → 정렬", "영향 없음"],
  ["defect 이름 변경", "Defect 칸 수정 (단, 연결된 issue 가 있으면 Issue_Log Defect 칸도 같이 수정)", "이후 자동 반영"],
  ["계측 step 추가", "Step_Master 빈 행 (최대 25 step · 안 쓰는 행은 접혀 있으니 왼쪽 + 로 펼침) 에 code · 이름 · 담당 · DR Target/UCL 입력 → Weekly_DR 에 그 code 로 defect 행 입력", "step DR · 분석 · Dashboard · 그래프 자동 · PPT ③⑤ 표 행 1개 / ④ 차트 열 1개 추가"],
  ["step 이름 변경 · 삭제", "Step_Master 에서 수정 / 삭제는 해당 행 내용 지우기 (Weekly_DR 의 그 step defect 행도 삭제)", "전 시트 반영"]], [2.0, 4.8, 2.8], { firstBold: true }));
c.push(gap(80));
c.push(tip("왜 안 깨지나", "Weekly_DR 에는 수식이 하나도 없고 값만 있음. step DR 은 'Step code 가 같은 행의 합(SUMIFS)', 세부 분석은 '같은 행 번호를 그대로 읽는 미러 시트(Defect_WoW)', issue 연결은 'Step|Defect 이름(key)' 으로 찾아가기 때문에 행을 넣거나 지워도 끊어지는 참조가 없음. 단 1~5행 머리글과 주차 열(W01~W52)은 그대로 둘 것."));
c.push(tip("경고 색", "Step 칸 빨강 = Step_Master 에 없는 code (오타) · Defect 칸 주황 = 같은 step 에 같은 defect 가 2번 입력됨 → 하나 삭제."));

c.push(new Paragraph({ children: [new PageBreak()] }));
c.push(H1("3. 매주 하는 일 (27W22 data · 6/9 수 보고 예시)"));
c.push(H2("Step 1. (월 오전) 세부 defect rate 입력 : Weekly_DR"));
c.push(P("system 에서 추출한 세부 defect rate(%) 를 해당 주차 열에 입력. step DR 과 총 DR 은 Step_DR_주간 시트에서 자동 합산되고, UCL 을 넘은 칸은 빨갛게 표시됨."));
c.push(ex("MI06 행들 W22 열 : nonwet 0.71 · void 0.36 · resi 0.14 · crack 0.05 · delam 0.04 → SAT DR 1.30 자동 (UCL 1.27 초과 → 빨강)"));
c.push(img("15_stepdr.png", 560)); c.push(cap("[그림 4] Step_DR_주간 (자동) : step DR = 같은 Step code 의 defect rate 합"));
c.push(tip("팁", "system 에서 같은 순서로 뽑으면 열 단위로 '값 붙여넣기' 한 번에 입력 가능. 검사 die 수 행은 참고용 (선택)."));
c.push(H2("Step 2. (월 오후) 보고 주차 확인 : Dashboard 맨 위"));
c.push(P("노란 칸을 비워두면 '데이터가 들어간 마지막 주차' 가 자동으로 보고 주차가 됨. 오른쪽에 '적용 : 27W22 (05/31~06/06)' 로 표시. 지난 주차를 다시 볼 때만 드롭다운에서 WW(예 27W21)를 고르고, 다 보면 다시 비움."));
c.push(img("03_dashboard.png")); c.push(cap("[그림 5] Dashboard : 보고 주차 지정 칸 · 카드 · step 표 · 8주 heat map"));
c.push(H2("Step 3. (월 오후) 무엇이 올랐는지 확인 : Dashboard / WoW_분석"));
c.push(P("step 별 금주 vs 전주 Δ, 판정(▲상승/▼하락), UCL 초과, 연속 상승 주수, 가장 크게 움직인 '주요 기여 defect' 와 기여율이 자동 계산됨. '자동 요약 문구' 열은 보고서에 그대로 쓸 수 있는 한 줄 문장."));
c.push(img("04_wow.png")); c.push(cap("[그림 6] WoW_분석 ① step DR 요약 (W17~W20 열은 캡처 위해 숨김)"));
c.push(ex("MI06 SAT DR 1.33% (전주 0.91%, +0.43%p, 상승) : nonwet +0.38%p 기여 · UCL 초과 · ISS-2027-06"));
c.push(H2("Step 4. (월 오후) issue 가 필요한지 판단 · 담당 배정 : Issue_후보"));
c.push(P("세부 defect 가 ▲상승 / UCL 초과 / 3주 연속 상승인데 열린 issue 가 없으면 이 시트에 자동으로 뜸. 제안 Issue ID 도 같이 표시."));
c.push(img("05_cand.png", 560)); c.push(cap("[그림 7] Issue_후보 : 27W22 에는 MI03 chipping 이 4주 연속 상승으로 후보에 뜬 상태"));
c.push(N("계측 이상 여부 먼저 확인 : recipe 변경, 계측 장비 PM, review 결과 real defect 비율, 재검"));
c.push(N("real defect → Issue_Log 에 등록 (Step 5) · 계측 기인이어도 등록 (원인 구분 = 계측 기인, 원복 후 close)"));
c.push(N("일시적 변동이면 등록하지 않고 Weekly_Comment 에 사유만 한 줄 기록"));
c.push(N("등록하면 후보 목록에서 자동으로 사라짐 (같은 Step · Defect 의 open issue 와 연결)"));
c.push(H2("Step 5. (월~화) 분석 · issue 기록 갱신 : Issue_Log"));
c.push(P("Issue_Log 는 1행 = issue 1건인 등록 양식. 처음엔 ① 등록 칸만 채우고, 분석이 진행되면 ② RCA 요약, 매주 ③ 대책·상태·차주 계획을 갱신. rate 와 Close 판단은 자동."));
c.push(img("06_issuelog.png")); c.push(cap("[그림 8] Issue_Log ① 등록 · ② 원인분석 요약 (오른쪽 위 '다음 Issue ID' 사용)"));
c.push(img("07_issuelog2.png")); c.push(cap("[그림 9] Issue_Log ③ 대책 · F/U (상태, Close 판단 자동, RCA Word 파일명 → '열기' 링크)"));
c.push(H2("Step 6. (수 오전) 업무보고 : PPT_보고자료 → PPT / Word"));
c.push(P("PPT_보고자료 시트는 장표 번호(①~⑧)별로 제목(노란 칸)과 표가 PPT 와 같은 행·열·순서로 만들어져 있음. 각 블록 머리에 복사 범위가 적혀 있음 (6장 참조)."));
c.push(img("08_ppt3.png")); c.push(cap("[그림 10] PPT_보고자료 ③ 블록 : step DR 총괄표 (헤더 포함 복사)"));
c.push(img("12_slide3.png", 560)); c.push(cap("[그림 11] 붙여넣은 결과 = PPT 3번 장표 (행·열·순서 동일)"));

c.push(new Paragraph({ children: [new PageBreak()] }));
c.push(H1("4. Issue 등록 양식 : 칸별 작성법"));
c.push(table(["칸", "작성 내용", "W22 예시 (ISS-2027-06)"], [
  ["Issue ID", "Issue_Log 오른쪽 위 '다음 Issue ID' 또는 Issue_후보 '제안 ID'", "ISS-2027-06"],
  ["등록 주차 · Step · Defect", "발생 주차 WW (드롭다운) / step code / defect 이름 (step 전체 이슈면 Defect 칸 = DR)", "27W22 / MI06 / nonwet"],
  ["현상 요약", "무엇이 얼마나 변했나 (숫자 포함 한 줄)", "SAT nonwet 0.33 → 0.71% 급증 (W22)"],
  ["(자동) rate · Target", "등록 시 / 현재 rate, 변화, Target 은 Weekly_DR 에서 자동", "0.71 / 0.71 / 0.25"],
  ["② 계측 확인 결과", "real 인지 계측 기인인지 + 근거", "real (review 94% · 재검 96%)"],
  ["② 집중 인자", "RCA_계산기 결론 한 줄 (설비·층·lot·shift)", "TCB #3 1.42% (타 0.3%) · 상위 5~8단"],
  ["② 4M 변경점", "Machine / Material / Method / Man / Measurement / Env 중 바뀐 것", "#3 W21 stage heater 교체 PM"],
  ["② 원인 구분 · Root cause · 원인 공정", "계측 / 공정 / 설비 / 자재 / 미확인 + 원인 (추정이면 '추정')", "설비 기인 / TCB #3 offset -4℃ 추정 / TCB"],
  ["③ 담당 정 · 부", "정 = 분석·대책 실행 / 부 = 부재 시 대체", "조OO / 윤OO"],
  ["③ 단기 · 장기 대책 · 차주 계획", "즉시 조치 / 재발 방지 / 다음 주 할 일", "offset 보정·lot 재검 / PM 후 검증 SOP / 보정 효과 확인"],
  ["③ 상태", "Open → 분석중 → 대책중 → 모니터링 → Close", "분석중"],
  ["③ Close 판단 (자동)", "최근 3주 연속 target 이하이면 'Close 가능' 표시 → 확인 후 상태 Close", "-"],
  ["③ Action Item 연계", "4주 이상 지속 · 공정 개선 필요 시 Action Item 과제 번호", "-"],
  ["③ RCA 보고서 파일명", "Word 파일명 입력 → '열기' 링크 자동 (04_RCA_원인분석 폴더 기준)", "ISS-2027-06_RCA_SAT_nonwet_v1.docx"]], [2.4, 4.0, 3.2], { firstBold: true }));

c.push(H1("5. RCA (원인분석) 하는 법"));
c.push(P("RCA = DR 이 오른 진짜 원인을 찾는 과정. 순서는 항상 같음 : 계측 이상인지 → 어디에 몰렸는지 → 무엇이 바뀌었는지 → 원인 확정 → 대책 · 효과 확인."));
c.push(table(["단계", "하는 일", "기록 위치"], [
  ["1. 계측 이상 여부", "recipe 변경 · 계측 장비 PM · review real 비율 · 재검 재현율", "Issue_Log ② 계측 확인 결과"],
  ["2. 집중 인자", "RCA_계산기에 설비·층·shift 별 투입/불량 입력 → 전체 대비 1.5배 이상 = 빨강", "Issue_Log ② 집중 인자 · Word 4장"],
  ["3. 4M 변경점", "PM·부품 교체, 자재 lot, recipe, 작업자, 계측, 환경 변경 이력", "Issue_Log ② 4M · Word 3장"],
  ["4. 가설 검증 → 원인", "가설별 검증 방법·결과 → 채택된 가설 = root cause", "Issue_Log ② Root cause · Word 5~6장"],
  ["5. 대책 · 효과 확인", "단기 · 장기 · 수평전개 → 3주 연속 target 이하 → close", "Issue_Log ③ · Word 7~8장"]], [2.0, 4.8, 2.8], { firstBold: true }));
c.push(gap(80));
c.push(img("10_rca.png")); c.push(cap("[그림 12] RCA_계산기 : issue 마다 덮어쓰기로 재사용 (예 : TCB #3 2.4배, 7~8단 1.8~2.1배)"));
c.push(tip("왜 시트 복사 안 하나", "issue 마다 시트를 복사하면 그림 때문에 Excel 이 금방 무거워짐. Excel 에는 계산기 1장 + Issue_Log 요약만 두고, 그림·상세는 issue 별 Word 파일(원인분석보고서 양식)로 04_RCA_원인분석 폴더에 저장. 파일명은 'ISS-2027-06_RCA_SAT_nonwet_v1.docx' 처럼 Issue ID 로 시작."));

c.push(new Paragraph({ children: [new PageBreak()] }));
c.push(H1("6. PPT · Word 보고서 만들기 : 붙여넣기 대응표"));
c.push(P("범위는 예시 파일(9 step) 기준. * 표시는 step 수에 따라 행·열이 늘어나는 범위로, Excel 각 블록 아래 빨간 '실제 복사 범위' 줄에 현재 범위가 자동 표시됨."));
const m = (k) => {
  const v = R[k] || "-";
  const mm = v.match(/^([A-Z]+)(\d+):([A-Z]+)(\d+)$/);
  if (!mm) return v;
  const r0 = Number(mm[2]);
  if (k === "s3") return `B${r0}:M${r0 + 10}*`;
  if (k === "s5") return `B${r0}:N${r0 + 9}*`;
  if (k === "c4") return `B${r0}:K${r0 + 26}*`;
  return v;
};
c.push(table(["PPT 장표", "Excel 블록 (PPT_보고자료)", "복사 범위", "붙여넣는 곳"], [
  ["1 표지", "① 표지 주차", m("t1"), "부제 (주차 · 날짜)"],
  ["2 요약", "② 제목 / 카드표 / 주요 변동표 / issue·차주 계획표", `${m("t2")} / ${m("cards")} / ${m("moves")} / ${m("issues2")}`, "제목 / 상단 카드표 / 좌측 표 / 우측 표"],
  ["3 step DR 총괄", "③ 제목 / 총괄표", `${m("t3")} / ${m("s3")}`, "제목 / 표"],
  ["4 총 DR 추이", "④ 제목 / 차트 데이터", `${m("t4")} / ${m("c4")}`, "제목 / 차트 → 데이터 편집 A1"],
  ["5 heat map", "⑤ 제목 / heat map 표", `${m("t5")} / ${m("s5")}`, "제목 / 표"],
  ["6 Top 5", "⑥ 제목 / 상승표 / 하락표 / 차트 데이터 2개", `${m("t6")} / ${m("s6u")} / ${m("s6d")} / ${m("c6u")} / ${m("c6d")}`, "제목 / 좌·우 표 / 좌·우 막대차트"],
  ["7 issue deep-dive", "⑦ Issue 선택 → 제목 2줄 / 세부 defect 표 / 차트 데이터 / RCA 요약표", `${m("t7a")}·${m("t7b")} / ${m("s7")} / ${m("c7")} / ${m("r7")}`, "제목 / 좌상 표 / 좌하 차트 / 우측 표"],
  ["8 issue 현황", "⑧ 제목 / issue 표", `${m("t8")} / ${m("s8")}`, "제목 / 표"],
  ["9 Appendix", "Step_Trend 시트 그래프 9개", "Ctrl+클릭으로 9개 선택", "장표에 붙여넣기 (기존 그래프 삭제)"],
  ["10 운영 rule", "- (고정)", "-", "수정 없음"]], [1.4, 3.4, 2.6, 2.2], { firstBold: true }));
c.push(H2("붙여넣기 요령"));
c.push(B([run("표 : ", { bold: true }), run("Excel 범위(헤더 포함) 복사 → PPT 표 안의 모든 셀을 드래그로 선택 → Ctrl+V. 표 테두리만 클릭하고 붙여넣으면 새 표가 생기므로 셀을 선택할 것.")]));
c.push(B([run("색 : ", { bold: true }), run("판정·UCL 초과 색까지 Excel 과 똑같이 하려면 붙여넣기 옵션에서 '원본 서식 유지' 선택. PPT 표 서식을 유지하려면 '대상 스타일 사용'.")]));
c.push(B([run("제목 : ", { bold: true }), run("노란 칸 복사 → PPT 제목 상자 클릭 → Ctrl+Shift+V (텍스트만 붙여넣기) → 글꼴이 장표 서식 그대로 유지.")]));
c.push(B([run("차트 : ", { bold: true }), run("PPT 차트 우클릭 → 데이터 편집 → 열린 시트의 A1 클릭 → Ctrl+V → 닫기.")]));
c.push(B([run("Word 주간보고서 : ", { bold: true }), run("같은 블록을 같은 방식으로 붙여넣기 (1장 = ②, 2장 = ③, 3장 = ⑥, 4장 = ⑦, 5장 = ⑧).")]));
c.push(B([run("직접 쓰는 칸 : ", { bold: true }), run("② 블록 '차주 계획' 노란 칸 하나뿐. ⑦ 은 노란 칸에서 보고할 Issue 를 드롭다운으로 선택 (비우면 금주 신규 issue 자동).")]));
c.push(img("09_ppt2.png", 470)); c.push(cap("[그림 13] PPT_보고자료 ② 블록 : 제목 · 카드표 · 주요 변동표 · issue/차주 계획표"));
c.push(img("13_slide2.png", 560)); c.push(cap("[그림 14] 붙여넣은 결과 = PPT 2번 요약 장표"));

c.push(H1("7. 자주 묻는 것"));
c.push(table(["질문", "답"], [
  ["defect 가 많은 step 은? 셀 삽입해도 되나?", "됩니다. Weekly_DR 은 행 삽입·삭제·정렬 자유, step 당 defect 개수 제한 없음 (전체 400행까지 분석). 그래프는 보고 주차 상위 5개 + 기타로 자동 정리."],
  ["'설정 기준 주차 변경' 은 어디서?", "따로 바꿀 필요 없음. 데이터가 들어간 마지막 주차가 자동 적용. 지난 주차를 다시 보려면 Dashboard 맨 위 노란 칸에서 WW 선택."],
  ["계측 step 이 늘어나면?", "Step_Master 빈 행에 새 step 정보 입력 (최대 25개 · 접힌 행은 왼쪽 + 버튼으로 펼침) → Weekly_DR 에 그 code 로 defect 행 추가. 엑셀은 전부 자동. PPT 는 PPT_보고자료 ③⑤ 블록 아래 빨간 '실제 복사 범위' 대로 복사하고, 장표 표에 행 1개 · ④ 차트 데이터에 열 1개를 추가해서 붙여넣기."],
  ["언제부터 쓸 수 있나?", "빈 템플릿 첫 열 = 2026-11-16 (26W47). WW47 · WW48 data 부터 바로 입력 가능. 더 이전 주부터 넣고 싶으면 설정 B6 을 앞당김 (예 2026-11-09 = 26W46). 60주 연속 (26W47 ~ 28W01)."],
  ["회사 WW 가 ISO 와 다르면?", "설정 B16 에서 WW 규칙 선택 + B6 을 같은 요일로 맞춤 (1월1일주(일) 이면 일요일). 머리글 · 보고 주차 표기가 모두 바뀜."],
  ["issue 는 어디서 생성되나?", "Issue_후보 시트가 '확인이 필요한 항목' 을 자동으로 보여주고, 사람이 판단해서 Issue_Log 맨 아래 빈 행에 등록. Issue_Log 1행이 곧 등록 양식."],
  ["RCA 는 계속 시트를 늘리나?", "아니요. Excel 은 RCA_계산기 1장 재사용 + Issue_Log 요약. 그림이 들어가는 상세는 issue 별 Word 파일로 폴더에 저장."],
  ["PPT 숫자 / 문장을 고쳐야 하나?", "아니요. 제목 문장 · 표 · 차트 데이터 모두 Excel 이 만들어줌. 문장을 바꾸고 싶으면 Issue_Log 의 원인 · 대책 칸을 고치면 자동 반영."],
  ["Action Item 과의 관계?", "DR tracker = 매주 상시 감시 · issue 발견. 4주 이상 지속되거나 공정 개선이 필요한 issue 는 Action Item tracker 에 과제로 올리고 Issue_Log 'Action Item 연계' 칸에 AI 번호 기입."]], [2.6, 7.0], { firstBold: true }));

const doc = new Document({ creator: "Stack Layer 모듈", title: "DR Tracker 사용설명서",
  styles: { default: { document: { run: { font: FONT, size: 20 } } }, paragraphStyles: [
    { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 28, bold: true, color: NAVY }, paragraph: { spacing: { before: 300, after: 140 }, keepNext: true, outlineLevel: 0 } },
    { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: FONT, size: 22, bold: true, color: BLUE }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 1 } }] },
  numbering: { config: [
    { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 260 } } } }, { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 800, hanging: 260 } } } }] },
    { reference: "num", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1)", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 420, hanging: 300 } } } }] }] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [run("HBM4 8Hi 이천 Stack Layer · DR Tracker 사용설명서", { size: 16, color: GRAY })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16, color: GRAY })] })] }) },
    children: c }] });
Packer.toBuffer(doc).then(b => { fs.writeFileSync(OUT, b); console.log("saved", OUT); });
