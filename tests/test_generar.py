"""Prueba de generar.py: python tests/test_generar.py

El render real de diagramas solo se prueba si mmdc esta en el PATH.
"""
import copy
import shutil
import sys
import tempfile
from pathlib import Path

import yaml
from docx import Document

SKILL = Path(__file__).resolve().parent.parent / "skills" / "documentacion"
sys.path.insert(0, str(SKILL / "scripts"))
import generar as g  # noqa: E402


def texto(ruta):
    d = Document(ruta)
    partes = [p.text for p in d.paragraphs]
    tablas = list(d.tables) + [t for s in d.sections for t in s.header.tables]
    partes += [c.text for t in tablas for r in t.rows for c in r.cells]
    return "\n".join(partes)


with tempfile.TemporaryDirectory() as tmp:
    ejemplo = yaml.safe_load((SKILL / "plantillas" / "ejemplo.yaml").read_text(encoding="utf-8"))
    datos = copy.deepcopy(ejemplo)
    datos["tituloRequerimiento"] = "Saldos <A&B>"
    del datos["nombreCoordinador"]
    salida = Path(tmp) / "out.docx"
    mmdc = shutil.which("mmdc")
    g.shutil.which = lambda _: None  # simula que falta mmdc
    avisos = g.generar(datos, salida)
    t = texto(salida)

    assert len(avisos) == 1 and "falta Mermaid CLI" in avisos[0], avisos
    assert not Document(salida).inline_shapes and "Figura" not in t, "sin mmdc no van diagramas"

    assert "{{" not in t and "{%" not in t, "quedaron etiquetas sin resolver"
    assert "Saldos <A&B>" in t, "caracteres especiales"
    assert "src/servicios/" in t and "Componente: saldos-api" in t, "bucle de componentes/archivos"
    assert "Laura Diaz" in t and "CP-01" in t and "Tabla LOG_CONSULTAS" in t
    assert "Diseño detallado\nNA\nCoordinador" in t, "coordinador ausente debe salir NA"
    assert t.count("NA") >= 7 + 4, "backups vacio y funcionalidades vacias deben salir NA"

    vacio = Path(tmp) / "vacio.docx"
    g.generar({}, vacio)
    t = texto(vacio)
    assert "{{" not in t and "DISEÑO DETALLADO\n\nNA\nNA\nComponente" in t, "sin diagrama de arquitectura sale NA"

    if mmdc:
        g.shutil.which = lambda _: mmdc
        datos = copy.deepcopy(ejemplo)
        datos["componentes"][0]["diagramas"].append({"titulo": "Roto", "codigo": "flowchart LR\n  a -->"})
        avisos = g.generar(datos, salida)
        t = texto(salida)
        assert len(avisos) == 1 and "'Roto'" in avisos[0], avisos
        assert len(Document(salida).inline_shapes) == 2 and "Figura 2. Consulta de saldo" in t
    else:
        print("mmdc no instalado: se omite la prueba de render")

print("ok")
