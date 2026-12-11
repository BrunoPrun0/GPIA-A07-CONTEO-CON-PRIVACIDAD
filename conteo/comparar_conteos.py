"""Compara el conteo manual con el del sistema, tramo por tramo, con IN y OUT por separado.

Usar SOLO después de terminar el conteo manual del tramo (protocolo ciego).

    python conteo/comparar_conteos.py \
        --manual  conteo/conteo_manual_test_3500-4000.csv  conteo/conteo_manual_test_7200-7700.csv \
        --sistema conteo/test_3500-4000_Bext_eventos.csv    conteo/test_7200-7700_Bext_eventos.csv

- Totales: error absoluto porcentual |sistema − manual| / manual, por dirección y en total.
- Emparejamiento por tiempo (tolerancia --tol, 3 s por defecto): muestra qué cruces del sistema
  coinciden con una marca manual. Así se ve si un total "correcto" esconde un error que se compensa
  con otro (por ejemplo, un cruce perdido y otro falso).
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path


def a_segundos(txt: str) -> float:
    s = 0.0
    for p in txt.split(":"):
        s = s * 60 + float(p)
    return s


def leer(ruta: Path, linea: str | None = None) -> list[tuple[float, str]]:
    with ruta.open(encoding="utf-8-sig") as f:
        filas = list(csv.DictReader(f))
    return [(a_segundos(r["tiempo_video"]), r["evento"]) for r in filas
            if r.get("evento") in ("IN", "OUT") and (linea is None or r.get("linea", linea) == linea)]


def emparejar(manual, sistema, tol):
    """Empareja, por dirección, cada cruce del sistema con la marca manual más cercana sin usar."""
    pares, solo_m, solo_s = [], [], []
    for ev in ("IN", "OUT"):
        M = sorted(t for t, e in manual if e == ev)
        S = sorted(t for t, e in sistema if e == ev)
        usadas = set()
        for ts in S:
            cand = [(abs(ts - tm), i) for i, tm in enumerate(M) if i not in usadas and abs(ts - tm) <= tol]
            if cand:
                _, i = min(cand)
                usadas.add(i)
                pares.append((M[i], ts, ev))
            else:
                solo_s.append((ts, ev))
        solo_m += [(tm, ev) for i, tm in enumerate(M) if i not in usadas]
    return pares, solo_m, solo_s


def mmss(seg: float) -> str:
    return f"{int(seg // 60):02d}:{seg % 60:05.2f}"


def epa(sist: int, man: int) -> str:
    return f"{abs(sist - man) / man * 100:.1f} %" if man else ("0.0 %" if sist == 0 else "n/d")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--manual", nargs="+", required=True, type=Path)
    p.add_argument("--sistema", nargs="+", required=True, type=Path)
    p.add_argument("--linea", default="Bext", help="línea a usar del CSV del sistema (por defecto Bext)")
    p.add_argument("--tol", type=float, default=3.0, help="tolerancia en segundos para emparejar cruces")
    p.add_argument("--detalle", action="store_true", help="lista los cruces sin pareja")
    a = p.parse_args()
    if len(a.manual) != len(a.sistema):
        raise SystemExit("Debe haber un CSV del sistema por cada CSV manual, en el mismo orden.")

    tot = dict(mIN=0, mOUT=0, sIN=0, sOUT=0, pares=0, solo_m=0, solo_s=0)
    print(f"{'tramo':40} {'IN man/sis':>11} {'OUT man/sis':>12} {'error IN':>9} {'error OUT':>10} {'coinciden':>10}")
    for fm, fs in zip(a.manual, a.sistema):
        M, S = leer(fm), leer(fs, a.linea)
        mi, mo = sum(e == "IN" for _, e in M), sum(e == "OUT" for _, e in M)
        si, so = sum(e == "IN" for _, e in S), sum(e == "OUT" for _, e in S)
        pares, solo_m, solo_s = emparejar(M, S, a.tol)
        print(f"{fm.stem:40} {mi:>5}/{si:<5} {mo:>6}/{so:<5} {epa(si, mi):>9} {epa(so, mo):>10} {len(pares):>4} de {len(M)}")
        if a.detalle:
            for t, ev in sorted(solo_m):
                print(f"    solo manual  {mmss(t)} {ev}   (el sistema no lo contó, o lo contó a más de {a.tol:g} s)")
            for t, ev in sorted(solo_s):
                print(f"    solo sistema {mmss(t)} {ev}   (posible falso positivo o dirección distinta)")
        for k, v in dict(mIN=mi, mOUT=mo, sIN=si, sOUT=so, pares=len(pares), solo_m=len(solo_m), solo_s=len(solo_s)).items():
            tot[k] += v

    man, sis = tot["mIN"] + tot["mOUT"], tot["sIN"] + tot["sOUT"]
    print("-" * 98)
    print(f"{'TOTAL':40} {tot['mIN']:>5}/{tot['sIN']:<5} {tot['mOUT']:>6}/{tot['sOUT']:<5} "
          f"{epa(tot['sIN'], tot['mIN']):>9} {epa(tot['sOUT'], tot['mOUT']):>10} {tot['pares']:>4} de {man}")
    print(f"\nError total (IN+OUT): {epa(sis, man)}  ·  meta del charter: < 5 %")
    print(f"Cruces emparejados: {tot['pares']} de {man} manuales · sin pareja: {tot['solo_m']} manuales, {tot['solo_s']} del sistema")


if __name__ == "__main__":
    main()
