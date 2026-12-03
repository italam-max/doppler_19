#!/bin/bash
# Depuracion Odoo 19 - 09: aplica 08 (imagenes base64 de calidad/aprobaciones a adjuntos y borra mail.mail enviados)
# y compacta cada tabla con VACUUM FULL con candados (lock 5 s, maximo 120 s). Si la tabla no baja a menos de la
# mitad (alguna sesion retenia filas viejas), reintenta cada 10 min hasta 6 veces. Salida en 09_salida.txt
cd ~/data/depuracion
tam() { psql -Atc "SELECT pg_total_relation_size('$1')"; }
{
echo "INICIO $(date -u)"; psql -Atc "SELECT 'BD ANTES', pg_size_pretty(pg_database_size(current_database()))"
DRY=0 odoo-bin shell --no-http < 08_extraer_imagenes_html.py 2>&1 | grep -E 'RESULTADO|IMAGENES|MAIL_MAIL|Error|Traceback'
for t in quality_point quality_check approval_request mail_mail; do
  a=$(tam $t)
  for i in 1 2 3 4 5 6; do
    psql -q -c "SET lock_timeout = '5s'" -c "SET statement_timeout = '120s'" -c "VACUUM (FULL, ANALYZE) $t"; d=$(tam $t)
    echo "$(date -u +%H:%M) $t intento=$i antes=$((a/1048576))MB despues=$((d/1048576))MB"
    [ $((d * 2)) -lt $a ] && break; sleep 600
  done
done
psql -Atc "SELECT 'BD DESPUES', pg_size_pretty(pg_database_size(current_database()))"; echo "FIN $(date -u)"
} > 09_salida.txt 2>&1
