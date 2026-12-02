"""Mide las cifras de cobertura y de falsa alarma que cita la documentación (no es parte de la suite ni del CI).

Uso::

    python scripts/medir_cobertura.py bootstrap --reps 1000
    python scripts/medir_cobertura.py fase2 --reps 1000

``bootstrap``: cobertura al 95 % de los intervalos de Pp y Ppk (clásico y BCa) con datos exponenciales(1), LSL = −2 y USL = 5
(verdad: Pp = 7/6 y Ppk = 1). ``fase2``: falsa alarma por punto (prueba 1, panel I) de ``phase_one`` + ``phase2`` con datos
normales; nominal 0,0027. El error estándar de una proporción con 1 000 repeticiones es ≈ 0,007 (cobertura) y ≈ 0,0002 a 0,0008
(falsa alarma).
"""
from __future__ import annotations

import argparse
import warnings

import numpy as np

import pccpy as pp

LSL, USL = -2.0, 5.0
VERDAD = {"pp": (USL - LSL) / 6.0, "ppk": min(USL - 1.0, 1.0 - LSL) / 3.0}


def cobertura(n: int, reps: int, bootstrap: bool) -> dict[str, float]:
    aciertos = {"pp": 0, "ppk": 0}
    for r in range(reps):
        x = np.random.default_rng(9000 + r).exponential(1.0, n)
        kw = dict(ci_method="bootstrap", n_boot=500, seed=r) if bootstrap else {}
        c = pp.capability_analysis(x, lsl=LSL, usl=USL, **kw)
        for k in aciertos:
            lo, hi = getattr(c, f"{k}_ci")
            aciertos[k] += lo <= VERDAD[k] <= hi
    return {k: v / reps for k, v in aciertos.items()}


def falsa_alarma(n_fase1: int, reps: int, nuevos: int = 2000) -> float:
    tasas = []
    for r in range(reps):
        rng = np.random.default_rng(300 + r)
        fase1 = pp.phase_one(pp.imr_chart, rng.normal(0, 1, n_fase1))
        v = fase1.phase2(rng.normal(0, 1, nuevos), tests=(1,)).violations()
        tasas.append(((v["panel"] == "I") & (v["prueba"] == 1)).sum() / nuevos)
    return float(np.mean(tasas))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("caso", choices=["bootstrap", "fase2"])
    ap.add_argument("--reps", type=int, default=300)
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    if a.caso == "bootstrap":
        for n in (30, 60, 200):
            print(f"n={n:3d}  clásico {cobertura(n, a.reps, False)}  BCa {cobertura(n, a.reps, True)}")
    else:
        for n1 in (25, 50, 100, 300):
            print(f"n Fase I = {n1:3d}  falsa alarma por punto = {falsa_alarma(n1, a.reps):.4f}")


if __name__ == "__main__":
    main()
