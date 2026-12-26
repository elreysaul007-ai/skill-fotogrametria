# skill-fotogrametria

Skill para **Claude** y **Codex**: planifica puntos de control en Google Earth y arma la entrega de un proyecto fotogramétrico con dron (ortomosaico, DTM, DSM, nube, curvas, galería e informe en Word).

## Instalar
1. Descarga este repositorio (**Code > Download ZIP**) y copia la carpeta `skill-fotogrametria` completa, sin cambiarle el nombre:

   | Programa | Para todos tus proyectos | Solo para un proyecto |
   |---|---|---|
   | Claude Code | `~/.claude/skills/` | `.claude/skills/` |
   | Codex | `~/.agents/skills/` | `.agents/skills/` |

   `~` es tu carpeta de usuario (en Windows, `%USERPROFILE%`).
2. Desde la carpeta de la skill, instala las librerías de Python 3.12: `pip install -r requirements.txt`
3. Abre una sesión nueva y pide, por ejemplo, "planifica los puntos de control de este polígono". También puedes llamarla por su nombre: `/skill-fotogrametria` en Claude Code, `$skill-fotogrametria` en Codex.

## Qué necesita cada parte (Windows)
| Parte | Requisito |
|---|---|
| Comprobar puntos y crear el KML | Python |
| Cuadrícula UTM y animación | Google Earth Pro |
| Entrega (carpetas 1 a 5) | ArcGIS Pro con Spatial Analyst y 3D Analyst |
| Informe (carpeta 7) | Python; Word para actualizar índices y crear el PDF |
| Procesar las fotos | Pix4Dmapper o Agisoft Metashape, con su licencia |

Los servidores MCP que nombra la skill (`google-earth`, `pix4d`, `metashape`) **no vienen incluidos** y son opcionales: sin ellos, procesa y exporta tú desde el programa y usa la skill para la entrega.

ArcGIS Pro y Google Earth se detectan solos. Si ArcGIS Pro no aparece, pon la ruta de su `python.exe` en la variable de entorno `ARCGIS_PYTHON`.

## Probar
Desde la carpeta `skill-fotogrametria`:

    python scripts/puntos_control.py ejemplos/poligono.kml ejemplos/puntos.csv prueba.kml

## Tu membrete
En `proyecto.json`, bloque `informe`, llena `empresa`: `nombre`, `contacto` y `logo` (ruta de la imagen). Las rutas son relativas; ver `skill-fotogrametria/references/proyecto_json.md`.

## Licencia
MIT. Ver `LICENSE`.
