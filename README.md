# linux-a-alcatel

Port propio de **postmarketOS / Linux mainline** para la tablet **Alcatel OneTouch Pixi 3 (10) Wi-Fi, modelo 8080** (SoC MediaTek **MT8127**, PMIC MT6323), una tablet que quedó pegada en Android 5.

> ## ⚠️ ADVERTENCIA: no uses la variante `panel-EXPERIMENTAL`
> `dts/mt8127-alcatel-8080-panel-EXPERIMENTAL.dts` (tubería DSI + driver `rm68200` con modo **800×1280 a 60 MHz ESTIMADO** y un parche que **salta la init DCS**) manejó el panel con **timings incorrectos** y dejó una **línea vertical persistente** en la pantalla de la unidad de pruebas (probable retención del LCD; si no se disipa, posible daño del driver de columna).
>
> **No la uses sin los timings reales del panel leídos del firmware de fábrica.**
> La variante por defecto, `dts/mt8127-alcatel-8080.dts`, es la **segura**: Linux no maneja el panel y solo reutiliza el framebuffer que deja el bootloader.

## Estado

| Pieza | Estado |
|---|---|
| Arranque de Linux 7.3 (kernel mainline, fork SED4906) desde la partición *recovery* | Funciona |
| initramfs de postmarketOS y shell de depuración | Funciona |
| Consola por serie USB (`ttyGS0`) | Funciona |
| Red USB (ECM, `usb0`, 172.16.42.1/2) | Funciona (con un gancho en el initramfs) |
| Watchdog MTK (reinicio a los 31 s) | Resuelto con un gancho en el initramfs |
| Framebuffer de LK vía `simple-framebuffer` | Se crea `fb0` 800×1280, pero **la pantalla no muestra imagen** tras el splash |
| GPU Mali-450 (`lima`) | Inicializa; sin probar con imagen |
| Pantalla (DSI + panel Raydium RM68200) | **No funciona**: faltan los timings reales; la variante experimental dañó la imagen del panel (ver advertencia) |
| Retroiluminación (backlight) | No: sin driver PWM propio; LK la deja encendida |
| USB-serie (cp210x, ch341, ftdi, pl2303, option), `cdc_acm`, cámara USB `uvcvideo` | Drivers cargados y registrados (verificado en vivo) |
| Táctil Goodix GT9xx (i2c-1, 0x5d), cargador bq24158, acelerómetros (MC3230/BMA2xx) | Driver incrustado, pero **falta su nodo en el DTS** (con GPIO/IRQ reales): aún no se detectan |
| eMMC interna | No inicializa en mainline (`Card stuck being busy`); desactivada en el DTS |
| Wi-Fi / Bluetooth internos (combo MT6627) | Sin driver mainline |

Probado en **dos unidades** del modelo 8080 con el mismo firmware (`LRX21M.vE6G-0`): la segunda se hizo completa con la variante segura (Linux no toca el panel) y quedó estable.

Detalles técnicos en [`docs/HARDWARE.md`](docs/HARDWARE.md) y la historia del trabajo en [`docs/BITACORA.md`](docs/BITACORA.md).

## Contenido

```
dts/                          Device trees (segura por defecto y EXPERIMENTAL)
pmaports/device-alcatel-8080/ Paquete de dispositivo para pmaports (deviceinfo, cmdline, gancho de initramfs)
pmaports/linux-cyberdeck/     Paquete del kernel (APKBUILD + config + el .dts que compila)
kernel/                       Fragmentos de configuración del kernel que se sumaron a la base
scripts/                      Armado de la imagen, grabado con mtkclient, monitor y consola serie
docs/                         Hardware y bitácora
logs/                         Registro de un arranque exitoso (dmesg por serie USB)
```

## Cómo compilar (pmbootstrap)

1. Instala [pmbootstrap](https://wiki.postmarketos.org/wiki/Pmbootstrap) y clona `pmaports`.
2. Copia los dos paquetes a `device/testing` de tu `pmaports`:
   ```sh
   cp -r pmaports/device-alcatel-8080 <pmaports>/device/testing/
   cp -r pmaports/linux-cyberdeck     <pmaports>/device/testing/
   ```
3. Actualiza las sumas y compila (el DTS lo compila el kernel; no se usa ningún `.dtb` armado a mano):
   ```sh
   pmbootstrap checksum linux-cyberdeck device-alcatel-8080
   pmbootstrap build linux-cyberdeck device-alcatel-8080
   pmbootstrap init      # elige device alcatel-8080
   pmbootstrap install   # arma el rootfs (boot-deploy fallará; es esperado, ver más abajo)
   ```
   El kernel base es [`SED4906/linux-custom`](https://github.com/SED4906/linux-custom) en el commit `410e9d2f` (Linux 7.3-rc5, la misma base del Amazon Fire 7 2015, también MT8127). El `APKBUILD` trae `_panel_experimental=0`: **déjalo así**.

## Cómo armar la imagen

`boot-deploy` de pmbootstrap pierde la cabecera MTK `KERNEL` al anexar el DTB y deja el initramfs con su propia cabecera `RECOVERY`, así que la imagen se arma a mano con [`scripts/armar_imagen.sh`](scripts/armar_imagen.sh), **dentro del rootfs** de pmbootstrap:

```sh
pmbootstrap chroot -r -- sh -s < scripts/armar_imagen.sh
```

El script anexa el DTB al kernel, fija initrd y bootargs de respaldo en `/chosen`, pone las cabeceras MTK (una sola por componente) y produce un `boot.img` de ≤ 16 MB con los offsets de la placa (base `0x80000000`, página 2048). Sácalo del chroot (en `/tmp/armar/boot.img`) con `pmbootstrap chroot`/`cp`.

## Cómo grabarla (en *recovery*, Android queda intacto)

El LK de la tablet está bloqueado y sin fastboot: se escribe la eMMC con [mtkclient](https://github.com/bkerler/mtkclient). Se graba en la partición **recovery** (offset `0x2D80000`, 16 MB); **Android sigue en `boot`**, así que si Linux no arranca, la tablet parte normal.

1. **Antes de tocar nada, respalda tu propia eMMC** con mtkclient (`printgpt` y al menos lectura de `0` a `0x4780000`, que incluye preloader, nvram, boot y recovery). Los datos de calibración (nvram) son propios de cada unidad: no los reemplaces por los de otra.
2. Compara tu `printgpt` con los offsets de [`docs/HARDWARE.md`](docs/HARDWARE.md); si difieren, ajusta `OFF`/`LEN`.
3. Recorta tu `recovery_raw.img` del respaldo y anota su sha256.
4. Edita las variables al inicio de [`scripts/grabar_recovery.sh`](scripts/grabar_recovery.sh) (serie, ruta de mtkclient, carpeta de respaldo, hash) y ejecuta:
   ```sh
   scripts/grabar_recovery.sh boot-8080.img
   ```
   El script verifica que sea una imagen Android de ≤ 16 MB, se niega si hay otras tablets Alcatel/MediaTek conectadas (mtkclient graba el primer equipo que entre en preloader) y pide escribir `GRABAR`.
5. Arranca Linux desde Android con `adb reboot recovery`.

### Cómo revertir

```sh
scripts/grabar_recovery.sh --revertir
```
Vuelve a escribir tu `recovery_raw.img` original (verificando su hash). Android en `boot` nunca se toca. [`scripts/grabar_root.sh`](scripts/grabar_root.sh) es un extra opcional (Magisk) con la misma lógica de guardas y reversa; no hace falta para postmarketOS.

> Escribir en la flash puede dejar la tablet inutilizable. Todo es bajo tu responsabilidad; trabaja siempre con respaldo propio.

## Depuración

- [`scripts/serie.py`](scripts/serie.py): ejecuta comandos en la shell de depuración por el serie USB.
- [`scripts/monitor_arranque.sh`](scripts/monitor_arranque.sh): manda la tablet a recovery y registra qué ve el Mac (interfaces, puertos serie, telnet). Solo lectura.
- Por red: `usb0` queda en `172.16.42.1` y el anfitrión toma `172.16.42.2`; telnet abierto en la shell de depuración.
- [`logs/arranque-exitoso-hito1.txt`](logs/arranque-exitoso-hito1.txt): dmesg de un arranque exitoso.

## Licencia

- El device tree (`dts/`, SPDX `GPL-2.0`) y todo lo derivado del kernel (`pmaports/linux-cyberdeck/`, configuración, fragmentos) son **GPL-2.0**.
- La licencia del resto del repositorio (scripts, documentación, paquete de dispositivo) **está por definir**; mientras tanto no se concede ninguna licencia adicional.

## Créditos

- [**SED4906/linux-custom**](https://github.com/SED4906/linux-custom): kernel mainline con soporte MT8127 (Amazon Fire 7 2015), base de este port, incluidos `mt8127.dtsi` y el DTS del Fire 7 del que deriva el nuestro. No se copia aquí: se descarga en el `APKBUILD`.
- [**postmarketOS**](https://postmarketos.org) y pmbootstrap / pmaports.
- [**mtkclient**](https://github.com/bkerler/mtkclient) (bkerler): acceso a la eMMC en modo preloader/BROM.
