<p align="center">
  <img src="docs/img/banner.svg" alt="linux-a-alcatel: postmarketOS y Linux 7.3 mainline en la Alcatel Pixi 3 (10) 8080" width="100%">
</p>

# linux-a-alcatel

Linux de verdad en una tablet que quedó pegada en Android 5. Este repo es un port propio de **postmarketOS con kernel mainline 7.3** para la **Alcatel OneTouch Pixi 3 (10) Wi-Fi, modelo 8080** (MediaTek MT8127, 1 GB de RAM), pensado como base de un *cyberdeck* de campo: terminal, radio por USB y trabajo sin red.

Linux arranca desde la partición *recovery*. Android queda intacto en `boot`, así que si algo sale mal la tablet sigue partiendo como siempre.

> [!WARNING]
> La pantalla ya funciona con los registros de Android, pero va **apagada por defecto**: la variante segura no toca el panel. El 7 dic unos timings estimados dejaron una línea en la unidad de pruebas. Antes de activar la variante de panel, lee [`docs/PANEL.md`](docs/PANEL.md).

## Estado

<p align="center">
  <img src="docs/img/estado.svg" alt="Tablero de estado: 8 frentes funcionan y 4 no" width="100%">
</p>

En corto: arranca, tiene red por USB y consola, reconoce dongles USB-serie y cámaras USB, y ya funcionan el táctil, el cargador y el acelerómetro. La pantalla ya muestra la terminal con los registros de Android, en una variante aparte (con táctil y sensores) que va apagada por defecto. Probado en dos unidades del modelo 8080 con el mismo firmware (`LRX21M.vE6G-0`).

## Documentación

| | |
|---|---|
| [**Guía**](docs/GUIA.md) | Compilar con pmbootstrap, armar la imagen, grabarla con mtkclient y revertir |
| [**Arranque**](docs/ARRANQUE.md) | Cómo pasa la tablet del bootloader a la shell de Linux, y por qué así |
| [**Hardware**](docs/HARDWARE.md) | Qué tiene la placa, buses, direcciones, memoria y particiones |
| [**Panel**](docs/PANEL.md) | Lo que se intentó con la pantalla, lo que salió mal y lo que falta |
| [**Diseño visual**](docs/DISENO-VISUAL.md) | El lenguaje visual del deck, base del futuro entorno gráfico |
| [**Bitácora**](docs/BITACORA.md) | La historia del trabajo, en orden |

## Qué hay en el repo

```
dts/                            device trees: el seguro (por defecto) y el EXPERIMENTAL
pmaports/device-alcatel-8080/   paquete del dispositivo (deviceinfo, cmdline, gancho del initramfs)
pmaports/linux-cyberdeck/       paquete del kernel (APKBUILD, config y el .dts que compila)
kernel/                         fragmentos de configuración que se sumaron a la base
scripts/                        armar la imagen, grabarla, monitorear el arranque, consola serie
scripts/graficas/gen.py         genera las gráficas de docs/img (python3 scripts/graficas/gen.py .)
docs/                           guía, arranque, hardware, panel, diseño y bitácora
logs/                           dmesg de un arranque exitoso
```

## Licencia

El device tree (`dts/`, SPDX `GPL-2.0`) y lo derivado del kernel (`pmaports/linux-cyberdeck/`, configuración y fragmentos) son **GPL-2.0**. La licencia del resto (scripts, documentación, paquete del dispositivo) está por definir; mientras tanto no se concede ninguna licencia adicional.

## Créditos

- [SED4906/linux-custom](https://github.com/SED4906/linux-custom): el kernel mainline con soporte MT8127 (Amazon Fire 7 2015) del que parte este port, con su `mt8127.dtsi` y el DTS del Fire 7. No se copia aquí: el `APKBUILD` lo descarga.
- [postmarketOS](https://postmarketos.org), pmbootstrap y pmaports.
- [mtkclient](https://github.com/bkerler/mtkclient) de bkerler, para leer y escribir la eMMC desde el preloader.

> Escribir en la flash puede dejar la tablet inutilizable. Todo corre por tu cuenta; trabaja siempre con un respaldo propio de tu unidad.
