# La pantalla: lo que se intentó y lo que falta

> [!CAUTION]
> El device tree `dts/mt8127-alcatel-8080-panel-EXPERIMENTAL.dts` y el parche del panel en el `APKBUILD` (`_panel_experimental=1`) manejaron la pantalla con timings **estimados**, y la unidad de pruebas quedó con una línea vertical persistente. No los uses hasta tener los datos reales del panel.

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

## Lo que falta para hacerlo bien

- ~~El pin de reset del panel~~: es el **GPIO 83** (`LCM_RST`), medido en vivo.
- Los **lanes, el reloj y los tiempos reales** del DSI. Se pueden leer de los registros del controlador DSI (`0x1400c000`) con Android de fábrica corriendo, porque Android maneja bien el panel.
- La **secuencia de encendido (DCS)** del módulo `rm68200_txd_wxga_pixi3`, que está en el `lk.bin` de fábrica.
- Un driver **PWM de la luz de fondo** (`disp-pwm`).

Con eso se puede escribir un modo y una secuencia propios para este panel, en lugar de adaptar los de otro.
