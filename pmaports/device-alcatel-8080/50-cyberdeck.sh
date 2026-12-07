#!/bin/sh
# Alcatel 8080 — arreglos del hito 1, se ejecuta solo (run_hooks /hooks en init_2nd).
# 1) Frenar el watchdog MTK: LK lo deja corriendo (31 s) y en la shell nadie lo alimenta.
#    Abrir /dev/watchdog y escribir 'V' = magic-close → se detiene (nowayout=0). Verificado.
[ -e /dev/watchdog ] && printf 'V' > /dev/watchdog 2>/dev/null
# 2) Red USB por el gadget g_cdc ya presente: pmOS no la levanta porque busca el gadget
#    configfs (ocupado por g_cdc). Repetimos a mano la rama usb0 de start_unudhcpd.
if [ -e /sys/class/net/usb0 ] && ! pidof unudhcpd >/dev/null 2>&1; then
    ifconfig usb0 172.16.42.1 up 2>/dev/null
    unudhcpd -i usb0 -s 172.16.42.1 -c 172.16.42.2 &
fi
