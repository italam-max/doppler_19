import io, csv, os, time
from PIL import Image, ImageOps
base = os.path.expanduser('~/data/compresion_masiva')
fs = env['ir.attachment']._filestore()
env.cr.execute("""SELECT id, store_fname FROM ir_attachment WHERE res_model='stock.picking' AND mimetype='image/jpeg' AND type='binary' AND store_fname IS NOT NULL AND file_size > 300000 ORDER BY id""")
pend = [(i, f) for i, f in env.cr.fetchall() if os.path.isfile(os.path.join(fs, f))]
print('INICIO', time.strftime('%H:%M:%S'), 'a procesar:', len(pend), flush=True)
ok = sg = err = 0; antes = desp = 0
with open(os.path.join(base, 'resultado.csv'), 'a', newline='') as fcsv:
    w = csv.writer(fcsv)
    for n, (aid, fname) in enumerate(pend, 1):
        try:
            att = env['ir.attachment'].browse(aid)
            src = os.path.join(fs, fname)
            img = ImageOps.exif_transpose(Image.open(src)); w0, h0 = img.size
            if img.mode != 'RGB':
                img = img.convert('RGB')
            img.thumbnail((1600, 1600))
            out = io.BytesIO(); img.save(out, 'JPEG', quality=75, optimize=True, progressive=True)
            new = out.getvalue(); old = att.file_size
            if len(new) < old * 0.7:
                att.write({'raw': new}); env.cr.commit()
                ok += 1; antes += old; desp += len(new)
                w.writerow([aid, att.res_id, old, len(new), '%sx%s' % (w0, h0), 'OK', fname])
            else:
                sg += 1; w.writerow([aid, att.res_id, old, len(new), '%sx%s' % (w0, h0), 'SIN_GANANCIA', fname])
        except Exception as e:
            env.cr.rollback(); err += 1; w.writerow([aid, '', '', '', '', 'ERROR %s' % e, fname])
        if n % 200 == 0:
            fcsv.flush(); print(time.strftime('%H:%M:%S'), n, '/', len(pend), 'ok', ok, 'sin_ganancia', sg, 'err', err, 'ahorro %.2f GB' % ((antes - desp) / 1073741824), flush=True)
        time.sleep(0.05)
print('FIN', time.strftime('%H:%M:%S'), 'ok', ok, 'sin_ganancia', sg, 'err', err, 'antes %.2f GB despues %.2f GB' % (antes / 1073741824, desp / 1073741824), flush=True)
