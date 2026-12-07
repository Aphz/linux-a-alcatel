# Bitácora técnica del port (resumida)

Notas del trabajo sobre una unidad de la Alcatel Pixi 3 (10) 8080, 6–7 de diciembre de 2026. Los números de serie y datos propios de la unidad se omitieron a propósito.

## Preparación (6 dic)
- Se respaldó la eMMC en solo lectura con mtkclient (`printgpt`, `gpt` y el rango `0`–`0x4780000`, que contiene nvram, boot y recovery propios). Comparada con otra unidad del mismo firmware (`vE6G-0`): GPT, preloader, lk, boot, recovery y logo idénticos; solo difieren unos cientos de bytes de nvram.
- Se quitaron apps de Android (debloat con `pm uninstall -k --user 0`, reversible) y se dejó el boot con Magisk como respaldo opcional. Android no se usa para el port; solo para dejar el equipo limpio y leer datos de hardware.
- Hardware leído en vivo: panel Raydium RM68200 MIPI-DSI WXGA (`lcm=rm68200_txd_wxga_pixi3`), táctil Goodix GT9xx (i2c-1 `0x5d`), cargador TI bq24158, acelerómetros MC3XXX/bma2xx, combo Wi-Fi/BT MT6627.
- Se halló en pmaports el kernel `linux-postmarketos-mediatek-mt8127` (Linux 7.3, fork SED4906/linux-custom) usado por el Amazon Fire 7 (2015), con el mismo SoC. Se tomó como base. Hay también un port antiguo de un pariente MT8127 con kernel 3.10 (archivado): sirve de referencia, no de base.
- Entorno: pmbootstrap 3.13 en una VM Linux (Colima) con ccache; mirrors por HTTPS (por HTTP los índices llegaban cortados).

## Hito 1: primer arranque (6 dic)
- Se escribió un DTS propio a partir del del Fire 7: RAM de 1 GB con las zonas de LK reservadas, `simple-framebuffer` 800×1280 `x8r8g8b8` stride 3200 en `0xBE400000`, tubería de pantalla MediaTek apagada, sin táctil/cargador/batería del Fire, i2c1 activo.
- Paquete `device-alcatel-8080` (DTB anexado, red USB ECM, etiquetas MTK, grabado por mtkclient). Imagen armada a mano porque `boot-deploy` pierde la cabecera MTK `KERNEL`.
- Imagen grabada en **recovery**; Android en `boot` intacto.
- Primeras pruebas: el kernel arrancaba (leía el DTB: «Machine model: Alcatel OneTouch Pixi 3 (10) Wi-Fi (8080)») pero la tablet reiniciaba a los ~45 s y la pantalla no mostraba nada. Por el puerto serie del gadget solo llegaban los primeros 512 B del log.
- Se corrigió una nota errónea: el kernel precompilado **sí** trae `ARM_ATAG_DTB_COMPAT`; los ATAG de LK pisan memoria/initrd/cmdline.
- Variante con `loglevel=3`, `regulator_ignore_unused` e iommu/larb/smi desactivados: el log reveló `Initramfs unpacking failed: invalid magic at start of compressed archive`.
- **Causa**: cabecera MTK duplicada en el initramfs (`boot-deploy` ya había dejado una `RECOVERY` y el script agregaba otra). Sin initramfs no hay init, se cuelga y el watchdog reinicia. Solución: una sola cabecera, con detección y validación del formato en `armar_imagen.sh`.
- **Hito 1 logrado**: el kernel 7.3 arranca entero, simpledrm toma `fb0` 800×1280×32, `lima` inicializa, el initramfs corre y se llega a la shell de depuración de postmarketOS (BusyBox). Log completo en `logs/arranque-exitoso-hito1.txt`.
- Hallazgos de ese arranque: (1) reinicio a ~31 s por el watchdog MTK; (2) red ECM sin IP porque `g_cdc` incrustado ocupa el UDC; (3) pantalla negra tras el splash (simpledrm no maneja el panel ni la luz de fondo); (4) la eMMC no inicializa en mainline, el rootfs irá en microSD o en el initramfs.
- Solución de 1 y 2 sin recompilar el kernel: gancho `50-cyberdeck.sh` en el initramfs que frena el watchdog (`printf V > /dev/watchdog`) y levanta `usb0` con `unudhcpd`. Verificado: ya no reinicia, el anfitrión toma `172.16.42.2` solo y hay telnet.

## Fase 2: kernel propio (6 dic noche)
- Se comprobó que con simplefb escribir blanco en `/dev/fb0` no se ve: la tubería OVL/RDMA→DSI está apagada y no hay `/sys/class/backlight`. Para ver imagen hay que encender la tubería DSI y manejar el panel RM68200.
- Paquete `linux-cyberdeck` (fork SED4906 + fragmentos): USB-serie (cp210x, ch341, ftdi, pl2303, option), USB ACM, táctil Goodix, cargador bq2415x, regulador MT6323, panel RM68200, DEBUG_FS/DEVMEM/SYSRQ. Verificado por `modules.builtin`.
- Kernel v2: cámara USB (UVC) y sensores de movimiento (mc3230, bma180, bmc150, kxcjk1013).
- El `.dts` pasó a vivir en el paquete del kernel, que lo compila en cada build (fuente única; el paquete del dispositivo ya no lleva `.dtb`).
- Dos revisiones de código endurecieron los scripts: guardas de grabado robustas (no grabar si hay otra tablet Alcatel/MediaTek conectada), `serie.py` que no reenvía comandos no idempotentes, `armar_imagen.sh` con `clk_ignore_unused`/`pd_ignore_unused` y `console=` en los bootargs de respaldo, magic lz4, eMMC desactivada en el DTS.

## Panel por DSI (7 dic): experimento que salió mal
1. **Backlight**: el panel quedaba en espera (`supplier backlight not ready`) porque el `pwm-backlight` no tenía driver PWM. Se desacopló (LK deja la luz encendida).
2. **Grafo OF**: `mipi_dsi_attach() failed: -19`. `mtk_dsi_host_attach` busca el panel por el grafo OF; se agregó `dsi:port@1 <-> panel:port`.
3. **Init DCS**: `mediatek-drm` ya enlazaba (`fb0` 800×1280, conector `DSI-1`), pero la init DCS del driver `rm68200` daba `-62 (ETIME)` y `Wait DSI IRQ Timeout`.
4. **Saltar la init DCS** (LK ya inicializó el panel): sin timeouts, el panel se enciende y recibe datos, pero se ven líneas convergentes al centro: **pixel clock/htotal incorrectos** (el modo 800×1280 a 60 MHz era una estimación).
5. **Incidente**: tras varios arranques manejando el panel con timings estimados quedó una **línea vertical persistente** en el centro, visible también en el splash de LK (que usa el timing correcto). Diagnóstico más probable: retención de imagen del LCD por manejo DC-desbalanceado; se espera que se disipe con la tablet apagada varias horas. Si persiste, sería daño del driver de columna (hardware).

**Regla resultante:** el panel solo se vuelve a manejar desde Linux con los timings reales leídos del firmware de fábrica (registros DSI en Android o LCM de LK), nunca estimados. La variante `panel-EXPERIMENTAL` queda publicada como referencia y **no debe usarse**; la variante por defecto es la segura (framebuffer de LK, sin tocar el panel).

## Pendiente
- Leer los timings reales del panel (registros DSI `0x1400c000` en Android o desensamblado de `lk.bin`) y el pin de reset.
- Driver PWM/backlight propio.
- Probar en vivo táctil, cargador, acelerómetros, USB-serie y cámara UVC (por serie/red, sin necesidad de pantalla).
- eMMC en mainline; rootfs en microSD.
- Wi-Fi/Bluetooth internos (MT6627): sin driver mainline; alternativa con adaptador USB.

## 2026-12-07 — segunda unidad, todo con la variante segura
- Otra Alcatel 8080 recién reseteada, mismo firmware. **GPT, boot y recovery idénticos** a la primera (solo difieren ~630 bytes de datos propios de la unidad, que se respaldan).
- Respaldo de solo lectura con mtkclient tomando el preloader con un **reinicio en caliente** (`adb reboot` con mtkclient ya esperando): no hace falta apagarla ni reenchufar.
- Root: como el boot de fábrica es byte a byte igual, sirve la misma imagen parcheada por Magisk 25.2 (verificada por hash). La app de Magisk puede quedarse en el splash sin red; el permiso de root se concede igual desde el diálogo (con la pantalla desbloqueada; con pantalla bloqueada se deniega solo) y se persiste con `magisk --sqlite`.
- Debloat de 85 paquetes (191 → 107). Para quitar Google Play Services hay que vaciar antes `/data/system/device_policies.xml` (con respaldo) y reiniciar.
- Imagen segura en *recovery*: kernel `-cyberdeck4`, DTB sin nodo de panel (DSI/PHY/OVL/RDMA/eMMC apagados). Tras escribir, la tablet queda en el preloader (USB `0e8d:2000`): `mtk reset` la apaga y se enciende con Power. Los scripts ahora hacen `wo …;reset`.
- Verificado por red: arranque estable (watchdog frenado), red automática, telnet, drivers USB-serie/ACM/UVC registrados, eMMC sin mensajes, y **nada toca el DSI** (`card0` = simplefb pasivo).
- Siguiente (sin riesgo para la pantalla): describir en el DTS el táctil, el cargador y los acelerómetros con sus GPIO/IRQ reales.

