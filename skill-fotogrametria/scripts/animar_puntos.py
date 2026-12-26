"""Animacion de Google Earth: anuncia cuantos puntos hay, vuela a cada uno, lo coloca y al final muestra todo.
Uso: python animar_puntos.py puntos.kml version [vuelo_s=1.0] [pausa_s=0.5] [dia]
Genera salida/capa_<version>.kml y salida/recorrido_<version>.kml en la carpeta actual (ejecutar desde la del proyecto). Usar una version nueva cada vez."""
import sys,re,math,os,html
from PIL import Image,ImageDraw,ImageFont
src,v=sys.argv[1:3]; FLY=float(sys.argv[3]) if len(sys.argv)>3 else 1.0; HOLD=float(sys.argv[4]) if len(sys.argv)>4 else .5
DIA=sys.argv[5] if len(sys.argv)>5 else "2026-12-20"   # cada version, un dia anterior a las ya abiertas
INTRO,FIN,TOTAL=3.5,2.5,5
from puntos_control import leer
ring,sup,pts=leer(src)
if not ring or not pts: sys.exit('El KML necesita un poligono y puntos')
pts=[(n or f'P{i+1}',x,y) for i,(n,x,y) in enumerate(pts)]; sup=html.unescape(sup)
N=len(pts); os.makedirs('salida',exist_ok=True)
xy=[tuple(map(float,q.split(',')[:2])) for q in ring.split()]
lo=(min(a[0] for a in xy)+max(a[0] for a in xy))/2; la=(min(a[1] for a in xy)+max(a[1] for a in xy))/2
MX=111320*math.cos(math.radians(la)); ancho=max((max(a[0] for a in xy)-min(a[0] for a in xy))*MX,(max(a[1] for a in xy)-min(a[1] for a in xy))*110660)
def hora(t):   # 1 s de recorrido = 10 s de reloj
    s=int(round(t*10)); return f"{DIA}T16:{s//60:02d}:{s%60:02d}Z"
F=lambda s,b=True: ImageFont.truetype(os.path.join(os.environ.get('WINDIR',''),'Fonts','')+('arialbd.ttf' if b else 'arial.ttf'),s)
def cartel(nombre,a,b,k=None):
    W,H=1200,230; im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,W-1,H-1),36,fill=(12,22,38,225)); d.rounded_rectangle((0,0,18,H-1),9,fill=(229,57,53,255))
    d.text((W/2,82),a,font=F(78),fill='white',anchor='mm'); d.text((W/2,158),b,font=F(46,False),fill=(255,214,90),anchor='mm')
    if k is not None: d.rounded_rectangle((60,200,W-60,212),6,fill=(70,82,100,255)); d.rounded_rectangle((60,200,60+(W-120)*k/N,212),6,fill=(229,57,53,255))
    im.save(f'salida/{v}_{nombre}.png')
def ov(nombre,t0,t1=None):
    return f'<ScreenOverlay><name>{nombre}</name><TimeSpan><begin>{hora(t0)}</begin>'+(f'<end>{hora(t1)}</end>' if t1 else '')+f'</TimeSpan><Icon><href>{v}_{nombre}.png</href></Icon><overlayXY x="0.5" y="1" xunits="fraction" yunits="fraction"/><screenXY x="0.5" y="0.88" xunits="fraction" yunits="fraction"/><size x="0.8" y="0" xunits="fraction" yunits="fraction"/></ScreenOverlay>'
def vista(t,x,y,rng,tilt=0,head=0):
    return f'<LookAt><gx:TimeStamp><when>{hora(t)}</when></gx:TimeStamp><gx:ViewerOptions><gx:option name="sunlight" enabled="0"/><gx:option name="historicalimagery" enabled="0"/></gx:ViewerOptions><longitude>{x:.8f}</longitude><latitude>{y:.8f}</latitude><altitude>0</altitude><heading>{head}</heading><tilt>{tilt}</tilt><range>{rng:.0f}</range><altitudeMode>relativeToGround</altitudeMode></LookAt>'
fly=lambda d,m,l: f'<gx:FlyTo><gx:duration>{d}</gx:duration><gx:flyToMode>{m}</gx:flyToMode>{l}</gx:FlyTo>'
cartel('inicio',f'{N} PUNTOS DE CONTROL',(sup+'  ·  ' if sup else '')+'empezando a colocar...',0)
G=ancho*1.05; pl=[fly(.1,'bounce',vista(0,lo,la,G)),fly(INTRO,'smooth',vista(INTRO,lo,la,G))]; ob=[ov('inicio',0,INTRO)]; t=INTRO
for i,(n,x,y) in enumerate(pts):
    cartel(f'p{i+1}',f'Colocando {html.unescape(n)}',f'{i+1} de {N}',i+1); lleg=t+FLY; sal=lleg+HOLD
    ob.append(ov(f'p{i+1}',t+.1,sal))
    ob.append(f'<Placemark><name>{n}</name><styleUrl>#pc</styleUrl><TimeSpan><begin>{hora(lleg)}</begin></TimeSpan><Point><coordinates>{x},{y},0</coordinates></Point></Placemark>')
    circ=' '.join(f'{x+28*math.cos(a)/MX:.8f},{y+28*math.sin(a)/110660:.8f},0' for a in [2*math.pi*j/36 for j in range(37)])
    ob.append(f'<Placemark><styleUrl>#aro</styleUrl><TimeSpan><begin>{hora(lleg)}</begin><end>{hora(sal+.5)}</end></TimeSpan><LineString><tessellate>1</tessellate><coordinates>{circ}</coordinates></LineString></Placemark>')
    pl+=[fly(FLY,'bounce',vista(lleg,x,y,330,35)),fly(HOLD,'smooth',vista(sal,x,y,330,35))]; t=sal
cartel('fin',f'{N} PUNTOS COLOCADOS',sup or 'Distribución completa',N)
ob.append(ov('fin',t+.1,t+FIN+TOTAL)); pl+=[fly(FIN,'bounce',vista(t+FIN,lo,la,G)),fly(TOTAL,'smooth',vista(t+FIN+TOTAL,lo,la,G))]; t+=FIN+TOTAL
HD='<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2">'
st='<Style id="pc"><IconStyle><scale>1.3</scale><Icon><href>http://maps.google.com/mapfiles/kml/paddle/red-circle.png</href></Icon><hotSpot x="32" y="1" xunits="pixels" yunits="pixels"/></IconStyle><LabelStyle><scale>1.1</scale></LabelStyle></Style><Style id="aro"><LineStyle><color>ff00ffff</color><width>5</width></LineStyle></Style><Style id="lim"><LineStyle><color>ff00ff55</color><width>4</width></LineStyle><PolyStyle><fill>0</fill></PolyStyle></Style>'
pol=f'<Placemark><name>{html.escape(sup)}</name><styleUrl>#lim</styleUrl><Polygon><tessellate>1</tessellate><outerBoundaryIs><LinearRing><coordinates>{ring}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>'
open(f'salida/capa_{v}.kml','w',encoding='utf-8').write(HD+f'<Document><name>Puntos animados {v}</name>{st}<Style><ListStyle><listItemType>checkHideChildren</listItemType></ListStyle></Style>{pol}'+''.join(ob)+'</Document></kml>')
open(f'salida/recorrido_{v}.kml','w',encoding='utf-8').write(HD+f'<gx:Tour><name>COLOCAR PUNTOS {v}</name><gx:Playlist>'+''.join(pl)+'</gx:Playlist></gx:Tour></kml>')
print(N,'puntos, duracion',round(t,1),'s')
