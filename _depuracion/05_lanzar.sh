#!/bin/bash
# Lanza 05_comprimir_lotes.py desacoplado de la terminal (sobrevive a desconexiones). Salida en salida_05_*.txt
# Uso: LOTE=2000 MAX_MIN=360 bash 05_lanzar.sh
cd ~/data/depuracion
OUT=salida_05_$(date +%Y%m%d_%H%M%S).txt
setsid nohup bash -c "LOTE=${LOTE:-2000} MAX_MIN=${MAX_MIN:-360} GC=${GC:-1} nice -n 19 odoo-bin shell --no-http < 05_comprimir_lotes.py" < /dev/null > $OUT 2>&1 &
echo "lanzado -> $OUT"
