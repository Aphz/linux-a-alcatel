#!/usr/bin/env python3
"""Generador de las gráficas «Deck de campo» de linux-a-alcatel.
Escribe SVG autocontenidos en docs/img/. Uso: python3 gen.py <ruta-repo>
"""
import math, random, sys, os
from xml.sax.saxutils import escape

REPO = sys.argv[1]
OUT = os.path.join(REPO, "docs", "img")
os.makedirs(OUT, exist_ok=True)

# ---------- paleta ----------
BG = "#15130F"; PANEL = "#1F1C17"; RAISED = "#2A261F"; LINE = "#3D362C"; GRID = "#2A261F"
TXT = "#EDE6D6"; TXT2 = "#A89F8C"; TXT3 = "#8A8272"
AMBER = "#F2A33A"; GREEN = "#A3C46B"; RED = "#E5533D"; BLUE = "#5DA9C9"
ST = {"ok": (GREEN, "funciona"), "pend": (AMBER, "pendiente"), "no": (RED, "no funciona")}

MONO = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"

WARN = []

def est(s, size, mono, weight=400):
    if mono:
        return len(s) * 0.602 * size
    return len(s) * (0.575 if weight >= 500 else 0.56) * size

def T(x, y, s, size=15, fill=TXT, mono=False, weight=400, anchor=None, max_w=None, extra=""):
    w = est(s, size, mono, weight)
    if max_w is not None and w > max_w:
        WARN.append(f"ANCHO: '{s}' est {w:.0f} > {max_w}")
    a = f' text-anchor="{anchor}"' if anchor else ""
    wt = f' font-weight="{weight}"' if weight != 400 else ""
    cls = "m" if mono else "s"
    return (f'<text class="{cls}" x="{x}" y="{y}" font-size="{size}" fill="{fill}"{wt}{a}{extra}>'
            f'{escape(s)}</text>')

def bevel_pts(x, y, w, h, c=8, corners=("tl", "br")):
    p = []
    p += [(x, y + c), (x + c, y)] if "tl" in corners else [(x, y)]
    p += [(x + w - c, y), (x + w, y + c)] if "tr" in corners else [(x + w, y)]
    p += [(x + w, y + h - c), (x + w - c, y + h)] if "br" in corners else [(x + w, y + h)]
    p += [(x + c, y + h), (x, y + h - c)] if "bl" in corners else [(x, y + h)]
    return " ".join(f"{a:g},{b:g}" for a, b in p)

def bevel(x, y, w, h, c=8, corners=("tl", "br"), fill=PANEL, stroke=LINE, sw=1, extra=""):
    f = fill if fill else "none"
    return (f'<polygon points="{bevel_pts(x, y, w, h, c, corners)}" fill="{f}" stroke="{stroke}" '
            f'stroke-width="{sw}" stroke-linejoin="miter"{extra}/>')

def tag(x_end, y, status, w=120):
    """Etiqueta de estado: marco biselado de línea fina, cuadro de color y texto mono."""
    col, word = ST[status]
    x = x_end - w
    s = bevel(x, y, w, 24, 4, fill=None)
    s += f'<rect x="{x+10}" y="{y+8}" width="8" height="8" fill="{col}"/>'
    s += T(x + 26, y + 17, word, 13, TXT2, mono=True, max_w=w - 32)
    return s

def regmarks(W, H, i=16, L=16):
    d = (f"M{i} {i+L}V{i}H{i+L} M{W-i-L} {i}H{W-i}V{i+L} "
         f"M{W-i} {H-i-L}V{H-i}H{W-i-L} M{i+L} {H-i}H{i}V{H-i-L}")
    return f'<path d="{d}" fill="none" stroke="{TXT3}" stroke-width="1"/>'

def head(W, H, title, desc, extra_defs=""):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title>
<desc id="d">{escape(desc)}</desc>
<defs>
<style>
.m{{font-family:{MONO};font-variant-numeric:tabular-nums}}
.s{{font-family:{SANS};font-variant-numeric:tabular-nums}}
</style>
<pattern id="grilla" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="{GRID}" stroke-width="1"/></pattern>
{extra_defs}
</defs>
<rect width="{W}" height="{H}" fill="{BG}"/>
<rect width="{W}" height="{H}" fill="url(#grilla)" opacity="0.55"/>
{regmarks(W, H)}
'''

def sheet_header(W, title, sub, hoja):
    s = T(48, 60, title, 28, TXT, weight=500, max_w=W - 300)
    s += T(48, 88, sub, 15, TXT2, max_w=W - 96)
    s += T(W - 48, 56, hoja, 13, TXT3, mono=True, anchor="end")
    s += f'<path d="M48 108H{W-48}" stroke="{LINE}" stroke-width="1"/>'
    return s

def arrow(x1, y1, x2, y2, col=AMBER, sw=1.5, dashed=False):
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    hx, hy = x2 - ux * 8, y2 - uy * 8
    px, py = -uy * 4, ux * 4
    da = ' stroke-dasharray="4 4"' if dashed else ""
    s = f'<path d="M{x1} {y1}L{hx:g} {hy:g}" stroke="{col}" stroke-width="{sw}" fill="none"{da}/>'
    s += f'<polygon points="{x2},{y2} {hx+px:g},{hy+py:g} {hx-px:g},{hy-py:g}" fill="{col}"/>'
    return s

# ---------- íconos (caja 24, se dibujan a 20 px con trazo efectivo 1,5) ----------
ICONS = {
    "boot": "M3 7L7 3H21V17L17 21H3Z M10 8L15 12L10 16",
    "shell": "M2 4H22V20H2Z M6 9L9 12L6 15 M11 16H17",
    "serial": "M3 7H21L18 15H6Z M8 11H9 M11.5 11H12.5 M15 11H16 M12 15V22",
    "net": "M10 2H14V6H10Z M3 17H7V21H3Z M17 17H21V21H17Z M12 6V12 M5 17V12H19V17",
    "watchdog": "M6 3H18 M6 21H18 M7 3L12 12L7 21 M17 3L12 12L17 21",
    "usb": "M12 21V4 M9 7L12 3L15 7 M12 15L6 11V8 M12 18L18 14V11 M4 5H8V8H4Z M16 8H20V11H16Z",
    "gpu": "M6 6H18V18H6Z M10 10H14V14H10Z M9 2V6 M15 2V6 M9 18V22 M15 18V22 M2 9H6 M2 15H6 M18 9H22 M18 15H22",
    "touch": "M3 8V3H8 M16 3H21V8 M21 16V21H16 M8 21H3V16 M12 7V17 M7 12H17",
    "display": "M2 4H22V17H2Z M8 21H16 M12 17V21",
    "backlight": "M9 9H15V15H9Z M12 2V5 M12 19V22 M2 12H5 M19 12H22 M5 5L7 7 M19 5L17 7 M5 19L7 17 M19 19L17 17",
    "emmc": "M8 2H20V22H4V6Z M9 6V9 M12 6V9 M15 6V9",
    "wifi": "M12 11V22 M8 22H16 M10 7H14V11H10Z M7 4L5 9L7 14 M17 4L19 9L17 14 M4 2L2 9L4 16 M20 2L22 9L20 16",
}

def icon(name, x, y, size=20, col=TXT2):
    k = size / 24
    return (f'<g transform="translate({x} {y}) scale({k:g})"><path d="{ICONS[name]}" fill="none" '
            f'stroke="{col}" stroke-width="{1.5/k:g}" stroke-linecap="square" stroke-linejoin="miter"/></g>')

def write(name, svg):
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(svg)
    print("escrito", p, os.path.getsize(p), "bytes")

# =====================================================================
# 1. banner.svg
# =====================================================================
def contours():
    rnd = random.Random(8080)
    cx, cy = 1096, 236
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    out = []
    for k in range(1, 34):
        r = 18 + k * 22
        pts = []
        for i in range(0, 73):
            t = i / 72 * 2 * math.pi
            d = (0.16 * math.sin(2 * t + ph[0] + k * 0.035)
                 + 0.08 * math.sin(3 * t + ph[1] - k * 0.05)
                 + 0.04 * math.sin(5 * t + ph[2] + k * 0.08)
                 + 0.02 * math.sin(7 * t + ph[3]))
            rr = r * (1 + d)
            pts.append((cx + 1.45 * rr * math.cos(t), cy + rr * math.sin(t)))
        dstr = "M" + " L".join(f"{a:.1f} {b:.1f}" for a, b in pts) + "Z"
        idx = (k % 5 == 0)
        out.append(f'<path d="{dstr}" fill="none" stroke="{LINE}" stroke-width="{1.25 if idx else 1}" '
                   f'opacity="{0.9 if idx else 0.55}"/>')
    return "\n".join(out)

def banner():
    W, H = 1280, 400
    defs = (f'<linearGradient id="fundido" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0.38" stop-color="#000"/><stop offset="0.72" stop-color="#fff"/></linearGradient>'
            f'<mask id="mascara"><rect width="{W}" height="{H}" fill="url(#fundido)"/></mask>')
    s = head(W, H, "linux-a-alcatel",
             "Portada: nombre del proyecto, una línea que dice qué es y una tablet Alcatel Pixi 3 (10) "
             "que muestra en su pantalla el panel de estado del deck: kernel 7.3.0-cyberdeck, red USB "
             "172.16.42.1, watchdog frenado y panel sin tocar. Al fondo, curvas de nivel.", defs)
    s += f'<g mask="url(#mascara)">{contours()}</g>'

    # bloque de texto (a la izquierda, sobre espacio calmo)
    s += T(64, 168, "linux-a-alcatel", 56, TXT, mono=True, weight=500, max_w=820)
    s += T(64, 216, "Linux mainline para la Alcatel Pixi 3 (10),", 20, TXT2, max_w=640)
    s += T(64, 244, "base de un cyberdeck de campo que trabaja sin red", 20, TXT2, max_w=640)
    s += T(64, 292, "postmarketOS · Linux 7.3 mainline · Alcatel Pixi 3 (10) 8080 · MT8127", 14, TXT3,
           mono=True, max_w=840)

    # tablet (800×1280 escalada): pantalla 200×320
    bx, by, bw, bh = 980, 16, 228, 368
    sx, sy, sw_, sh = 994, 40, 200, 320
    s += bevel(bx, by, bw, bh, 16, ("tl", "tr", "br", "bl"), fill=PANEL, stroke=LINE)
    s += f'<rect x="{bx+bw}" y="96" width="3" height="40" fill="{LINE}"/>'
    s += f'<rect x="{bx+bw}" y="148" width="3" height="20" fill="{LINE}"/>'
    s += f'<rect x="1092" y="26" width="4" height="4" fill="{RAISED}" stroke="{LINE}" stroke-width="1"/>'
    s += f'<rect x="{sx}" y="{sy}" width="{sw_}" height="{sh}" fill="#100E0B" stroke="{LINE}" stroke-width="1"/>'
    # cota
    s += f'<path d="M960 {sy}H968 M964 {sy}V{sy+sh} M960 {sy+sh}H968" stroke="{TXT3}" stroke-width="1" fill="none"/>'
    s += (f'<text class="m" x="952" y="{sy+sh/2:g}" font-size="13" fill="{TXT3}" text-anchor="middle" '
          f'transform="rotate(-90 952 {sy+sh/2:g})">800 × 1280</text>')

    # interfaz del deck dentro de la pantalla
    cx0 = sx + 12; cw = sw_ - 24
    s += T(cx0, 64, "cyberdeck", 13, TXT, weight=500)
    s += T(sx + sw_ - 12, 64, "usb0", 13, TXT2, mono=True, anchor="end")
    s += f'<path d="M{cx0} 76H{cx0+cw}" stroke="{LINE}" stroke-width="1"/>'
    s += T(cx0, 96, "Estado del sistema", 13, TXT2, max_w=cw)
    rows = [("Kernel", "7.3.0-cyberdeck", GREEN), ("Red USB", "172.16.42.1", GREEN),
            ("Watchdog", "frenado", GREEN), ("Panel", "sin tocar", AMBER)]
    y = 108
    for lab, val, col in rows:
        s += bevel(cx0, y, cw, 48, 6, fill=PANEL, stroke=LINE)
        s += T(cx0 + 10, y + 19, lab, 13, TXT2, max_w=cw - 40)
        s += T(cx0 + 10, y + 38, val, 14, TXT, mono=True, max_w=cw - 20)
        s += f'<rect x="{cx0+cw-18}" y="{y+10}" width="8" height="8" fill="{col}"/>'
        y += 56
    # y = 332
    s += f'<path d="M{cx0} 336H{cx0+cw}" stroke="{LINE}" stroke-width="1"/>'
    s += T(cx0, 352, "~ #", 14, TXT2, mono=True)
    s += f'<rect x="{cx0+34}" y="341" width="8" height="14" fill="{AMBER}"/>'
    s += "</svg>\n"
    write("banner.svg", s)

# =====================================================================
# 2. estado.svg
# =====================================================================
def estado():
    W = 1100
    rows = [
        ("boot", "Arranque de Linux 7.3 desde recovery", "LK carga el boot.img de la partición recovery; Android sigue intacto en boot", "ok"),
        ("shell", "initramfs de postmarketOS y shell de depuración", "La shell de depuración de pmOS queda lista al terminar el arranque", "ok"),
        ("serial", "Consola por serie USB (ttyGS0)", "Gadget g_cdc del kernel: serie ACM con console=ttyGS0", "ok"),
        ("net", "Red USB automática", "usb0 172.16.42.1 → Mac 172.16.42.2 por ECM y DHCP; acceso por telnet", "ok"),
        ("watchdog", "Watchdog MTK (31 s) frenado por el gancho", "El gancho 50-cyberdeck escribe V en /dev/watchdog (magic-close)", "ok"),
        ("usb", "USB-serie, ACM y cámara USB (UVC)", "cp210x, ch341, ftdi, pl2303, ACM y UVC incluidos en el kernel", "ok"),
        ("gpu", "GPU Mali-450 (lima)", "El driver lima inicializa; falta probarla dibujando en pantalla", "ok"),
        ("touch", "Táctil Goodix GT9271, cargador bq24158 y acelerómetro BMA222E", "Nodos en el DTS con pines medidos en vivo; eventos táctiles, carga y gravedad verificados", "ok"),
        ("display", "Pantalla DSI y panel Raydium RM68200", "Registros de Android verificados 16/16; variante aparte, apagada por defecto", "ok"),
        ("backlight", "Retroiluminación", "Sin driver PWM: no existe /sys/class/backlight", "no"),
        ("emmc", "eMMC interna", "msdc0 no inicializa en mainline (card stuck being busy)", "no"),
        ("wifi", "Wi-Fi y Bluetooth internos (MT6627)", "El combo MT6627 no tiene driver mainline", "no"),
    ]
    n = {k: sum(1 for r in rows if r[3] == k) for k in ("ok", "pend", "no")}
    # alto
    y0 = 248; RH = 56; G = 8; GG = 24
    y = y0; pos = []
    prev = None
    for r in rows:
        if prev and prev != r[3]:
            y += GG - G
        pos.append(y); y += RH + G; prev = r[3]
    end = y - G
    H = end + 72
    s = head(W, H, "Estado del port",
             f"Tablero de estado de Linux 7.3 mainline en la Alcatel Pixi 3 (10) 8080: {n['ok']} frentes funcionan, "
             f"{n['pend']} pendientes y {n['no']} no funcionan. Cada fila tiene un ícono, el nombre, el detalle y su estado.")
    s += sheet_header(W, "Estado del port", "Qué funciona hoy en la Alcatel Pixi 3 (10) 8080 con Linux 7.3 mainline",
                      "hoja 1/4 · estado")
    # resumen: una sola barra apilada
    s += T(48, 148, "12 frentes revisados", 15, TXT, weight=500)
    s += T(1052, 148, "corte: diciembre 2026", 13, TXT3, mono=True, anchor="end")
    segs = [(k, col) for k, col in (("ok", GREEN), ("pend", AMBER), ("no", RED)) if n[k]]
    total = 1004 - 4 * (len(segs) - 1)
    x = 48; xs = {}
    for k, col in segs:
        ww = round(total * n[k] / len(rows)); xs[k] = x
        s += f'<rect x="{x}" y="164" width="{ww}" height="16" fill="{col}" opacity="0.85"/>'
        x += ww + 4
    def lab(x, n, word, anchor=None):
        ww = est(word, 14, True)
        if anchor == "end":
            o = T(x, 216, word, 14, TXT2, mono=True, anchor="end")
            o += T(x - round(ww) - 8, 216, n, 28, TXT, mono=True, weight=500, anchor="end")
            return o
        o = T(x, 216, n, 28, TXT, mono=True, weight=500)
        o += T(x + 26, 216, word, 14, TXT2, mono=True)
        return o
    if n["ok"]: s += lab(xs["ok"], str(n["ok"]), "funcionan")
    if n["pend"]: s += lab(xs["pend"], str(n["pend"]), "pendientes" if n["pend"] > 1 else "pendiente")
    if n["no"]: s += lab(1052, str(n["no"]), "no funcionan", "end")
    # filas
    for (ic, name, det, st), y in zip(rows, pos):
        s += bevel(48, y, 1004, RH, 8)
        s += icon(ic, 68, y + 18)
        s += T(104, y + 24, name, 15, TXT, weight=500, max_w=780)
        s += T(104, y + 44, det, 14, TXT2, max_w=780)
        s += tag(1036, y + 16, st)
    s += T(48, H - 40, "Detalle en docs/HARDWARE.md y docs/BITACORA.md", 13, TXT3, mono=True)
    s += "</svg>\n"
    write("estado.svg", s)

# =====================================================================
# 3. arranque.svg
# =====================================================================
def arranque():
    W, H = 1200, 768
    s = head(W, H, "Cadena de arranque",
             "Flujo de arranque: preloader, LK, partición recovery (boot.img con kernel zImage más DTB y "
             "ramdisk initramfs zstd), kernel 7.3 con ARM_ATAG_DTB_COMPAT, initramfs de postmarketOS, gancho "
             "50-cyberdeck que frena el watchdog y levanta usb0, y shell por ttyGS0 y telnet 172.16.42.1. "
             "Desde LK sale una rama a la partición boot con Android 5 y Magisk, intacta. Se entra a Linux con "
             "adb reboot recovery.")
    s += sheet_header(W, "Cadena de arranque", "Del preloader de MediaTek a la shell de postmarketOS, sin tocar Android",
                      "hoja 2/4 · arranque")
    CW, CH = 252, 196
    cols = [48, 332, 616, 900]
    R1, R2 = 236, 484
    inner = CW - 40

    def card(x, y, step, title, hl=False):
        o = bevel(x, y, CW, CH, 8, fill=PANEL, stroke=AMBER if hl else LINE, sw=1.5 if hl else 1)
        o += T(x + 20, y + 28, f"paso {step}", 13, TXT3, mono=True)
        o += T(x + 20, y + 54, title, 17, TXT, weight=500, max_w=inner)
        return o

    def lines(x, y, ls, start=84):
        o = ""
        for i, (txt, kind) in enumerate(ls):
            yy = y + start + 20 * i
            if kind == "m":
                o += T(x + 20, yy, txt, 13, TXT, mono=True, max_w=inner)
            else:
                o += T(x + 20, yy, txt, 14, TXT2, max_w=inner)
        return o

    # rama: partición boot
    bx, by = 332, 132
    s += bevel(bx, by, 536, 64, 8, fill=None, stroke=TXT3, extra=' stroke-dasharray="4 4"')
    s += T(bx + 20, by + 28, "Partición boot", 15, TXT, weight=500)
    s += T(bx + 20, by + 48, "Android 5 + Magisk, intacto; lo arranca un reinicio normal", 14, TXT2, max_w=496)
    s += f'<path d="M{bx+124} {R1}V{by+64}" stroke="{TXT3}" stroke-width="1.5" stroke-dasharray="4 4"/>'
    s += f'<polygon points="{bx+124},{by+64} {bx+120},{by+72} {bx+128},{by+72}" fill="{TXT3}"/>'
    s += T(bx + 136, 220, "modo normal", 13, TXT3, mono=True)

    # fila 1
    x = cols[0]; s += card(x, R1, 1, "Preloader")
    s += lines(x, R1, [("Primera etapa de MediaTek:", "s"), ("inicia la RAM y carga LK", "s")])
    s += T(x + 20, R1 + 176, "de fábrica", 13, TXT3, mono=True)

    x = cols[1]; s += card(x, R1, 2, "LK (Little Kernel)")
    s += lines(x, R1, [("Solo pasa ATAG, no entiende", "s"), ("device tree.", "s"),
                       ("Quita una cabecera MTK", "s"), ("de 512 B al copiar.", "s")])
    s += T(x + 20, R1 + 176, "de fábrica", 13, TXT3, mono=True)

    x = cols[2]; s += card(x, R1, 3, "Partición recovery", hl=True)
    s += T(x + 20, R1 + 84, "boot.img ≤ 16 MB", 13, TXT2, mono=True)
    for i, (hdr, sub) in enumerate((("KERNEL", "zImage + DTB anexado"), ("RECOVERY", "initramfs zstd"))):
        yy = R1 + 96 + i * 48
        s += bevel(x + 20, yy, inner, 40, 4, fill=RAISED, stroke=LINE)
        s += T(x + 32, yy + 17, hdr, 13, TXT, mono=True)
        s += T(x + 32, yy + 33, sub, 13, TXT2, max_w=inner - 24)

    x = cols[3]; s += card(x, R1, 4, "Kernel 7.3")
    s += lines(x, R1, [("ARM_ATAG_DTB_COMPAT", "m"), ("Los ATAG de LK pisan", "s"),
                       ("memoria, initrd y cmdline", "s"), ("del DTB anexado", "s")])

    # fila 2 (de derecha a izquierda)
    x = cols[3]; s += card(x, R2, 5, "initramfs de pmOS")
    s += lines(x, R2, [("Desempaca el initramfs zstd", "s"), ("y corre el init de", "s"),
                       ("postmarketOS, que lanza", "s"), ("los ganchos", "s")])

    x = cols[2]; s += card(x, R2, 6, "Gancho 50-cyberdeck")
    s += T(x + 20, R2 + 84, "Watchdog", 14, TXT2)
    s += T(x + 20, R2 + 104, "printf V > /dev/watchdog", 13, TXT, mono=True, max_w=inner)
    s += T(x + 20, R2 + 136, "Red USB", 14, TXT2)
    s += T(x + 20, R2 + 156, "usb0 172.16.42.1 + DHCP", 13, TXT, mono=True, max_w=inner)

    x = cols[1]; s += card(x, R2, 7, "Shell")
    for i, (k, v) in enumerate((("Serie", "ttyGS0"), ("Telnet", "172.16.42.1"), ("Mac", "172.16.42.2"))):
        yy = R2 + 84 + 24 * i
        s += T(x + 20, yy, k, 14, TXT2)
        s += T(x + 96, yy, v, 13, TXT, mono=True, max_w=inner - 76)
    s += f'<rect x="{x+20}" y="{R2+168}" width="8" height="8" fill="{GREEN}"/>'
    s += T(x + 36, R2 + 176, "lista para usar", 14, TXT2)

    # leyenda (col 1, fila 2)
    x = cols[0]
    s += T(x, R2 + 28, "Cómo leerlo", 15, TXT, weight=500)
    s += f'<path d="M{x} {R2+60}H{x+28}" stroke="{AMBER}" stroke-width="1.5"/>'
    s += T(x + 40, R2 + 65, "camino a Linux", 14, TXT2)
    s += f'<path d="M{x} {R2+92}H{x+28}" stroke="{TXT3}" stroke-width="1.5" stroke-dasharray="4 4"/>'
    s += T(x + 40, R2 + 97, "rama que no se toca", 14, TXT2)
    s += bevel(x, R2 + 116, 28, 16, 4, fill=None, stroke=AMBER, sw=1.5)
    s += T(x + 40, R2 + 129, "donde vive Linux", 14, TXT2)
    s += T(x + 40, R2 + 161, "de fábrica", 13, TXT3, mono=True)
    s += T(x + 132, R2 + 161, "no se modifica", 14, TXT2)

    # flechas
    ay = R1 + 96
    for i in range(3):
        s += arrow(cols[i] + CW + 4, ay, cols[i + 1] - 4, ay)
    s += arrow(cols[3] + CW // 2, R1 + CH + 4, cols[3] + CW // 2, R2 - 4)
    by2 = R2 + 96
    s += arrow(cols[3] - 4, by2, cols[2] + CW + 4, by2)
    s += arrow(cols[2] - 4, by2, cols[1] + CW + 4, by2)

    # nota al pie: tecla con el comando
    fy = 712
    s += bevel(48, fy, 188, 28, 4, fill=RAISED, stroke=LINE)
    s += T(60, fy + 19, "adb reboot recovery", 14, TXT, mono=True, max_w=168)
    s += T(252, fy + 19, "entra a Linux; un reinicio normal vuelve a Android desde boot", 15, TXT2, max_w=880)
    s += "</svg>\n"
    write("arranque.svg", s)

# =====================================================================
# 4. particiones.svg
# =====================================================================
def particiones():
    W, H = 1200, 580
    s = head(W, H, "Mapa de la eMMC",
             "Mapa de particiones de la eMMC de la Alcatel 8080, en orden y no a escala: preloader, lk en "
             "0x1D20000, boot en 0x1D80000 (16 MB, Android y Magisk), recovery en 0x2D80000 (16 MB, aquí vive "
             "Linux), logo en 0x4400000, custpack en 0x4780000, system en 0x44580000, cache en 0x9BD80000 y data "
             "en 0xABD80000. El respaldo propio de cada unidad, head.bin, va de 0 a 0x4780000 (71 MB).")
    s += sheet_header(W, "Mapa de la eMMC", "Dónde vive cada cosa en la memoria interna de la 8080 (firmware vE6G-0)",
                      "hoja 3/4 · particiones")
    s += T(48, 144, "eMMC interna, en orden físico", 15, TXT, weight=500)
    s += bevel(1052, 126, 100, 24, 4, fill=None)
    s += T(1102, 143, "no a escala", 13, TXT2, mono=True, anchor="middle")
    blocks = [
        ("preloader…", "0x0", None, ["+ nvram y", "firmware"], 116),
        ("lk", "0x1D20000", None, [], 100),
        ("boot", "0x1D80000", "16 MB", ["Android 5", "+ Magisk"], 160),
        ("recovery", "0x2D80000", "16 MB", ["postmarketOS"], 172),
        ("logo", "0x4400000", None, [], 96),
        ("custpack", "0x4780000", None, [], 104),
        ("system", "0x44580000", None, [], 108),
        ("cache", "0x9BD80000", None, [], 108),
        ("data", "0xABD80000", None, [], 108),
    ]
    x = 48; Y = 164; BH = 160
    xs = []
    for name, off, size, notes, w in blocks:
        hl = name == "recovery"
        xs.append((x, w))
        if hl:
            s += bevel(x, Y, w, BH, 8, fill=PANEL, stroke=AMBER, sw=1.5)
        else:
            s += bevel(x, Y, w, BH, 8)
        s += T(x + 10, Y + 28, name, 14, TXT, mono=True, max_w=w - 20)
        s += T(x + 10, Y + 52, off, 13, TXT2, mono=True, max_w=w - 20)
        if size:
            s += T(x + 10, Y + 72, size, 13, TXT2, mono=True)
        if hl:
            s += T(x + 10, Y + 112, "← Linux", 17, AMBER, weight=500)
            s += T(x + 10, Y + 132, notes[0], 13, TXT2, max_w=w - 20)
        else:
            for i, n in enumerate(notes):
                s += T(x + 10, Y + 112 + 20 * i, n, 13, TXT2, max_w=w - 20)
        x += w + 4
    assert x - 4 == 1152, x
    # corchete del respaldo: 0 … inicio de custpack
    xe = xs[4][0] + xs[4][1]
    s += f'<path d="M48 340V348H{xe}V340 M{(48+xe)//2} 348V356" fill="none" stroke="{TXT3}" stroke-width="1"/>'
    mono_txt = "head.bin = 0 … 0x4780000 (71 MB)"
    s += T(48, 384, mono_txt, 14, TXT, mono=True)
    s += T(48 + round(est(mono_txt, 14, True)) + 12, 384, "es el respaldo propio de cada unidad", 15, TXT2)
    # paneles de detalle
    panels = [
        ("Recovery: aquí vive Linux", ["Se graba el boot.img de postmarketOS", "(≤ 16 MB). Para volver atrás se",
                                       "reescribe recovery_raw.img."]),
        ("Boot: Android intacto", ["Android 5 + Magisk sigue en su", "partición y arranca como siempre."]),
        ("Offsets de la GPT", ["Medidos en la 8080, firmware vE6G-0.", "Confírmalos con mtk printgpt en",
                               "tu unidad antes de grabar."]),
    ]
    for i, (t, ls) in enumerate(panels):
        px = 48 + i * 376
        s += bevel(px, 420, 352, 112, 8)
        s += T(px + 20, 452, t, 15, TXT, weight=500, max_w=312)
        for j, l in enumerate(ls):
            s += T(px + 20, 478 + 20 * j, l, 14, TXT2, max_w=312)
    s += "</svg>\n"
    write("particiones.svg", s)

# =====================================================================
# 5. hardware.svg
# =====================================================================
def hardware():
    W, H = 1100, 680
    left = [("Panel", "Raydium RM68200", "MIPI-DSI · 4 lanes", "ok"),
            ("Táctil", "Goodix GT9271", "i2c-1 · 0x5d · INT 30, RST 25", "ok"),
            ("Cargador", "TI bq24158", "i2c-1 · 0x6a", "ok"),
            ("Acelerómetro", "Bosch BMA222E", "i2c-2 · 0x18", "ok"),
            ("PMIC", "MT6323", "pwrap · teclas, RTC, auxadc", "ok")]
    right = [("USB OTG", "MUSB", "gadget ECM + ACM", "ok"),
             ("GPU", "Mali-450", "lima", "ok"),
             ("Watchdog", "TOPRGU (mtk-wdt)", "31 s · frenado por el gancho", "ok"),
             ("eMMC", "msdc0", "no inicializa en mainline", "no"),
             ("Wi-Fi/BT/FM/GPS", "MT6627", "sin driver mainline", "no")]
    s = head(W, H, "Mapa de hardware",
             "Diagrama de bloques: el SoC MediaTek MT8127 (4× Cortex-A7, 1 GB) al centro y diez periféricos "
             "conectados. Funcionan: táctil Goodix GT9271, cargador TI bq24158, acelerómetro BMA222E, "
             "panel Raydium RM68200 por MIPI-DSI, USB OTG MUSB, GPU Mali-450 con lima, PMIC MT6323 y watchdog TOPRGU. No funcionan: "
             "eMMC (msdc0) y el combo Wi-Fi/BT/FM/GPS MT6627.")
    s += sheet_header(W, "Mapa de hardware", "Periféricos de la 8080 alrededor del SoC, con su bus y su estado en Linux 7.3",
                      "hoja 4/4 · hardware")
    CW, CH = 312, 80
    LX, RX = 48, 740
    ys = [132 + 92 * i for i in range(5)]
    chip = (456, 236, 188, 240)
    cx, cy, cw, ch = chip
    pins = [276, 316, 356, 396, 436]

    def card(x, y, name, model, bus, st):
        o = bevel(x, y, CW, CH, 8)
        o += T(x + 16, y + 28, name, 15, TXT, weight=500, max_w=CW - 16 - 16 - 120 - 12)
        o += tag(x + CW - 16, y + 12, st)
        o += T(x + 16, y + 52, model, 14, TXT, mono=True, max_w=CW - 32)
        o += T(x + 16, y + 70, bus, 13, TXT2, mono=True, max_w=CW - 32)
        return o

    for i, (item, y) in enumerate(zip(left, ys)):
        my = y + CH // 2; p = pins[i]
        ex = {0: 416, 1: 392, 2: 404, 3: 392, 4: 416}[i]
        s += f'<path d="M{LX+CW} {my}H{ex}V{p}H{cx}" fill="none" stroke="{TXT3}" stroke-width="1.5"/>'
        s += f'<rect x="{cx-4}" y="{p-2}" width="4" height="4" fill="{TXT2}"/>'
        s += card(LX, y, *item)
    for i, (item, y) in enumerate(zip(right, ys)):
        my = y + CH // 2; p = pins[i]
        ex = {0: 684, 1: 708, 2: 696, 3: 708, 4: 684}[i]
        s += f'<path d="M{RX} {my}H{ex}V{p}H{cx+cw}" fill="none" stroke="{TXT3}" stroke-width="1.5"/>'
        s += f'<rect x="{cx+cw}" y="{p-2}" width="4" height="4" fill="{TXT2}"/>'
        s += card(RX, y, *item)

    # chip (el momento de la hoja)
    tick = ""
    for k in range(cx + 18, cx + cw - 10, 16):
        tick += f"M{k} {cy-8}V{cy} M{k} {cy+ch}V{cy+ch+8} "
    for k in range(cy + 20, cy + ch - 10, 16):
        if k not in pins:
            tick += f"M{cx-8} {k}H{cx} M{cx+cw} {k}H{cx+cw+8} "
    s += f'<path d="{tick}" stroke="{LINE}" stroke-width="2"/>'
    s += bevel(cx, cy, cw, ch, 16, ("tl",), fill=RAISED, stroke=AMBER, sw=1.5)
    s += bevel(cx + 20, cy + 32, cw - 40, ch - 64, 8, ("tl",), fill=None, stroke=LINE)
    s += f'<rect x="{cx+12}" y="{cy+ch-20}" width="8" height="8" fill="{LINE}"/>'
    mx = cx + cw // 2
    s += T(mx, 300, "SoC MediaTek", 13, TXT2, anchor="middle")
    s += T(mx, 344, "MT8127", 32, AMBER, mono=True, weight=500, anchor="middle", max_w=cw - 48)
    s += T(mx, 376, "4× Cortex-A7", 15, TXT, anchor="middle")
    s += T(mx, 400, "1 GB · ARMv7", 13, TXT2, mono=True, anchor="middle")

    # leyenda
    s += f'<path d="M48 604H1052" stroke="{LINE}" stroke-width="1"/>'
    lx = 48
    cnt = {k: sum(1 for c in left + right if c[3] == k) for k in ("ok", "pend", "no")}
    for st, n in ((k, v) for k, v in cnt.items() if v):
        col, word = ST[st]
        s += f'<rect x="{lx}" y="626" width="8" height="8" fill="{col}"/>'
        txt = f"{word} · {n}"
        s += T(lx + 16, 635, txt, 13, TXT2, mono=True)
        lx += 16 + round(est(txt, 13, True)) + 32
    s += T(1052, 635, "Las líneas son el bus físico; el cuadro indica el estado en Linux 7.3", 14, TXT2,
           anchor="end", max_w=600)
    s += "</svg>\n"
    write("hardware.svg", s)

# =====================================================================
# 6. paleta.svg
# =====================================================================
def paleta():
    W, H = 920, 388
    s = head(W, H, "Paleta Deck de campo",
             "Muestra de la paleta Deck de campo: base de superficies y texto (fondo #15130F, panel #1F1C17, "
             "elevado #2A261F, línea #3D362C, texto #EDE6D6, secundario #A89F8C, tenue #8A8272) y colores de "
             "señal (ámbar #F2A33A, verde campo #A3C46B, rojo bengala #E5533D, azul radio #5DA9C9).")
    s += T(48, 56, "Paleta · Deck de campo", 20, TXT, weight=500)
    s += T(W - 48, 56, "docs/DISENO-VISUAL.md", 13, TXT3, mono=True, anchor="end")
    s += f'<path d="M48 72H{W-48}" stroke="{LINE}" stroke-width="1"/>'
    s += T(48, 100, "Base: superficies y texto", 14, TXT2)
    base = [("Fondo", BG), ("Panel", PANEL), ("Elevado", RAISED), ("Línea", LINE),
            ("Texto", TXT), ("Secundario", TXT2), ("Tenue", TXT3)]
    for i, (n, c) in enumerate(base):
        x = 48 + i * 120
        s += bevel(x, 112, 104, 56, 8, fill=c, stroke=LINE)
        s += T(x, 192, n, 14, TXT, max_w=104)
        s += T(x, 212, c, 13, TXT2, mono=True, max_w=104)
    s += T(48, 252, "Señal y estados", 14, TXT2)
    sig = [("Ámbar de señal", AMBER, "acento"), ("Verde campo", GREEN, "funciona"),
           ("Rojo bengala", RED, "no funciona"), ("Azul radio", BLUE, "información")]
    for i, (n, c, u) in enumerate(sig):
        x = 48 + i * 208
        s += bevel(x, 264, 196, 44, 8, fill=c, stroke=LINE)
        s += T(x, 332, n, 14, TXT, max_w=196)
        s += T(x, 352, f"{c} · {u}", 13, TXT2, mono=True, max_w=196)
    s += "</svg>\n"
    write("paleta.svg", s)

banner(); estado(); arranque(); particiones(); hardware(); paleta()
print("\n".join(WARN) if WARN else "sin avisos de ancho")
