# Depuracion Odoo 19 - 00: inventario del filestore (existe/falta, viejo/reciente, por modelo). Solo lectura.
# Uso: python3 00_inventario_filestore.py > inventario.txt
import os, subprocess, collections
DB = os.environ.get('PGDATABASE') or subprocess.check_output(['psql','-Atc','select current_database()']).decode().strip()
FS = os.path.expanduser('~/data/filestore/' + DB)
CORTE = os.environ.get('CORTE', '2022-12-01')
sql = ("SELECT store_fname, max(file_size), (max(create_date) < '%s')::int, "
       "string_agg(DISTINCT coalesce(res_model,'(tecnico)'), ',') FROM ir_attachment "
       "WHERE store_fname IS NOT NULL GROUP BY 1" % CORTE)
rows = subprocess.check_output(['psql','-At','-F','|','-c',sql]).decode().splitlines()
tot = collections.defaultdict(lambda: [0, 0]); mod = collections.defaultdict(lambda: [0, 0])
for r in rows:
    f, s, v, m = r.split('|', 3); s = int(s or 0)
    e = 'existe' if os.path.isfile(os.path.join(FS, f)) else 'falta'
    k = (e, 'viejo' if v == '1' else 'reciente'); tot[k][0] += 1; tot[k][1] += s
    if e == 'existe' and v == '1':
        mod[m][0] += 1; mod[m][1] += s
g = lambda b: '%.2f GB' % (b / 1073741824)
print('DB', DB, 'corte', CORTE, 'archivos', len(rows))
for k in sorted(tot): print('%-8s %-9s %8d archivos %10s' % (k[0], k[1], tot[k][0], g(tot[k][1])))
print('--- archivos VIEJOS que SI existen, por modelo ---')
for m, (n, s) in sorted(mod.items(), key=lambda x: -x[1][1])[:20]: print('%-45s %7d %10s' % (m[:45], n, g(s)))
