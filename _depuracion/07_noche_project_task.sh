#!/bin/bash
# Depuracion Odoo 19 - 07: aplica 06 (plantillas de Studio en project.task) y compacta la tabla con VACUUM FULL
# solo cuando ninguna otra sesion (p. ej. el respaldo diario) retiene versiones viejas de las filas. Espera hasta 90 min.
# Uso: bash 07_noche_project_task.sh   -> salida en 07_salida.txt
cd ~/data/depuracion
{
echo "INICIO $(date -u)"
psql -Atc "SELECT 'ANTES', pg_size_pretty(pg_total_relation_size('project_task')), pg_size_pretty(pg_database_size(current_database()))"
DRY=0 odoo-bin shell --no-http < 06_project_task_plantillas.py 2>&1 | grep -E 'CAMPO|DEFAULTS|Error|Traceback'
X=$(psql -Atc "SELECT txid_current() % 4294967296")
for i in $(seq 1 90); do
  n=$(psql -Atc "SELECT count(*) FROM pg_stat_activity WHERE pid <> pg_backend_pid() AND backend_xmin IS NOT NULL AND backend_xmin::text::bigint < $X")
  [ "$n" = 0 ] && break; echo "$(date -u +%H:%M) esperando a $n sesion(es)"; sleep 60
done
time psql -c 'VACUUM (FULL, ANALYZE) project_task'
psql -Atc "SELECT 'DESPUES', pg_size_pretty(pg_total_relation_size('project_task')), pg_size_pretty(pg_database_size(current_database()))"
echo "FIN $(date -u)"
} > 07_salida.txt 2>&1
