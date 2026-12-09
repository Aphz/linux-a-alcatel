# Bitácora del port

Lo que hicimos, en orden, del 6 al 7 de diciembre de 2026. Las unidades se nombran por orden de llegada y sin número de serie.

## 6 dic — preparar la primera unidad

Lo primero fue respaldar la eMMC en solo lectura con mtkclient: `printgpt`, `gpt` y el tramo de `0` a `0x4780000`, donde viven la nvram, el boot y la recovery de esa unidad. Al compararla con otra tablet del mismo firmware (`vE6G-0`), la GPT, el preloader, el lk, el boot, la recovery y el logo salieron idénticos. Solo cambiaban unos cientos de bytes de nvram.

Después limpiamos Android (`pm uninstall -k --user 0`, que se puede revertir) y le dejamos el boot con Magisk. Android no participa del port: sirve para dejar la tablet liviana y para leer el hardware en vivo. Así salieron el panel Raydium RM68200 (`lcm=rm68200_txd_wxga_pixi3`), el táctil Goodix en i2c-1 `0x5d`, el cargador TI bq24158, los acelerómetros MC3XXX y bma2xx, y el combo MT6627.

En pmaports ya existía un kernel Linux 7.3 para el MT8127: el del Amazon Fire 7 (2015), del fork SED4906/linux-custom. Partimos de ahí. También hay un port viejo de un pariente MT8127 con kernel 3.10, archivado, que sirvió solo de consulta.

Todo se compiló con pmbootstrap 3.13 en una VM Linux (Colima). Los mirrors tuvieron que ir por HTTPS, porque por HTTP los índices llegaban cortados.

## 6 dic — el primer arranque

El device tree propio salió del del Fire 7. Le pusimos 1 GB de RAM con las zonas del LK reservadas y un `simple-framebuffer` de 800×1280 (`x8r8g8b8`, stride 3200) en `0xBE400000`. Apagamos la cadena de pantalla de MediaTek, sacamos el táctil, el cargador y la batería del Fire y dejamos activo el i2c1. La imagen la armamos a mano, porque `boot-deploy` perdía la cabecera MTK `KERNEL`, y la grabamos en recovery.

Las primeras pruebas fueron frustrantes:

- El kernel arrancaba (leía el DTB: «Machine model: Alcatel OneTouch Pixi 3 (10) Wi-Fi (8080)»), pero la tablet se reiniciaba a los ~45 s.
- La pantalla no mostraba nada.
- Por el serie USB solo llegaban los primeros 512 bytes del log.

Con `loglevel=3` apareció el error real: `Initramfs unpacking failed: invalid magic at start of compressed archive`. El initramfs traía dos cabeceras MTK: una de `boot-deploy` y otra nuestra. El LK quitaba una y el kernel tropezaba con la otra. Sin initramfs no había `init`, el kernel se quedaba colgado y el watchdog lo reiniciaba. Con una sola cabecera arrancó.

En ese punto, el kernel 7.3 llegaba completo a la shell de depuración de postmarketOS: simpledrm tomaba `fb0` y `lima` inicializaba. El log completo está en [`logs/arranque-exitoso-hito1.txt`](../logs/arranque-exitoso-hito1.txt).

Quedaban cuatro problemas:

1. El watchdog de MediaTek reiniciaba la tablet a los 31 s.
2. La red USB no tomaba IP, porque el gadget `g_cdc` incrustado le ganaba el controlador USB al de postmarketOS.
3. La pantalla se iba a negro después del logo.
4. La eMMC no inicializaba en mainline.

Los dos primeros se resolvieron sin recompilar, con un gancho en el initramfs ([`50-cyberdeck.sh`](../pmaports/device-alcatel-8080/50-cyberdeck.sh)). El gancho frena el watchdog con `printf V > /dev/watchdog` y levanta `usb0` con `unudhcpd`. Desde ahí la tablet no se volvió a reiniciar sola, la máquina anfitriona recibe `172.16.42.2` y hay telnet.

## 6 dic en la noche — kernel propio

Escribir blanco en `/dev/fb0` no se veía ni con linterna. La cadena OVL/RDMA→DSI estaba apagada y no había `/sys/class/backlight`. Para ver imagen había que encender el DSI y manejar el panel de verdad.

El paquete `linux-cyberdeck` suma al fork de SED4906 los drivers del deck:

- USB-serie: cp210x, ch341, ftdi, pl2303 y option;
- `cdc_acm`, para placas con USB nativo como la ESP32-C6;
- el táctil Goodix, el cargador bq2415x, el regulador MT6323 y el panel RM68200;
- en la segunda versión, cámara USB (UVC) y los sensores mc3230, bma180, bmc150 y kxcjk1013.

Comprobamos con `modules.builtin` que quedaran incrustados.

El `.dts` se mudó al paquete del kernel, que lo compila en cada build. Así ya no hay un `.dtb` armado a mano que se pueda quedar viejo.

Dos revisiones de código endurecieron los scripts:

- no se graba si hay otra tablet Alcatel o MediaTek conectada;
- `serie.py` ya no reenvía comandos;
- la imagen siempre lleva `clk_ignore_unused`, `pd_ignore_unused` y `console=`;
- la eMMC quedó apagada en el device tree.

## 7 dic — la pantalla, y lo que salió mal

Para manejar el panel por DSI hubo que destrabar tres cosas:

1. **La luz de fondo.** El panel quedaba en espera (`supplier backlight not ready`) porque el `pwm-backlight` no tenía driver. Le quitamos esa dependencia: el LK ya deja la luz encendida.
2. **El grafo OF.** Daba `mipi_dsi_attach() failed: -19`. El driver DSI de MediaTek busca el panel por el grafo OF, así que agregamos `dsi:port@1 ↔ panel:port`.
3. **La secuencia de encendido.** Con eso, `mediatek-drm` enlazó y `fb0` pasó a ser suyo (conector `DSI-1`). Pero la secuencia DCS del driver `rm68200` daba `-62 (ETIME)` y `Wait DSI IRQ Timeout`.

Como el LK ya había encendido el panel, probamos saltarnos esa secuencia. Los errores desaparecieron y el panel empezó a recibir imagen. Pero el modo de 800×1280 a 60 MHz era una estimación, y en pantalla se veían líneas que se cerraban hacia el centro.

Después de varios arranques así, quedó **una línea vertical persistente** en el centro, visible incluso en el logo del LK, que usa los tiempos correctos. Lo más probable es retención del LCD por manejarlo con tiempos que no le corresponden. Si es eso, se va con la tablet apagada varias horas. Si no se va, es daño del driver de columna, y eso ya es hardware.

Desde ese día la regla es una sola: el panel solo se vuelve a manejar con sus tiempos reales, leídos del firmware de fábrica. La variante `panel-EXPERIMENTAL` quedó publicada como referencia, pero no se debe usar. Más detalle en [PANEL.md](PANEL.md).

## 7 dic — segunda unidad, sin tocar el panel

La primera unidad quedó apagada, reposando. Hicimos todo de nuevo en otra 8080 recién reseteada, con el mismo firmware. La GPT, el boot y la recovery salieron idénticos a los de la primera; solo cambiaban unos 630 bytes de datos propios, que quedaron respaldados.

Lo que aprendimos en esta vuelta:

- **mtkclient sin reenchufar.** Basta con un reinicio en caliente (`adb reboot` con mtkclient ya esperando) para que tome el preloader al paso. No hay que apagar la tablet ni desenchufarla.
- **Root.** Como el boot de fábrica es byte a byte igual, sirvió la misma imagen con Magisk 25.2, verificada por hash. La app de Magisk se quedó pegada en su pantalla de inicio por falta de red, pero el diálogo de permiso salió igual. Ojo: con la pantalla bloqueada el permiso se deniega solo, así que hay que desbloquear antes. El permiso se dejó fijo con `magisk --sqlite`.
- **Debloat.** Salieron 85 paquetes (de 191 quedaron 107). Para desinstalar Google Play Services hay que vaciar antes `/data/system/device_policies.xml`, con respaldo, y reiniciar.
- **Grabado.** Después de escribir, la tablet queda detenida en el preloader (USB `0e8d:2000`). `mtk reset` la apaga y se vuelve a encender con Power. Los scripts ahora terminan con `wo …;reset`.

Resultado, verificado por red:

- arranque estable con el watchdog frenado;
- red automática y telnet;
- drivers USB-serie, ACM y UVC registrados;
- la eMMC no aparece en el log;
- nada toca el DSI (`card0` es simplefb, pasivo).

## 8 dic — táctil, cargador y acelerómetro

En la segunda unidad, con Linux corriendo, mandamos por la red `i2c-tools` y `devmem2` de Alpine al initramfs, y miramos sin escribir nada:

- El cargador respondía en `0x6a` y el acelerómetro en `0x18`. El acelerómetro dio ID `0xF8`: es un BMA222E. El MC3XXX que nombra Android no está.
- El táctil no respondía en `0x5d`.

El pin de interrupción lo encontramos en Android, tocando la pantalla mientras leíamos los GPIO. El de reset salió comparando Android con Linux: era el único de los candidatos que el bootloader dejaba en bajo. Al subirlo, el Goodix apareció.

Con eso escribimos tres nodos en el device tree seguro. Para el cargador pusimos los mismos valores que el chip ya tenía. Resultado en Linux:

- un Goodix GT9271 que entrega eventos con coordenadas;
- el bq24158 cargando con valores idénticos a los de antes;
- el BMA222E marcando −9,8 m/s² en el eje z, con la tablet acostada.

Ninguno de los tres toca la pantalla.

## Lo que queda

- Leer los tiempos reales del panel (registros DSI en `0x1400c000` con Android corriendo, o el `lk.bin` de fábrica). El pin de reset ya se conoce: GPIO 83.
- Un driver PWM propio para la luz de fondo.
- La eMMC en mainline; mientras tanto, el rootfs irá en una microSD.
- Wi-Fi y Bluetooth internos (MT6627): no hay driver mainline, así que la alternativa es un adaptador USB.
- Radios (fase 3): un Wi-Fi USB para conectarse y otro en modo monitor a la vez (MT7612U, MT7601U o AR9271), la ESP32-C6 por USB como sonda de 2,4 GHz, BLE y Zigbee, LoRa 915 MHz y un RTL-SDR. Necesita los drivers como módulos y el rootfs en microSD.

## 8 dic — la pantalla, ahora con los datos de Android

Con Android de fábrica y root, leímos los registros del DSI y del PLL. Las dos unidades tienen el mismo panel (`lcm=1-rm68200_txd_wxga_pixi3`). El panel usa **4 lanes**; el driver de mainline declaraba 2.

Simulamos en el computador lo que escribiría mainline: la fórmula genérica no llega exacto. En vez de buscar un modo que se acerque, el parche escribe los valores de Android tal cual, solo en esta máquina.

La primera prueba fue en la unidad que ya tenía la línea. Se vio la terminal, y los 16 registros leídos en vivo calzaron con Android. Un detalle: al apagar la pantalla, el panel se fue a dormir y no despertó, porque el parche se saltaba también los comandos para despertarlo. Corregido: ahora solo se salta la secuencia de fábrica. Después vimos que al arrancar ese "despierta" fallaba (el DSI seguía en modo video desde el bootloader), así que la prueba de apagar y encender no era válida. Va corregido y ya está probado: arranca limpio, y apagar y encender la pantalla funciona. Detalle completo en [PANEL.md](PANEL.md).

## 8 dic — el táctil, con teclas pegadas

Con la pantalla funcionando, el teclado en pantalla del modo de depuración respondía mal. Faltaba `evdev`, el módulo que entrega los toques a los programas: ahora va dentro del kernel. Las coordenadas calzan con la pantalla (esquinas medidas: 33,39 / 764,35 / 42,1248 / 774,1243). Pero algunas veces se perdía el aviso de "dedo levantado" y la tecla quedaba pegada.

La causa probable está en el driver `goodix`: tras levantar el dedo el chip manda interrupciones sin datos, y el driver borraba igual el buffer del chip, a veces justo cuando llegaba el aviso de soltar. El parche `goodix-no-borrar-soltado.patch` solo lo borra si leyó un frame. Probado: se escribió un nombre completo en el teclado en pantalla sin ninguna tecla pegada.


## 8 dic — luz de fondo y lector microSD (rama `luz-de-fondo`, sin probar del todo)

**Luz de fondo.** En Android, el brillo sale del bloque BLS (`0x1400A000`). Usa un registro de duty de 10 bits (`0xA0`) con un período fijo de 1024 ciclos de 26 MHz, unos 25,4 kHz. El driver de mainline está hecho para otra variante, la del MT2701, y en el MT8127 no movía nada. El parche `bls-mt8127-duty.patch` agrega el modo del MT8127.

Además, el reloj de 26 MHz del `mt8127.dtsi` no tenía nombre. Eso dejaba sin padre, con tasa 0, a `pwm_sel`, `univpll` y los relojes de la MMC. Lo arregla `clock-output-names = "clk26m"` en el DTS.

En la tablet, el kernel registra la luz de fondo y con brillo máximo escribe lo mismo que Android con 255 (`0x3FF`). La pantalla sigue calzando 16/16 y el resto del hardware funciona igual que antes. Antes probamos a mano, escribiendo los valores de Android en los registros: se vio cada nivel y, apagada, la pantalla quedó negra del todo. **Falta** probar los niveles pasando por el driver.

**microSD.** Agregamos el nodo `mmc1` (MSDC1). En el MT8127 usa los pines **121 a 126**, no los mismos del MT2701. Va a 3,3 V fijos, que el bootloader ya deja encendidos en el PMIC, y como no conocemos el pin que detecta la tarjeta, el kernel la sondea cada cierto tiempo. Compila, pero **no está probado**: todavía no hay una tarjeta para ponerle.
