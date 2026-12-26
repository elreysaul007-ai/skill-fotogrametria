"""Control minimo de Google Earth Pro para los scripts de esta skill (Windows). No necesita ningun servidor MCP."""
import ctypes, json, os, re, subprocess, tempfile, time
import ctypes.wintypes as wt

OUT = os.path.join(tempfile.gettempdir(), "skill_fotogrametria_ge")
os.makedirs(OUT, exist_ok=True)
CAM = os.path.join(OUT, "claude_camara.kml")
CAM_LINK = os.path.join(OUT, "claude_camara_enlace.kml")
STATE = os.path.join(OUT, "estado.json")
GE_EXE_CANDIDATES = [os.path.join(os.environ[v], "Google", "Google Earth Pro", "client", "googleearth.exe")
                     for v in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432") if os.environ.get(v)]
user32 = ctypes.windll.user32
try: user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception: pass


def ge_exe() -> str | None:
    for p in GE_EXE_CANDIDATES:
        if os.path.exists(p):
            return p
    try:
        out = subprocess.run(["cmd", "/c", "ftype", "GoogleEarth.kmlfile"], capture_output=True, text=True).stdout
        m = re.search(r'"([^"]+googleearth\.exe)"', out, re.I)
        if m and os.path.exists(m.group(1)):
            return m.group(1)
    except Exception:
        pass
    return None


def ge_process() -> dict | None:
    """PID y hora de inicio de googleearth.exe (o None)."""
    ps = ("Get-Process googleearth -ErrorAction SilentlyContinue | Select-Object -First 1 "
          "| ForEach-Object { '{0}|{1}' -f $_.Id, $_.StartTime.ToString('o') }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                         creationflags=0x08000000).stdout.strip()
    if not out:
        return None
    pid, start = out.split("|", 1)
    return {"pid": int(pid), "inicio": start}


def load_json(path: str, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path: str, data) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def open_in_ge(path: str) -> None:
    exe = ge_exe()
    if not exe:
        raise RuntimeError("No encontre googleearth.exe (Google Earth Pro no instalado).")
    subprocess.Popen([exe, path], close_fds=True, creationflags=0x00000008)  # DETACHED_PROCESS


def write_cam(look: str = "") -> None:
    tmp = CAM + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">'
                f"{'<NetworkLinkControl>' + look + '</NetworkLinkControl>' if look else ''}"
                "<Document><name>Camara</name></Document></kml>\n")
    os.replace(tmp, CAM)


def mover_camara(look: str) -> None:
    """Mueve la camara con un NetworkLink propio que se abre una sola vez por sesion de Google Earth.

    Reabrir un mismo KML hace que Google Earth pregunte si lo recarga; refrescar un enlace, no.
    Tras el vuelo se quita el LookAt para que el usuario pueda mover la camara libremente.
    """
    write_cam(look)
    proc = ge_process()
    st = load_json(STATE, {})
    espera = 2.5
    if not proc or st.get("camara_cargada_en") != proc["inicio"]:
        href = "file:///" + CAM.replace("\\", "/")
        with open(CAM_LINK, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">'
                    "<NetworkLink><name>Claude (camara)</name><open>0</open><refreshVisibility>0</refreshVisibility>"
                    f"<flyToView>1</flyToView><Link><href>{href}</href><refreshMode>onInterval</refreshMode>"
                    "<refreshInterval>1</refreshInterval></Link></NetworkLink></kml>\n")
        open_in_ge(CAM_LINK)
        st["camara_cargada_en"] = proc["inicio"] if proc else None
        save_json(STATE, st)
        espera = 5
    time.sleep(espera)
    write_cam()


def ge_hwnd(pid: int | None) -> int | None:
    found: list[int] = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _):
        if not user32.IsWindowVisible(h):
            return True
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if pid and p.value != pid:
            return True
        buf = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, buf, 256)
        if "Google Earth" in buf.value:
            found.append(h)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else None


def volar_a(lat, lon, distancia_m=1500):
    mover_camara(f"<LookAt><longitude>{lon:.8f}</longitude><latitude>{lat:.8f}</latitude><altitude>0</altitude>"
                 f"<heading>0</heading><tilt>0</tilt><range>{distancia_m}</range><altitudeMode>relativeToGround</altitudeMode></LookAt>")
