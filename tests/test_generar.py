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
    assert "src/servicios/" in t and "API: saldos-api" in t, "bucle de componentes/archivos"
    assert "SALDOS <A&B>" in t and "Componente 1" in t and "consultar_saldo():" in t, "tabla del componente"
    assert "Memoria: No guarda estado" in t and "Anexos: No aplica" in t, "tabla del componente"
    assert "CP-01\nsaldos-api\nConsulta de saldo" in t, "columna componente en casos de prueba"
    assert "Laura Diaz" in t and "CP-01" in t and "Tabla LOG_CONSULTAS" in t
    assert "Diseño detallado\nNA\nCoordinador" in t, "coordinador ausente debe salir NA"
    assert t.count("NA") >= 7 + 4, "backups vacio y funcionalidades vacias deben salir NA"

    vacio = Path(tmp) / "vacio.docx"
    g.generar({}, vacio)
    t = texto(vacio)
    assert "{{" not in t and "DISEÑO DETALLADO\n\nNA\n" in t, "sin diagrama de arquitectura sale NA"
    assert "Funciones principales:\nNA" in t and "Limitaciones:\nNA" in t and "Anexos: NA" in t, "tabla vacia sale NA"

    falso = Path(tmp) / "mmdc"  # simula mmdc sin navegador
    falso.write_text('#!/bin/sh\necho "Error: Could not find Chrome (ver. 131.0)" >&2\nexit 1\n')
    falso.chmod(0o755)
    g.shutil.which = lambda _: str(falso)
    if sys.platform != "win32":
        avisos = g.generar(copy.deepcopy(ejemplo), salida)
        assert len(avisos) == 1 and "falta el navegador" in avisos[0], avisos

    edge = Path(tmp) / "Edge" / "msedge.exe"  # simula Windows con Edge
    edge.parent.mkdir()
    edge.touch()
    nombre, rutas, propia = g.os.name, g.NAVEGADORES_WINDOWS, g.os.environ.pop("PUPPETEER_EXECUTABLE_PATH", None)
    g.os.name, g.NAVEGADORES_WINDOWS = "nt", [("%NO_EXISTE%", "x.exe"), (tmp, str(Path("Edge") / "msedge.exe"))]
    assert g.entorno_mmdc()["PUPPETEER_EXECUTABLE_PATH"] == str(edge)
    g.os.environ["PUPPETEER_EXECUTABLE_PATH"] = "propio"
    assert g.entorno_mmdc()["PUPPETEER_EXECUTABLE_PATH"] == "propio", "respeta la variable del usuario"
    g.os.name, g.NAVEGADORES_WINDOWS = nombre, rutas
    del g.os.environ["PUPPETEER_EXECUTABLE_PATH"]
    if propia:
        g.os.environ["PUPPETEER_EXECUTABLE_PATH"] = propia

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
