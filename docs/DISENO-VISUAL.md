# Diseño visual: «Deck de campo»

El lenguaje visual del proyecto. Lo usan las gráficas de `docs/img/` y será la base del entorno gráfico del deck en la tablet. El mundo es el equipo de campo de noche: un plano técnico, una carta topográfica y la luz ámbar de una linterna sobre la mesa de trabajo.

![Paleta](img/paleta.svg)

## Dirección

- **Producto:** Linux mainline en la Alcatel Pixi 3 (10) 8080, base de un cyberdeck que trabaja sin red. Va dirigido a quien quiera repetirlo en su propia unidad.
- **Carácter:** sobrio, exacto y de taller.
- **Mundo:** planos técnicos, curvas de nivel y una linterna ámbar.
- **Momento:** cada pieza tiene un solo elemento rico y todo lo demás queda en calma. En el banner es la tablet con la interfaz, en estado la barra 7/1/4, en arranque la tarjeta recovery, en particiones el bloque recovery y en hardware el chip MT8127.
- **Firma:** el chaflán a 45° en una esquina, que reemplaza a la esquina redondeada.

## Paleta

| Rol | Código | Uso |
|---|---|---|
| Fondo | `#15130F` | Lienzo: tierra nocturna, casi negro cálido |
| Panel | `#1F1C17` | Tarjetas y filas |
| Elevado | `#2A261F` | Superficie sobre un panel (bloques internos, teclas) y grilla de fondo |
| Línea | `#3D362C` | Bordes de 1 px |
| Texto | `#EDE6D6` | Texto principal (hueso) |
| Secundario | `#A89F8C` | Detalle, ejes y valores secundarios |
| Tenue | `#8A8272` | Metadatos y notas (contraste ≈ 4,8:1 sobre el fondo) |
| Ámbar de señal | `#F2A33A` | Único acento: el camino o la pieza que importa. También marca el estado pendiente |
| Verde campo | `#A3C46B` | Estado: funciona |
| Rojo bengala | `#E5533D` | Estado: no funciona o peligro |
| Azul radio | `#5DA9C9` | Información (reservado; casi no se usa) |

Reglas:

- Las superficies son siempre neutras y tranquilas. El color queda para el acento y los estados.
- El ámbar marca una sola idea por pieza: el camino o la parte que importa (las flechas del arranque, el bloque recovery, el chip), además del estado pendiente. Nunca va de relleno.
- No se usan brillos, sombras de color, degradados entre tonos ni bordes de neón. La profundidad se logra con el paso panel → elevado y una línea fina.

## Formas

- **Biseles a 45°:** chaflán de 8 px en paneles (4 px en etiquetas y teclas), en la esquina superior izquierda y en la inferior derecha. El chip y la tablet llevan chaflanes propios.
- **Marcas de registro:** escuadras de 16 px en las cuatro esquinas del lienzo, con el color tenue.
- **Grilla:** celdas de 24 px en `#2A261F` al 55 %, apenas visible.
- **Curvas de nivel:** solo en el banner. Son contornos irregulares en el color de línea, con una curva maestra más marcada cada cinco, y se funden hacia el lado del texto.
- **Espaciado:** grilla de 4 px, con márgenes de 48 y separaciones de 4, 8, 12, 16, 24 y 32. Los elementos iguales tienen el mismo tamaño, y el espacio dentro de un grupo es menor que el espacio entre grupos.

## Tipografía

- **Interfaz:** la sans del sistema (`-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif`).
- **Cifras, código y metadatos:** la mono del sistema (`ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace`), con cifras tabulares. Se usa para offsets, IP, rutas, comandos, versiones y la línea «hoja n/4».
- **Pesos:** 400 y 500. Nada de negritas de 700 o más.
- **Jerarquía:** se marca por tamaño y color, no por peso. Título 28, subtítulo 15 secundario, cuerpo 14–15 y metadatos 13 mono tenue. Nunca menos de 13 px.
- **Mayúsculas:** se escribe en minúscula de oración, sin rótulos en MAYÚSCULAS con espaciado. Las únicas mayúsculas son las de los nombres propios y los identificadores literales (`KERNEL`, `RECOVERY`, `ARM_ATAG_DTB_COMPAT`).
- **Textos breves:** sin punto final ni exclamaciones, y sin itálica.
- **Fuentes:** no se cargan fuentes externas, porque GitHub no las carga dentro de `<img>`.

## Estados

Un cuadro de 8 × 8 px (nunca un círculo) más una palabra mono en color secundario. Cuando el estado va solo se encierra en una etiqueta biselada de línea fina:

- funciona: cuadro verde campo
- pendiente: cuadro ámbar
- no funciona: cuadro rojo bengala

El color vive solo en el cuadro. El texto y el marco siguen neutros.

## Íconos

Dibujo de línea propio a 20 px, con trazo de 1,5, esquinas en inglete y el color del texto secundario. Hay uno por fila, en una columna fija. No se usan emojis ni fuentes de íconos.

## Para el entorno gráfico del deck

La pantalla de la tablet del banner es el primer boceto: barra superior con el nombre y la interfaz activa, filas biseladas con una etiqueta y un valor mono, un cuadro de estado y una línea de comandos con cursor ámbar. Las mismas reglas valen ahí: superficies quietas, un solo acento, sin animaciones en bucle y, si algo se mueve, que sea breve y explique un cambio.

## Fuentes de las reglas

Las reglas de calidad (grilla de 4 px, un acento, minúscula de oración, pesos 400–500, un solo momento por pieza) se adaptaron de *unslop*, de Damir Sokolovsky ([@heydamir](https://x.com/heydamir)), con licencia CC BY 4.0.

Las gráficas son SVG autocontenidos: no usan JavaScript, `foreignObject` ni recursos externos. Se generan con [`scripts/graficas/gen.py`](../scripts/graficas/gen.py) (`python3 scripts/graficas/gen.py .` desde la raíz del repo); si cambia el estado del port, se edita ahí y se regeneran.
