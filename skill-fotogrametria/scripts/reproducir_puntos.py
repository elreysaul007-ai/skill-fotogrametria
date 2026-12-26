"""Reproduce la animacion en Google Earth (abierto) y guarda una hoja de cuadros para verificarla, sin tocar el raton.
Uso: python reproducir_puntos.py version duracion_s [cada_s=0.75]   (misma carpeta donde se corrio animar_puntos.py)"""
import sys,time,os,ctypes
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ge as g
from PIL import Image
from ctypes import wintypes as wt
u=ctypes.windll.user32; gd=ctypes.windll.gdi32
for f in(u.GetWindowDC,gd.CreateCompatibleDC,gd.CreateCompatibleBitmap,gd.SelectObject): f.restype=ctypes.c_void_p
def cap(h):
    r=wt.RECT(); u.GetWindowRect(h,ctypes.byref(r)); w,H=r.right-r.left,r.bottom-r.top
    dc=ctypes.c_void_p(u.GetWindowDC(h)); m=ctypes.c_void_p(gd.CreateCompatibleDC(dc)); b=ctypes.c_void_p(gd.CreateCompatibleBitmap(dc,w,H)); gd.SelectObject(m,b); u.PrintWindow(h,m,2)
    bi=(ctypes.c_uint32*10)(40,w,ctypes.c_uint32(-H).value,1|(32<<16),0,0,0,0,0,0); buf=ctypes.create_string_buffer(w*H*4); gd.GetDIBits(m,b,0,H,buf,bi,0)
    gd.DeleteObject(b); gd.DeleteDC(m); u.ReleaseDC(h,dc); return Image.frombuffer('RGB',(w,H),buf.raw,'raw','BGRX',0,1)
v,T=sys.argv[1],float(sys.argv[2]); P=float(sys.argv[3]) if len(sys.argv)>3 else .75
a=os.path.abspath('salida'); h=g.ge_hwnd(g.ge_process()['pid'])
g.open_in_ge(f'{a}\\capa_{v}.kml'); time.sleep(4); g.open_in_ge(f'{a}\\recorrido_{v}.kml'); t0=time.time(); f=[]
while len(f)*P<T: time.sleep(max(0,t0+len(f)*P-time.time())); f.append(cap(h))
f=[i.resize((280,int(i.height*280/i.width))) for i in f]; n=8; o=Image.new('RGB',(280*n,f[0].height*((len(f)+n-1)//n)))
for k,i in enumerate(f): o.paste(i,(k%n*280,k//n*f[0].height))
o.save(f'salida/hoja_{v}.jpg'); print(f'salida/hoja_{v}.jpg')
