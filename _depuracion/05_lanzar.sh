#!/bin/bash
# Lanza 05_comprimir_lotes.py desacoplado de la terminal, con vigilante: si el proceso muere, lo reanuda
# (el archivo que lo tumbo queda en cuarentena) hasta agotar la ventana MAX_MIN o 10 reintentos.
# Uso: LOTE=2000 MAX_MIN=360 bash 05_lanzar.sh   -> salida en salida_05_*.txt
cd ~/data/depuracion
FIN=$(( $(date +%s) + ${MAX_MIN:-360} * 60 )); OUT=salida_05_$(date +%Y%m%d_%H%M%S).txt
setsid nohup bash -c "for i in 1 2 3 4 5 6 7 8 9 10; do R=\$(( ($FIN - \$(date +%s)) / 60 )); [ \$R -lt 2 ] && break; LOTE=${LOTE:-2000} MAX_MIN=\$R GC=${GC:-1} nice -n 19 odoo-bin shell --no-http < 05_comprimir_lotes.py && break; echo REINTENTO \$i \$(date -u +%H:%M) codigo=\$?; sleep 20; done" < /dev/null > $OUT 2>&1 &
echo "lanzado -> $OUT"
