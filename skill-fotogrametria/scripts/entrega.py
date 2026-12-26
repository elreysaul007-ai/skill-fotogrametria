# -*- coding: utf-8 -*-
"""Entrega fotogrametrica en 7 carpetas (1_Ortomosaico ... 7_Informe).

    python entrega.py proyecto.json                  todo
    python entrega.py proyecto.json --revisar        solo muestra que archivos encontro y que falta
    python entrega.py proyecto.json --solo productos | --solo informe

El JSON se explica en references/proyecto_json.md. Nunca se escribe en la carpeta del proceso.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile, unicodedata
sys.stdout.reconfigure(encoding='utf-8')
AQUI = os.path.dirname(os.path.abspath(__file__))

def python_arcgis():
    """Python de ArcGIS Pro: variable ARCGIS_PYTHON, registro de Windows o carpeta de programas."""
    c = [os.environ.get('ARCGIS_PYTHON')]
    try:
        import winreg
        for h in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(h, r'SOFTWARE\ESRI\ArcGISPro') as k: c.append(os.path.join(winreg.QueryValueEx(k, 'InstallDir')[0], 'bin', 'Python', 'envs', 'arcgispro-py3', 'python.exe'))
            except OSError: pass
    except ImportError: pass
    c.append(os.path.join(os.environ.get('ProgramFiles', ''), 'ArcGIS', 'Pro', 'bin', 'Python', 'envs', 'arcgispro-py3', 'python.exe'))
    return next((x for x in c if x and os.path.exists(x)), None)

def sin_tildes(s): return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')
def lista(v): return [] if not v else [v] if isinstance(v, str) else list(v)

def buscar(o):
    """Encuentra los productos dentro de un proyecto Pix4D o de una carpeta con exportaciones de Metashape."""
    def g(*pats, no=()):
        for p in pats:
            r = sorted(f for f in glob.glob(os.path.join(glob.escape(o), '**', p), recursive=True)
                       if not any(x in os.path.relpath(f, o).lower() for x in ('1_initial', '.files', 'tiles', *no)))
            if r: return r
        return []
    return {'ortomosaico': g('*transparent_mosaic*.tif', '*_mosaic*.tif', '*orto*.tif', '*ortho*.tif', no=('dsm.tif', 'dtm.tif')),
            'dsm': g('*dsm.tif', '*DSM*.tif', no=('mosaic', 'dtm')), 'dtm_programa': g('*dtm.tif', '*DTM*.tif', no=('mosaic',)),
            'nube_terreno': g('*terreno*.la[sz]', '*ground*.la[sz]'), 'nube_vegetacion': g('*vegetaci*.la[sz]'),
            'nube': g('*densified_point_cloud*.la[sz]', '*nube*.la[sz]', '*cloud*.la[sz]', no=('terreno', 'ground', 'vegetaci'))}

def cargar(ruta):
    c = json.load(open(ruta, encoding='utf-8-sig')); base = os.path.dirname(os.path.abspath(ruta))
    ab = lambda p: os.path.normpath(os.path.join(base, p))
    for k in ('nombre', 'epsg', 'salida'):
        if not c.get(k): sys.exit('Falta "%s" en el JSON' % k)
    c['salida'] = ab(c['salida'])
    for k in ('origen', 'ortomosaico', 'dsm', 'dtm', 'fotos', 'fotos_campo', 'puntos_control'):
        if isinstance(c.get(k), str) and c[k]: c[k] = ab(c[k])
    for k in ('nube', 'nube_terreno', 'nube_vegetacion'): c[k] = [ab(x) for x in lista(c.get(k))]
    if c.get('origen'):
        if not os.path.isdir(c['origen']): sys.exit('No existe la carpeta origen: ' + c['origen'])
        e = buscar(c['origen'])
        for k in ('ortomosaico', 'dsm'):
            if not c.get(k):
                if len(e[k]) > 1: sys.exit('Hay varios archivos para "%s"; indica cual en el JSON:\n  ' % k + '\n  '.join(e[k]))
                c[k] = e[k][0] if e[k] else None
        for k in ('nube', 'nube_terreno', 'nube_vegetacion'): c[k] = c[k] or e[k]
        if not c.get('dtm') and len(e['dtm_programa']) == 1: c['dtm_programa'] = e['dtm_programa'][0]
    # sin nube, el unico terreno posible es el DTM del programa
    if not c.get('dtm') and not (c['nube'] or c['nube_terreno']): c['dtm'] = c.get('dtm_programa')
    limpio = re.sub(r'[^A-Za-z0-9]+', '_', sin_tildes(c['nombre'])).strip('_')
    c.setdefault('nombre_archivo', limpio)
    ini = ''.join(p[0] for p in limpio.split('_'))
    c.setdefault('sigla', (ini if len(ini) > 1 else limpio[:8]).lower())
    c['sigla'] = re.sub(r'[^A-Za-z0-9]', '', c['sigla'])[:9]
    c.setdefault('celda_dtm', 0.2); c.setdefault('malla', 1); c.setdefault('suavizado', 1); c.setdefault('curva_minima', 2)
    c['intervalos'] = [float(x) for x in (c.get('intervalos') or [2])]
    c.setdefault('clases_terreno', [2, 11]); c.setdefault('clases_vegetacion', [3, 4, 5])
    return c

def main():
    a = argparse.ArgumentParser(); a.add_argument('json'); a.add_argument('--solo', choices=['productos', 'informe']); a.add_argument('--revisar', action='store_true')
    a = a.parse_args(); c = cargar(a.json)
    for k in ('ortomosaico', 'dsm', 'dtm', 'nube', 'nube_terreno', 'nube_vegetacion', 'salida'): print('%-16s %s' % (k, c.get(k) or '— no encontrado'))
    falta = [k for k in ('ortomosaico', 'dsm') if not c.get(k)] + [f for k in ('ortomosaico', 'dsm', 'dtm') if (f := c.get(k)) and not os.path.exists(f)]
    falta += [f for k in ('nube', 'nube_terreno', 'nube_vegetacion') for f in c[k] if not os.path.exists(f)]
    if falta and a.solo != 'informe': sys.exit('FALTA: ' + ', '.join(falta))
    if a.revisar: return
    if c.get('origen') and os.path.normcase(os.path.commonpath([c['origen'], c['salida']]) if c['origen'][:2].lower() == c['salida'][:2].lower() else '') == os.path.normcase(c['salida']):
        sys.exit('ERROR: la salida no puede contener la carpeta del proceso.')
    for s in ('1_Ortomosaico', '2_DTM', '3_DSM', '4_Nube_de_Puntos', '5_Curvas_de_nivel', '6_Galeria_Fotografica', '7_Informe'): os.makedirs(os.path.join(c['salida'], s), exist_ok=True)
    tr = os.path.join(os.path.dirname(c['salida']), '_trabajo_entrega_' + c['nombre_archivo']); os.makedirs(tr, exist_ok=True)
    res = os.path.join(tr, 'resultado.json')
    if a.solo != 'informe':
        c['temporal'] = tempfile.mkdtemp(prefix='entrega_'); j = os.path.join(tr, 'config.json'); json.dump(c, open(j, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if os.path.exists(res): os.remove(res)
        env = {k: v for k, v in os.environ.items() if k not in ('PROJ_LIB', 'GDAL_DATA', 'PYTHONPATH')}; env['PYTHONIOENCODING'] = 'utf-8'
        PRO = python_arcgis()
        if not PRO: sys.exit('No se encontro ArcGIS Pro. Si esta instalado, indica su python.exe en la variable ARCGIS_PYTHON.')
        rc = subprocess.run([PRO, os.path.join(AQUI, 'productos_arcpy.py'), j, res], env=env).returncode; shutil.rmtree(c['temporal'], ignore_errors=True)
        if rc or not os.path.exists(res): sys.exit('Fallaron los productos (ver mensaje de arriba)')
    av = json.load(open(res, encoding='utf-8'))['avisos'] if os.path.exists(res) else []
    if c.get('fotos_campo'):
        gal = os.path.join(c['salida'], '6_Galeria_Fotografica')
        for f in sorted(os.listdir(c['fotos_campo'])):
            if f.lower().endswith(('.jpg', '.jpeg', '.png')): shutil.copy2(os.path.join(c['fotos_campo'], f), gal)
    else: av.append('6_Galeria_Fotografica quedo vacia: faltan las fotos de campo ("fotos_campo").')
    if a.solo != 'productos':
        import informe
        av += informe.generar(c, tr)
    print('\nENTREGA:', c['salida'])
    if av: print('AVISOS (transmitirlos al usuario):\n - ' + '\n - '.join(av))
if __name__ == '__main__': main()
