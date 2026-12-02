#!/bin/bash
set -e
cd "$(dirname "$0")"
SK=/root/.claude/skills/synced/5296dd1d-8ee1-4968-870b-206aa46652b6_42df8ede-18d5-4e97-9ed9-3d81346ba374
SC=${SCRATCH:-/tmp/claude-0/-home-user-my-brief/a7e05e14-6de7-5566-8a82-f35982df1d6c/scratchpad}/drbuild
O=../dr_monitoring; P=HBM4_8Hi_StackLayer_DR
mkdir -p $SC $O
python3 dr_export.py $SC/dr.json
for m in example blank; do
  s=$([ $m = example ] && echo 예시 || echo 빈템플릿)
  python3 build_dr_xlsx.py $m $SC/tracker_$m.xlsx
  python3 $SK/xlsx/scripts/recalc.py $SC/tracker_$m.xlsx 240 | tr -d '\n '; echo " $m"
  python3 build_dr_pptx.py $m $SC/tracker_$m.xlsx "$O/${P}_주간보고장표_${s}.pptx"
  python3 dr_xl_export.py $m $SC/tracker_$m.xlsx $SC/xlb_$m.json
  node build_dr_docx.js $SC/dr.json weekly $m "$O/${P}_주간보고서_${s}.docx" $SC/xlb_$m.json
  node build_dr_docx.js $SC/dr.json rca $m "$O/${P}_원인분석보고서_${s}.docx"
  cp $SC/tracker_$m.xlsx "$O/${P}_Tracker_${s}.xlsx"
done
for f in $O/*.docx; do zip -d "$f" '*/' >/dev/null 2>&1 || true; done
for f in $O/*.pptx; do python3 $SK/pptx/scripts/office/validate.py "$f" | tail -1; done
for f in $O/*.docx; do python3 $SK/docx/scripts/office/validate.py "$f" 2>&1 | tail -1; done
