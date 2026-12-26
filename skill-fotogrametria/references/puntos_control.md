# Planificación de puntos de control en Google Earth

Antes del vuelo, a partir del KML del polígono. Los scripts controlan Google Earth Pro directamente. Las herramientas `volar_a`, `dibujar`, `captura_google_earth`… son de un servidor MCP de Google Earth, opcional: sin él, abrir los KML a mano (doble clic) y mirar con `cuadricula_ge.py`.

## Criterio
- Un punto cada **~300 m, con tolerancia de ±50 m**: los dos vecinos más cercanos entre 250 y 350 m.
- **Si el usuario pide una cantidad fija de puntos, manda la cantidad**: repartirlos parejo y decirle qué separación resulta (comprobar con otro rango, p. ej. `280 450`). Ejemplo: 136.59 ha con 15 puntos = 310–449 m.
- En áreas grandes (más de ~100 ha), decirle cuántos puntos salen a 300 m antes de colocarlos: 136.59 ha dieron 23 y al reducir a 15 se repartieron así (11 por el borde y 4 adentro).
- **Junto a caminos o cruces de calle**, en suelo despejado. **Donde no haya camino se coloca igual**, en suelo despejado o borde de parcela: el técnico llega por donde pueda. Nunca sobre techos, árboles, patios cerrados ni propiedad sin acceso.
- La mayoría cerca del perímetro, **por dentro**, cubriendo las esquinas, y uno o dos al centro.
- Pocos puntos: 8 en 66 ha, 10 en 58 ha y 15 en 137 ha son buenas referencias. En áreas grandes, repartir más puntos al interior.
- Pin rojo `red-circle`, nombres PC1, PC2… y polígono verde con la superficie.
- Ejemplo ficticio para probar: `ejemplos/poligono.kml` y `ejemplos/puntos.csv`.

## Si el usuario tiene apuro ("ubica de una vez", "sin navegar")
Una vista general o pocos sectores, `puntos_control.py`, abrir el KML y entregar la tabla. Sin revisión punto por punto ni animación; decirle claramente que no se revisaron de cerca y que el técnico confirma el lugar exacto.

## El polígono está dibujado en Google Earth, sin archivo
- Los dibujos nuevos no están en `myplaces.kml` hasta que se guarda. Comprobar por coordenadas: hay muchos "Untitled Polygon" y no se debe tomar otro.
- Para sacar los vértices exactos: seleccionar el polígono en Lugares y pulsar Ctrl+C; el portapapeles recibe el KML completo. Guardarlo como `poligono.kml`. Si el asistente puede controlar la pantalla, lo hace con permiso; si no, pedir al usuario clic derecho > "Guardar lugar como…" en formato KML. No calcar esquinas de una captura.

## Pasos
1. Abrir el polígono (`abrir_kml`) y mirar la vista general, luego de cerca por sectores (`volar_a` con 250–450 m de distancia + `captura_google_earth`).
   Para leer coordenadas: `python scripts/cuadricula_ge.py poligono.kml s 620 E,N E,N …` (cuadrícula UTM cada 100 m; espera a que la cámara se quede quieta, porque capturar antes da errores de hasta 45 m). Máximo 6 sectores por llamada.
2. Elegir los puntos en UTM y escribir `puntos.csv` (`nombre,este,norte`).
3. `python scripts/puntos_control.py poligono.kml puntos.csv salida.kml` — comprueba distancias, que estén dentro y la cobertura. Preguntar antes de sobrescribir (`--si`).
4. Revisar cada punto de cerca con los pines puestos y correr los que caigan mal. Para probar, usar `dibujar` y `borrar_de_capa` (solo los propios ids), no reabrir el KML una y otra vez.
5. Presentar con la animación (abajo), salvo que tenga apuro, y entregar tabla de coordenadas, KML y avisos: acceso, cielo despejado, fecha de la imagen. Si hacen falta puntos de verificación, se miden aparte.

## Cambiar la cantidad o borrar los anteriores
1. Calcular y comprobar la nueva distribución primero, con otro nombre de KML.
2. En Lugares (el asistente si controla la pantalla; si no, el usuario): clic en la capa anterior, verificar que es la seleccionada, Supr, leer el nombre en el aviso y aceptar. Borrar solo la capa que abrió el asistente.
3. Abrir el KML nuevo y verificar. Queda en "Lugares temporales": recordarle "Guardar en Mis lugares".

## Animación de colocación
Letrero con la cantidad de puntos → vuela a cada uno (1 s), aparece el pin con un aro amarillo y espera 0,5 s, con "Colocando PC3 · 3 de 10" y barra de avance → vista general con todos.

    cd <carpeta del proyecto>
    python <skill>/scripts/animar_puntos.py puntos.kml version1 [vuelo_s] [pausa_s] [dia]
    python <skill>/scripts/reproducir_puntos.py version1 29

- Mirar `salida/hoja_<version>.jpg` antes de decir que funciona. Duración = 11 s + 1,5 s por punto.
- **Mirar antes la pantalla**: `captura_google_earth` + `listar_capa`. Si hay marcas sueltas (cuadrículas de apoyo, pruebas), salen en la animación. Borrar las propias; si son de otra sesión, preguntar al usuario ANTES de lanzar.
- Google Earth es uno solo: si otra sesión lo está moviendo, no animar a la vez.
- **Ocultar antes la capa fija** de puntos (desmarcarla en Lugares), o los pines ya se verán desde el inicio.
- Cada versión con **nombre nuevo y un día anterior**: así las versiones ya abiertas quedan ocultas. Reabrir el mismo KML hace que Google Earth pregunte y bloquee la ventana.
- No cerrar la barra de reproducción durante la muestra: los letreros se enciman. Para repetir, doble clic en "COLOCAR PUNTOS …".
- El letrero va al 88 % de la altura; más arriba lo tapa la barra de tiempo.
- `AnimatedUpdate` hacia otro archivo no funciona; por eso se anima con `TimeSpan` y la hora del recorrido.
- Borrar o desmarcar en el panel Lugares exige ratón real (control de pantalla con permiso, o el usuario). Quitar solo lo que abrió el asistente; si el usuario está usando el ratón, no insistir.

## "Vuelve a colocar los puntos"
Repetir la misma distribución aprobada, no rediseñarla:
1. Guardar siempre `puntos_<proyecto>.csv` junto a la animación.
2. Si falta el KML de puntos, regenerarlo con `puntos_control.py` y avisarle.
3. Limpiar marcas sueltas, `animar_puntos.py` con versión y día nuevos, `reproducir_puntos.py` y revisar la hoja de cuadros.
4. Cerrar con la tabla de coordenadas, cómo repetir la animación y los avisos de campo.
