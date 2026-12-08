# Hardware de la Alcatel Pixi 3 (10) Wi-Fi (8080)

<p align="center"><img src="img/hardware.svg" alt="Diagrama de bloques: el MT8127 al centro y sus periféricos, con el estado de cada uno" width="100%"></p>

Firmware de fábrica de las unidades medidas: `LRX21M.vE6G-0` (Android 5.0.1, compilado en diciembre de 2018), con un kernel 3.10.54 sin device tree (la placa está descrita en C).

## Componentes

| Pieza | Dato |
|---|---|
| SoC | MediaTek MT8127: 4 × Cortex-A7 (ARMv7), ~967 MB de RAM visibles para Linux |
| PMIC | MT6323, por pwrap (teclas, RTC, auxadc) |
| Panel | Raydium RM68200, MIPI-DSI, 800×1280. Módulo TXD: `lcm=1-rm68200_txd_wxga_pixi3`. Ver [PANEL.md](PANEL.md) |
| Táctil | Goodix GT9xx en i2c-1, dirección `0x5d` (con el driver `gt9xx` de fábrica). Hay un FocalTech `fts` en `0x38` registrado pero sin enlazar |
| Cargador | TI bq24158 en i2c-1, `0x6a` (familia `bq2415x`) |
| Acelerómetros | MC3XXX (`0x4c`) y bma2xx (`0x18`) en i2c-2 |
| Wi-Fi, Bluetooth, FM y GPS | Combo MT6627, sin driver mainline |
| GPU | Mali-450 (`lima` inicializa en mainline) |
| USB | MUSB OTG (`USB_MUSB_MEDIATEK`); en Linux trabaja como gadget (ECM + ACM) |
| eMMC | MSDC0. **No inicializa en mainline** (`Card stuck being busy`), por eso está apagada en el device tree |

## Estado en mainline

| | Detalle |
|---|---|
| Funciona | Arranque, initramfs y shell, serie USB, red USB, watchdog controlado, USB-serie (cp210x, ch341, ftdi, pl2303, option), `cdc_acm`, cámara USB (`uvcvideo`), GPU `lima` |
| Falta poco | Táctil, cargador y acelerómetros: el driver está incrustado en el kernel, pero el device tree todavía no los describe con sus GPIO e IRQ reales, así que el kernel no los busca |
| No funciona | Pantalla y luz de fondo ([PANEL.md](PANEL.md)), eMMC, Wi-Fi y Bluetooth internos |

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
- táctil `TOUCHSCREEN_GOODIX`, cargador `CHARGER_BQ2415X` y regulador `REGULATOR_MT6323`;
- panel `DRM_PANEL_RAYDIUM_RM68200`;
- depuración: `DEBUG_FS`, `DEVMEM`, `MAGIC_SYSRQ`;
- cámara USB (`USB_VIDEO_CLASS`) y sensores IIO (`MC3230`, `BMA180`, `BMC150_ACCEL`, `KXCJK1013`).

Los fragmentos están en [`kernel/`](../kernel). La configuración completa que resulta es [`pmaports/linux-cyberdeck/config-cyberdeck.armv7`](../pmaports/linux-cyberdeck/config-cyberdeck.armv7).
