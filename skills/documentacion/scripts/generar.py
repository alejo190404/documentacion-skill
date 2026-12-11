"""Genera el documento de diseño detallado (.docx) a partir de un YAML y de plantillas/plantilla.docx.

Uso: python generar.py <datos.yaml> <salida.docx>

Todo campo ausente, vacio o nulo en el YAML sale como "NA" en el Word.
Los diagramas Mermaid se renderizan con Mermaid CLI (mmdc). Si falta mmdc o un diagrama
tiene errores, se omite del Word y se imprime una linea "ADVERTENCIA:" en stderr.
Codigos de salida: 0 correcto (aunque haya advertencias), 1 error de entrada, 2 falta una dependencia.
"""
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import yaml
    from docx.shared import Cm
    from docxtpl import DocxTemplate, InlineImage
    from jinja2 import ChainableUndefined, Environment, Undefined
except ImportError as e:
    print(f"Falta la dependencia '{e.name}'. Instalar con: python -m pip install -r "
          f"{Path(__file__).resolve().parent.parent / 'requirements.txt'}", file=sys.stderr)
    sys.exit(2)

PLANTILLA = Path(__file__).resolve().parent.parent / "plantillas" / "plantilla.docx"
INSTALAR_MMDC = "npm install -g @mermaid-js/mermaid-cli"
ANCHO_CM, ALTO_MAX_CM = 16, 20


def na(valor):
    return "NA" if valor is None or valor == "" or isinstance(valor, Undefined) else valor


def diagramas(datos: dict) -> list[dict]:
    """Diagramas con codigo, en orden de aparicion en el documento."""
    lista = [datos.get("diagramaArquitectura")]
    for comp in datos.get("componentes") or []:
        lista += (comp or {}).get("diagramas") or []
    return [d for d in lista if isinstance(d, dict) and d.get("codigo")]


def tamano(png: Path) -> dict:
    """Ancho de pagina; si la imagen queda muy alta, se limita por alto."""
    ancho, alto = struct.unpack(">II", png.read_bytes()[16:24])
    if ANCHO_CM * alto / ancho > ALTO_MAX_CM:
        return {"height": Cm(ALTO_MAX_CM)}
    return {"width": Cm(ANCHO_CM)}


def renderizar(doc, lista: list[dict], tmp: Path) -> list[str]:
    """Agrega 'imagen' y 'numero' a cada diagrama que se pudo renderizar. Devuelve advertencias."""
    if not lista:
        return []
    mmdc = shutil.which("mmdc")
    if not mmdc:
        return [f"no se incluyeron {len(lista)} diagramas porque falta Mermaid CLI. Instalar con: {INSTALAR_MMDC}"]
    avisos, numero = [], 0
    for i, diag in enumerate(lista):
        mmd, png = tmp / f"{i}.mmd", tmp / f"{i}.png"
        mmd.write_text(diag["codigo"], encoding="utf-8")
        r = subprocess.run([mmdc, "-i", str(mmd), "-o", str(png), "-s", "3", "-b", "white"],
                           capture_output=True, text=True)
        if r.returncode or not png.exists():
            error = (r.stderr or r.stdout).strip().splitlines()
            avisos.append(f"no se incluyo el diagrama '{diag.get('titulo')}': {' | '.join(error[:5])}")
            continue
        numero += 1
        diag["imagen"] = InlineImage(doc, str(png), **tamano(png))
        diag["numero"] = numero
    return avisos


def generar(datos: dict, salida: Path) -> list[str]:
    """Genera el Word y devuelve las advertencias."""
    doc = DocxTemplate(PLANTILLA)
    with tempfile.TemporaryDirectory() as tmp:
        avisos = renderizar(doc, diagramas(datos), Path(tmp))
        doc.render(datos, Environment(undefined=ChainableUndefined, finalize=na, autoescape=True))
        salida.parent.mkdir(parents=True, exist_ok=True)
        doc.save(salida)
    return avisos


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 1
    entrada, salida = Path(sys.argv[1]), Path(sys.argv[2])
    try:
        datos = yaml.safe_load(entrada.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as e:
        print(f"No se pudo leer {entrada}: {e}", file=sys.stderr)
        return 1
    for aviso in generar(datos, salida):
        print(f"ADVERTENCIA: {aviso}", file=sys.stderr)
    print(f"Documento generado: {salida.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
