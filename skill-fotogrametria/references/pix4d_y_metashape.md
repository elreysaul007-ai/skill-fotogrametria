# Qué exportar de cada programa

## Pix4Dmapper (MCP pix4d)
`analizar_fotos → crear_proyecto → importar_gcp → configurar_opciones → abrir_proyecto → iniciar_proceso → marcar_gcp → reoptimizar → informe_calidad`.
- Paso 2: nube LAS y **clasificación de la nube activada** (sin ella no hay `Solo_Terreno.las` ni DTM).
- Paso 3: DSM y ortomosaico GeoTIFF con las teselas unidas.
- En el JSON basta `"origen": "proceso"`: se buscan `*_transparent_mosaic*.tif`, `*_dsm.tif` y `*_densified_point_cloud*.las` (acepta varias partes).

## Metashape (MCP metashape)
`analizar_fotos → nuevo_proyecto → cargar_fotos → alinear → importar_gcp → marcar_gcp → depurar_enlace, optimizar → errores_gcp → profundidad, nube, filtrar_confianza, clasificar_terreno, dem, ortomosaico`.
- Exportar, todo en la misma zona UTM: ortomosaico TIF, DSM TIF y **la nube LAS completa con sus clases**. También sirven aparte la nube de terreno y la de vegetación.
- Exportar cada proyecto a su propia carpeta y usarla como `origen`. Si la carpeta tiene varios proyectos, indicar los archivos uno por uno (`ortomosaico`, `dsm`, `nube`…).
- Si solo hay nubes de terreno y vegetación, la entrega sale, pero avisa que falta la nube completa.

## Terreno
Por defecto el DTM se hace desde la nube de terreno. Para usar un DTM ya editado en el programa, ponerlo en `"dtm"`. Si no hay nube, se usa el DTM encontrado en `origen`.
