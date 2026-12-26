---
name: skill-fotogrametria
description: Proceso fotogramétrico con dron, de los puntos de control a la entrega, con fotos procesadas en Pix4Dmapper o Agisoft Metashape. Planifica puntos de control (GCP) en Google Earth desde el KML de un polígono (~300 m) y los muestra con una animación. Genera la entrega en 7 carpetas (ortomosaico, DTM, DSM, nube de puntos (LAS, SHP, TXT, XLS), curvas de nivel (DWG y SHP), galería e informe metodológico en Word). Úsala siempre que se hable de fotogrametría, fotos de dron, ortomosaico, DTM, DSM, nube densa, GCP, puntos de control, planificación de vuelo, curvas de nivel desde dron, Pix4D, Metashape, "la entrega del proyecto" o "el informe del vuelo", aunque no se nombre la skill.
compatibility: Windows y Python 3.12. Según la parte, Google Earth Pro, ArcGIS Pro (Spatial Analyst y 3D Analyst) y Word.
---

# SKILL Fotogrametria

El programa de proceso puede cambiar; **la entrega no**. Todo proyecto termina en `ENTREGA_PROY` con el formato de `references/formato_entrega.md`.

Todas las rutas de esta skill son relativas a su carpeta (`<skill>`); las del proyecto, relativas a la carpeta del trabajo. Requisitos e instalación: `README.md`.

## Antes del vuelo: puntos de control
Si el usuario da un polígono y pide puntos de control, sigue `references/puntos_control.md`: criterio (~300 m ± 50, junto a caminos pero también donde no los hay, perímetro y centro; si fija una cantidad, manda la cantidad), la comprobación y la animación de colocación en Google Earth. Esto no requiere elegir Pix4D o Metashape.

## Flujo
1. **Programa**: si el usuario no lo dijo, pregunta Pix4D o Metashape. Pide solo lo que falte: carpeta de fotos, GCP, zona UTM, intervalo de curvas.
2. **Procesar** con el MCP correspondiente, si está disponible; si no, guía al usuario para que lo haga en el programa. Exportar lo que indica `references/pix4d_y_metashape.md`. Confirma antes de lanzar procesos largos o sobrescribir.
3. **Escribir `proyecto.json`** junto al proyecto (`references/proyecto_json.md`; ejemplo en `ejemplos/proyecto.json`). Pregunta de una vez los datos del informe que no salen de los archivos: departamento, municipio, personal, app de vuelo, traslapes, cantidad de vuelos, GNSS, tipo de altura, monumentación de BM.
4. **Revisar entradas**: `python scripts/entrega.py proyecto.json --revisar`
5. **Generar**: `python scripts/entrega.py proyecto.json` (`--solo productos` o `--solo informe` para repetir una parte). Python 3.12 normal; el script llama solo al Python de ArcGIS Pro (necesita Spatial Analyst y 3D Analyst). Un proyecto de 6 ha tarda 1–3 min según las curvas (las de 50 cm son lo más lento); en proyectos grandes lánzalo en segundo plano.
6. **Verificar**: mira `_trabajo_entrega_<Nombre>/revision_informe.pdf` (queda fuera de la entrega), las curvas y el DTM. Transmite al usuario **todos** los AVISOS. Abre la carpeta de entrega.

## Reglas
- **No inventar datos.** Lo que falta sale en rojo como `[COMPLETAR: …]` en el informe; no se entrega al cliente hasta que no quede ninguno.
- El terreno se toma de la nube clasificada. Clases por defecto: terreno 2 y 11, vegetación 3, 4 y 5. En zonas sin construcciones (canteras, taludes) usa `"clases_terreno": [2, 6, 11]`; en zona urbana **no**, porque mete techos en el DTM.
- Comprueba qué altura traen los GCP (elipsoidal u ortométrica) y ponla en `tipo_altura`.
- GSD del nombre del ortomosaico: redondeado (2.6 cm → `3cm`).
- Informa el error de puntos de control y de verificación por separado.
- Los nombres de personas y clientes van solo en el `proyecto.json` de cada trabajo, nunca en la skill.
- Pix4D y Metashape no dan alturas idénticas: no mezcles productos de los dos en una misma entrega.

## Archivos
- `scripts/cuadricula_ge.py` (captura con cuadrícula UTM para leer coordenadas), `scripts/puntos_control.py` (comprueba la distribución y crea el KML), `scripts/animar_puntos.py` (animación) y `scripts/reproducir_puntos.py` (la reproduce y captura).
- `scripts/entrega.py` (entrada), `scripts/productos_arcpy.py` (carpetas 1–5), `scripts/informe.py` (carpeta 7).
- `scripts/ge.py`: control de Google Earth que usan los otros scripts.
- `assets/plantilla_informe.docx`: plantilla con marcas `{{…}}`; si se edita, conservar las marcas.
- `assets/dron/<modelo>/`: fotos (`1.png`, `2.png`) y `ficha.json` `{sección: {dato: valor}}` del dron. Hoy solo está el Phantom 4 Pro (su ficha va dentro de la plantilla). Para otro dron, crear la carpeta con datos del fabricante; sin ella se omite la ficha y se avisa.
