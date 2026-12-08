#!/usr/bin/env python3
"""Tras arrancar el kernel de panel: lee por red los registros DSI/PLL que dejó mainline y los
compara con el volcado de Android. Si algo no calza, apaga la salida (fb0/blank) al tiro.
Solo lectura de registros (devmem2 sin valor = leer). Uso: python3 -I verificar_panel.py"""
import os, re, socket, sys, time

IP = "172.16.42.1"
DEVMEM = os.environ.get("DEVMEM2", os.path.join(os.path.dirname(os.path.abspath(__file__)), "devmem2"))  # devmem2 de Alpine armv7
DSI, PHY = 0x1400C000, 0x10010000
ESPERADO = {  # dirección: (nombre, valor Android, máscara a comparar)
    DSI + 0x14: ("MODE_CTRL", 0x3, 0x3),
    DSI + 0x18: ("TXRX_CTRL", 0x0001003C, 0x1003C),
    DSI + 0x1C: ("PSCTRL", 0x00030960, 0x33FFF),
    DSI + 0x20: ("VSA_NL", 4, 0xFFF), DSI + 0x24: ("VBP_NL", 8, 0xFFF),
    DSI + 0x28: ("VFP_NL", 8, 0xFFF), DSI + 0x2C: ("VACT_NL", 1280, 0xFFF),
    DSI + 0x50: ("HSA_WC", 0, 0xFFF), DSI + 0x54: ("HBP_WC", 400, 0xFFF), DSI + 0x58: ("HFP_WC", 60, 0xFFF),
    DSI + 0x110: ("TIMECON0", 0x0F080404, ~0), DSI + 0x114: ("TIMECON1", 0x18140610, ~0),
    DSI + 0x118: ("TIMECON2", 0x0F160000, ~0), DSI + 0x11C: ("TIMECON3", 0x00081803, ~0),
    PHY + 0x50: ("PLL_CON0 txdiv0+EN", 0x9, 0x19),
    # PCW: mainline da 0x44ec62ef (+4,5 ppm, bajo la tolerancia del cristal); se acepta solo ese valor o el de Android
    PHY + 0x58: ("PLL_CON2 pcw", 0x44EC4EC4, ~0),
}
PCW_MAINLINE = 0x44EC62EF


def esperar_red(t=120):
    fin = time.time() + t
    while time.time() < fin:
        try:
            return socket.create_connection((IP, 23), 2)
        except OSError:
            time.sleep(1)
    sys.exit("sin red con la tablet (172.16.42.1:23)")


def cmd(s, c, t=2.0):
    s.sendall(c.encode() + b"\n")
    s.settimeout(0.3); b = b""; fin = time.time() + t
    while time.time() < fin:
        try:
            b += s.recv(65536)
        except socket.timeout:
            pass
    return re.sub(rb"\xff[\xfb-\xfe].|\x1b\[[0-9;?]*[a-zA-Z]", b"", b).decode("utf-8", "replace")


def apagar(s, motivo):
    print("CORTE:", motivo)
    print(cmd(s, "for f in /sys/class/graphics/fb*/blank; do echo 1 > $f; done; cat /sys/class/graphics/fb0/blank"))
    sys.exit(1)


def main():
    t0 = time.time()
    s = esperar_red()
    if "--encender" in sys.argv:  # tras un corte: volver a mostrar y leer de inmediato
        cmd(s, "echo 0 > /sys/class/graphics/fb0/blank", 1)
    print(f"red arriba en {time.time()-t0:.0f}s")
    cmd(s, "mkdir -p /tmp/h; cd /tmp/h; nc -l -p 9002 > devmem2 &", 1.5)
    with socket.create_connection((IP, 9002), 5) as d, open(DEVMEM, "rb") as f:
        d.sendall(f.read())
    time.sleep(1)
    cmd(s, "pkill nc; cp /tmp/h/devmem2 /tmp/h/dm; chmod +x /tmp/h/dm", 1)  # nc deja devmem2 abierto (Text file busy)
    malos = []
    for a, (n, v, m) in ESPERADO.items():
        out = cmd(s, f"/tmp/h/dm 0x{a:08x} w", 1.2)
        g = re.search(r"Read at address.*?:\s*0x([0-9A-Fa-f]+)", out)
        if not g:
            apagar(s, f"no pude leer {n}: {out[-200:]!r}")
        r = int(g.group(1), 16)
        ok = (r & m) == (v & m) or (n.startswith("PLL_CON2") and r == PCW_MAINLINE)
        print(f"{n:20} leído={r:#010x} android={v:#010x} {'OK' if ok else 'DIFIERE'}")
        if not ok:
            malos.append(n)
    if malos:
        apagar(s, "difieren " + ", ".join(malos))
    print(f"TODO CALZA ({time.time()-t0:.0f}s desde que hubo red). Panel sigue encendido.")


if __name__ == "__main__":
    main()
