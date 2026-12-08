#!/bin/sh
# Arma boot.img para la RECOVERY de la Alcatel 8080. Corre DENTRO del rootfs de pmbootstrap
# (copiarlo antes a <work>/chroot_rootfs_alcatel-8080/tmp/; ver docs/GUIA.md, paso 3):
#   pmbootstrap chroot -r -- env BOOTARGS="pmos.debug-shell loglevel=4 regulator_ignore_unused" sh /tmp/armar_imagen.sh
# Por qué a mano: boot-deploy pierde la cabecera MTK «KERNEL» al anexar el DTB y deja
# /boot/initramfs con su propia cabecera «RECOVERY» (si se agrega otra, queda doble y el kernel
# no encuentra el initramfs). LK quita UNA cabecera al cargar. El kernel trae ARM_ATAG_DTB_COMPAT:
# los ATAG de LK pisan memoria/initrd/cmdline; los valores de /chosen quedan de respaldo.
set -e
apk add -q dtc mtk-mkimage android-tools-mkbootimg >/dev/null 2>&1 || true
mkinitfs >/tmp/mkinitfs.log 2>&1 || true        # boot-deploy puede fallar; solo queremos /boot/initramfs
# boot-deploy falla DESPUÉS de escribir /boot/initramfs (esperado). Pero si mkinitfs no lo dejó
# fresco (<120 s), abortamos para no empaquetar un ramdisk viejo en silencio.
[ -s /boot/initramfs ] || { echo "mkinitfs no generó /boot/initramfs (ver /tmp/mkinitfs.log)"; exit 1; }
[ -n "$(find /boot/initramfs -mmin -2 2>/dev/null)" ] || { echo "/boot/initramfs no es reciente: mkinitfs falló antes de reescribirlo"; exit 1; }
W=/tmp/armar; rm -rf $W; mkdir -p $W; cd $W
# boot-deploy deja /boot/initramfs YA con cabecera MTK (88168858 «RECOVERY»): se quita para no duplicarla.
if [ "$(head -c 4 /boot/initramfs | od -A n -t x1 | tr -d ' ')" = "88168858" ]; then
  tail -c +513 /boot/initramfs > rd
else
  cp /boot/initramfs rd
fi
INITRD=$W/rd
# magics del descompresor de initramfs del kernel: gzip, xz, zstd, lz4-legacy(0221), lz4-frame(0422), lzma, bzip2
case "$(head -c 2 $INITRD | od -A n -t x1 | tr -d ' ')" in 1f8b|fd37|28b5|0221|0422|5d00|425a) ;; *) echo "initramfs sin formato conocido"; exit 1;; esac
SZ=$(stat -c %s $INITRD)
START=$((0x84000000)); END=$((START + SZ))
DTBSRC=$(find /boot/dtbs -name mt8127-alcatel-8080.dtb 2>/dev/null | head -1)
[ -n "$DTBSRC" ] || { echo "no encuentro mt8127-alcatel-8080.dtb en /boot/dtbs (¿lo compiló el kernel?)"; exit 1; }
cp "$DTBSRC" dtb
# clk_ignore_unused/pd_ignore_unused: evitan que el framework apague el reloj del framebuffer de LK.
# (Además vienen en CONFIG_CMDLINE del kernel vía ATAG_DTB_COMPAT_CMDLINE_EXTEND; esto lo hace explícito.)
# console= va SIEMPRE en el /chosen de respaldo: si el camino ATAG no transporta cmdline, la
# shell de depuración igual sale por tty0 y por el serie USB (ttyGS0).
BA="${BOOTARGS:-pmos.debug-shell} console=tty0 console=ttyGS0,115200 clk_ignore_unused pd_ignore_unused"
fdtput -t s dtb /chosen bootargs "$BA"
fdtput -t x dtb /chosen linux,initrd-start $(printf %x $START)
fdtput -t x dtb /chosen linux,initrd-end   $(printf %x $END)
[ $(( $(fdtget -t x dtb /chosen linux,initrd-end | sed 's/^/0x/') - $(fdtget -t x dtb /chosen linux,initrd-start | sed 's/^/0x/') )) -eq $SZ ] || { echo "initrd mal fijado"; exit 1; }
cat /boot/vmlinuz dtb > k-dtb
mtk-mkimage KERNEL k-dtb k-mtk
mtk-mkimage RECOVERY $INITRD r-mtk     # UNA sola cabecera, como la recovery de fábrica (LK la quita)
mkbootimg --kernel k-mtk --ramdisk r-mtk --base 0x80000000 --kernel_offset 0x00008000 \
  --ramdisk_offset 0x04000000 --second_offset 0x00f00000 --tags_offset 0x00000100 \
  --pagesize 2048 --cmdline "console=tty0 console=ttyGS0,115200 pmos.debug-shell clk_ignore_unused pd_ignore_unused" -o boot.img
T=$(stat -c %s boot.img)
[ $T -le 16777216 ] || { echo "boot.img $T > 16 MB"; exit 1; }
echo "initramfs=$SZ initrd=0x$(printf %x $START)-0x$(printf %x $END) boot.img=$T"
fdtget dtb /chosen bootargs
sha256sum boot.img
