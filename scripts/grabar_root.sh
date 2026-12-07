#!/bin/zsh
# Graba un boot parcheado con Magisk (root) en la tablet. OPCIONAL: no hace falta para postmarketOS.
# Reversa: grabar_root.sh --revertir  (vuelve a grabar el boot original de ESTA tablet)
#
# === EDITAR ANTES DE USAR (no hay valores personales en este archivo) ===
DECK="<SERIE_TABLET>"                 # serie de la tablet a grabar (adb devices)
PROTEGER=("<SERIE_OTRA>")             # series de otras tablets que NO deben estar conectadas (puede quedar vacío)
B="<CARPETA_DE_RESPALDO>"             # carpeta con tu respaldo: boot_raw.img (original) y boot_magisk.img (parcheado)
MTK="<RUTA_A_MTKCLIENT>/mtk.sh"       # wrapper de mtkclient
HASH_ORIGINAL="<SHA256_DE_TU_BOOT_RAW>"       # sha256 de tu boot_raw.img
HASH_MAGISK="<SHA256_DE_TU_BOOT_MAGISK>"      # sha256 de tu boot_magisk.img
# Offset/largo de la partición boot (de la GPT de la 8080; confírmalo con `mtk printgpt`).
OFF=0x1D80000; LEN=0x1000000
# ============================================================
set -e
for v in "$DECK" "$B" "$MTK" "$HASH_ORIGINAL" "$HASH_MAGISK"; do
  [[ "$v" == "<"* ]] && { echo "ERROR: edita las variables al inicio del script (quedan marcadores <...>)"; exit 1; }
done
if [[ "$1" == "--revertir" ]]; then IMG=$B/boot_raw.img; ESPERADO=$HASH_ORIGINAL; QUE="boot ORIGINAL (quitar root)";
else IMG=$B/boot_magisk.img; ESPERADO=$HASH_MAGISK; QUE="boot con MAGISK (root)"; fi
REAL=$(shasum -a 256 "$IMG" | cut -d' ' -f1)
[[ "$REAL" == "$ESPERADO" ]] || { echo "ERROR: la imagen no coincide con su hash. No se graba nada."; exit 1; }
# Guardas (mtkclient graba el primer equipo en preloader; no filtra por serie):
OTROS=$(adb devices 2>/dev/null | awk 'NR>1 && $1!="" && $1!="'$DECK'" && $2!=""{print $1}')
if [[ -n "$OTROS" ]]; then echo "ERROR: hay otras tablets por adb: $OTROS — desenchúfalas."; exit 1; fi
for P in $PROTEGER; do
  [[ "$P" == "<"* ]] && continue
  if adb devices 2>/dev/null | grep -q "$P"; then echo "ERROR: la tablet protegida ($P) está conectada. Desenchúfala primero."; exit 1; fi
done
USB=$(system_profiler SPUSBDataType 2>/dev/null | awk -v deck="$DECK" '
  /Vendor ID: 0x(1bbb|0e8d)/ {mtk=1; n++; next}
  /Vendor ID:/ {mtk=0; next}
  mtk && /Serial Number:/ {if($3==deck) d++; else bad=bad" "$3}
  END{ if(bad!="") print "serie-distinta:"bad; else if(n>d) print "mediatek-sin-serie" }')
if [[ -n "$USB" ]]; then echo "ERROR: hay otro equipo Alcatel/MediaTek por USB ($USB) — desenchúfalo."; exit 1; fi
echo "Se va a grabar: $QUE"
echo "Destino: partición boot (offset $OFF, largo $LEN) de la tablet que entre en modo preloader."
echo "Antes: SOLO la tablet a grabar ($DECK) enchufable; las demás DESENCHUFADAS."
read "OK?Escribe GRABAR para continuar: "
[[ "$OK" == "GRABAR" ]] || { echo "Cancelado. No se grabó nada."; exit 1; }
if adb devices | grep -q "^$DECK"; then
  echo "Reiniciando la tablet para entrar al preloader…"; ( sleep 4; adb -s $DECK reboot </dev/null ) &
else
  echo "Tablet sin adb: enchúfala APAGADA cuando aparezca 'Waiting for PreLoader'."
fi
"$MTK" multi "wo $OFF $LEN $IMG;reset"
echo "La tablet queda apagada: presiona Power para encenderla."
echo "Listo. Desenchufa y enciende la tablet normal."
