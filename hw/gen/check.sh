#!/bin/sh
# Regenerate boards, panel and JLCPCB files, then summarise ERC/DRC. Usage: sh hw/gen/check.sh
K="/c/Program Files/KiCad/10.0/bin"
cd "$(dirname "$0")" || exit 1
"$K/python.exe" gen_footprints.py >/dev/null && "$K/python.exe" gen_sch.py >/dev/null && "$K/python.exe" gen_pcb.py >/dev/null 2>&1 || exit 1
cd ..
"$K/python.exe" gen/gen_panel.py >/dev/null 2>&1 || exit 1
"$K/python.exe" gen/export_jlc.py 2>/dev/null | head -1
for b in tag base; do
  "$K/kicad-cli.exe" sch erc -o $b/erc.rpt $b/$b.kicad_sch >/dev/null
  "$K/kicad-cli.exe" pcb drc --schematic-parity -o $b/drc.rpt $b/$b.kicad_pcb >/dev/null
  echo "== $b: $(grep -c '^\[' $b/erc.rpt) ERC items"
  grep -E "^\[" $b/drc.rpt | sed 's/\].*/]/' | sort | uniq -c
done
