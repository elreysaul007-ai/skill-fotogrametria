# proyecto.json

Rutas absolutas o relativas al JSON (las del bloque `informe`, relativas a la carpeta que contiene la entrega). Obligatorios: `nombre`, `epsg`, `salida`, y `origen` o los archivos sueltos.

| Clave | Uso |
|---|---|
| `nombre`, `sigla`, `nombre_archivo` | la sigla y el nombre de archivo se deducen |
| `origen` | carpeta del proyecto Pix4D o de lo exportado de Metashape |
| `ortomosaico`, `dsm`, `dtm`, `nube`, `nube_terreno`, `nube_vegetacion` | solo si no se detectan; las nubes admiten lista |
| `salida` | carpeta `ENTREGA_PROY` del proyecto |
| `intervalos` | metros: `[2]`, `[1, 0.5, 0.25]`… |
| `celda_dtm` 0.2, `malla` 1, `suavizado` 1, `curva_minima` 2 | valores por defecto |
| `clases_terreno` [2, 11], `clases_vegetacion` [3, 4, 5] | clases LAS |
| `fotos` | fotos del vuelo: cuenta, fecha, horas, dron y posiciones |
| `fotos_campo` | van a `6_Galeria_Fotografica` y al anexo |
| `puntos_control` | TXT/CSV `ID X Y Z` |

Bloque `informe`: `empresa` {`nombre`, `contacto`, `logo`} (membrete; el logo es una imagen PNG o JPG), `departamento`, `municipio`, `proyecto`, `contratante`, `programa`, `app_vuelo`, `traslape_lateral`, `traslape_frontal`, `personal` {rol: nombre}, `vuelos` [..], `tipo_altura`, `gnss_marca`, `gnss_modelo`, `bms` [{`nombre`, `material`, `placa`, `dimensiones`, `ubicacion`, `fotos`}], `metodo_aux`, `aux_material`, `aux_ubicacion`, `fotos_aux`, `capturas_mision`, `capturas_config`, `fotos_personal`, `fotos_dron`. Opcionales para cambiar textos: `fecha_informe`, `subtitulo`, `objetivo`, `entregables`, `fechas_horas`, `dias`, `procesamiento`, `texto_captura`, `texto_dron`, `dron`, `area_ha`, `n_imagenes`.

Los puntos de `puntos_control` que no están en `bms` van a la monografía de auxiliares. Las coordenadas de los BM se toman de ese archivo.
