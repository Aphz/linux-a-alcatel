# Hardware de la Alcatel Pixi 3 (10) Wi-Fi (8080)

<p align="center"><img src="img/hardware.svg" alt="Diagrama de bloques: el MT8127 al centro y sus periféricos, con el estado de cada uno" width="100%"></p>

Firmware de fábrica de las unidades medidas: `LRX21M.vE6G-0` (Android 5.0.1, compilado en diciembre de 2018), con un kernel 3.10.54 sin device tree (la placa está descrita en C).

## Componentes

| Pieza | Dato |
|---|---|
| SoC | MediaTek MT8127: 4 × Cortex-A7 (ARMv7), ~967 MB de RAM visibles para Linux |
| PMIC | MT6323, por pwrap (teclas, RTC, auxadc) |
| Panel | Raydium RM68200, MIPI-DSI, 800×1280. Módulo TXD: `lcm=1-rm68200_txd_wxga_pixi3`. Ver [PANEL.md](PANEL.md) |
| Táctil | Goodix **GT9271** (firmware 1040) en i2c-1, `0x5d`. INT = GPIO 30 (EINT8), reset = GPIO 25. Android registra además un FocalTech `fts` en `0x38` que no está montado |
| Cargador | TI bq24158 en i2c-1, `0x6a` (familia `bq2415x`) |
| Acelerómetro | Bosch **BMA222E** en i2c-2, `0x18` (chip ID `0xF8`). Android registra un MC3XXX en `0x4c` que no está montado |
| Wi-Fi, Bluetooth, FM y GPS | Combo MT6627, sin driver mainline |
| GPU | Mali-450 (`lima` inicializa en mainline) |
| USB | MUSB OTG (`USB_MUSB_MEDIATEK`), compilado en doble rol. Arranca como dispositivo (gadget ECM + ACM) y se puede pasar a host desde sysfs |
| eMMC | MSDC0. **No inicializa en mainline** (`Card stuck being busy`), por eso está apagada en el device tree |

## Estado en mainline

| | Detalle |
|---|---|
| Funciona | Arranque, initramfs y shell, serie USB (`ttyGS0`), red USB (ECM), watchdog controlado, GPU `lima`, táctil Goodix, cargador bq24158 y acelerómetro BMA222E |
| Funciona con la variante experimental | Pantalla, con el táctil verificado sobre ella. Pide `_panel_experimental=1` y `mt8127-alcatel-8080-panel-EXPERIMENTAL.dts` ([PANEL.md](PANEL.md)) |
| En la rama, sin probar del todo | Luz de fondo por PWM del BLS (verificada por sysfs, faltan los niveles) y lector microSD |
| Compilado, sin probar | USB host por el doble rol del MUSB, y con él los drivers del lado host: USB-serie (cp210x, ch341, ftdi, pl2303, option), `cdc_acm`, cámara USB (`uvcvideo`). También `uinput` |
| No funciona | eMMC, Wi-Fi y Bluetooth internos |

## Cómo se encontraron los pines

Nada de esto venía en una hoja de datos. Salió midiendo en la tablet:

- **INT del táctil (GPIO 30):** con Android corriendo se leyó `/sys/class/misc/mtgpio/pin` cinco veces por segundo mientras alguien tocaba la pantalla. El GPIO 30 cambiaba con cada toque y quedaba quieto sin tocar. Al apagar la pantalla, el driver lo pasa a salida en bajo para dormir el chip.
- **Reset del táctil (GPIO 25):** al apagar la pantalla bajan los GPIO 25, 26, 27 y 83. En Linux, el bootloader deja 26, 27 y 83 en alto pero el 25 en bajo, y por eso el táctil no respondía. Al subirlo con `devmem2` el chip apareció en el bus.
- **Cargador:** sus registros se leyeron con `i2cget` y el device tree reescribe exactamente esos valores (4,34 V de carga, 500 mA de entrada). `ti,resistor-sense` vale 68 para que el driver escriba los mismos códigos de corriente que ya tiene el chip.
- **Acelerómetro:** el registro de ID devolvió `0xF8`, que corresponde al BMA222E.
- **Reset del panel:** el GPIO 83 es `LCM_RST`. Todavía no se usa (ver [PANEL.md](PANEL.md)).

## Memoria

- RAM del kernel: `0x80000000`–`0xBE2FFFFF`.
- Zonas que reserva el LK: `0xBE300000` (1 MiB), el **framebuffer en `0xBE400000`** (`0x1A00000`) y `0xBFE00000` (2 MiB). Además, `mtk_ram_console` en `0x83F00000`.
- Framebuffer del LK: 800×1280, 32 bpp (`x8r8g8b8`), stride de 3200 bytes.

## Particiones

<p align="center"><img src="img/particiones.svg" alt="Mapa de la eMMC con los offsets de cada partición" width="100%"></p>

Offsets de la GPT de la 8080 con firmware `vE6G-0`. **Confírmalos con `mtk printgpt` en tu unidad.**

| Partición | Offset | Para qué |
|---|---|---|
| lk | `0x1D20000` | bootloader (no se toca) |
| boot | `0x1D80000` (16 MB) | Android (de fábrica o con Magisk) |
| recovery | `0x2D80000` (16 MB) | **Linux** |
| logo | `0x4400000` | logo del arranque |
| custpack | `0x4780000` | personalización de fábrica de Alcatel |
| system | `0x44580000` | Android |
| cache | `0x9BD80000` | Android |
| userdata | `0xABD80000` | Android |

El tramo de `0` a `0x4780000` (unos 71 MB) trae preloader, nvram, boot, recovery y logo: es el respaldo mínimo de cada unidad. Entre las dos unidades probadas, la GPT y el firmware salieron idénticos; solo cambiaban unos 630 bytes de nvram y datos propios.

## Kernel

Se partió de la configuración `ford_defconfig` del fork SED4906 y se le incrustó esto:

- USB-serie: `CP210X`, `CH341`, `FTDI_SIO`, `PL2303`, `OPTION`, `WWAN`;
- `USB_ACM` y `USB_OTG`;
- MUSB en doble rol (`USB_MUSB_DUAL_ROLE`, con `USB_ROLE_SWITCH`) y `INPUT_UINPUT`;
- táctil `TOUCHSCREEN_GOODIX`, cargador `CHARGER_BQ2415X` y regulador `REGULATOR_MT6323`;
- panel `DRM_PANEL_RAYDIUM_RM68200`;
- depuración: `DEBUG_FS`, `DEVMEM`, `MAGIC_SYSRQ`;
- cámara USB (`USB_VIDEO_CLASS`) y sensores IIO (`MC3230`, `BMA180`, `BMC150_ACCEL`, `KXCJK1013`).

Los fragmentos están en [`kernel/`](../kernel). La configuración completa que resulta es [`pmaports/linux-cyberdeck/config-cyberdeck.armv7`](../pmaports/linux-cyberdeck/config-cyberdeck.armv7).

## USB: dispositivo y host

El MUSB queda en doble rol (`USB_MUSB_DUAL_ROLE`). El device tree lo declara `dr_mode = "otg"` con `usb-role-switch`, y además `role-switch-default-mode = "peripheral"`. Sin esa línea el driver arrancaría sin rol y dejaría que el pin ID decida, y eso en esta placa no está medido. El parche `musb-mtk-rol-inicial.patch` lee la propiedad en el probe y deja el puerto como **dispositivo** desde el principio, con la misma secuencia de PHY que el kernel solo gadget. La red ECM (`172.16.42.1`) y la consola `ttyGS0` siguen igual que antes. La propiedad se lee **solo al arrancar**: después manda lo que se escriba en sysfs.

`mediatek,musb.yaml` no lista `role-switch-default-mode`, así que `make dtbs_check` lo marcaría. El dtb compila igual.

El rol se cambia en `/sys/class/usb_role/*/role`. Los valores útiles son `device` y `host`:

```sh
cat /sys/class/usb_role/*/role        # device al arrancar
```

> **PELIGRO: no escribas `none`.** Ese valor le devuelve el control al pin ID sin vuelta automática. Si el pin dice host o nada, se pierden la red USB y la consola serie hasta reiniciar, o hasta volver a grabar la imagen si el problema se repite al arrancar.

Pasar a host corta la red USB y la consola serie, que son la sesión desde la que se da la orden. Por eso el cambio tiene que programar su propia vuelta. La vuelta la hace el shell, no el kernel: no hay temporizador en el driver.

```sh
R=$(echo /sys/class/usb_role/*/role)
nohup sh -c "echo host > $R; sleep 120; echo device > $R" >/dev/null 2>&1 &
```

Falta comprobar que la imagen trae `nohup` (en busybox es opcional). Si no está, esto hace lo mismo:

```sh
R=$(echo /sys/class/usb_role/*/role)
( trap "" HUP; echo host > $R; sleep 120; echo device > $R ) </dev/null >/dev/null 2>&1 &
```

Durante esos 120 s el puerto es host. Después vuelve a dispositivo y la red ECM regresa (en el PC puede hacer falta levantar la interfaz de nuevo). Si algo falla, un reinicio deja el puerto otra vez como dispositivo. Para dejarlo en host sin vuelta, la orden se da desde la propia tablet (teclado o terminal en pantalla).

En host la tablet **no da 5 V** por el micro-USB: el device tree no describe ningún regulador de VBUS. Tampoco está comprobado que baste un hub con fuente propia. El t-phy no fuerza `VBUSVALID` y los hubs no devuelven VBUS por el puerto de subida, así que el controlador podría marcar `VBUSERROR` y soltar la sesión. Lo más probable es que funcione con un cable OTG en Y o un adaptador OTG con inyección de 5 V. Se prueba en la fase 0. Todo esto está compilado, pero todavía no se ha probado en la tablet.
