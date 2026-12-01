# Depuracion Odoo 19 - 05: compresion por lotes de PDF y JPEG adjuntos (reanudable). APLICA cambios.
# Candados: excluye tecnicos/fiscales/Sign; salta PDF firmados o cifrados; valida que el resultado abra y tenga
# las mismas paginas; solo reemplaza si ahorra >20%; commit por archivo; registra todo en CSV.
# Uso: LOTE=2000 MAX_MIN=360 GC=1 nice -n 19 odoo-bin shell --no-http < 05_comprimir_lotes.py
import io, os, csv, resource, subprocess, tempfile, time, datetime, collections
from PIL import Image, ImageOps
from odoo.tools.pdf import PdfFileReader
LOTE = int(os.environ.get('LOTE', '2000')); MAX_MIN = int(os.environ.get('MAX_MIN', '360')); GC = os.environ.get('GC', '1') == '1'
MAX_PX, CALIDAD, MIN_AHORRO = 1920, 80, 0.20
BASE = os.path.expanduser('~/data/depuracion'); HECHOS = os.path.join(BASE, 'procesados_05.txt')
import fcntl; LOCK = open(os.path.join(BASE, '05.lock'), 'w'); fcntl.flock(LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)  # una sola corrida a la vez
LOG = os.path.join(BASE, 'log_05_%s.csv' % datetime.datetime.now().strftime('%Y%m%d_%H%M'))
Att = env['ir.attachment']; FS = Att._filestore(); t0 = time.time()
hechos = set(open(HECHOS).read().split()) if os.path.exists(HECHOS) else set()
# Cuarentena: si la corrida anterior murio procesando un archivo, ese archivo no se vuelve a intentar
EN_CURSO = os.path.join(BASE, 'en_curso_05.txt')
previo = open(EN_CURSO).read().strip() if os.path.exists(EN_CURSO) else ''
if previo and previo not in hechos:
    open(HECHOS, 'a').write(previo + '\n'); open(os.path.join(BASE, 'cuarentena_05.txt'), 'a').write(previo + '\n'); hechos.add(previo); print('CUARENTENA', previo)
if GC:
    Att._gc_file_store(); env.cr.commit()
env.cr.execute("""SELECT store_fname, mimetype, array_agg(id), max(file_size) FROM ir_attachment WHERE store_fname IS NOT NULL
 AND mimetype IN ('application/pdf', 'image/jpeg') AND res_model IS NOT NULL
 AND res_model NOT IN ('ir.ui.view','ir.module.module','res.company','website','account.move','account.payment')
 AND res_model NOT LIKE 'sign.%' GROUP BY 1, 2 ORDER BY max(file_size) DESC""")
cola = [g for g in env.cr.fetchall() if g[0] not in hechos and os.path.isfile(os.path.join(FS, g[0]))][:LOTE]
def paginas(b):
    return len(PdfFileReader(io.BytesIO(b), strict=False).pages)
def pdf(raw):
    if b'/ByteRange' in raw or b'/Encrypt' in raw:
        raise ValueError('firmado o cifrado')
    with tempfile.TemporaryDirectory() as d:
        i, o = os.path.join(d, 'i.pdf'), os.path.join(d, 'o.pdf'); open(i, 'wb').write(raw)
        subprocess.run(['gs', '-q', '-dNOPAUSE', '-dBATCH', '-dSAFER', '-sDEVICE=pdfwrite', '-dCompatibilityLevel=1.5', '-dPDFSETTINGS=/ebook', '-sOutputFile=' + o, i], timeout=120, check=True, preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30)))
        nuevo = open(o, 'rb').read()
    if paginas(nuevo) != paginas(raw):
        raise ValueError('paginas no coinciden')
    return nuevo
def jpg(raw):
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))); img.thumbnail((MAX_PX, MAX_PX))
    out = io.BytesIO(); img.convert('RGB').save(out, 'JPEG', quality=CALIDAD, optimize=True, progressive=True)
    nuevo = out.getvalue(); Image.open(io.BytesIO(nuevo)).verify(); return nuevo
tot = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
with open(LOG, 'w', newline='') as f, open(HECHOS, 'a') as h:
    w = csv.writer(f); w.writerow(['adjuntos', 'modelo', 'res_id', 'nombre', 'tipo', 'bytes_antes', 'bytes_despues', 'estado', 'archivo_original', 'archivo_nuevo'])
    for fname, mime, ids, _ in cola:
        if time.time() - t0 > MAX_MIN * 60:
            print('TIEMPO agotado, se reanuda en la siguiente corrida'); break
        atts = Att.browse(ids); raw = open(os.path.join(FS, fname), 'rb').read(); t = tot[mime]; t[0] += 1; t[1] += len(raw)
        open(EN_CURSO, 'w').write(fname); nuevo_fname = fname
        try:
            nuevo = pdf(raw) if mime == 'application/pdf' else jpg(raw)
            if len(nuevo) < len(raw) * (1 - MIN_AHORRO):
                atts.write({'raw': nuevo}); env.cr.commit(); nuevo_fname = atts[0].store_fname
                estado = 'comprimido'; t[2] += 1; t[3] += len(nuevo)
            else:
                estado = 'sin cambio'; nuevo = raw; t[3] += len(raw)
        except Exception as e:
            env.cr.rollback(); estado = 'omitido: %s' % str(e)[:60]; nuevo = raw; t[3] += len(raw); t[4] += 1
        a = atts[0]
        w.writerow([' '.join(map(str, ids)), a.res_model, a.res_id, a.name, mime, len(raw), len(nuevo), estado, fname, nuevo_fname])
        h.write(fname + '\n' + (nuevo_fname + '\n' if nuevo_fname != fname else '')); h.flush(); f.flush()
        open(EN_CURSO, 'w').close()
if GC:
    Att._gc_file_store(); env.cr.commit()
for m, (n, a, c, d, o) in tot.items():
    print('RESULTADO %s archivos=%s comprimidos=%s omitidos=%s antes=%.1fMB despues=%.1fMB ahorro=%.1fMB (%.0f%%)' % (m, n, c, o, a / 1048576, d / 1048576, (a - d) / 1048576, 100.0 * (a - d) / (a or 1)))
print('PENDIENTES aprox=%s minutos=%.1f log=%s' % (len(cola) - sum(v[0] for v in tot.values()), (time.time() - t0) / 60, LOG))
