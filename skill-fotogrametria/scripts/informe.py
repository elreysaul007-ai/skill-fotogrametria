# -*- coding: utf-8 -*-
"""7_Informe: rellena assets/plantilla_informe.docx. Lo llama entrega.py."""
import copy, glob, json, os, re, warnings
import numpy as np
from PIL import Image, ImageOps
import docx
from docx.shared import Cm, RGBColor
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
warnings.filterwarnings('ignore'); Image.MAX_IMAGE_PIXELS = None
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets')
DRONES = {'FC6310': 'PHANTOM 4 PRO', 'FC6310S': 'PHANTOM 4 PRO V2.0', 'FC6310R': 'PHANTOM 4 RTK', 'L1D-20c': 'MAVIC 2 PRO', 'M3E': 'MAVIC 3 ENTERPRISE', 'FC330': 'PHANTOM 4', 'FC3411': 'AIR 2S'}
MES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()
W = lambda t: qn('w:' + t)
AV = []
def pend(que):
    AV.append('Informe: falta ' + que); return '[COMPLETAR: %s]' % que

# ---------- datos de las fotos ----------
def leer_fotos(carp):
    import datetime as dt
    r = {'n': 0, 'modelo': None, 't': [], 'xy': []}
    if not carp: return r
    fs = sorted({os.path.normcase(f): f for e in ('jpg', 'jpeg') for f in glob.glob(os.path.join(glob.escape(carp), '**', '*.' + e), recursive=True)}.values())
    r['n'] = len(fs)
    for f in fs:
        try:
            x = Image.open(f).getexif(); s = x.get_ifd(0x8769); g = x.get_ifd(0x8825); r['modelo'] = r['modelo'] or str(x.get(272, '')).strip('\0 ')
            t = s.get(0x9003)
            if t: r['t'].append(dt.datetime.strptime(str(t).strip('\0 '), '%Y:%m:%d %H:%M:%S'))
            if g.get(2) and g.get(4):
                h = lambda v, q: float(v[0] + v[1] / 60 + v[2] / 3600) * (-1 if q in ('S', 'W') else 1)
                r['xy'].append((h(g[4], g[3]), h(g[2], g[1])))
        except Exception: pass
    r['t'].sort(); return r

# ---------- figuras desde los productos ya entregados ----------
class Figuras:
    def __init__(s, c, tr):
        import rasterio; s.rio = rasterio; S = c['salida']; s.tr = tr
        u = lambda *p: (glob.glob(os.path.join(glob.escape(S), *p)) or [None])[0]
        s.orto, s.dsm = u('1_Ortomosaico', '*.tif'), u('3_DSM', '*.tif')
        s.dtm = next((os.path.dirname(h) for h in glob.glob(os.path.join(glob.escape(S), '2_DTM', '*', 'hdr.adf'))), None)
        s.curvas = sorted(glob.glob(os.path.join(glob.escape(S), '5_Curvas_de_nivel', 'GIS', '*.shp')), key=os.path.getsize)
    def leer(s, f, ext=None, lado=1800):
        """arreglo reducido + extension real (xmin, ymin, xmax, ymax)"""
        with s.rio.open(f) as r:
            w = r.window(*ext).round_offsets().round_lengths() if ext else s.rio.windows.Window(0, 0, r.width, r.height)
            k = max(w.width, w.height, lado) / lado; sh = (r.count, max(1, int(w.height / k)), max(1, int(w.width / k)))
            a = r.read(window=w, out_shape=sh, masked=True, boundless=bool(ext), resampling=s.rio.enums.Resampling.average)
            return a, r.window_bounds(w)
    def img_orto(s, ext=None):
        a, b = s.leer(s.orto, ext); x = np.moveaxis(np.asarray(a.data[:3]), 0, -1).astype('u1')
        ok = np.asarray(a.data[3]) > 127 if a.shape[0] > 3 else ~np.ma.getmaskarray(a)[0]
        if a.shape[0] < 4: ok &= x.sum(-1) > 0
        x = x.copy(); x[~ok] = 255; return Image.fromarray(x), b
    def img_sombra(s, f, ext=None):
        a, b = s.leer(f, ext); z = np.ma.filled(a[0].astype('f8'), np.nan); z[z < -1000] = np.nan
        k = (b[2] - b[0]) / z.shape[1]; dy, dx = np.gradient(z, k)
        p = np.arctan(np.hypot(dx, dy)); asp = np.arctan2(dy, -dx); az, al = np.radians(135), np.radians(45)
        h = np.sin(al) * np.cos(p) + np.cos(al) * np.sin(p) * np.cos(az - asp)
        g = np.where(np.isnan(h), 255, 255 * h.clip(0, 1)).astype('u1'); return Image.fromarray(g).convert('RGB'), b
    def lineas(s, im, b, color, w):
        import shapefile; from PIL import ImageDraw
        D = ImageDraw.Draw(im); kx, ky = im.width / (b[2] - b[0]), im.height / (b[3] - b[1])
        for q in shapefile.Reader(s.curvas[0]).iterShapes():
            if q.bbox[0] > b[2] or q.bbox[2] < b[0] or q.bbox[1] > b[3] or q.bbox[3] < b[1]: continue
            for i, j in zip(q.parts, list(q.parts[1:]) + [len(q.points)]):
                D.line([((x - b[0]) * kx, (b[3] - y) * ky) for x, y in q.points[i:j]], fill=color, width=w)
        return im
    def recorte(s, im, extra=20):
        bb = ImageOps.invert(im.convert('L')).getbbox()
        return im.crop((max(0, bb[0] - extra), max(0, bb[1] - extra), min(im.width, bb[2] + extra), min(im.height, bb[3] + extra))) if bb else im
    def guardar(s, im, n, rec=True):
        f = os.path.join(s.tr, n + '.jpg'); (s.recorte(im) if rec else im).save(f, quality=90); return f
    def detalle(s):
        "ventana 3:2 en la zona con datos mas completos"
        a, b = s.leer(s.dtm, lado=300); from scipy import ndimage as nd
        ok = (~np.ma.getmaskarray(a)[0]) & (np.ma.filled(a[0], -1e9) > -1000); k = (b[2] - b[0]) / ok.shape[1]
        lado = min(b[2] - b[0], b[3] - b[1]) * .45; n = max(3, int(lado / k))
        m = nd.uniform_filter(ok.astype(float), (max(2, int(n / 1.5)), n), mode='constant'); d = nd.distance_transform_edt(ok)
        i, j = np.unravel_index(np.argmax(m + 1e-3 * d / (d.max() or 1)), m.shape); x, y = b[0] + (j + .5) * k, b[3] - (i + .5) * k
        return (x - lado / 2, y - lado / 3, x + lado / 2, y + lado / 3)
    def area_ha(s):
        with s.rio.open(s.orto) as r: px = abs(r.res[0] * r.res[1]) * r.width * r.height
        im, _ = s.img_orto(); return px * (np.asarray(im).min(-1) < 255).mean() / 1e4
    def centro_punto(s, x, y, n, m=30):
        from PIL import ImageDraw
        with s.rio.open(s.orto) as r: b = r.bounds
        if not (b.left < x < b.right and b.bottom < y < b.top): return None
        im, w = s.img_orto((x - m * 1.33, y - m, x + m * 1.33, y + m))
        if (np.asarray(im).min(-1) == 255).mean() > .5: return None
        q = im.width / (w[2] - w[0]); cx, cy = (x - w[0]) * q, (w[3] - y) * q; R = max(4, im.width // 60)
        ImageDraw.Draw(im).ellipse([cx - R, cy - R, cx + R, cy + R], fill=(0, 220, 0), outline=(0, 90, 0), width=2)
        return s.guardar(im, 'bm_' + re.sub(r'\W', '_', n), False)
    def mision(s, xy, epsg):
        from pyproj import Transformer; from PIL import ImageDraw
        P = np.array(Transformer.from_crs(4326, epsg, always_xy=True).transform(*np.array(xy).T)).T
        im, b = s.img_orto(); m = 25
        e = (min(b[0], P[:, 0].min()) - m, min(b[1], P[:, 1].min()) - m, max(b[2], P[:, 0].max()) + m, max(b[3], P[:, 1].max()) + m)
        if max(e[2] - e[0], e[3] - e[1]) > 5 * max(b[2] - b[0], b[3] - b[1]): return None
        k = 1600 / max(e[2] - e[0], e[3] - e[1]); T = Image.new('RGB', (int((e[2] - e[0]) * k), int((e[3] - e[1]) * k)), 'white')
        T.paste(im.resize((int((b[2] - b[0]) * k), int((b[3] - b[1]) * k))), (int((b[0] - e[0]) * k), int((e[3] - b[3]) * k)))
        D = ImageDraw.Draw(T); q = [((x - e[0]) * k, (e[3] - y) * k) for x, y in P]; D.line(q, fill=(0, 200, 160), width=2)
        for x, y in q: D.ellipse([x - 6, y - 6, x + 6, y + 6], fill='white', outline=(0, 90, 80), width=2)
        return s.guardar(T, 'mision', False)

# ---------- utilidades de Word ----------
def poner(run, f, an, al):
    im = ImageOps.exif_transpose(Image.open(f)); w, h = im.size; k = min(an / w, al / h)
    if max(w, h) > 1800 or im.getexif().get(274, 1) != 1 or im.format not in ('JPEG', 'PNG', None):
        import io
        im = im.convert('RGB'); im.thumbnail((1800, 1800)); b = io.BytesIO(); im.save(b, 'JPEG', quality=88); b.seek(0); f = b
    run.add_picture(f, Cm(w * k), Cm(h * k))
def sust(p, d):
    "reemplaza marcas {{X}} dentro de los runs de un parrafo"
    for t in p.iter(W('t')):
        if '{{' in (t.text or ''): t.text = re.sub(r'\{\{(\w+)\}\}', lambda m: str(d.get(m[1], m[0])), t.text)
def logo_png(f):
    "encaja el logo, sin deformarlo, en el espacio de la plantilla"
    import io
    q = Image.open(f).convert('RGBA'); L = Image.new('RGBA', (1184, 374), (255, 255, 255, 0)); q = ImageOps.contain(q, L.size)
    L.paste(q, ((L.width - q.width) // 2, (L.height - q.height) // 2)); b = io.BytesIO(); L.save(b, 'PNG'); return b.getvalue()
def quitar(*ps):
    for p in ps:
        if p is not None and p.getparent() is not None: p.getparent().remove(p)

def generar(c, tr):
    AV.clear(); I = c.get('informe') or {}; F = Figuras(c, tr); ft = leer_fotos(c.get('fotos'))
    D = docx.Document(os.path.join(ASSETS, 'plantilla_informe.docx')); body = D.element.body
    ab = lambda p: p if os.path.isabs(p) else os.path.join(os.path.dirname(c['salida']), p)
    def hallar(t):
        for p in body.iter(W('p')):
            e = p.find(W('pPr') + '/' + W('pStyle'))
            if e is not None and re.match(r'(TOC|TDC)\d', e.get(W('val'))): continue      # no tocar los indices
            if t in ''.join(x.text or '' for x in p.iter(W('t'))): return p
    def lista(marca, items):
        p = hallar('{{%s}}' % marca)
        for it in items:
            q = copy.deepcopy(p); p.addprevious(q); ts = list(q.iter(W('t'))); ts[0].text = ''
            r = ts[0].getparent()
            for k, s in enumerate(str(it).split('\t')):
                if k: r.append(docx.oxml.OxmlElement('w:tab'))
                e = docx.oxml.OxmlElement('w:t'); e.text = s; e.set(qn('xml:space'), 'preserve'); r.append(e)
        quitar(p)
    def imagen(marca, fs, an=15.5, al=17.5, cap=None):
        """pone una o varias imagenes; si no hay, quita tambien el pie de figura"""
        p = hallar('{{%s}}' % marca); fs = [f for f in fs if f]
        if not fs:
            quitar(p, hallar(cap) if cap else None); return False
        P = Paragraph(p, D); P.runs[0].text = ''
        for i, f in enumerate(fs):
            if i: P.add_run('  ')
            poner(P.add_run(), f, an, al)
        return True
    dias = sorted({t.date() for t in ft['t']}); fecha = lambda x: '%d de %s de %d' % (x.day, MES[x.month - 1], x.year)
    dron = I.get('dron') or DRONES.get(ft['modelo'] or '') or pend('modelo de dron'); app = I.get('app_vuelo') or pend('aplicación de vuelo')
    iv = c['intervalos']; ti = lambda v: ('%g metro%s' % (v, '' if v == 1 else 's')) if v >= 1 else '%g cm' % (v * 100)
    with F.rio.open(F.orto) as r: gsd = r.res[0] * 100
    ha = I.get('area_ha') or round(F.area_ha(), 1)
    n = I.get('n_imagenes') or ft['n'] or pend('número de imágenes')
    trasl = lambda k: ('%g%%' % I[k]) if I.get(k) else pend(k.replace('_', ' '))
    # puntos de control
    pts = []
    if c.get('puntos_control'):
        for l in open(c['puntos_control'], encoding='utf-8-sig'):
            q = [x for x in re.split(r'[\s,;]+', l.strip()) if x]
            try: v = [float(x) for x in q[1:4]]
            except ValueError: continue
            if len(v) < 3: continue
            if (v[0] > v[1]) and v[0] > 1e6: v[0], v[1] = v[1], v[0]   # venia N, E
            pts.append((q[0], *v))
    bms = [x if isinstance(x, dict) else {'nombre': x} for x in I.get('bms', [])]; idx = {p[0]: p for p in pts}; nb = {b['nombre'] for b in bms}
    for b in bms:
        if 'e' not in b and b['nombre'] in idx: _, b['e'], b['n'], b['h'] = idx[b['nombre']]
    aux = [p for p in pts if p[0] not in nb]
    zona = '%d %s' % (c['epsg'] % 100, 'SUR' if c['epsg'] // 100 == 327 else 'NORTE') if c['epsg'] // 100 in (326, 327) else 'EPSG %d' % c['epsg']
    alt = I.get('tipo_altura') or (pend('tipo de altura de los puntos (elipsoidal u ortométrica)') if pts else '')
    E = I.get('empresa') or {}
    if E.get('logo'):
        for r in D.part.rels.values():
            if r.reltype.endswith('/image') and '/logo' in str(r.target_part.partname): r.target_part._blob = logo_png(ab(E['logo']))
    dic = {'EMPRESA': E.get('nombre') or pend('nombre de la empresa'), 'EMPRESA_CONTACTO': E.get('contacto') or '', 'FECHA': I.get('fecha_informe') or __import__('datetime').date.today().strftime('%d-%m-%Y'),
        'SUBTITULO': I.get('subtitulo') or 'Captura de imágenes y topografía de DRON de %s' % c['nombre'],
        'DEPARTAMENTO': I.get('departamento') or pend('departamento'), 'MUNICIPIO': I.get('municipio') or pend('municipio'),
        'N_IMAGENES': n, 'OBJETIVO': I.get('objetivo') or 'Captura de imágenes y topografía de Dron para “%s”' % c['nombre'],
        'GSD': '%.1f' % gsd, 'AREA': '%g' % ha, 'TRASLAPE_LATERAL': trasl('traslape_lateral'), 'TRASLAPE_FRONTAL': trasl('traslape_frontal'),
        'APP': app, 'TEXTO_APP': 'Se ha usado la aplicación denominada %s para la misión planificada.' % app, 'DRON': dron,
        'TEXTO_DRON': I.get('texto_dron') or 'Se ha utilizado el DRON %s%s para la captura de imágenes.' % (dron, ' de la marca DJI' if dron in DRONES.values() else ''),
        'INTERVALO': ti(max(iv)), 'PROYECTO': I.get('proyecto') or c['nombre'], 'ZONA': zona, 'TIPO_ALTURA': 'ALTURA ' + alt.upper() if alt and alt[0] != '[' else 'ALTURA ' + alt,
        'EQUIPO_MARCA': I.get('gnss_marca') or (pend('marca del GNSS') if pts else ''), 'EQUIPO_MODELO': I.get('gnss_modelo') or (pend('modelo del GNSS') if pts else ''),
        'TEXTO_CAPTURA': I.get('texto_captura') or 'Se procedió a la captura de imágenes de DRON in situ%s.' % (', en coordinación con ' + I['contratante'] if I.get('contratante') else ''),
        'N_DIAS': '%d día%s' % (len(dias), '' if len(dias) == 1 else 's') if dias else pend('días de vuelo'),
        'TEXTO_MONOGRAFIA': 'En el presente proyecto se han realizado %s, los cuales se presentan a continuación:' % ' y '.join(
            (['una monografía para cada BM'] if bms else []) + (['una monografía general para los puntos auxiliares'] if aux else [])),
        'AUX_NOMBRES': ', '.join(p[0] for p in aux), 'AUX_DESCRIPCION': 'Se procedió a colocar los puntos %s%s' % (', '.join(p[0] for p in aux), ', siendo estos mensurados con ' + I['metodo_aux'] if I.get('metodo_aux') else ''),
        'AUX_MATERIAL': I.get('aux_material') or (pend('material de los puntos auxiliares') if aux else ''), 'AUX_UBICACION': I.get('aux_ubicacion') or (pend('ubicación de los puntos auxiliares') if aux else '')}
    # listas
    ent = I.get('entregables') or ['Imágenes con coordenadas X,Y,Z', '%s hectáreas de superficie' % dic['AREA'], 'DTM, DSM, Ortomosaico',
        'Curvas de nivel de %s en formato SHP, DWG' % ' y '.join(ti(x) for x in sorted(iv, reverse=True)), 'Nube de puntos en formato X,Y,Z'] \
        + (['%d puntos BM monumentados' % len(bms)] if bms else []) + (['%d puntos auxiliares' % len(aux)] if aux else [])
    lista('ENTREGABLES', ent)
    lista('PERSONAL', ['%s:\t%s%s' % (k, '\t' * (2 if len(k) < 14 else 1 if len(k) < 18 else 0), v) for k, v in (I.get('personal') or {'Personal': pend('personal del proyecto')}).items()])
    por = {q: [t for t in ft['t'] if t.date() == q] for q in dias}
    lista('FECHAS_HORAS', I.get('fechas_horas') or (['El vuelo fue realizado en fecha ' + ' y '.join(fecha(x) for x in dias)] + ['El %s las imágenes se tomaron entre las %s y las %s.' % (fecha(q), v[0].strftime('%H:%M'), v[-1].strftime('%H:%M')) for q, v in por.items()] if dias else [pend('fecha y hora del vuelo')]))
    lista('DIAS', I.get('dias') or ['Día %d.- Se capturaron %d imágenes.' % (i, len(v)) for i, v in enumerate(por.values(), 1)] or [pend('detalle por día')])
    lista('VUELOS', [I['vuelos']] if isinstance(I.get('vuelos'), str) else I.get('vuelos') or [pend('cantidad de vuelos')])
    lista('PROCESAMIENTO', I.get('procesamiento') or ['El procesamiento de imágenes se realizó con %s.' % (I.get('programa') or pend('programa de procesamiento'))])
    # figuras
    cap = [ab(x) for x in I.get('capturas_mision', [])]; dic['CAP_MISION'] = 'Misión planificada de ' + app
    if not cap and ft['xy']:
        cap = [F.mision(ft['xy'], c['epsg'])]; dic['CAP_MISION'] = 'Posición de las fotografías capturadas'
    imagen('IMG_MISION', cap, 15.5, 11 if len(cap) == 1 else 7, '{{CAP_MISION}}')
    cf = [ab(x) for x in I.get('capturas_config', [])]
    if not imagen('IMG_CONFIG', cf, 7.3, 9):
        for p in [p for p in body.iter(W('p')) if 'Configuraciones {{APP}}' in ''.join(t.text or '' for t in p.iter(W('t')))]: quitar(p)
        quitar(hallar('A continuación, presentamos las configuraciones'))
    slug = re.sub(r'\W+', '_', dron.lower()).strip('_'); cd = os.path.join(ASSETS, 'dron', slug)
    fd = [ab(x) for x in I.get('fotos_dron', [])] or sorted(glob.glob(os.path.join(cd, '*.png')) + glob.glob(os.path.join(cd, '*.jpg')))
    imagen('IMG_DRON', fd[:2], 13, 8, 'Dron Utilizado')
    imagen('IMG_PERSONAL', [ab(x) for x in I.get('fotos_personal', [])], 13, 8, 'Personal del Proyecto')
    b, e = F.detalle(), None
    im, _ = F.img_orto(); imagen('IMG_ORTO', [F.guardar(im, 'orto')], cap=None)
    im, _ = F.img_sombra(F.dtm); imagen('IMG_DTM', [F.guardar(im, 'dtm')], al=19)
    im, _ = F.img_sombra(F.dsm); imagen('IMG_DSM', [F.guardar(im, 'dsm')], al=19)
    _, e = F.leer(F.dtm); im = Image.new('RGB', (1800, max(1, int(1800 * (e[3] - e[1]) / (e[2] - e[0])))), 'white')
    imagen('IMG_CURVAS', [F.guardar(F.lineas(im, e, (0, 140, 0), 2), 'curvas')], al=19)
    im, w = F.img_sombra(F.dtm, b); im = im.resize((1600, int(1600 * im.height / im.width))); imagen('IMG_CURVAS_DTM', [F.guardar(F.lineas(im, w, (235, 235, 70), 3), 'c_dtm', False)], al=9)
    im, w = F.img_orto(b); imagen('IMG_CURVAS_ORTO', [F.guardar(F.lineas(im, w, (255, 235, 60), 3), 'c_orto', False)], al=9)
    gal = sorted(f for f in glob.glob(os.path.join(glob.escape(c['salida']), '6_Galeria_Fotografica', '*')) if f.lower().endswith(('.jpg', '.jpeg', '.png')))
    if not imagen('GALERIA', gal, 14, 9.6): quitar(hallar('Galería Fotográfica') if False else next((p for p in body.findall(W('p')) if ''.join(t.text or '' for t in p.iter(W('t'))) == 'Galería Fotográfica'), None)); Paragraph(hallar('Características DRON'), D).paragraph_format.page_break_before = False
    # monografias
    tabs = [t for t in body.findall(W('tbl')) if '{{BM}}' in ''.join(x.text or '' for x in t.iter(W('t'))) or '{{P}}' in ''.join(x.text or '' for x in t.iter(W('t')))]
    tB, tA = tabs
    def fotos_tabla(t, fs, an=7.2, al=5.6):
        trs = t.findall(W('tr')); m = trs[5]
        for i in range(0, len(fs), 2):
            q = copy.deepcopy(m); m.addprevious(q)
            for tc, f in zip(q.findall(W('tc')), fs[i:i + 2]): poner(Paragraph(tc.find(W('p')), D).add_run(), f, an, al)
        quitar(m)
    def salto(ref):
        p = docx.oxml.OxmlElement('w:p'); ref.addprevious(p); r = Paragraph(p, D).add_run(); r.add_break(docx.enum.text.WD_BREAK.PAGE); return p
    for bm in bms:
        t = copy.deepcopy(tB); tB.addprevious(t); salto(t); no = bm['nombre']
        if 'e' not in bm: AV.append('Informe: %s no tiene coordenadas' % no)
        g = lambda k: bm.get(k) or pend('%s de %s' % (k, no))
        dd = dict(dic, BM=no, BM_MATERIAL=g('material'), BM_PLACA=g('placa'), BM_DIMENSIONES=g('dimensiones'), BM_UBICACION=g('ubicacion'),
                  **{'BM_' + k.upper(): '%.3f' % bm[k] if k in bm else '—' for k in 'enh'})
        fs = [ab(x) for x in bm.get('fotos', [])]; s = F.centro_punto(bm['e'], bm['n'], no) if 'e' in bm else None
        sust(t, dd); fotos_tabla(t, (fs[:2] + ([s] if s else []) + fs[2:]))
    if aux:
        salto(tA); fila = next(r for r in tA.iter(W('tr')) if '{{P}}' in ''.join(x.text or '' for x in r.iter(W('t'))) and r.getparent() is not tA)
        for p in aux:
            q = copy.deepcopy(fila); fila.addprevious(q); sust(q, {'P': p[0], 'E': '%.3f' % p[1], 'N': '%.3f' % p[2], 'H': '%.3f' % p[3]})
        quitar(fila); fotos_tabla(tA, [ab(x) for x in I.get('fotos_aux', [])] or [x for x in (F.centro_punto(p[1], p[2], p[0]) for p in aux) if x][:8])
    else: quitar(tA)
    quitar(tB)
    if not (bms or aux):
        quitar(hallar('{{TEXTO_MONOGRAFIA}}'), next((p for p in body.findall(W('p')) if ''.join(t.text or '' for t in p.iter(W('t'))) == 'MONOGRAFIA DE PUNTO'), None))
        AV.append('Informe: sin puntos de control; se omitió la sección MONOGRAFIA DE PUNTO.')
    # ficha tecnica del dron: solo si es la del dron usado
    if slug != 'phantom_4_pro':
        h = next(p for p in body.findall(W('p')) if 'Características DRON' in ''.join(t.text or '' for t in p.iter(W('t'))))
        q = h.getnext(); fic = []
        while q is not None and q.tag != W('sectPr'): fic.append(q); q = q.getnext()
        fj = os.path.join(cd, 'ficha.json')
        if os.path.exists(fj):
            hm, tm = fic[0], next(x for x in fic if x.tag == W('tbl')); fin = fic[-1]
            for sec, filas in json.load(open(fj, encoding='utf-8')).items():
                h3, t = copy.deepcopy(hm), copy.deepcopy(tm); ts = list(h3.iter(W('t'))); ts[0].text = sec; [setattr(x, 'text', '') for x in ts[1:]]
                fm = t.findall(W('tr')); [quitar(x) for x in fm[1:]]
                for k, v in filas.items():
                    r = copy.deepcopy(fm[0]); fm[0].addprevious(r)
                    for tc, s in zip(r.findall(W('tc')), (k, v)):
                        z = list(tc.iter(W('t'))); z[0].text = s; [setattr(x, 'text', '') for x in z[1:]]
                quitar(fm[0]); fin.addnext(h3); h3.addnext(t); fin = t
        else:
            quitar(h); AV.append('Informe: no hay ficha técnica del %s; se omitió esa sección (crear assets/dron/%s/ficha.json con datos del fabricante).' % (dron, slug))
        quitar(*fic)
    sust(D.element, dic)
    for p in list(body.iter(W('p'))):      # lo pendiente, en rojo
        if '[COMPLETAR' in ''.join(t.text or '' for t in p.iter(W('t'))):
            for r in Paragraph(p, D).runs:
                if '[COMPLETAR' in r.text: r.font.color.rgb = RGBColor(220, 0, 0)
    D.core_properties.subject = dic['SUBTITULO']
    out = os.path.join(c['salida'], '7_Informe', 'InformeDeTrabajo_%s.docx' % c['nombre_archivo']); D.save(out)
    # Word: indices, numeracion y PDF de revision
    try:
        import win32com.client as w32
        w = w32.DispatchEx('Word.Application'); w.Visible = False; w.DisplayAlerts = 0
        try:
            q = w.Documents.Open(out)
            sep = w.International(17)      # el separador de estilos del indice depende del idioma de Windows
            for i in range(1, q.TablesOfContents.Count + 1):
                k = q.TablesOfContents(i).Range.Fields(1).Code
                k.Text = ' TOC \\h \\z \\t "GI-Figuras%s1" ' % sep if 'GI-Figuras' in k.Text else ' TOC \\o "1-2" \\h \\z '
            for _ in 1, 2:
                for i in range(1, q.TablesOfContents.Count + 1): q.TablesOfContents(i).Update()
                for i in range(1, q.TablesOfFigures.Count + 1): q.TablesOfFigures(i).Update()
                q.Fields.Update()
            q.Save(); q.ExportAsFixedFormat(os.path.join(tr, 'revision_informe.pdf'), 17)
        finally:
            try: q.Close(False); w.Quit()
            except Exception: pass   # Word a veces ya se desconecto: el archivo esta guardado
    except Exception as x: AV.append('Informe: Word no pudo actualizar los índices (%s). Ábrelo y pulsa Ctrl+E, F9.' % x)
    return list(dict.fromkeys(AV))
