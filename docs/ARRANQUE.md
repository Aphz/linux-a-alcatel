# Cómo arranca Linux en la 8080

<p align="center"><img src="img/arranque.svg" alt="Cadena de arranque: preloader, LK, partición recovery, kernel 7.3, initramfs, gancho y shell" width="100%"></p>

La tablet trae un bootloader bloqueado y pensado para Android 5. No hay fastboot ni manera de cambiar el LK, así que todo el port se acomoda a lo que el bootloader ya hace. Casi cada decisión de abajo salió de algo que falló antes.

## Por qué en recovery

Linux se graba en la partición `recovery` y Android sigue en `boot`. Con eso:

- un arranque normal va a Android, como siempre;
- `adb reboot recovery` entra a Linux;
- si la imagen de Linux falla, la tablet no queda inservible: basta con reiniciar.

## LK no sabe de device tree

El LK de MediaTek de esta placa se escribió para un kernel 3.10 sin device tree. Al kernel le entrega todo por **ATAG**: memoria, initrd y la línea de comandos de fábrica (`root=/dev/ram`, `vmalloc=496M`, `lcm=1-rm68200_txd_wxga_pixi3`, `vram=27262976`, etc.).

El kernel mainline necesita un device tree. La solución es la que usa el Fire 7 2015, que tiene el mismo SoC:

- el DTB va **anexado al final del zImage**;
- el kernel trae `ARM_ATAG_DTB_COMPAT` y `ARM_ATAG_DTB_COMPAT_CMDLINE_EXTEND`, así que al descomprimirse mezcla los ATAG con el DTB;
- en la mezcla, los ATAG pisan la memoria, el initrd y la línea de comandos, y lo que dejamos en `/chosen` queda solo de respaldo.

## Las cabeceras MTK

El LK espera que el kernel y el ramdisk traigan cada uno una cabecera MediaTek de 512 bytes (`KERNEL` y `RECOVERY`). Al cargarlos **quita una**. Si el componente trae dos, la segunda llega al kernel como basura.

Eso pasó en una prueba. `boot-deploy` de postmarketOS ya había dejado el initramfs con su cabecera, y al armar la imagen se le agregó otra. El kernel no encontraba el initramfs (`Initramfs unpacking failed: invalid magic`), se quedaba sin `init` y el watchdog lo reiniciaba. Por eso [`armar_imagen.sh`](../scripts/armar_imagen.sh) quita la cabecera previa y revisa el formato antes de poner la suya.

Formato del `boot.img`: página de 2048 bytes, base `0x80000000`, kernel en `+0x8000`, ramdisk en `+0x04000000`, tags en `+0x100`. Debe pesar 16 MB como máximo, que es lo que mide la partición.

## El gancho del initramfs

Sin rootfs en la eMMC, postmarketOS se queda en su shell de depuración dentro del initramfs. Ahí aparecían dos problemas, y los dos se resolvieron con un gancho ([`50-cyberdeck.sh`](../pmaports/device-alcatel-8080/50-cyberdeck.sh)) que el initramfs corre antes de abrir la shell:

1. **Watchdog.** El LK deja corriendo el watchdog de MediaTek con 31 segundos de plazo, y en la shell nadie lo alimenta, así que la tablet se reiniciaba sola. El gancho lo apaga con un *magic close*: `printf V > /dev/watchdog`.
2. **Red USB.** El kernel base trae incrustado el gadget `g_cdc` (red ECM y serie ACM), que toma el controlador USB antes que el gadget configfs de postmarketOS. Por eso `unudhcpd` nunca arrancaba. El gancho levanta `usb0` en `172.16.42.1` y lanza `unudhcpd` a mano, y tu máquina recibe `172.16.42.2` sola.

Se usa ECM y no RNDIS porque macOS no trae RNDIS.

## Las salidas

- **Red:** telnet a `172.16.42.1`.
- **Serie USB:** `ttyGS0`, que aparece como `cu.usbmodem…` en el Mac. Apenas arranca el gadget llegan los primeros 512 bytes del log del kernel; sirvió para diagnosticar cuando no había ninguna otra salida.
- **Pantalla:** se queda en el logo del bootloader o en negro. Con el device tree seguro, Linux no maneja el panel. Ver [PANEL.md](PANEL.md).

## Parámetros que importan

| Parámetro | Para qué |
|---|---|
| `clk_ignore_unused`, `pd_ignore_unused` | que el kernel no apague relojes ni dominios que dejó encendidos el bootloader |
| `regulator_ignore_unused` | que no corte a los 30 s reguladores que cree sin uso |
| `console=ttyGS0,115200` | log por el serie USB |
| `pmos.debug-shell` | entrar directo a la shell del initramfs |
