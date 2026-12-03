# Depuracion Odoo 19 - 08: extrae imagenes base64 incrustadas en campos HTML a adjuntos comprimidos (una sola vez por
# contenido) y cambia el src por /web/image/<id>?access_token=... Se ve igual en pantalla y la BD deja de cargar la imagen.
# Campos: quality.point.failure_message, quality.check.note, approval.request.reason. Ademas borra mail.mail ya enviados.
# Uso: DRY=1 odoo-bin shell --no-http < 08_extraer_imagenes_html.py   (DRY=0 aplica; registro en 08_log.csv)
import base64, csv, hashlib, io, os, re
from PIL import Image, ImageOps
DRY = os.environ.get('DRY', '1') == '1'
BASE = os.path.expanduser('~/data/depuracion')
OBJ = [('quality.point', 'quality_point', 'failure_message'), ('quality.check', 'quality_check', 'note'), ('approval.request', 'approval_request', 'reason')]
RX = re.compile(r'data:image/(png|jpe?g|gif|webp);base64,([A-Za-z0-9+/=\s]+)')
Att = env['ir.attachment'].sudo(); cache = {}
def comprimir(raw):
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))); img.thumbnail((1920, 1920))
    alpha = 'A' in img.getbands() or 'transparency' in img.info
    p = io.BytesIO(); img.save(p, 'PNG', optimize=True); png = p.getvalue()
    if alpha:
        return png, 'png'
    j = io.BytesIO(); img.convert('RGB').save(j, 'JPEG', quality=85, optimize=True, progressive=True); jpg = j.getvalue()
    return (jpg, 'jpg') if len(jpg) < len(png) * 0.7 else (png, 'png')
def url_para(raw, model, rid):
    h = hashlib.sha1(raw).hexdigest()
    if h not in cache:
        nuevo, ext = comprimir(raw)
        if DRY:
            cache[h] = ('/web/image/0', len(nuevo))
        else:
            a = Att.create({'name': 'imagen_%s.%s' % (h[:10], ext), 'raw': nuevo, 'res_model': model, 'res_id': rid, 'mimetype': 'image/jpeg' if ext == 'jpg' else 'image/png'})
            a.generate_access_token()
            cache[h] = ('/web/image/%s?access_token=%s' % (a.id, a.access_token), len(nuevo))
    return cache[h][0]
with open(os.path.join(BASE, '08_log.csv'), 'a', newline='') as f:
    w = csv.writer(f)
    for model, tabla, campo in OBJ:
        env.cr.execute('SELECT id FROM %s WHERE %s LIKE %%s ORDER BY id' % (tabla, campo), ('%data:image%',))
        ids = [r[0] for r in env.cr.fetchall()]; antes = despues = imgs = err = 0
        for i, rid in enumerate(ids, 1):
            env.cr.execute('SELECT %s FROM %s WHERE id = %%s' % (campo, tabla), (rid,)); html = env.cr.fetchone()[0]
            partes, pos, n = [], 0, 0
            for m in RX.finditer(html):
                try:
                    url = url_para(base64.b64decode(re.sub(r'\s', '', m.group(2))), model, rid)
                    partes += [html[pos:m.start()], url]; pos = m.end(); n += 1
                except Exception as e:
                    err += 1
            if not n:
                continue
            nuevo = ''.join(partes) + html[pos:]; antes += len(html); despues += len(nuevo); imgs += n
            if not DRY:
                env.cr.execute('UPDATE %s SET %s = %%s WHERE id = %%s' % (tabla, campo), (nuevo, rid))
                w.writerow([model, rid, campo, n, len(html), len(nuevo)])
                if i % 100 == 0:
                    env.cr.commit()
        if not DRY:
            env.cr.commit()
        print('RESULTADO %-17s registros=%s imagenes=%s errores=%s texto_antes=%.1fMB texto_despues=%.2fMB' % (model, len(ids), imgs, err, antes / 1048576, despues / 1048576))
print('IMAGENES unicas=%s peso_en_adjuntos=%.1fMB' % (len(cache), sum(v[1] for v in cache.values()) / 1048576))
Mail = env['mail.mail'].sudo(); enviados = Mail.search([('state', '=', 'sent')]).ids
if not DRY:
    for k in range(0, len(enviados), 2000):
        Mail.browse(enviados[k:k + 2000]).unlink(); env.cr.commit()
print('MAIL_MAIL enviados=%s borrados=%s' % (len(enviados), 0 if DRY else len(enviados)))
