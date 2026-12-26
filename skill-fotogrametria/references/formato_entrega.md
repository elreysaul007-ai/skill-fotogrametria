# Formato de entrega (7 carpetas)

`<Nombre>` = nombre del proyecto con guiones bajos; `<sigla>` = iniciales en minúscula (Loma Verde → `lv`).

| Carpeta | Contenido | Cómo se hace |
|---|---|---|
| `1_Ortomosaico` | `Ortomosaico_<Nombre>_<GSD>cm.tif` + `.tfw` + `.prj` | copia sin remuestrear, RGBA |
| `2_DTM` | ESRI GRID `dtm_<sigla>` + `info`, `.ovr`, `.aux.xml` | LAS de terreno → ráster 0.20 m, BINNING AVERAGE LINEAR |
| `3_DSM` | `Proceso_<sigla>_dsm.tif` + `.tfw` + `.prj` | copia sin remuestrear |
| `4_Nube_de_Puntos` | `Nube_de_Puntos.txt` (tabuladores) y `.xls`: PUNTO, ESTE, NORTE, ALTURA | malla de 1 m sobre el DTM |
| `4_…\LAS` | `Proceso_<sigla>_group1_densified_point_cloud.las`, `Solo_Terreno.las`, `Solo_Vegetacion.las` | nube completa y separada por clases |
| `4_…\SHP` | `Nube_de_Puntos_DTM.shp` (Id, PUNTO, POINT_X, POINT_Y, ALTURA) | la misma malla |
| `5_Curvas_de_nivel\CAD` | `Curvas_<Nombre>_DTM_<intervalo>.dwg` (2018, polilíneas con elevación) | Contour → SmoothLine PAEK 1 m → ExportCAD |
| `5_…\GIS` | `Curvas_<Nombre>_<intervalo>.shp` (campo Contour) | sin tramos de menos de 2 m |
| `6_Galeria_Fotografica` | fotos de campo | si no hay, queda vacía y avisa |
| `7_Informe` | `InformeDeTrabajo_<Nombre>.docx` | ver abajo |

Sistema: WGS84 UTM (19S = 32719, 20S = 32720).

## Informe
Portada (fecha, INFORME METODOLOGICO, subtítulo) · Índice e índice de figuras · 1 Introducción · 2 Objetivo general · 3 Objetivos específicos · 4 Alcances y/o entregables · 5 Metodología (5.1 misión, 5.2 equipos, 5.3 personal) · 6 Captura de imágenes in situ · 7 Monografía de punto (una por BM + una general de auxiliares con tabla) · 8 Productos obtenidos (ortomosaico, DTM, DSM, curvas, curvas sobre DTM y sobre ortomosaico) · 9 Anexos (galería, características del dron).

## Notas
- TXT con fin de línea de Windows.
- La malla en `.xls` se parte en hojas de 65 535 filas; con más de 327 675 puntos sale `.xlsx`.
- Sin capturas de la app de vuelo, la figura de la misión muestra la posición de las fotos (EXIF) sobre el ortomosaico.
