# Hardware y hallazgos técnicos: Alcatel Pixi 3 (10) Wi-Fi (8080)

Firmware de fábrica de la unidad medida: `LRX21M.vE6G-0` (Android 5.0.2), kernel 3.10.54 sin device tree (placa definida en C).

## Componentes

| Pieza | Dato |
|---|---|
| SoC | MediaTek MT8127, 4 × Cortex-A7 (ARMv7), ~968 MB de RAM visibles para Linux |
| PMIC | MT6323 (por pwrap) |
| Panel | **Raydium RM68200**, MIPI-DSI, 800×1280 (WXGA). Cadena de fábrica: `lcm=1-rm68200_txd_wxga_pixi3` (módulo TXD) |
| Táctil | **Goodix GT9xx** en i2c-1, dirección `0x5d` (el driver de fábrica `gt9xx` se enlaza). Un FocalTech `fts` en `0x38` aparece registrado pero no se enlaza |
| Cargador | **TI bq24158** en i2c-1, `0x6a` (familia `bq2415x`) |
| Acelerómetro | MC3230 / `MC3XXX` y/o `bma2xx` (se incrustaron los drivers IIO `mc3230`, `bma180`, `bmc150`, `kxcjk1013`) |
| Wi-Fi / Bluetooth / FM / GPS | Combo **MT6627**; sin driver mainline |
| GPU | Mali-450 (`lima` inicializa en mainline) |
| USB | Controlador MUSB OTG (`USB_MUSB_MEDIATEK`) |
| eMMC | MSDC0; **no inicializa en mainline** (`mmc0: Card stuck being busy`, `Failed to initialize a non-removable card`) |

## Arranque

- **LK** (little kernel de MediaTek) no verifica firma. Al copiar el kernel y el ramdisk **quita una cabecera MTK de 512 B** (cadenas «mkimg header exist… skip»). Por eso cada componente lleva **una sola** cabecera: `KERNEL` en el kernel y `ROOTFS` (en `boot`) o `RECOVERY` (en `recovery`) en el ramdisk.
- **LK solo pasa ATAG** (no entiende device tree). El kernel necesita `ARM_ATAG_DTB_COMPAT` (viene en el kernel base) y `ARM_ATAG_DTB_COMPAT_CMDLINE_EXTEND`: los ATAG pisan memoria, initrd y cmdline del DTB, y la cmdline de fábrica (`root=/dev/ram vmalloc=… lcm=… vram=…`) se suma a los bootargs. El `/chosen` del DTB (initrd y bootargs) queda como respaldo.
- Cabecera Android: página 2048, base `0x80000000`, kernel `+0x00008000`, ramdisk `+0x04000000`, second `+0x00f00000`, tags `+0x00000100`. Imagen ≤ 16 MB (tamaño de la partición).
- Si el initramfs queda con **cabecera MTK duplicada**, LK quita una y el kernel ve la segunda: `Initramfs unpacking failed: invalid magic at start of compressed archive`, sin `init`, cuelgue y reinicio por watchdog. `scripts/armar_imagen.sh` detecta y quita la cabecera previa.
- Cmdline de fábrica observada: `vram=27262976` (= `0x1A00000`) y `lcm=1-rm68200_txd_wxga_pixi3`.

## Mapa de memoria

- RAM del kernel: `0x80000000`–`0xBE2FFFFF`.
- Zonas reservadas de LK: `0xBE300000` (1 MiB), **framebuffer `0xBE400000`** (`0x1A00000`), `0xBFE00000` (2 MiB). Más `mtk_ram_console` en `0x83F00000`.
- **Framebuffer de LK**: `0xBE400000`, 800×1280, 32 bpp (`x8r8g8b8`), **stride 3200**.

## Particiones (eMMC)

Offsets de la GPT de la 8080 (firmware `vE6G-0`; **confirma con `mtk printgpt` en tu unidad**):

| Partición | Offset | Largo |
|---|---|---|
| boot (Android) | `0x1D80000` | 16 MB (`0x1000000`) |
| recovery | `0x2D80000` | 16 MB (`0x1000000`) |

El rango `0`–`0x4780000` (~71 MB) contiene preloader, nvram, boot, recovery y logo; es el respaldo mínimo recomendable. Entre dos unidades distintas la GPT y las particiones de firmware resultaron idénticas; solo difieren unos cientos de bytes de nvram/datos propios de cada unidad.

## Hallazgos de comportamiento

- **Watchdog `mtk-wdt`**: LK lo deja corriendo con `timeout=31 sec`; en la shell nadie lo alimenta y la tablet reinicia a los ~31 s. Se frena con magic-close: `printf V > /dev/watchdog` (`nowayout=0`). Automatizado en `pmaports/device-alcatel-8080/50-cyberdeck.sh`.
- **Gadget USB `g_cdc` incrustado** en el kernel base (red ECM + serie ACM, ID `0525:a4aa`, con `console=ttyGS0`). Toma el UDC antes que el gadget configfs de postmarketOS (`UDC … busy`), de modo que `start_unudhcpd` no corre. Solución sin recompilar: el gancho levanta `usb0` (`172.16.42.1`) y lanza `unudhcpd` a mano. macOS no trae RNDIS: se usa **ECM** (`deviceinfo_usb_network_function="ecm.usb0"`); además llega por IPv6 de enlace local sin configurar nada.
- **Consola por serie USB**: el buffer inicial (512 B) llega por `ttyGS0` apenas arranca el gadget; el resto del log, con la shell de depuración.
- **simple-framebuffer / simpledrm** toma el framebuffer de LK (`fb0` 800×1280×32) pero **no se ve nada**: no existe `/sys/class/backlight` y la tubería de pantalla MediaTek (OVL/RDMA→DSI) quedó apagada, así que nada se escanea al panel. Escribir blanco a `/dev/fb0` no se ve ni con linterna.
- **Reguladores**: sin `regulator_ignore_unused`, el kernel apaga reguladores «sin uso» a los 30 s.
- **Relojes/dominios**: se pasan `clk_ignore_unused pd_ignore_unused` para que el framework no apague el reloj del framebuffer de LK.
- **Panel por DSI (experimento)**: para que `mediatek-drm` enlace hay que (1) quitar la dependencia de `backlight` del panel (si no, queda en `devices_deferred`: `supplier backlight not ready`, porque el nodo `pwm-backlight` no tenía driver PWM) y (2) declarar el **grafo OF** `dsi:port@1 <-> panel:port` (`mtk_dsi_host_attach` busca el panel con `devm_drm_of_get_bridge` en el puerto 1 y luego en el 0). Con eso `/dev/fb0` pasa a ser de `mediatek-drm` (conector `DSI-1`). La init DCS del driver mainline `rm68200` (hecho para otro panel de 720×1280) da `-62 (ETIME)` y `Wait DSI IRQ Timeout` / `failed to switch cmd mode`; saltándola, el panel recibe datos pero con los timings estimados se ven líneas convergentes y quedó la línea persistente (ver `BITACORA.md`).
- **Datos que faltan** para manejar el panel con seguridad: pin de reset, lanes/clock/timings reales del DSI y secuencia DCS del LCM `rm68200_txd_wxga_pixi3` (extraíbles de los registros DSI `0x1400c000` en Android o de `lk.bin`).

## Kernel (resumen de config)

Sobre la base `ford_defconfig` del fork SED4906 se incrustaron: `USB_SERIAL` (`CP210X`, `CH341`, `FTDI_SIO`, `PL2303`, `OPTION`, `WWAN`), `USB_ACM`, `USB_OTG`, `TOUCHSCREEN_GOODIX`, `CHARGER_BQ2415X`, `REGULATOR_MT6323`, `DRM_PANEL_RAYDIUM_RM68200`, `DEBUG_FS`, `DEVMEM`, `MAGIC_SYSRQ`, y en la v2 cámara USB (`USB_VIDEO_CLASS`) y sensores IIO. Ver `kernel/*.fragment`; `pmaports/linux-cyberdeck/config-cyberdeck.armv7` es la configuración completa resultante.
