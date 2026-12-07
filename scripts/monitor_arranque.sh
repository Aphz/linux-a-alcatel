#!/bin/zsh
# Manda la tablet a recovery (Linux) y registra cada 0,5 s qué ve el Mac: interfaces nuevas,
# puertos serie USB y el telnet de depuración. Solo lectura (no escribe nada en la tablet).
#
# === EDITAR ANTES DE USAR ===
# Número de serie de la tablet tal como lo muestra `adb devices` (Android debe estar encendido).
S="<SERIE_TABLET>"
# Carpeta donde se guardan los registros.
OUT="${OUT:-./logs}"
[[ "$S" == "<SERIE_TABLET>" ]] && { echo "Edita la variable S con la serie de tu tablet (adb devices)"; exit 1; }
mkdir -p $OUT
L=$OUT/monitor_$(date +%Y%m%d_%H%M%S).txt
ANTES=$(ifconfig -l)
until [ "$(adb -s $S shell getprop sys.boot_completed </dev/null | tr -d '\r')" = 1 ]; do sleep 2; done
T0=$(date +%s)
adb -s $S reboot recovery </dev/null
PREV=""
TTYSTARTED=0
VISTOS=""
PIDS=()
TELNETDONE=0
for i in {1..140}; do
  t=$(( $(date +%s) - T0 ))
  NUEVAS=""
  for x in $(ifconfig -l); do
    if [[ " $ANTES " != *" $x "* ]]; then
      st=$(ifconfig $x 2>/dev/null | awk '/status/{print $2}')
      ip=$(ifconfig $x 2>/dev/null | awk '/inet /{print $2}')
      NUEVAS="$NUEVAS $x:$st:$ip"
    fi
  done
  TTYS=( /dev/cu.usbmodem*(N) )
  K="if=[$NUEVAS] tty=[${TTYS[*]}]"
  if [[ "$K" != "$PREV" ]]; then echo "t=${t}s $K" >> $L; PREV="$K"; fi
  # Lector simple (sin stty ni escrituras) en cada puerto nuevo; el del preloader (READY) sirve de autoprueba.
  for tt in $TTYS; do
    if [[ " $VISTOS " != *" $tt "* ]]; then VISTOS="$VISTOS $tt"; cat $tt > $L.${tt:t}.t${t}s 2>&1 & PIDS+=($!); fi
  done
  if (( TELNETDONE == 0 )) && nc -z -G 1 172.16.42.1 23 2>/dev/null; then
    TELNETDONE=1
    ( { printf 'dmesg\ncat /proc/cmdline\n'; sleep 3 } | nc -G 2 172.16.42.1 23 > $L.telnet 2>&1 ) & PIDS+=($!)
  fi
  (( t > 70 )) && break
  sleep 0.5
done
kill $PIDS 2>/dev/null
echo "== $L"; cat $L
for f in $L.cu.*(N); do echo "== $f ($(wc -c < $f) bytes)"; strings $f | tail -60; done
[[ -f $L.telnet ]] && { echo "== telnet"; strings $L.telnet | tail -80; }
