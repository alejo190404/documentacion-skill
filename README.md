# documentacion-skill

Skill `documentacion` para agentes de IA. Genera el documento Word de diseño detallado y desarrollo con la plantilla estandar del banco, a partir de un escaneo completo de un repositorio (rama actual, otra rama local o repositorio remoto). Funciona en Windows, macOS y Linux.

Flujo: el agente escanea el repositorio, pregunta los datos que el codigo no da, escribe `docs/diseno-<repo>-<rama>.yaml` y ejecuta `scripts/generar.py`, que produce `docs/diseno-<repo>-<rama>.docx`.

Sigue el estandar [Agent Skills](https://agentskills.io): toda la carpeta `skills/documentacion/` es el skill. Para instalarlo en cualquier herramienta, se copia esa carpeta.

```
skills/documentacion/
  SKILL.md                 instrucciones del agente
  requirements.txt         dependencias de Python
  scripts/generar.py       YAML -> Word
  plantillas/plantilla.docx  plantilla del banco con etiquetas docxtpl
  plantillas/ejemplo.yaml  esquema de datos de la plantilla
tests/                     pruebas del repositorio (no forman parte del skill)
```

## Requisitos

| Dependencia | Instalacion |
|---|---|
| Python 3.12+ | Windows: `winget install Python.Python.3.12` · macOS: `brew install python@3.12` · Linux: `sudo apt install python3.12 python3.12-venv` |
| docxtpl y PyYAML | `python -m pip install -r skills/documentacion/requirements.txt` |
| Git | https://git-scm.com/downloads |
| Mermaid CLI (`mmdc`), para los diagramas | `npm install -g @mermaid-js/mermaid-cli` (requiere Node.js). Sin el, el Word se genera sin diagramas y el script lo advierte. |

## Instalacion

### Un comando (cualquier herramienta compatible)

```
npx skills add alejo190404/documentacion-skill
```

El CLI [`skills`](https://github.com/vercel-labs/skills) detecta los agentes instalados (Claude Code, GitHub Copilot, Codex, Cursor, entre otros) y copia el skill en la carpeta que corresponde a cada uno.

### Manual

Clona el repositorio y copia `skills/documentacion` en la carpeta de skills de tu herramienta:

| Herramienta | Global (usuario) | Por proyecto |
|---|---|---|
| Claude Code | `~/.claude/skills/documentacion` | `.claude/skills/documentacion` |
| GitHub Copilot (VS Code) | `~/.copilot/skills/documentacion` | `.github/skills/documentacion` |
| Otras (Codex, etc.) | `~/.agents/skills/documentacion` | `.agents/skills/documentacion` |

macOS / Linux:

```
git clone https://github.com/alejo190404/documentacion-skill.git
mkdir -p ~/.claude/skills
cp -R documentacion-skill/skills/documentacion ~/.claude/skills/
python3.12 -m pip install -r ~/.claude/skills/documentacion/requirements.txt
```

Windows (PowerShell):

```
git clone https://github.com/alejo190404/documentacion-skill.git
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse documentacion-skill\skills\documentacion "$env:USERPROFILE\.claude\skills\"
py -3.12 -m pip install -r "$env:USERPROFILE\.claude\skills\documentacion\requirements.txt"
```

Cambia `.claude` por la carpeta de tu herramienta (consulta la tabla anterior).

## Uso del script

El agente ejecuta el script, pero tambien se puede usar directamente:

```
python skills/documentacion/scripts/generar.py <datos.yaml> <salida.docx>
```

- El esquema del YAML esta en `skills/documentacion/plantillas/ejemplo.yaml`. Todo campo ausente, vacio o nulo sale como "NA".
- Los diagramas (`diagramaArquitectura` y `componentes[].diagramas`) van como codigo Mermaid en el YAML y se insertan como imagen. Si falta `mmdc` o un diagrama tiene errores, se omite y el script imprime `ADVERTENCIA:` en stderr.
- Codigos de salida: `0` si todo salio bien, `1` si el YAML no se pudo leer y `2` si falta una dependencia.

## Desarrollo

```
python3.12 -m venv .venv
.venv/bin/pip install -r skills/documentacion/requirements.txt   # Windows: .venv\Scripts\pip
.venv/bin/python tests/test_generar.py
```
