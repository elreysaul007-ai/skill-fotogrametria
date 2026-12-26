"""Captura Google Earth desde arriba con cuadricula UTM encima (solo en la imagen) para leer coordenadas de caminos.
Uso: python cuadricula_ge.py poligono.kml prefijo distancia_m [este,norte ...]   Sin centros: una vista general.
Distancia util: 620 m por sector (~8 s cada uno). La linea roja calculada debe caer sobre el poligono; si no, no usar la lectura.
Supone la ventana de Google Earth a media pantalla (960 px) con el panel lateral abierto."""
import sys,time,ctypes,os
import math
from PIL import Image,ImageDraw
from ctypes import wintypes as wt
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from puntos_control import leer,utm
import ge as g
u=ctypes.windll.user32; gd=ctypes.windll.gdi32
for f in(u.GetWindowDC,gd.CreateCompatibleDC,gd.CreateCompatibleBitmap,gd.SelectObject): f.restype=ctypes.c_void_p
def cap(h):
    r=wt.RECT(); u.GetWindowRect(h,ctypes.byref(r)); w,H=r.right-r.left,r.bottom-r.top
    dc=ctypes.c_void_p(u.GetWindowDC(h)); m=ctypes.c_void_p(gd.CreateCompatibleDC(dc)); b=ctypes.c_void_p(gd.CreateCompatibleBitmap(dc,w,H)); gd.SelectObject(m,b); u.PrintWindow(h,m,2)
    bi=(ctypes.c_uint32*10)(40,w,ctypes.c_uint32(-H).value,1|(32<<16),0,0,0,0,0,0); buf=ctypes.create_string_buffer(w*H*4); gd.GetDIBits(m,b,0,H,buf,bi,0)
    gd.DeleteObject(b); gd.DeleteDC(m); u.ReleaseDC(h,dc); return Image.frombuffer('RGB',(w,H),buf.raw,'raw','BGRX',0,1)
from PIL import ImageChops,ImageStat
def quieta(h,mx=14):
    t=time.time(); a=cap(h); ok=0
    while time.time()-t<mx:
        time.sleep(.7); b=cap(h); k=b.width/960; z=tuple(int(v*k) for v in(230,200,850,900))
        d=ImageStat.Stat(ImageChops.difference(a.crop(z),b.crop(z)).convert('L')).mean[0]; a=b
        ok=ok+1 if d<.15 else 0
        if ok>=2: break
    print('espera %.1fs dif %.2f'%(time.time()-t,d),b.size); return b
def toma(E,N,R,nom,grid=100):
    lo,la=T.transform(E,N,direction='INVERSE')
    g.volar_a(lat=la,lon=lo,distancia_m=R); h=g.ge_hwnd(g.ge_process()['pid']); im=quieta(h)
    k=im.width/960; x0,y0,x1,y1=[int(v*k) for v in(206,87,958,1003)]
    im=im.crop((x0,y0,x1,y1)); W,H=im.size; mpp=2*R*math.tan(math.radians(30))/W
    c=math.radians(math.degrees(math.radians(lo-MC)*math.sin(math.radians(la))))
    def px(e,n):
        a,b=e-E,n-N; x=a*math.cos(c)+b*math.sin(c); y=-a*math.sin(c)+b*math.cos(c)
        return W/2+x/mpp,H/2-y/mpp
    S=2 if W<900 else 1
    im=im.resize((W*S,H*S)); d=ImageDraw.Draw(im,'RGBA'); P=lambda e,n:tuple(q*S for q in px(e,n))
    L=int(max(W,H)*mpp/2)
    for e in range((E-L)//grid*grid,E+L,grid):
        d.line([P(e,N-L),P(e,N+L)],fill=(0,255,255,130)); d.text((P(e,N)[0]+2,2),str(e%10000),fill='cyan',font_size=20)
    for n in range((N-L)//grid*grid,N+L,grid):
        d.line([P(E-L,n),P(E+L,n)],fill=(0,255,255,130)); d.text((2,P(E,n)[1]),str(n%10000),fill='cyan',font_size=20)
    d.line([P(*v) for v in V+V[:1]],fill=(255,0,0,200),width=1)
    im.save(nom,quality=88)
if __name__=='__main__':
    ring,_,_=leer(sys.argv[1]); T,zona=utm(ring); MC=int(zona[:-1])*6-183
    V=[T.transform(*map(float,q.split(',')[:2])) for q in ring.split()]
    R=float(sys.argv[3]); C=[tuple(int(float(v)) for v in a.split(',')) for a in sys.argv[4:]] or [tuple(int((min(v[i] for v in V)+max(v[i] for v in V))/2) for i in(0,1))]
    for i,(e,n) in enumerate(C): toma(e,n,R,f'{sys.argv[2]}{i+1}.jpg'); print(f'{sys.argv[2]}{i+1}.jpg',e,n,zona)
