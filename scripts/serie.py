#!/usr/bin/env python3
"""Shell de depuración de postmarketOS por el serie USB (ttyGS0) de la Alcatel 8080.
La consola la leen dos procesos: algunas líneas se pierden. Por eso cada comando se manda
con marca de fin y se reintenta hasta que la marca vuelve.
Uso: python3 -I serie.py 'comando' [seg_por_intento] [intentos]"""
import os, sys, termios, time, select, glob, re

# Puerto(s) que hay que ignorar: en macOS el preloader de MediaTek también aparece como
# /dev/cu.usbmodem*. Edita IGNORAR con el sufijo de ese puerto (o déjalo vacío); también se
# puede pasar por la variable de entorno SERIE_IGNORAR.
IGNORAR = os.environ.get('SERIE_IGNORAR', '')
ports = [p for p in sorted(glob.glob('/dev/cu.usbmodem*')) if not (IGNORAR and p.endswith(IGNORAR))]
if not ports:
    sys.exit('No hay puerto serie USB de Linux (¿la tablet está en Linux?)')
fd = os.open(ports[-1], os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
# Modo raw: sin eco/ICANON ni traducción CR/NL, para que la captura sea fiable.
try:
    a = termios.tcgetattr(fd)
    a[0] &= ~(termios.ICRNL | termios.INLCR | termios.IGNCR)   # iflag
    a[1] &= ~termios.OPOST                                     # oflag
    a[3] &= ~(termios.ECHO | termios.ICANON)                   # lflag
    termios.tcsetattr(fd, termios.TCSANOW, a)
except Exception:
    pass

def leer(hasta, t):
    buf, fin = b'', time.time() + t
    while time.time() < fin:
        r, _, _ = select.select([fd], [], [], 0.2)
        if r:
            try:
                buf += os.read(fd, 65536)
            except BlockingIOError:
                pass
            if hasta in buf:
                break
    return buf

cmd = sys.argv[1]
t = float(sys.argv[2]) if len(sys.argv) > 2 else 6
n = int(sys.argv[3]) if len(sys.argv) > 3 else 6
# El comando se ESCRIBE UNA sola vez (no es idempotente reenviarlo: reboot/rm/dd/escrituras).
# Luego solo se RELEE hasta ver la marca de fin, repartido en n ventanas de t segundos.
leer(b'\0', 0.3)
tag = '__F%d__' % (int(time.time()) % 1000000)
payload = ("%s; echo %s''%s\n" % (cmd, tag[:3], tag[3:])).encode()   # la marca no aparece entera en el eco
# Escribir TODO el comando (os.write en O_NONBLOCK puede escribir parcial): si no, quedaría cortado.
while payload:
    try:
        payload = payload[os.write(fd, payload):]
    except BlockingIOError:
        time.sleep(0.05)
out = b''
for _ in range(n):
    out += leer(tag.encode(), t)
    if tag.encode() in out:
        break
out = out.decode('utf-8', 'replace').replace('\r', '')
if tag in out:
    out = re.sub(r'\x1b\[[0-9;?]*[a-zA-Z]', '', out.split(tag)[0])
    lines = out.split('\n')
    if lines and cmd in lines[0]:
        lines = lines[1:]
    sys.stdout.write('\n'.join(lines))
    sys.exit(0)
sys.exit('sin respuesta tras %d intentos (el comando se envió una sola vez)' % n)
