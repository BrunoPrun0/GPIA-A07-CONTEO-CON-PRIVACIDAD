"""Comprueba que este Python tenga las versiones exactas de requirements.txt. Sale con 1 si falta algo.

Lo usa iniciar_plataforma.bat para decidir si debe instalar. Solo lee metadatos: no carga las librerías.
"""
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

faltan = []
for linea in (Path(__file__).parent / "requirements.txt").read_text(encoding="utf-8").splitlines():
    if "==" not in linea or linea.startswith(("#", "-")):
        continue
    nombre, pedida = linea.strip().split("==")
    try:
        instalada = version(nombre).split("+")[0]  # torch agrega "+cpu"
    except PackageNotFoundError:
        instalada = "no instalada"
    if instalada != pedida:
        faltan.append(f"  {nombre}: se necesita {pedida}, hay {instalada}")
if faltan:
    print("\n".join(faltan))
sys.exit(1 if faltan else 0)
