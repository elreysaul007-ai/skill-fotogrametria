# -*- coding: utf-8 -*-
"""Carpetas 1 a 5 de la entrega. Lo lanza entrega.py con el Python de ArcGIS Pro (arcpy)."""
import json, os, shutil, struct, sys, time
import numpy as np
import arcpy

cfg = json.load(open(sys.argv[1], encoding='utf-8'))
OUT, NOM, SIG = cfg['salida'], cfg['nombre_archivo'], cfg['sigla']
SR = arcpy.SpatialReference(int(cfg['epsg']))
AVISOS = []
arcpy.env.overwriteOutput = True
arcpy.env.addOutputsToMap = False
arcpy.CheckOutExtension('Spatial'); arcpy.CheckOutExtension('3D')
TMP = cfg['temporal']

def d(*p):
    r = os.path.join(OUT, *p); os.makedirs(r, exist_ok=True); return r
T0 = time.time()
def log(*a): print('[%4d s]' % (time.time() - T0), *a, flush=True)

# ---------- 1 y 3: rasteres (copia exacta, sin remuestrear) ----------
def copiar_raster(src, dst):
    r = arcpy.Raster(src); s = r.spatialReference
    if s and s.name != 'Unknown' and s.factoryCode and s.factoryCode != SR.factoryCode:
        sys.exit('ERROR: %s esta en %s y el proyecto pide EPSG %s. Exportalo en el sistema correcto.' % (src, s.name, SR.factoryCode))
    shutil.copy2(src, dst)
    b, bs = os.path.splitext(dst)[0], os.path.splitext(src)[0]
    if os.path.exists(bs + '.tfw'): shutil.copy2(bs + '.tfw', b + '.tfw')
    else:
        cx, cy, e = r.meanCellWidth, r.meanCellHeight, r.extent
        open(b + '.tfw', 'w').write('\n'.join('%.12f' % v for v in (cx, 0, 0, -cy, e.XMin + cx / 2, e.YMax - cy / 2)) + '\n')
    open(b + '.prj', 'w').write(SR.exportToString().split(';')[0])
    if not s or s.name == 'Unknown':
        arcpy.management.DefineProjection(dst, SR)
        AVISOS.append('%s no traia sistema de coordenadas: se le asigno EPSG %s.' % (os.path.basename(src), SR.factoryCode))

# ---------- 4: LAS ----------
def cab(f):
    h = open(f, 'rb').read(375)
    if h[:4] != b'LASF': sys.exit('ERROR: no es LAS: ' + f)
    return h, struct.unpack('<I', h[96:100])[0], h[104] & 63, struct.unpack('<H', h[105:107])[0]
def abrir(f):
    h, off, fmt, L = cab(f)
    n = struct.unpack('<Q', h[247:255])[0] if h[25] >= 4 else struct.unpack('<I', h[107:111])[0]
    return h, off, fmt, L, np.memmap(f, np.uint8, 'r', offset=off, shape=(n, L)), n
def clases(m, fmt, a, b): return (m[a:b, 15] & 31) if fmt < 6 else m[a:b, 16]
PASO = 4000000
def filtrar(fs, dst, cl):
    """Une y filtra por clase sin tocar las coordenadas. Devuelve los puntos escritos."""
    h0, off, fmt, L, _, _ = abrir(fs[0]); tot = 0; ret = np.zeros(15, np.int64)
    lo, hi = np.full(3, 2**62), np.full(3, -2**62)
    with open(dst, 'wb') as o:
        o.write(open(fs[0], 'rb').read(off))
        for f in fs:
            h, _, fm, l, m, n = abrir(f)
            if (fm, l, h[131:179]) != (fmt, L, h0[131:179]): sys.exit('ERROR: las partes LAS tienen distinto formato, escala u origen: ' + f)
            for a in range(0, n, PASO):
                b = min(n, a + PASO); s = np.asarray(m[a:b][np.isin(clases(m, fmt, a, b), cl)])
                if not len(s): continue
                o.write(s.tobytes()); tot += len(s)
                x = s[:, :12].copy().view('<i4'); lo = np.minimum(lo, x.min(0)); hi = np.maximum(hi, x.max(0))
                ret += np.bincount(s[:, 14] & (7 if fmt < 6 else 15), minlength=16)[1:16]
        if tot:
            e = np.array(struct.unpack('<3d', h0[131:155])); k = np.array(struct.unpack('<3d', h0[155:179]))
            mn, mx = lo * e + k, hi * e + k
            o.seek(179); o.write(struct.pack('<6d', mx[0], mn[0], mx[1], mn[1], mx[2], mn[2]))
            leg = h0[25] < 4 or (fmt < 6 and tot < 2**32)
            o.seek(107); o.write(struct.pack('<6I', *([tot] + list(ret[:5]) if leg else [0] * 6)))
            if h0[25] >= 4:
                o.seek(235); o.write(struct.pack('<QI', 0, 0))
                o.seek(247); o.write(struct.pack('<16Q', tot, *ret))
    if not tot: os.remove(dst)
    return tot
def huella(fs, cel=1.0):
    """Mascara de 1 m donde hay puntos de verdad (evita inventar terreno fuera del vuelo)."""
    from scipy import ndimage as nd
    hs = [cab(f)[0] for f in fs]; b = np.array([struct.unpack('<6d', h[179:227]) for h in hs])
    x0, y1 = b[:, 1].min(), b[:, 2].max(); W = int((b[:, 0].max() - x0) / cel) + 2; H = int((y1 - b[:, 3].min()) / cel) + 2
    g = np.zeros((H, W), bool)
    for f in fs:
        h, _, _, _, m, n = abrir(f); e = struct.unpack('<3d', h[131:155]); k = struct.unpack('<3d', h[155:179])
        for a in range(0, n, PASO):
            x = m[a:a + PASO, :8].copy().view('<i4')
            g[((y1 - (x[:, 1] * e[1] + k[1])) / cel).astype(int).clip(0, H - 1), ((x[:, 0] * e[0] + k[0] - x0) / cel).astype(int).clip(0, W - 1)] = True
    p = 5; q = np.pad(g, p)
    q = nd.binary_closing(q, nd.generate_binary_structure(2, 1), iterations=p)[p:-p, p:-p]
    return q, x0, y1, cel

def sin_laz(fs):
    r = []
    for f in fs:
        if f.lower().endswith('.laz'):
            arcpy.conversion.ConvertLas(f, TMP, compression='NO_COMPRESSION'); f = os.path.join(TMP, os.path.splitext(os.path.basename(f))[0] + '.las')
        r.append(f)
    return r

log('1_Ortomosaico'); O = d('1_Ortomosaico')
gsd = arcpy.Raster(cfg['ortomosaico']).meanCellWidth * 100
gt = ('%dcm' % round(gsd)) if gsd >= 1 else ('%dmm' % round(gsd * 10))
copiar_raster(cfg['ortomosaico'], os.path.join(O, 'Ortomosaico_%s_%s.tif' % (NOM, gt)))
log('3_DSM'); copiar_raster(cfg['dsm'], os.path.join(d('3_DSM'), 'Proceso_%s_dsm.tif' % SIG))

log('4_Nube_de_Puntos\\LAS'); LAS = d('4_Nube_de_Puntos', 'LAS')
nube, ter, veg = (sin_laz(cfg.get(k) or []) for k in ('nube', 'nube_terreno', 'nube_vegetacion'))
for i, f in enumerate(nube, 1):
    shutil.copy2(f, os.path.join(LAS, 'Proceso_%s_group1_densified_point_cloud%s.las' % (SIG, '_part_%d' % i if len(nube) > 1 else '')))
if not nube: AVISOS.append('Falta la nube densa completa en 4_Nube_de_Puntos\\LAS (en Metashape: exportarla con todas las clases).')
cont = {}
for f in nube:
    _, _, fmt, _, m, n = abrir(f)
    for a in range(0, n, PASO):
        for c, k in zip(*np.unique(clases(m, fmt, a, min(n, a + PASO)), return_counts=True)): cont[int(c)] = cont.get(int(c), 0) + int(k)
if cont: log('  clases de la nube:', cont)
fT, fV = os.path.join(LAS, 'Solo_Terreno.las'), os.path.join(LAS, 'Solo_Vegetacion.las')
nT = filtrar(ter or nube, fT, cfg['clases_terreno']) if (ter or nube) else 0
nV = filtrar(veg or nube, fV, cfg['clases_vegetacion']) if (veg or nube) else 0
log('  terreno: %d  vegetacion: %d' % (nT, nV))
if not nT: AVISOS.append('La nube no tiene puntos clasificados como terreno: clasificala en Pix4D/Metashape. No hay Solo_Terreno.las.')
if not nV: AVISOS.append('No hay puntos clasificados como vegetacion: no se creo Solo_Vegetacion.las.')
if cont.get(6, 0) > 0.03 * sum(cont.values()) and 6 not in cfg['clases_terreno']:
    AVISOS.append('%.0f %% de la nube esta como edificio (clase 6) y quedo fuera del terreno. Si en la zona no hay construcciones, son taludes mal clasificados: usa "clases_terreno": [2, 6, 11].' % (100 * cont[6] / sum(cont.values())))

log('2_DTM'); D2 = d('2_DTM'); grid = os.path.join(D2, ('dtm_' + SIG)[:13].lower()); cel = float(cfg['celda_dtm'])
t = os.path.join(TMP, 'dtm.tif')
if cfg.get('dtm'):
    r = arcpy.Raster(cfg['dtm'])
    if not r.spatialReference or r.spatialReference.name == 'Unknown': arcpy.env.outputCoordinateSystem = SR
    elif r.spatialReference.factoryCode not in (0, SR.factoryCode): sys.exit('ERROR: el DTM no esta en EPSG %s' % SR.factoryCode)
    cel = max(cel, r.meanCellWidth) if r.meanCellWidth > cel else cel
    arcpy.management.Resample(cfg['dtm'], t, cel, 'BILINEAR'); origen = 'DTM del programa'
elif nT:
    lasd = os.path.join(TMP, 't.lasd'); arcpy.management.CreateLasDataset(fT, lasd, spatial_reference=SR, compute_stats='COMPUTE_STATS')
    arcpy.conversion.LasDatasetToRaster(lasd, os.path.join(TMP, 'dtm0.tif'), 'ELEVATION', 'BINNING AVERAGE LINEAR', 'FLOAT', 'CELLSIZE', cel, 1)
    r = arcpy.Raster(os.path.join(TMP, 'dtm0.tif')); a = arcpy.RasterToNumPyArray(r, nodata_to_value=np.nan)
    g, x0, y1, c = huella(nube or [f for f in (fT, fV) if os.path.exists(f)])
    fi = ((y1 - (r.extent.YMax - (np.arange(a.shape[0]) + .5) * cel)) / c).astype(int).clip(0, g.shape[0] - 1)
    co = ((r.extent.XMin + (np.arange(a.shape[1]) + .5) * cel - x0) / c).astype(int).clip(0, g.shape[1] - 1)
    a[~g[np.ix_(fi, co)]] = np.nan
    a = np.where(np.isnan(a), -9999, a).astype('f4')
    z = arcpy.NumPyArrayToRaster(a, arcpy.Point(r.extent.XMin, r.extent.YMin), cel, cel, -9999); arcpy.management.DefineProjection(z, SR); z.save(t)
    origen = 'nube de terreno'
else: sys.exit('ERROR: no hay DTM ni nube con terreno clasificado; no se puede hacer DTM, malla ni curvas.')
# se arma aparte y se copia completa: sobrescribir un ESRI GRID en el sitio falla (Permission denied)
G = os.path.join(TMP, 'g'); os.makedirs(G); g0 = os.path.join(G, os.path.basename(grid))
arcpy.management.CopyRaster(t, g0); arcpy.management.DefineProjection(g0, SR); arcpy.management.BuildPyramidsandStatistics(g0)
arcpy.management.ClearWorkspaceCache()
for x in os.listdir(G):      # solo reemplaza lo que genera este script: dtm_<sigla>*, info
    o, n = os.path.join(G, x), os.path.join(D2, x)
    if os.path.isdir(o): shutil.copytree(o, n, dirs_exist_ok=True)
    else: shutil.copy2(o, n)
log('  %s, celda %.2f m, hecho desde %s' % (os.path.basename(grid), cel, origen))

log('4_Nube_de_Puntos (malla)'); N4 = d('4_Nube_de_Puntos'); SHP = d('4_Nube_de_Puntos', 'SHP')
r = arcpy.Raster(grid); a = arcpy.RasterToNumPyArray(r, nodata_to_value=np.nan); e = r.extent; M = float(cfg['malla'])
X = np.arange(e.XMin + M / 2, e.XMax, M); Y = np.arange(e.YMin + M / 2, e.YMax, M)
ci = ((X - e.XMin) / r.meanCellWidth).astype(int).clip(0, a.shape[1] - 1); fi = ((e.YMax - Y) / r.meanCellHeight).astype(int).clip(0, a.shape[0] - 1)
Z = a[np.ix_(fi, ci)]; j, i = np.nonzero(~np.isnan(Z)); n = len(j)
P = np.empty(n, dtype=[('Id', '<i4'), ('PUNTO', '<i4'), ('POINT_X', '<f8'), ('POINT_Y', '<f8'), ('ALTURA', '<f4')])
P['Id'] = 0; P['PUNTO'] = np.arange(1, n + 1); P['POINT_X'] = X[i]; P['POINT_Y'] = Y[j]; P['ALTURA'] = np.round(Z[j, i], 3)
s = os.path.join(SHP, 'Nube_de_Puntos_DTM.shp')
if arcpy.Exists(s): arcpy.management.Delete(s)
arcpy.da.NumPyArrayToFeatureClass(P, s, ('POINT_X', 'POINT_Y'), SR); arcpy.management.AddSpatialIndex(s)
cabz = ['PUNTO', 'ESTE', 'NORTE', 'ALTURA']
with open(os.path.join(N4, 'Nube_de_Puntos.txt'), 'w', newline='') as f:
    f.write('\t'.join(cabz) + '\r\n'); f.writelines('%d\t%.3f\t%.3f\t%.3f\r\n' % tuple(q) for q in P[['PUNTO', 'POINT_X', 'POINT_Y', 'ALTURA']].tolist())
filas = [(q[0], round(q[1], 3), round(q[2], 3), round(q[3], 3)) for q in P[['PUNTO', 'POINT_X', 'POINT_Y', 'ALTURA']].tolist()]
for x in ('xls', 'xlsx'):
    x = os.path.join(N4, 'Nube_de_Puntos.' + x)
    if os.path.exists(x): os.remove(x)
if n <= 5 * 65535:
    import xlwt
    wb = xlwt.Workbook()
    for h, k in enumerate(range(0, n, 65535), 1):
        ws = wb.add_sheet('Nube_de_Puntos' + ('_%d' % h if n > 65535 else ''))
        for c, v in enumerate(cabz): ws.write(0, c, v)
        for f_, q in enumerate(filas[k:k + 65535], 1):
            for c, v in enumerate(q): ws.write(f_, c, v)
    wb.save(os.path.join(N4, 'Nube_de_Puntos.xls'))
else:
    import openpyxl
    wb = openpyxl.Workbook(write_only=True)
    for h, k in enumerate(range(0, n, 1048575), 1):
        ws = wb.create_sheet('Nube_de_Puntos_%d' % h); ws.append(cabz)
        for q in filas[k:k + 1048575]: ws.append(q)
    wb.save(os.path.join(N4, 'Nube_de_Puntos.xlsx')); AVISOS.append('La malla tiene %d puntos: no cabe en .xls y se entrego .xlsx.' % n)
log('  %d puntos cada %g m' % (n, M))

log('5_Curvas_de_nivel'); GIS, CAD = d('5_Curvas_de_nivel', 'GIS'), d('5_Curvas_de_nivel', 'CAD')
gdb = arcpy.management.CreateFileGDB(TMP, 'c.gdb')[0]
def limpiar(fc):
    "en el modelo no hay curvas de menos de 2 m"
    with arcpy.da.UpdateCursor(fc, ['SHAPE@LENGTH']) as q:
        for x in q:
            if x[0] < cfg['curva_minima']: q.deleteRow()
for iv in cfg['intervalos']:
    et = ('%gm' % iv).replace('.', '_') if iv >= 1 else '%dcm' % round(iv * 100)
    c1 = os.path.join(gdb, 'c1_' + et); c2 = os.path.join(gdb, 'Contour_dtm_%s_%s' % (SIG, et))
    arcpy.sa.Contour(grid, c1, iv, 0, 1)
    limpiar(c1)      # antes de suavizar: miles de tramos diminutos hacen lentisimo RESOLVE_ERRORS
    arcpy.cartography.SmoothLine(c1, c2, 'PAEK', '%g Meters' % cfg['suavizado'], 'FIXED_CLOSED_ENDPOINT', 'RESOLVE_ERRORS')
    limpiar(c2)
    arcpy.management.AddField(c2, 'Elevation', 'DOUBLE'); arcpy.management.CalculateField(c2, 'Elevation', '!Contour!')
    dwg = os.path.join(CAD, 'Curvas_%s_DTM_%s.dwg' % (NOM, et))
    if os.path.exists(dwg): os.remove(dwg)
    arcpy.conversion.ExportCAD(c2, 'DWG_R2018', dwg, 'Ignore_Filenames_in_Tables', 'Overwrite_Existing_Files')
    arcpy.management.DeleteField(c2, 'Elevation')
    s = os.path.join(GIS, 'Curvas_%s_%s.shp' % (NOM, et))
    if arcpy.Exists(s): arcpy.management.Delete(s)
    arcpy.conversion.ExportFeatures(c2, s)
    log('  cada %g m: %s curvas' % (iv, arcpy.management.GetCount(s)[0]))
json.dump({'avisos': AVISOS, 'gsd_cm': gsd, 'dtm': grid, 'n_malla': n, 'origen_dtm': origen}, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
for f in os.listdir(LAS):
    if f.lower().endswith('.lasx'): os.remove(os.path.join(LAS, f))
# arcpy se cuelga al cerrar el interprete (tambien con os._exit): el proceso se termina a si mismo; entrega.py borra los temporales
sys.stdout.flush()
import ctypes; k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; k.TerminateProcess(ctypes.c_void_p(k.GetCurrentProcess()), 0)
