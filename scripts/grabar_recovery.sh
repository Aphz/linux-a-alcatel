#!/bin/zsh
# Graba una imagen de prueba de postmarketOS en la partición RECOVERY de la Alcatel 8080.
# Android (partición boot) queda intacto: si Linux no arranca, la tablet sigue partiendo normal.
# Uso:  grabar_recovery.sh <imagen.img>     (graba la imagen de prueba)
#       grabar_recovery.sh --revertir       (devuelve la recovery original de esta tablet)
#
# === EDITAR ANTES DE USAR (no hay valores personales en este archivo) ===
# Serie de la tablet que se va a grabar (la que muestra `adb devices`).
DECK="<SERIE_TABLET>"
# Series de OTRAS tablets Alcatel/MediaTek que NO deben estar conectadas (mtkclient graba el
# primer equipo que entre en preloader y no filtra por serie). Separadas por espacio; puede quedar vacío.
PROTEGER=("<SERIE_OTRA>")
# Ruta al wrapper de mtkclient (https://github.com/bkerler/mtkclient), p. ej. un script que active su venv.
MTK="<RUTA_A_MTKCLIENT>/mtk.sh"
# Carpeta con TU respaldo de la eMMC de ESTA tablet (debe contener recovery_raw.img, recortada de tu head.bin).
BK="<CARPETA_DE_RESPALDO>"
# SHA-256 de tu recovery_raw.img (calcúlalo tú con `shasum -a 256` justo después de respaldar).
RAW_SHA="<SHA256_DE_TU_RECOVERY_RAW>"
# Offset y largo de la partición recovery. Estos valores salen de la GPT de la 8080 (firmware vE6G-0);
# confírmalos con `mtk printgpt` en TU tablet antes de grabar.
OFF=0x2D80000; LEN=0x1000000          # recovery: 16 MB
# ============================================================
set -e
for v in "$DECK" "$MTK" "$BK" "$RAW_SHA"; do
  [[ "$v" == "<"* ]] && { echo "✖ Edita las variables al inicio del script (quedan marcadores <...>)"; exit 1; }
done

if [[ "$1" == "--revertir" ]]; then
  IMG=$BK/recovery_raw.img
  [[ "$(shasum -a 256 $IMG | cut -d' ' -f1)" == $RAW_SHA ]] || { echo "✖ recovery_raw.img no calza con su hash"; exit 1; }
else
  IMG="$1"
  [[ -f "$IMG" ]] || { echo "Uso: $0 <imagen.img> | --revertir"; exit 1; }
  [[ "$(head -c 8 "$IMG")" == "ANDROID!" ]] || { echo "✖ $IMG no es una imagen de arranque Android"; exit 1; }
  SZ=$(stat -f %z "$IMG")
  (( SZ <= 16777216 )) || { echo "✖ $IMG pesa $SZ bytes: no cabe en recovery (16 MB)"; exit 1; }
fi

# Guarda 1: por adb solo puede estar la del deck (si adb falla, OTROS queda vacío y seguimos a la guarda 2).
OTROS=$(adb devices 2>/dev/null | awk 'NR>1 && $1!="" && $1!="'$DECK'" && $2!=""{print $1}')
if [[ -n "$OTROS" ]]; then echo "✖ Hay otras tablets por adb: $OTROS — desenchúfalas (mtkclient no filtra por serie)"; exit 1; fi
for P in $PROTEGER; do
  [[ "$P" == "<"* ]] && continue
  if adb devices 2>/dev/null | grep -q "$P"; then echo "✖ La tablet protegida ($P) está conectada"; exit 1; fi
done
# Guarda 2: por USB no puede haber otro equipo Alcatel/MediaTek (0x1bbb / 0x0e8d) distinto de la del deck.
# Resetea la bandera en CADA 'Vendor ID' (no se arrastra entre bloques); n = bloques MediaTek, d = los que son el deck.
# Reporta serie distinta (BAD) y también un MediaTek SIN número de serie (n>d), típico en BROM/preloader.
USB=$(system_profiler SPUSBDataType 2>/dev/null | awk -v deck="$DECK" '
  /Vendor ID: 0x(1bbb|0e8d)/ {mtk=1; n++; next}
  /Vendor ID:/ {mtk=0; next}
  mtk && /Serial Number:/ {if($3==deck) d++; else bad=bad" "$3}
  END{ if(bad!="") print "serie-distinta:"bad; else if(n>d) print "mediatek-sin-serie" }')
if [[ -n "$USB" ]]; then echo "✖ Hay otro equipo Alcatel/MediaTek por USB ($USB) — desenchúfalo (mtkclient graba el primero que entre en preloader)"; exit 1; fi

echo "Imagen: $IMG"; shasum -a 256 "$IMG"
echo "Destino: partición recovery ($OFF, 16 MB) de la tablet $DECK. Boot/Android no se toca."
read "?Escribe GRABAR para seguir: " R; [[ "$R" == "GRABAR" ]] || { echo "Cancelado"; exit 1; }

# Relleno a 16 MB para no dejar restos de la recovery anterior.
TMP=$(mktemp -t recovery16); trap 'rm -f "$TMP"' EXIT
cp "$IMG" "$TMP"; truncate -s 16777216 "$TMP" 2>/dev/null || dd if=/dev/zero bs=1 count=0 seek=16777216 of="$TMP" 2>/dev/null

if adb devices | grep -q "^$DECK"; then
  # Reinicio en caliente: al pasar por el preloader, mtkclient (que ya está esperando) la toma.
  # No hace falta apagarla ni reenchufar el USB.
  echo "Reiniciando la tablet para entrar al preloader…"; ( sleep 4; adb -s $DECK reboot </dev/null ) &
else
  echo "Tablet sin adb: enchúfala APAGADA cuando aparezca 'Waiting for PreLoader'."
fi
# 'reset' al final: si no, la tablet queda detenida en el preloader (USB 0e8d:2000).
$MTK multi "wo $OFF $LEN $TMP;reset"
rm -f "$TMP"
echo "✔ Grabado. La tablet queda apagada: presiona Power; cuando arranque Android: adb reboot recovery."
