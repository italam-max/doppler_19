#!/bin/bash
# Depuracion Odoo 19 - 03: medir compresion de PDF con Ghostscript (/ebook). SOLO LECTURA: comprime copias en /tmp.
# Uso: MUESTRA=60 bash 03_muestra_pdf.sh
DB=$(psql -Atc 'select current_database()'); FS=~/data/filestore/$DB; N=${MUESTRA:-60}; T=$(mktemp -d)
psql -At -F'|' -c "SELECT store_fname FROM ir_attachment WHERE store_fname IS NOT NULL AND mimetype='application/pdf' AND res_model IS NOT NULL AND res_model NOT LIKE 'sign.%' AND res_model NOT IN ('account.move','account.payment') ORDER BY md5(store_fname) LIMIT $((N*3))" | while read f; do [ -f "$FS/$f" ] && echo "$f"; done | head -n $N > $T/lista
A=0; D=0; OK=0
while read f; do
  s=$(stat -c%s "$FS/$f")
  timeout 60 gs -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=pdfwrite -dCompatibilityLevel=1.5 -dPDFSETTINGS=/ebook -sOutputFile=$T/o.pdf "$FS/$f" 2>/dev/null
  n=$(stat -c%s $T/o.pdf 2>/dev/null || echo $s)
  A=$((A+s)); if [ $n -lt $((s*80/100)) ]; then D=$((D+n)); OK=$((OK+1)); else D=$((D+s)); fi; rm -f $T/o.pdf
done < $T/lista
echo "RESULTADO pdf=$(wc -l < $T/lista) comprimibles=$OK antes=$((A/1048576))MB despues=$((D/1048576))MB ahorro=$(( (A-D)*100/(A+1) ))%"; rm -rf $T
