# Depuracion Odoo 19 - 06: quitar plantillas por defecto de Studio en project.task y vaciar las copias sin editar.
# Respalda los ir.default en 06_respaldo_defaults.json y registra las tareas vaciadas en 06_tareas_vaciadas.csv.
# Las tareas donde el usuario edito el campo NO se tocan. write_date no cambia.
# Uso: DRY=1 odoo-bin shell --no-http < 06_project_task_plantillas.py   (DRY=0 aplica)
import json, os, csv
DRY = os.environ.get('DRY', '1') == '1'
MIN_REP = int(os.environ.get('MIN_REP', '50'))  # contenido identico en >= MIN_REP tareas = plantilla, no captura de usuario
BASE = os.path.expanduser('~/data/depuracion')
CAMPOS = ['x_studio_cubo', 'x_studio_cubo_2', 'x_studio_field_WdWh2', 'x_studio_resguardo_1', 'x_studio_nota_v', 'x_studio_dimensiones', 'x_studio_nota_dimensiones']
defs = env['ir.default'].sudo().search([('field_id.model', '=', 'project.task'), ('field_id.name', 'in', CAMPOS)])
respaldo = [{'campo': d.field_id.name, 'user_id': d.user_id.id, 'company_id': d.company_id.id, 'condition': d.condition, 'json_value': d.json_value} for d in defs]
if not DRY:
    json.dump(respaldo, open(os.path.join(BASE, '06_respaldo_defaults.json'), 'w'), ensure_ascii=False)
filas = []
for r in respaldo:
    c, valor = r['campo'], json.loads(r['json_value'])
    if not valor:
        continue
    env.cr.execute('SELECT md5("%s"), count(*) FROM project_task WHERE "%s" IS NOT NULL GROUP BY 1 HAVING count(*) >= %%s ORDER BY 2 DESC' % (c, c), (MIN_REP,))
    grupos = env.cr.fetchall(); hashes = [g[0] for g in grupos]
    env.cr.execute('SELECT md5(%s)', (valor,)); hashes.append(env.cr.fetchone()[0]); top = (hashes, [g[1] for g in grupos])
    if DRY:
        env.cr.execute('SELECT count(*) FROM project_task WHERE md5("%s") = ANY(%%s)' % c, (hashes,))
        n = env.cr.fetchone()[0]
    else:
        env.cr.execute('UPDATE project_task SET "%s" = NULL WHERE md5("%s") = ANY(%%s) RETURNING id' % (c, c), (hashes,))
        ids = [x[0] for x in env.cr.fetchall()]; n = len(ids); filas += [[c, i] for i in ids]
    env.cr.execute('SELECT count(*) FROM project_task WHERE "%s" IS NOT NULL' % c)
    print('CAMPO %-28s plantilla=%5s  grupos_repetidos=%s  con_dato=%s' % (c, n, top[1], env.cr.fetchone()[0]))
if not DRY:
    with open(os.path.join(BASE, '06_tareas_vaciadas.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['campo', 'task_id']); w.writerows(filas)
    defs.unlink(); env.cr.commit()
print('DEFAULTS encontrados=%s dry=%s' % (len(respaldo), DRY))
