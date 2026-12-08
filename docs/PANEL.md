# La pantalla: lo que se intentó y lo que falta

> [!IMPORTANT]
> Desde el 8 dic Linux maneja el panel con **los mismos registros que deja Android**, verificados uno a uno en la tablet. Va apagado por defecto: hay que activar `_panel_experimental=1` y usar `dts/mt8127-alcatel-8080-panel-EXPERIMENTAL.dts`. El 7 dic, con timings estimados, la unidad de pruebas quedó con una línea vertical; no vuelvas a usar valores que no salgan de la tablet.

## El panel

Es un **Raydium RM68200** de 800×1280 por MIPI-DSI, en un módulo de TXD. El nombre que usa el firmware de fábrica es `lcm=1-rm68200_txd_wxga_pixi3`. Mainline tiene un driver `panel-raydium-rm68200`, pero se escribió para otro panel con el mismo controlador: 720×1280, con otra secuencia de encendido y otros tiempos.

## Lo que pasa con el device tree seguro

El bootloader enciende el panel y muestra su logo. Linux reutiliza la memoria de ese framebuffer con `simple-framebuffer` y crea `/dev/fb0`, pero **no maneja el panel**. La cadena de pantalla de MediaTek (OVL y RDMA hacia el DSI) queda apagada y nada llega a la pantalla, que se queda en el logo o en negro. No se ve imagen, pero tampoco hay riesgo.

## Lo que se probó para manejarlo

Fueron cuatro pasos, cada uno destrabando el anterior:

1. **Encender la cadena DSI** en el device tree (iommu, larb, smi, ovl, rdma, color, mutex, dsi, mipi-tx) y declarar el panel. Resultado: el panel quedaba en espera. `/sys/kernel/debug/devices_deferred` decía `supplier backlight not ready`, porque el nodo `pwm-backlight` no tenía driver.
2. **Quitar la dependencia de la luz de fondo** (el bootloader ya la deja encendida). Resultado: `mipi_dsi_attach() failed: -19`. El driver DSI busca el panel en el grafo OF y no lo encontraba.
3. **Declarar el grafo** `dsi:port@1 ↔ panel:port`. Resultado: `mediatek-drm` enlazó, `/dev/fb0` pasó a ser suyo y la pantalla pasó del logo a solo luz de fondo. Pero la secuencia de encendido del driver fallaba: `MIPI DSI DCS write failed: -62` y `failed to switch cmd mode`.
4. **Saltarse esa secuencia**, ya que el bootloader había dejado el panel encendido. Resultado: los errores desaparecieron y el panel empezó a recibir imagen. Con los tiempos estimados (800×1280 a 60 MHz), lo que se veía eran líneas que convergían al centro. Tras varios arranques quedó **una línea vertical persistente**, que se ve incluso en el logo del bootloader.

## Qué fue la línea

Lo más probable es retención en el LCD: carga que queda atrapada en las celdas cuando el panel se maneja con tiempos que no le corresponden. En LCD eso suele irse con la tablet apagada varias horas. Si no se va, sería daño en el driver de columna del panel, y eso ya es hardware. Ningún programa lo arregla.

La lección: **el panel solo se vuelve a manejar con sus datos reales**, nunca con valores estimados.

## 8 dic: con los registros de Android

Con Android de fábrica corriendo y root, se leyeron los registros del DSI (`0x1400c000`) y del PLL MIPI (`0x10010000`):

| Registro | Android | Qué significa |
|---|---|---|
| `TXRX_CTRL` | `0x0001003c` | **4 lanes**, reloj no continuo |
| `MODE_CTRL` | `3` | video en ráfaga (burst) |
| `PSCTRL` | `0x00030960` | RGB888, 2400 bytes por línea |
| `VSA/VBP/VFP/VACT` | 4 / 8 / 8 / 1280 | tiempos verticales |
| `HSA/HBP/HFP_WC` | 0 / 400 / 60 | tiempos horizontales, en bytes |
| `TIMECON0..3` | `0f080404 18140610 0f160000 00081803` | tiempos de la capa física |
| `PLL_CON2` | `0x44ec4ec4` | 448 Mbps por lane |

El driver `panel-raydium-rm68200` de mainline declara **2 lanes**. Esa es la causa más probable de la línea del 7 dic.

`scripts/modo_panel.py` simula lo que escribiría mainline y lo compara con esa tabla. Ningún modo da HBP 400 y HFP 60 exactos con la fórmula genérica de `mtk_dsi` (quedan a 1–2 bytes), y los `TIMECON` salen distintos. Por eso el parche `pmaports/linux-cyberdeck/panel-pixi3-android.diff` no busca acercarse:

- en el panel: 4 lanes, 800×1280, reloj de 74 667 kHz y porches verticales 8/4/8;
- se salta la secuencia de fábrica (la carga el bootloader), pero conserva despertar y encender el panel;
- en `mtk_dsi`, solo en esta máquina: pasa a modo comando al encender, porque el bootloader lo deja en video;
- en `mtk_dsi`, solo si la máquina es `alcatel,8080`: escribe `HSA/HBP/HFP_WC` y `TIMECON0..3` tal cual Android.

El PLL queda en `0x44ec62ef`, 4,5 ppm sobre Android, bajo la tolerancia del cristal. El *spread spectrum* del PLL queda apagado.

**Resultado en la unidad de pruebas** (con la variante de panel, que ya incluye táctil, cargador y acelerómetro): se ve la terminal. `scripts/verificar_panel.py` leyó en vivo los 16 registros y todos calzan. Si alguno no calza, apaga la salida al tiro. Al arrancar, el primer comando DCS fallaba (`failed to switch cmd mode`): el bootloader deja el DSI en modo video y el driver esperaba un fin de cuadro que nunca llegaba. El panel seguía mostrando imagen, pero el kernel lo daba por no encendido, así que apagar la pantalla no lo dormía. El parche ahora pone el DSI en modo comando al encenderlo. **Verificado el 8 dic:** arranca sin ese error, y al apagar la pantalla la imagen se va a negro y al encenderla vuelve la terminal, con los 16 registros otra vez iguales a Android. La misma tarde estuvo varias horas encendida con la terminal en vivo, sin reiniciarse. Queda un brillo tenue con la pantalla apagada: es la luz de fondo, que nadie apaga todavía.

## Lo que falta

- Un driver **PWM de la luz de fondo** (`disp-pwm`). Hoy queda como la deja el bootloader. Por eso, con la pantalla apagada, se ve un brillo tenue.
- Tras encender la pantalla, el teclado del modo de depuración (`buffyboard`) no se redibuja solo: aparece donde lo tocas. Es del programa, no del kernel.
