"""Comprueba una distribucion de puntos de control y genera su KML.
Uso: python puntos_control.py poligono.kml puntos.csv salida.kml [min=250] [max=350]
puntos.csv: nombre,este,norte (UTM WGS84, zona del poligono; se imprime). No sobrescribe salida.kml salvo con --si."""
import sys,re,math,os,csv
from pyproj import Transformer
from shapely.geometry import Polygon,Point
def leer(ruta):
    """(anillo como texto, nombre, [(nombre,lon,lat)]) de un KML, aunque tenga prefijos sin declarar."""
    t=open(ruta,encoding='utf-8-sig').read(); ring=None; sup=''; pts=[]
    for p in re.findall(r'<Placemark\b.*?</Placemark>',t,re.S):
        n=re.search(r'<name>(.*?)</name>',p,re.S); n=n[1].strip() if n else ''
        c=re.search(r'<coordinates>(.*?)</coordinates>',p,re.S)
        if not c: continue
        if '<Polygon' in p: ring,sup=ring or c[1].strip(),sup or n
        elif '<Point' in p: pts.append((n,*map(float,c[1].strip().split(',')[:2])))
    return ring,sup,pts
def utm(ring):
    lo,la=map(float,ring.split()[0].split(',')[:2]); z=int((lo+180)//6)+1
    return Transformer.from_crs(4326,(32700 if la<0 else 32600)+z,always_xy=True),f"{z}{'S' if la<0 else 'N'}"
if __name__=='__main__':
    si='--si' in sys.argv; a=[x for x in sys.argv[1:] if x!='--si']; pol,cs,out=a[:3]; mi,ma=(float(a[3]),float(a[4])) if len(a)>4 else (250,350)
    if os.path.exists(out) and not si: sys.exit(f'{out} ya existe: confirma con el usuario y repite con --si')
    ring,_,_=leer(pol); T,zona=utm(ring); P=Polygon([T.transform(*map(float,q.split(',')[:2])) for q in ring.split()])
    pts=[(r[0].strip(),float(r[1]),float(r[2])) for r in csv.reader(open(cs,encoding='utf-8-sig')) if len(r)>2 and re.match(r'\s*-?\d',r[1])]
    print(f'zona {zona}  {P.area/1e4:.2f} ha  {len(pts)} puntos'); mal=0
    for n,e,k in pts:
        d=sorted((math.dist((e,k),(e2,k2)),n2) for n2,e2,k2 in pts if n2!=n)[:2]; q=Point(e,k); av=[]
        if not P.contains(q): av.append('FUERA DEL POLIGONO')
        if d and not (mi<=d[0][0] and d[-1][0]<=ma): av.append(f'vecinos fuera de {mi:.0f}-{ma:.0f} m')
        mal+=bool(av); print(f'{n}: borde {P.exterior.distance(q):.0f} m; '+', '.join(f'{b} {x:.0f} m' for x,b in d),*('  << '+x for x in av))
    x0,y0,x1,y1=P.bounds; s=max(5,(x1-x0)/80)
    g=[(x0+i*s,y0+j*s) for i in range(int((x1-x0)/s)+1) for j in range(int((y1-y0)/s)+1)]
    print('lugar mas alejado de un punto:',round(max(min(math.dist(c,p[1:]) for p in pts) for c in g if P.contains(Point(c)))),'m; avisos:',mal)
    st=lambda i,z:f'<Style id="{i}"><IconStyle><scale>{z}</scale><Icon><href>http://maps.google.com/mapfiles/kml/paddle/red-circle.png</href></Icon><hotSpot x="32" y="1" xunits="pixels" yunits="pixels"/></IconStyle><ListStyle><ItemIcon><href>http://maps.google.com/mapfiles/kml/paddle/red-circle-lv.png</href></ItemIcon></ListStyle></Style>\n'
    k='<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n<Document>\n<name>'+os.path.basename(out)+'</name>\n<open>1</open>\n'+st('n',1.1)+st('h',1.3)
    k+='<StyleMap id="pc"><Pair><key>normal</key><styleUrl>#n</styleUrl></Pair><Pair><key>highlight</key><styleUrl>#h</styleUrl></Pair></StyleMap>\n<Style id="lim"><LineStyle><color>ff00ff55</color><width>4</width></LineStyle><PolyStyle><fill>0</fill></PolyStyle></Style>\n'
    k+=f'<Placemark><name>SUP: {P.area/1e4:.2f} has</name><styleUrl>#lim</styleUrl><Polygon><tessellate>1</tessellate><outerBoundaryIs><LinearRing><coordinates>{ring}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>\n'
    for n,e,q in pts:
        lo,la=T.transform(e,q,direction='INVERSE'); k+=f'<Placemark><name>{n}</name><description>UTM {zona} WGS84: E {e:.0f}  N {q:.0f}</description><styleUrl>#pc</styleUrl><Point><coordinates>{lo:.9f},{la:.9f},0</coordinates></Point></Placemark>\n'
    open(out,'w',encoding='utf-8').write(k+'</Document>\n</kml>\n'); print('guardado',out)
