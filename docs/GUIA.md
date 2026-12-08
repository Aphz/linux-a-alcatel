# Guía: compilar, armar, grabar y revertir

Lo que sigue es el camino que funcionó en las dos unidades probadas. Antes de empezar, lee [ARRANQUE.md](ARRANQUE.md) si quieres entender por qué cada paso es como es.

Vas a necesitar:

- [pmbootstrap](https://wiki.postmarketos.org/wiki/Pmbootstrap) en un Linux (se usó una VM con Colima en un Mac).
- [mtkclient](https://github.com/bkerler/mtkclient) en la máquina donde enchufas la tablet.
- `adb`, y la tablet con depuración USB activa.
- Una sola tablet Alcatel/MediaTek conectada mientras grabas. mtkclient no distingue por número de serie: graba en la primera que entra al preloader.

## 1. Respaldar tu unidad (solo lectura)

Hazlo antes que cualquier otra cosa. La zona de `0` a `0x4780000` (unos 71 MB) trae preloader, nvram, boot, recovery y logo. La nvram es de cada unidad (calibración y datos propios), así que nunca la reemplaces por la de otra tablet.

```sh
B=~/respaldo-8080/emmc-backup; mkdir -p "$B"
mtk multi "printgpt;gpt $B;ro 0 0x4780000 $B/head.bin"     # mtkclient queda esperando el preloader
adb reboot                                                 # en otra terminal: al reiniciar pasa por el preloader y mtkclient la toma
```

Después recorta `boot` y `recovery` de tu `head.bin` y anota sus hashes:

```sh
cd "$B"
dd if=head.bin of=boot_raw.img     bs=524288 skip=$((0x1D80000/524288)) count=32
dd if=head.bin of=recovery_raw.img bs=524288 skip=$((0x2D80000/524288)) count=32
shasum -a 256 head.bin boot_raw.img recovery_raw.img > SHA256SUMS.txt
```

Compara la salida de `printgpt` con los offsets de [HARDWARE.md](HARDWARE.md#particiones). Si tu firmware no es `vE6G-0` y los offsets cambian, ajusta `OFF` y `LEN` en los scripts.

<p align="center"><img src="img/particiones.svg" alt="Mapa de la eMMC: Linux va en recovery (0x2D80000), Android queda en boot" width="100%"></p>

## 2. Compilar

1. Copia los dos paquetes a `device/testing` de tu `pmaports`:
   ```sh
   cp -r pmaports/device-alcatel-8080 <pmaports>/device/testing/
   cp -r pmaports/linux-cyberdeck     <pmaports>/device/testing/
   ```
2. Configura pmbootstrap con el dispositivo `alcatel-8080` y compila. El `.dtb` lo genera el kernel a partir del `.dts`; no hay ningún binario armado a mano.
   ```sh
   pmbootstrap init                                    # dispositivo: alcatel-8080
   pmbootstrap checksum linux-cyberdeck device-alcatel-8080
   pmbootstrap build linux-cyberdeck device-alcatel-8080
   ```
   Deja `_panel_experimental=0` en el `APKBUILD` del kernel (ver [PANEL.md](PANEL.md)).
3. Crea el rootfs con los paquetes instalados. Basta con el chroot; no hace falta `pmbootstrap install`:
   ```sh
   pmbootstrap chroot -r -- apk add device-alcatel-8080 linux-cyberdeck
   ```

## 3. Armar la imagen

`boot-deploy` arma mal la imagen para esta placa, por las cabeceras MTK que se explican en [ARRANQUE.md](ARRANQUE.md#las-cabeceras-mtk). La imagen se arma a mano con [`scripts/armar_imagen.sh`](../scripts/armar_imagen.sh), que corre **dentro** del rootfs de pmbootstrap:

```sh
W=$(pmbootstrap config work)
sudo cp scripts/armar_imagen.sh "$W/chroot_rootfs_alcatel-8080/tmp/"
pmbootstrap chroot -r -- env BOOTARGS="pmos.debug-shell loglevel=4 regulator_ignore_unused" sh /tmp/armar_imagen.sh
sudo cp "$W/chroot_rootfs_alcatel-8080/tmp/armar/boot.img" boot-8080.img
```

El script hace esto:

1. Regenera el initramfs.
2. Le quita la cabecera MTK que deja `boot-deploy` y revisa que quede un formato válido.
3. Anexa el DTB al kernel y deja initrd y bootargs de respaldo en `/chosen`.
4. Le pone una sola cabecera MTK a cada componente.
5. Arma un `boot.img` de 16 MB como máximo, con base `0x80000000` y página 2048.

Si `mkinitfs` no dejó un initramfs nuevo, el script aborta en vez de empaquetar uno viejo.

## 4. Grabar en recovery

Edita las variables del principio de [`scripts/grabar_recovery.sh`](../scripts/grabar_recovery.sh):

- `DECK`: la serie de tu tablet.
- `PROTEGER`: las series de otras tablets que no deben estar enchufadas.
- `MTK`: la ruta a mtkclient.
- `BK`: tu carpeta de respaldo.
- `RAW_SHA`: el hash de tu `recovery_raw.img`.

Después corre:

```sh
scripts/grabar_recovery.sh boot-8080.img
```

El script:

- revisa que sea una imagen Android de 16 MB como máximo;
- se niega a seguir si hay otra tablet Alcatel/MediaTek conectada (por adb o por USB);
- pide escribir `GRABAR`;
- reinicia la tablet en caliente para que mtkclient la tome en el preloader (no hay que reenchufar);
- graba y termina con un `reset`.

La tablet queda apagada: préndela con Power. Cuando Android termine de arrancar:

```sh
adb reboot recovery
```

A los pocos segundos tu máquina recibe `172.16.42.2` por USB y la tablet queda en `172.16.42.1`. La pantalla se queda en el logo de Alcatel o en negro: es lo esperado con el device tree seguro.

## 5. Revertir

```sh
scripts/grabar_recovery.sh --revertir
```

Vuelve a escribir tu `recovery_raw.img` original y revisa su hash antes. Android, en `boot`, nunca se toca.

[`scripts/grabar_root.sh`](../scripts/grabar_root.sh) es opcional: graba un boot parcheado por Magisk, con las mismas guardas y su propia reversa. postmarketOS no lo necesita; sirve para dejar Android con root y leer datos de hardware desde ahí.

## 6. Depurar

- **Shell por red:** `telnet 172.16.42.1`, o `nc 172.16.42.1 23`.
- **Shell por serie USB:** [`scripts/serie.py 'comando'`](../scripts/serie.py). Escribe el comando una sola vez y espera la marca de fin, porque la consola la leen dos procesos y a veces se pierden líneas.
- **Ver el arranque desde fuera:** [`scripts/monitor_arranque.sh`](../scripts/monitor_arranque.sh) manda la tablet a recovery y anota cada medio segundo qué interfaces y puertos serie aparecen en tu máquina. Solo lee.
- **Lo que debería verse:** [`logs/arranque-exitoso-hito1.txt`](../logs/arranque-exitoso-hito1.txt) es el dmesg de un arranque bueno.
- **Algo quedó en espera:** `cat /sys/kernel/debug/devices_deferred`. Así se encontraron los bloqueos del panel.
