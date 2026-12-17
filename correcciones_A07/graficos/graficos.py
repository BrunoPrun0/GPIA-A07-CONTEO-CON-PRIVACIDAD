"""Burnup y burndown del producto, y burndown del Sprint 9, con sus CSV de datos.

    python correcciones_A07/graficos/graficos.py            # corte 17/12; el cierre del 18/12 va punteado
    python correcciones_A07/graficos/graficos.py --cerrado  # usar SOLO cuando el 18/12 ya esté todo entregado

Fuente: story points y fechas de término de Jira (leídas el 17/12/2026). SCRUM-42, 48, 49, 51 y 52
figuran terminadas en Jira desde el 17/12 a la 01:07, pero se cuentan el 18/12, cuando se entregan.
"""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).parent
CERRADO = "--cerrado" in sys.argv
AZUL, NARANJA, TINTA, GRIS, GRILLA = "#257de0", "#f47230", "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": TINTA,
                     "axes.labelcolor": GRIS, "xtick.color": GRIS, "ytick.color": GRIS})

# --- datos ---
HITOS = ["Inicio", "S3", "S4", "S5", "S6", "S7", "S8", "S9\n11/12", "S9\n17/12", "S9\n18/12"]
PLAN = [0, 6, 26, 36, 42, 70, 78, 78, 78, 78]
HECHO = [0, 6, 26, 36, 42, 42, 49, 62, 76, 86]
ALCANCE = [78] * 6 + [88] * 4
# Sprint 9: 33 SP seleccionados. Término en Jira: 10/12 SCRUM-55 (4); 11/12 SCRUM-37, 56 y 58 (9);
# 12/12 SCRUM-39 (3); 17/12 SCRUM-43, 45 y 50 (7); 18/12 SCRUM-42, 48, 49, 51 y 52 (10).
DIAS = ["Inicio", "10/12", "11/12", "12/12", "13/12", "14/12", "15/12", "16/12", "17/12", "18/12"]
CERRADOS = [0, 4, 9, 3, 0, 0, 0, 0, 7, 10]
PENDIENTE = [33 - sum(CERRADOS[:i + 1]) for i in range(len(DIAS))]
IDEAL = [round(33 * (1 - i / 9), 1) for i in range(10)]
assert PENDIENTE[-1] == 0


def lienzo(titulo, sub, etiquetas, ymax, ylabel):
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    fig.subplots_adjust(left=.08, right=.80, top=.82, bottom=.16)
    fig.text(.08, .935, titulo, fontsize=15, weight="bold")
    fig.text(.08, .885, sub, fontsize=10.5, color=GRIS)
    ax.set_xticks(range(len(etiquetas)), etiquetas)
    ax.set_ylim(0, ymax)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color=GRILLA, lw=.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#bdbdbd")
    return fig, ax


def real(ax, y):
    x = range(len(y))
    n = len(y) if CERRADO else len(y) - 1
    ax.plot(x[:n], y[:n], color=AZUL, lw=2.4, marker="o", ms=6.5, mec="white", mew=1.2, zorder=4, clip_on=False)
    if not CERRADO:
        ax.plot(x[-2:], y[-2:], color=AZUL, lw=2, ls=(0, (2, 2)), zorder=3)
        ax.plot(x[-1], y[-1], "o", ms=7, mfc="white", mec=AZUL, mew=1.8, zorder=4, clip_on=False)


CIERRE = "" if CERRADO else " Punteado: cierre previsto con la entrega del 18/12."
pie = dict(fontsize=8.5, color=GRIS)

fig, ax = lienzo("Burnup del producto", "Story points acumulados al cierre de cada sprint." + CIERRE, HITOS, 100, "Story points")
ax.step(range(10), ALCANCE, where="mid", color=GRIS, lw=1.8)
ax.plot(range(10), PLAN, color=NARANJA, lw=2, ls=(0, (5, 2)))
real(ax, HECHO)
for i, dy in ((4, -14), (6, -14), (7, -14), (8, -16)):
    ax.annotate(HECHO[i], (i, HECHO[i]), (6, dy), textcoords="offset points", weight="bold")
ax.annotate("CR-01: −8 y +18 SP", (5.5, 88), (-6, 6), textcoords="offset points", ha="right", fontsize=9.5, color=GRIS)
for y, t in ((91.5, "Alcance vigente: 88"), (84.5, f"Terminado{'' if CERRADO else ' (previsto)'}: 86"), (77, "Plan original: 78")):
    ax.text(9.25, y, t, va="center", fontsize=10)
fig.text(.08, .03, "Fuente: Jira, proyecto SCRUM. S7 sin cierres: las tareas dependían del acceso a la cámara. Quedan 2 SP sin hacer (SCRUM-46, Could).", **pie)
fig.savefig(AQUI / "burnup_producto.png")

fig, ax = lienzo("Burndown del Sprint 9", "Story points pendientes al final de cada día (selección: 33 SP)." + CIERRE, DIAS, 36, "Story points pendientes")
ax.plot(range(10), IDEAL, color=NARANJA, lw=2, ls=(0, (5, 2)))
real(ax, PENDIENTE)
for i in (0, 1, 2, 3, 7, 8, 9):
    ax.annotate(PENDIENTE[i], (i, PENDIENTE[i]), (7, 7), textcoords="offset points", weight="bold")
ax.text(3.15, 22.2, "Ideal", fontsize=10)
ax.text(5, 18, "Pendiente real", fontsize=10, ha="center")
fig.text(.08, .03, "Fuente: fechas de término en Jira. Varios cierres se registraron en lote, por lo que la fecha puede ser posterior al trabajo.", **pie)
fig.savefig(AQUI / "burndown_sprint9.png")

RESTO = [a - t for a, t in zip(ALCANCE, HECHO)]
RESTO_PLAN = [78 - p for p in PLAN]
fig, ax = lienzo("Burndown del producto", "Story points pendientes al cierre de cada sprint." + CIERRE, HITOS, 90, "Story points pendientes")
ax.plot(range(10), RESTO_PLAN, color=NARANJA, lw=2, ls=(0, (5, 2)), clip_on=False)
real(ax, RESTO)
for i in (0, 1, 2, 3, 5, 6, 7, 8, 9):
    ax.annotate(RESTO[i], (i, RESTO[i]), (7, 7), textcoords="offset points", weight="bold")
ax.text(4.65, 13, "Plan original", fontsize=10, ha="right")
ax.text(1.75, 62, "Pendiente real", fontsize=10)
ax.text(6, 46.5, "CR-01: −8 y +18 SP", fontsize=9.5, color=GRIS, ha="center")
fig.text(.08, .03, "Fuente: Jira, proyecto SCRUM. SP contados en el sprint asignado a cada tarea; sin historial diario. Quedan 2 SP sin hacer (SCRUM-46, Could).", **pie)
fig.savefig(AQUI / "burndown_producto.png")

for nombre, cab, filas in (
    ("burnup_producto.csv", ["hito", "plan_acumulado", "terminado_acumulado", "alcance_vigente", "pendiente", "tipo"],
     [(h.replace("\n", " "), p, t, a, a - t) for h, p, t, a in zip(HITOS, PLAN, HECHO, ALCANCE)]),
    ("burndown_sprint9.csv", ["dia", "sp_cerrados", "pendiente", "ideal", "tipo"], list(zip(DIAS, CERRADOS, PENDIENTE, IDEAL)))):
    with open(AQUI / nombre, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows([*fila, "real" if CERRADO or i < len(filas) - 1 else "previsto"] for i, fila in enumerate(filas))
