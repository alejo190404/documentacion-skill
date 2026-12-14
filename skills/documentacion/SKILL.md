---
name: documentacion
description: Usar cuando el usuario pida generar el documento Word de la plantilla Documento de Diseño Detallado y Desarrollo del requerimiento para un repositorio (rama actual, otra rama local o repositorio remoto). Escanea el repositorio, arma un YAML y genera el .docx con diagramas Mermaid.
---

# Documentacion

## Metadatos
- version: 3.1.0
- fecha: 2026-12-11
- cambios:
  - La skill solo genera el documento Word de diseño detallado con `plantillas/plantilla.docx`.
  - Flujo: escaneo completo del repositorio -> YAML -> `scripts/generar.py` -> `.docx`.
  - 3.1.0: diagramas Mermaid (arquitectura y por componente) renderizados con Mermaid CLI.

En este documento, `<skill>` es la carpeta que contiene este SKILL.md.

## Requisitos de entorno
- Python 3.12 o superior (`python --version` o `python3 --version`). Si falta o la version es menor, detener el flujo e indicar como instalarlo.
- Dependencias: `python -m pip install -r <skill>/requirements.txt` (docxtpl, PyYAML).
- Git en la linea de comandos.
- Mermaid CLI para los diagramas: `npm install -g @mermaid-js/mermaid-cli` (requiere Node.js). Sin el, el documento se genera sin diagramas.
- Navegador Chromium para Mermaid CLI. En Windows se usa Chrome o Edge si estan instalados; si no hay ninguno: `npx puppeteer browsers install chrome-headless-shell`.

## Entradas
- Repositorio: ruta local (por defecto, el directorio actual), varias rutas si el documento abarca varios repositorios, o una URL remota.
- Rama: opcional.

## Flujo

### 1. Preparar el origen del escaneo
Por cada repositorio:
- **Sin rama indicada, o la rama indicada es la actual**: escanear la carpeta tal como esta en disco, incluidos los cambios sin commit. No ejecutar comandos de git que modifiquen la copia de trabajo.
- **Rama local distinta de la actual**: crear un worktree temporal y escanearlo. No usar `git checkout`, para no tocar la copia de trabajo ni los cambios pendientes del usuario:
  ```
  git -C <repo> worktree add <carpeta_temporal> <rama>
  ```
- **Repositorio remoto (URL)**:
  ```
  git clone --branch <rama> <url> <carpeta_temporal>
  ```
  Si falla por autenticacion, detener el flujo e indicar al usuario como configurar sus credenciales de git.
- Las carpetas temporales se crean en el directorio temporal del sistema y se eliminan al final del flujo (`git worktree remove <carpeta>` para el worktree), aunque el flujo falle.

### 2. Escaneo completo
- Archivos a considerar: `git ls-files` mas `git ls-files --others --exclude-standard` (sin commit, no ignorados). Omitir binarios, imagenes y lockfiles.
- Leer los puntos de entrada, la configuracion, los manifiestos de dependencias (package.json, pom.xml, requirements.txt, etc.), la infraestructura como codigo, los scripts de base de datos, el README y los tests. Con eso, entender que hace el componente, con que se integra y como se despliega.
- Datos de git: nombre del repositorio (carpeta o URL), rama (`git rev-parse --abbrev-ref HEAD`) y `git config user.name`.

### 3. Preguntar los datos faltantes
En un solo mensaje, preguntar al usuario los datos que el codigo no da:
- `codigoRequerimiento` y `tituloRequerimiento`.
- `nombreCoordinador` y aprobadores adicionales (seccion, nombre, cargo), si los hay.
- `linkArquitecturaAprobada`: preguntar qué diagrama de arquitectura aprobado existe y dónde está alojado.
- `descripcionRequerimiento`: proponer un borrador basado en el escaneo y pedir que lo confirme o lo corrija.
- Casos de prueba: proponer los obtenidos de los tests del repositorio y pedir el valor de "Aprobado".
- Confirmar el `tipo` inferido de cada componente.
Lo que el usuario no responda queda sin valor en el YAML (sale "NA").

### 4. Escribir el YAML
- Ruta: `docs/diseno-<repo>-<rama>.yaml` en el repositorio local escaneado. Si el origen es un clon temporal, en `docs/` del directorio de trabajo actual. Con varios repositorios, `<repo>` es el del primero.
- Esquema: `<skill>/plantillas/ejemplo.yaml`. Usar exactamente esas claves.
- Regla general: si no se encuentra informacion para un campo o una seccion, se omite o se deja vacio y el Word muestra "NA". No inventar nombres, fechas, cargos ni datos tecnicos.
- Valores que YAML interpreta como booleanos (Si, No) van entre comillas.

Guia por campo:
- `fechaElaboracion`: fecha actual, DD/MM/AAAA.
- `nombreResponsable`: `git config user.name`.
- `diagramaArquitectura` (obligatorio): `titulo` y `codigo` Mermaid (`flowchart`). Muestra los componentes, sus integraciones (bases de datos, colas, APIs externas, gateways) y el sentido de los flujos, solo con lo que se ve en el codigo o la configuracion. Si no hay informacion suficiente, omitirlo (sale "NA").
- `componentes`: uno por repositorio. `repositorio`: nombre del repositorio; `nombre`: nombre del componente; `tipo`: API, Microservicio, Lambda, Batch, Libreria, Frontend, Base de datos, etc.
- Tabla del componente (encabezado: `tituloRequerimiento` en mayusculas):
  - `tipoCambio`: `Creacion`, `Modificacion` o `Existente`. `descripcion`: que hace el componente, que lo activa y con que se integra (2-4 lineas).
  - `funcionesPrincipales`: lista de `nombre` (funcion o metodo, p. ej. `handler()`) y `descripcion` (una linea). Solo las del flujo principal.
  - `caracteristicas`: lista de `nombre` y `descripcion` (integraciones, variables de entorno, concurrencia, seguridad).
  - `limitaciones`: lista de `nombre` y `descripcion` (limites de tamaño, tiempos de espera, validaciones que rechazan entradas). `memoria`: texto sobre uso de memoria o almacenamiento temporal; sale como la ultima viñeta de Limitaciones.
  - `parametrosEntrada` y `parametrosSalida`: evento, request o argumentos que recibe, y respuesta o payload que produce, con sus campos.
  - `anexos`: texto; `No aplica` si no hay.
- `componentes[].archivos`: solo los archivos relevantes (puntos de entrada, controladores, servicios, modelos, configuracion, scripts de BD, IaC). Dejar fuera tests, assets y archivos generados. `tipoCambio`: `Existente`. `descripcionCambio`: una linea sobre lo que hace el archivo. Si pasan de ~40 filas, agrupar por carpeta (`archivo: src/servicios/`).
- `componentes[].diagramas` (opcionales): lista de `titulo` y `codigo`. `sequenceDiagram` para el flujo principal del componente; `erDiagram` si hay scripts de base de datos. No agregar diagramas que repitan el de arquitectura.
- Mermaid: sintaxis valida, etiquetas cortas, sin estilos ni colores; entre comillas las etiquetas con parentesis, llaves o caracteres especiales (`a["consultar(cuenta)"]`).
- `depuraciones`: solo si el codigo crea tablas, archivos, logs u objetos que crecen y se depuran (jobs de limpieza, TTL, politicas de ciclo de vida). Un elemento por objeto: `objeto`, `descripcion`, `tipo`, `periodicidad`, `proceso`.
- `backups`: solo si hay respaldo configurado en el codigo o en la IaC. Un elemento por objeto: `objeto`, `descripcion`, `tipo`, `frecuencia`, `dias`, `hora`, `retencion`.
- `componentesAdicionales`: colas, topicos, buckets, jobs, certificados u otros recursos de infraestructura de los que dependa el componente. `nombre` y `tipo`.
- `funcionalidades`: `programas` (artefactos que se entregan), `baseDatos` (tablas, columnas o indices que crean o modifican los scripts), `scripts` (cada script y que contiene), `parametrizaciones` (variables, propiedades y feature flags, con sus valores por ambiente si estan en el repo) y `arquitectura` (enlaces o documentos de arquitectura que haya en el repo).
- `anexos`: el ticket del requerimiento y los documentos o enlaces relevantes. `codigo` y `descripcion`.
- `verificacionesAdicionales`: analisis estatico, pruebas de integracion o de seguridad que esten configurados en el pipeline del repo.
- `casosPrueba`: uno por componente. Todos los test relevantes. `id` (CP-01, CP-02...), `componente` (el `nombre` del componente al que pertenece la prueba), `descripcion`, `resultado` (resultado esperado) y `aprobado`.

### 5. Generar el Word
- Ruta de salida: la misma del YAML, con extension `.docx`. Si el YAML o el `.docx` ya existen, preguntar antes de sobrescribir.
- Ejecutar (usar `python3` si `python` no apunta a 3.12+):
  ```
  python "<skill>/scripts/generar.py" "<ruta.yaml>" "<ruta.docx>"
  ```
- Codigos de salida: 0 correcto; 1 error al leer el YAML (corregirlo y repetir); 2 falta una dependencia de Python (mostrar la instruccion que imprime el script).
- Lineas `ADVERTENCIA:` en stderr (con codigo 0): un diagrama no se incluyo en el Word.
  - "no se incluyo el diagrama '<titulo>': <error>": corregir el codigo Mermaid de ese diagrama en el YAML y repetir este paso, maximo 2 intentos.
  - "falta Mermaid CLI" o "falta el navegador": no reintentar; no es un error del codigo Mermaid.

### 6. Cierre
- Eliminar las carpetas temporales del paso 1.
- Informar las rutas del `.docx` y del `.yaml`. Repetir las advertencias que queden; si falta Mermaid CLI o el navegador, indicar que el documento no incluye diagramas y dar la instruccion de instalacion que imprimio el script. Pedir al usuario que revise el `.docx`. Para corregirlo, se edita el YAML y se vuelve a ejecutar el paso 5 sin escanear de nuevo.
- Recordar que, al abrir el documento, se actualiza la tabla de contenido (clic derecho > Actualizar campos) si cambio la paginacion.

## Plantilla
`<skill>/plantillas/plantilla.docx` es la plantilla estandar del banco con las etiquetas convertidas a sintaxis docxtpl (Jinja2): `{{ campo }}`, `{%p for %}` y `{%tr for %}`. Si el banco publica una nueva version de la plantilla, hay que volver a poner esas etiquetas en los mismos lugares.

## Limites
- No modificar el codigo del repositorio escaneado. Solo se escriben los archivos de `docs/`.
- Escribir en español neutro, claro y profesional, sin emojis.
