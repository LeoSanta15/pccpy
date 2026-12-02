"""Validación de la instalación: comprueba pccpy contra referencias independientes y genera un informe.

Cada comprobación calcula un resultado con pccpy y lo compara con una **referencia independiente**: una tabla publicada,
una fórmula escrita aparte con NumPy/SciPy, una definición matemática o una simulación con semilla fija. Sirve para
documentar que la versión instalada, en *este* entorno, da los resultados esperados (por ejemplo, para un expediente de
calidad), y se ejecuta sin pytest::

    python -m pccpy.validation                       # resumen y código de salida 0/1
    python -m pccpy.validation --markdown informe.md # informe completo con el entorno

**No es una validación contra Minitab**: Minitab es propietario y aquí no se compara con él. Valida las fórmulas y las
convenciones documentadas por Minitab y la bibliografía contra referencias abiertas.
"""
from __future__ import annotations

import argparse
import math
import platform
import sys
import warnings
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import scipy
from scipy import stats

from ._constants import control_chart_constants
from ._frames import etiquetas
from ._i18n import N_, tr

_COLUMNAS = {
    "id": N_("id"), "description": N_("descripción"), "source": N_("referencia"), "expected": N_("esperado"),
    "obtained": N_("obtenido"), "error": N_("error"), "tolerance": N_("tolerancia"), "passed": N_("correcta"),
}


@dataclass(frozen=True)
class Check:
    """Una comprobación: lo que debería salir (``expected``), lo que salió (``obtained``) y si coinciden."""

    id: str
    description: str
    source: str
    expected: np.ndarray
    obtained: np.ndarray
    tolerance: float
    error: float
    passed: bool
    detail: str = ""  # texto del error si la comprobación no pudo ejecutarse


@dataclass(frozen=True)
class _Definicion:
    id: str
    description: str  # texto en español marcado con N_()
    source: str
    funcion: Callable[[], tuple]
    tolerance: float
    relative: bool = False
    params: tuple = ()


_REGISTRO: list[_Definicion] = []


def _comprobacion(id: str, description: str, source: str, tolerance: float = 1e-9, relative: bool = False,
                  params: tuple = ()):
    """Registra una comprobación; la función devuelve ``(esperado, obtenido)`` (escalares o arreglos)."""

    def registrar(funcion):
        _REGISTRO.append(_Definicion(id, description, source, funcion, tolerance, relative, params))
        return funcion

    return registrar


# ── 1. constantes de las cartas ──────────────────────────────────────────────
_TABLA = {  # n: (d2, d3, c4, A2, A3, D3, D4, B3, B4); Montgomery, Introduction to SQC, apéndice VI
    2: (1.128, 0.853, 0.7979, 1.880, 2.659, 0.0, 3.267, 0.0, 3.267),
    5: (2.326, 0.864, 0.9400, 0.577, 1.427, 0.0, 2.114, 0.0, 2.089),
    10: (3.078, 0.797, 0.9727, 0.308, 0.975, 0.223, 1.777, 0.284, 1.716),
}
_CLAVES = ("d2", "d3", "c4", "A2", "A3", "D3", "D4", "B3", "B4")


def _constantes(n: int):
    c = control_chart_constants(n)
    return np.array(_TABLA[n]), np.array([c[k] for k in _CLAVES])


for _n in _TABLA:
    _comprobacion(f"constantes-n{_n}", N_("Constantes d2, d3, c4, A2, A3, D3, D4, B3 y B4 para n = {n}"),
                  "Montgomery, Introduction to Statistical Quality Control, tabla de factores", 6e-4, params=(_n,))(
        lambda n=_n: _constantes(n))


# ── 2. límites de control por fórmula manual ─────────────────────────────────
_X = np.array([10.2, 9.8, 10.5, 10.1, 9.7, 10.3, 10.0, 10.6, 9.9, 10.2, 10.4, 9.6, 10.1, 10.3, 9.8])
_G = np.array([[10.2, 9.8, 10.5, 10.1], [9.7, 10.3, 10.0, 10.6], [9.9, 10.2, 10.4, 9.6], [10.1, 10.3, 9.8, 10.0],
               [10.5, 10.2, 9.9, 10.4]])


def _d2_d3(n: int) -> tuple:
    """d2 = E[R] y d3 = sd[R] del rango de n normales estándar, por integración numérica."""
    from scipy import integrate, stats

    f, F = stats.norm.pdf, stats.norm.cdf
    d2 = integrate.quad(lambda x: 1 - F(x) ** n - (1 - F(x)) ** n, -10, 10, epsabs=1e-13, epsrel=1e-13)[0]
    er2 = integrate.dblquad(lambda y, x: n * (n - 1) * f(x) * f(y) * (F(y) - F(x)) ** (n - 2) * (y - x) ** 2,
                            -9, 9, lambda x: x, lambda x: 9, epsabs=1e-12, epsrel=1e-12)[0]
    return d2, math.sqrt(er2 - d2 * d2)


@_comprobacion("limites-imr", N_("Límites de la carta I-MR (X̄ ± 3·MR̄/d2; D4·MR̄)"), "Montgomery (2019), cap. 6", 1e-9)
def _imr():
    from .charts import imr_chart

    mr = np.abs(np.diff(_X))
    d2, d3 = _d2_d3(2)
    esperado = [_X.mean() + 3 * mr.mean() / d2, _X.mean() - 3 * mr.mean() / d2, (1 + 3 * d3 / d2) * mr.mean()]
    c = imr_chart(_X)
    return np.array(esperado), np.array([c["I"].ucl[0], c["I"].lcl[0], c["MR"].ucl[0]])


@_comprobacion("limites-xbar-r", N_("Límites de la carta Xbar-R (X̿ ± A2·R̄; D4·R̄)"), "Montgomery (2019), cap. 6", 1e-9)
def _xbar_r():
    from .charts import xbar_r_chart

    rbar = (np.ptp(_G, axis=1)).mean()
    gm = _G.mean()
    d2, d3 = _d2_d3(4)
    a2, d4 = 3 / (d2 * math.sqrt(4)), 1 + 3 * d3 / d2  # A2 = 3/(d2·√n); D4 = 1 + 3·d3/d2
    c = xbar_r_chart(_G)
    return np.array([gm + a2 * rbar, gm - a2 * rbar, d4 * rbar]), np.array(
        [c["Xbar"].ucl[0], c["Xbar"].lcl[0], c["R"].ucl[0]])


@_comprobacion("limites-xbar-s", N_("Límites de la carta Xbar-S (X̿ ± A3·S̄; B4·S̄)"), "Montgomery (2019), cap. 6", 1e-9)
def _xbar_s():
    from .charts import xbar_s_chart

    sbar = _G.std(axis=1, ddof=1).mean()
    gm = _G.mean()
    c4 = 0.9213177319
    a3, b4 = 3 / (c4 * 2.0), 1 + 3 * math.sqrt(1 - c4**2) / c4
    c = xbar_s_chart(_G)
    return np.array([gm + a3 * sbar, gm - a3 * sbar, b4 * sbar]), np.array(
        [c["Xbar"].ucl[0], c["Xbar"].lcl[0], c["S"].ucl[0]])


_D = np.array([3, 5, 2, 4, 6, 1, 3, 5, 2, 4])
_N = np.array([200, 180, 220, 200, 210, 190, 200, 205, 195, 200])


@_comprobacion("limites-p", N_("Límites de la carta P con n variable (p̄ ± 3·√(p̄(1−p̄)/n))"), "Montgomery (2019), cap. 7", 1e-12)
def _p():
    from .charts import p_chart

    pbar = _D.sum() / _N.sum()
    h = 3 * np.sqrt(pbar * (1 - pbar) / _N)
    c = p_chart(_D, _N)
    return np.concatenate([pbar + h, np.maximum(pbar - h, 0)]), np.concatenate([c["P"].ucl, c["P"].lcl])


@_comprobacion("limites-np-c-u", N_("Límites de las cartas NP, C y U"), "Montgomery (2019), cap. 7", 1e-12)
def _np_c_u():
    from .charts import c_chart, np_chart, u_chart

    pbar = _D.sum() / (200 * len(_D))
    np_ucl = 200 * pbar + 3 * math.sqrt(200 * pbar * (1 - pbar))
    cbar = _D.mean()
    nu = np.full(len(_D), 2.0)
    ubar = _D.sum() / nu.sum()
    return (np.array([np_ucl, cbar + 3 * math.sqrt(cbar), ubar + 3 * math.sqrt(ubar / 2)]),
            np.array([np_chart(_D, 200)["NP"].ucl[0], c_chart(_D)["C"].ucl[0], u_chart(_D, nu)["U"].ucl[0]]))


# ── 3. pruebas de causas especiales (patrones construidos a mano) ────────────
_PATRONES = [  # (prueba, datos con mu=0 y sigma=1, índices (base 0) que deben marcarse)
    (1, [0] * 10 + [3.5] + [0] * 9, [10]),
    (2, [1] * 9 + [-1], [8]),
    (3, [0, 0.2, 0.4, 0.6, 0.8, 1.0], [5]),
    (4, [1, -1] * 7, [13]),
    (5, [2.5, 0, 2.5], [2]),
    (6, [1.5, 1.5, 0, 1.5, 1.5], [4]),
    (7, [0.5] * 15, [14]),
    (8, [1.5, -1.5] * 4, [7]),
]


def _marcados(prueba: int, datos: list) -> list:
    from .charts import imr_chart

    c = imr_chart(np.array(datos, dtype=float), mu=0.0, sigma=1.0, tests=(prueba,))
    return c["I"].violations.get(prueba, np.array([], dtype=int)).tolist()


for _t, _d, _e in _PATRONES:
    _comprobacion(f"prueba-{_t}", N_("Prueba de causas especiales {t}: marca el punto que completa el patrón"),
                  "Western Electric / Nelson; documentación de Minitab", 0.0, params=(_t,))(
        (lambda t=_t, d=_d, e=_e: (np.array(e, dtype=float), np.array(_marcados(t, d), dtype=float))))


@_comprobacion("prueba-1-simulacion", N_("Tasa de falsas alarmas de la prueba 1 en 400 000 puntos normales (≈ 0,0027)"),
               "Φ(−3)·2 = 0,0026998; simulación con semilla fija", 4e-4)
def _falsas_alarmas():
    from .charts import imr_chart

    x = np.random.default_rng(20260105).normal(size=400_000)
    c = imr_chart(x, mu=0.0, sigma=1.0, tests=(1,))
    return 2 * stats.norm.cdf(-3), c["I"].flagged.size / x.size


# ── 4. capacidad ─────────────────────────────────────────────────────────────
@_comprobacion("capacidad-indices", N_("Cp, Cpk, Pp y Ppk desde estadísticos (media 50, σ dentro 1,5, σ global 2, LEI 44, LES 58)"),
               "Definiciones: Cp = (LES−LEI)/6σ; Cpk = mín(LES−μ, μ−LEI)/3σ", 1e-12)
def _cap_indices():
    from .capability import capability_analysis_summary

    r = capability_analysis_summary(50.0, 2.0, 100, lsl=44, usl=58, std_within=1.5)
    return np.array([14 / 9, 6 / 4.5, 14 / 12, 6 / 6]), np.array([r.cp, r.cpk, r.pp, r.ppk])


@_comprobacion("capacidad-zbench", N_("Z.Bench y PPM esperado globales desde la distribución normal"),
               "Z.Bench = Φ⁻¹(1 − P(fuera de especificaciones)); SciPy", 1e-6)
def _cap_z():
    from .capability import capability_analysis_summary

    p = stats.norm.cdf(-(58 - 50) / 2) + stats.norm.cdf(-(50 - 44) / 2)
    r = capability_analysis_summary(50.0, 2.0, 100, lsl=44, usl=58, std_within=1.5)
    return np.array([stats.norm.isf(p), p * 1e6]), np.array([r.z_bench_overall, r.ppm_overall[2]])


# ── 5. normalidad e intervalos de tolerancia ─────────────────────────────────
@_comprobacion("anderson-darling", N_("Estadístico A² de Anderson-Darling de la prueba de normalidad"),
               "scipy.stats.anderson", 1e-10)
def _ad():
    from .normality import normality_test

    x = np.array([10.1, 10.0, 10.2, 9.9, 10.05, 10.12, 9.95, 10.08, 10.01, 9.97, 10.3, 9.8])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ref = stats.anderson(x).statistic
    return ref, normality_test(x).statistic


@_comprobacion("tolerancia-unilateral", N_("Factor k del intervalo de tolerancia unilateral (n = 10, 95/95)"),
               "t no central exacta: k = t'(γ; n−1, z_p·√n)/√n; tabla publicada: 2,911", 1e-9)
def _k_uni():
    from .tolerance import tolerance_interval_summary

    n, p, g = 10, 0.95, 0.95
    ref = stats.nct.ppf(g, n - 1, stats.norm.ppf(p) * math.sqrt(n)) / math.sqrt(n)
    return ref, tolerance_interval_summary(0.0, 1.0, n, coverage=p, confidence=g, sides="upper").k_factor


@_comprobacion("tolerancia-bilateral", N_("Factor k del intervalo de tolerancia bilateral (n = 10, 95/95)"),
               "Tabla de factores K para límites de tolerancia normales (3,379); aproximación de Howe", 5e-3)
def _k_bi():
    from .tolerance import tolerance_interval_summary

    return 3.379, tolerance_interval_summary(0.0, 1.0, 10, coverage=0.95, confidence=0.95).k_factor


# ── 6. muestreo de aceptación ────────────────────────────────────────────────
@_comprobacion("z14-plan", N_("Plan Z1.4 para lote 1000, AQL 1,0 %, nivel II: n = 80 (código J), Ac = 2"),
               "ANSI/ASQ Z1.4, tabla II-A", 0.0)
def _z14():
    from .acceptance import acceptance_sampling_attributes

    plan = acceptance_sampling_attributes(N=1000, aql=1.0)
    return np.array([80.0, 2.0]), np.array([plan.n, plan.c], dtype=float)


@_comprobacion("z14-tabla", N_("Celdas conocidas de la tabla Z1.4 (n y Ac en varias letras y AQL)"),
               "ANSI/ASQ Z1.4, tabla II-A", 0.0)
def _z14_tabla():
    from .acceptance import acceptance_sampling_attributes

    celdas = [  # (N del lote, AQL %, n, Ac)
        (400, 1.0, 50, 1), (200, 1.5, 32, 1), (1000, 0.65, 80, 1), (1000, 1.5, 80, 3), (1000, 2.5, 80, 5),
        (1000, 4.0, 80, 7), (1000, 6.5, 80, 10), (2000, 0.65, 125, 2), (2000, 1.0, 125, 3), (5000, 1.0, 200, 5),
        (5000, 0.25, 200, 1), (20000, 1.0, 315, 7), (100000, 1.0, 500, 10), (200000, 1.0, 800, 14),
        (600000, 1.0, 1250, 21),
    ]
    esperado = np.array([(n, ac) for _, _, n, ac in celdas], dtype=float)
    obtenido = np.array([(p.n, p.c) for p in (acceptance_sampling_attributes(N=N, aql=a) for N, a, _, _ in celdas)],
                        dtype=float)
    return esperado, obtenido


@_comprobacion("z14-niveles", N_("Letras de código de la tabla I de Z1.4 (niveles de inspección I, II y III) y su plan"),
               "ANSI/ASQ Z1.4, tablas I y II-A", 0.0)
def _z14_niveles():
    from .acceptance import acceptance_sampling_attributes

    celdas = [  # (N del lote, nivel, AQL %, n, Ac): solo celdas con número de aceptación propio (sin flechas)
        (1000, 1, 2.5, 32, 2), (1000, 2, 1.0, 80, 2), (1000, 3, 1.0, 125, 3), (200, 3, 2.5, 50, 3),
        (10000, 1, 1.0, 80, 2), (10000, 3, 1.0, 315, 7), (100000, 2, 1.0, 500, 10), (600000, 3, 0.65, 2000, 21),
    ]
    esperado = np.array([(n, ac) for *_, n, ac in celdas], dtype=float)
    obtenido = np.array([(p.n, p.c) for p in (acceptance_sampling_attributes(N=N, aql=a, inspection_level=nv)
                                              for N, nv, a, _, _ in celdas)], dtype=float)
    return esperado, obtenido


@_comprobacion("curva-oc", N_("Probabilidad de aceptación del plan (n = 80, c = 2) para p = 0,5 %, 1 % y 3 %"),
               "Distribución binomial acumulada; SciPy", 1e-12)
def _oc():
    from .acceptance import acceptance_sampling_attributes

    plan = acceptance_sampling_attributes(N=1000, aql=1.0)
    p = np.array([0.005, 0.01, 0.03])
    return stats.binom.cdf(2, 80, p), np.array([plan.pa(v) for v in p])


@_comprobacion("capacidad-binomial", N_("Capacidad binomial: p̄, intervalo exacto de Clopper-Pearson y Z del proceso"),
               "scipy.stats.binomtest (intervalo exacto); Z = Φ⁻¹(1 − p̄)", 1e-9)
def _cap_binomial():
    from .capability_attr import capability_binomial

    d, n = 29, 1600
    ic = stats.binomtest(d, n).proportion_ci(confidence_level=0.95, method="exact")
    esperado = [d / n, ic.low, ic.high, stats.norm.isf(d / n)]
    r = capability_binomial([3, 5, 2, 4, 6, 1, 3, 5], [200] * 8)
    return np.array(esperado), np.array([r.p_bar, r.p_ci[0], r.p_ci[1], r.z])


@_comprobacion("capacidad-poisson", N_("Capacidad Poisson: DPU e intervalo exacto de Garwood (cuantiles de la gamma)"),
               "Garwood (1936): cuantiles de la distribución gamma", 1e-9)
def _cap_poisson():
    from .capability_attr import capability_poisson

    d, u = 29, 84.0
    esperado = [d / u, stats.gamma.ppf(0.025, d) / u, stats.gamma.ppf(0.975, d + 1) / u]
    r = capability_poisson([3, 5, 2, 4, 6, 1, 3, 5], [10, 12, 10, 9, 11, 10, 10, 12])
    return np.array(esperado), np.array([r.dpu, r.dpu_ci[0], r.dpu_ci[1]])


@_comprobacion("bootstrap-bca", N_("Intervalo bootstrap BCa y percentil de la media frente a scipy.stats.bootstrap"),
               "scipy.stats.bootstrap (BCa y percentil); error de Monte Carlo", 3e-2)
def _bootstrap():
    from .bootstrap import bootstrap_ci

    x = np.random.default_rng(1).lognormal(0, 1, 60)
    esperado, obtenido = [], []
    for metodo, ref in (("bca", "BCa"), ("percentile", "percentile")):
        sc = stats.bootstrap((x,), np.mean, confidence_level=0.95, n_resamples=20000, method=ref,
                             random_state=3).confidence_interval
        r = bootstrap_ci(x, np.mean, method=metodo, n_boot=20000, seed=3, vectorized=True)
        esperado += [sc.low, sc.high]
        obtenido += list(r.ci)
    return np.array(esperado), np.array(obtenido)


@_comprobacion("capacidad-bootstrap", N_("Intervalos bootstrap de Pp y Ppk frente a un cálculo manual con los mismos remuestreos"),
               "Fórmulas de Pp y Ppk escritas aparte; remuestreo con la misma semilla", 1e-9)
def _cap_bootstrap():
    from .bootstrap import bootstrap_ci
    from .capability import capability_analysis

    x = np.random.default_rng(2).gamma(4, 1, 80) + 5
    lsl, usl = 6.0, 22.0

    def manual(m):
        mu, s = np.mean(m), np.std(m, ddof=1)
        return np.array([(usl - lsl) / (6 * s), min(mu - lsl, usl - mu) / (3 * s)])

    lo, hi = bootstrap_ci(x, manual, n_boot=500, seed=5).ci
    r = capability_analysis(x, lsl, usl, ci_method="bootstrap", n_boot=500, seed=5)
    return np.array([lo[0], hi[0], lo[1], hi[1]]), np.array([*r.pp_ci, *r.ppk_ci])


@_comprobacion("transformaciones", N_("Yeo-Johnson y familia de Johnson frente a las definiciones de scipy"),
               "scipy.stats.yeojohnson; z = Φ⁻¹(F(x)) con johnsonsu, johnsonsb y lognorm", 1e-8)
def _transformaciones():
    from .transforms import Transformation

    rng = np.random.default_rng(3)
    x = np.concatenate([-rng.gamma(2, 1, 20), rng.gamma(2, 1, 40)])
    esperado, obtenido = [], []
    for lam in (-1.0, 0.0, 0.5, 2.0, 2.5):
        esperado.append(stats.yeojohnson(x, lmbda=lam))
        obtenido.append(Transformation("yeo-johnson", {"lambda": lam}).forward(x))
    casos = [("SU", stats.johnsonsu, (0.5, 1.5, 10.0, 2.0), (0.5, 1.5, 10.0, 2.0)),
             ("SB", stats.johnsonsb, (0.3, 1.2, 0.0, 10.0), (0.3, 1.2, 0.0, 10.0))]
    for familia, dist, args, (a, b, loc, scale) in casos:
        v = dist.rvs(*args, size=40, random_state=1)
        esperado.append(stats.norm.ppf(dist.cdf(v, *args)))
        obtenido.append(Transformation("johnson", {"family": familia, "a": a, "b": b, "loc": loc,
                                                   "scale": scale}).forward(v))
    v = stats.lognorm.rvs(0.5, 2.0, 3.0, size=40, random_state=2)
    esperado.append(stats.norm.ppf(stats.lognorm.cdf(v, 0.5, 2.0, 3.0)))
    obtenido.append(Transformation("johnson", {"family": "SL", "a": 0.0, "b": 2.0, "loc": 2.0, "scale": 3.0}).forward(v))
    return np.concatenate(esperado), np.concatenate(obtenido)


@_comprobacion("fase1-transformacion", N_("Fase I con transformación Box-Cox frente a un cálculo manual (reajuste por pasada)"),
               "scipy.stats.boxcox; I-MR con d2 = 2/√π y prueba 1 escritas aparte", 1e-9)
def _fase1_transformacion():
    from .charts import imr_chart
    from .phase1 import phase_one

    x = np.random.default_rng(7).gamma(4.0, 2.0, 90) + 1.0
    x[[12, 47]] *= 8.0  # dos puntos con causa especial
    conservados = np.arange(x.size)
    while True:  # Fase I a mano: transformar, calcular mu y sigma (sin unir puntos separados por un excluido), excluir |z − mu| > 3 sigma y repetir
        z, lam = stats.boxcox(x[conservados])
        d = np.abs(np.diff(z))[np.diff(conservados) == 1]  # solo rangos móviles entre puntos consecutivos
        mu, sigma = z.mean(), d.mean() / (2 / np.sqrt(np.pi))
        fuera = np.abs(z - mu) > 3 * sigma
        if not fuera.any():
            break
        conservados = conservados[~fuera]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # avisa de que lambda cambia entre pasadas
        r = phase_one(imr_chart, x, transform="boxcox", tests=(1,), robust_fit=False)
    esperado = np.array([lam, mu, sigma, x.size - conservados.size])
    obtenido = np.array([r.transformation.params["lambda"], r.limits["mu"], r.limits["sigma"], r.excluded.size])
    return esperado, obtenido


@_comprobacion("ajuste-robusto", N_("Fase I con ajuste robusto de la transformación frente a un cálculo manual (medcouple en bucle)"),
               "Medcouple y diagrama de cajas ajustado (Hubert y Vandervieren, 2008) escritos con bucles; scipy.stats.boxcox", 1e-9)
def _ajuste_robusto():
    from .charts import imr_chart
    from .phase1 import phase_one

    def medcouple_lento(v):  # definición con dos bucles, sin vectorizar
        v = np.sort(v)
        m = np.median(v)
        h = [((b - m) - (m - a)) / (b - a) for a in v[v <= m] for b in v[v >= m] if b > a]
        return float(np.median(h))

    def dentro(v):
        q1, q3 = np.percentile(v, [25, 75])
        mc = medcouple_lento(v)
        iqr = q3 - q1
        if mc >= 0:
            lo, hi = q1 - 1.5 * np.exp(-4 * mc) * iqr, q3 + 1.5 * np.exp(3 * mc) * iqr
        else:
            lo, hi = q1 - 1.5 * np.exp(-3 * mc) * iqr, q3 + 1.5 * np.exp(4 * mc) * iqr
        return (v >= lo) & (v <= hi)

    rng = np.random.default_rng(11)
    x = rng.lognormal(1, 0.6, 100)
    x[[20, 70]] *= 20.0
    conservados = np.arange(x.size)
    while True:  # cada pasada: ajustar sin los puntos fuera de la caja ajustada, transformar todos, I-MR y prueba 1
        v = x[conservados]
        _, lam = stats.boxcox(v[dentro(v)])
        z = stats.boxcox(v, lmbda=lam)
        d = np.abs(np.diff(z))[np.diff(conservados) == 1]  # solo rangos móviles entre puntos consecutivos
        mu, sigma = z.mean(), d.mean() / (2 / np.sqrt(np.pi))
        fuera = np.abs(z - mu) > 3 * sigma
        if not fuera.any():
            break
        conservados = conservados[~fuera]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = phase_one(imr_chart, x, transform="boxcox", tests=(1,))
    esperado = np.array([lam, mu, sigma, x.size - conservados.size])
    obtenido = np.array([r.transformation.params["lambda"], r.limits["mu"], r.limits["sigma"], r.excluded.size])
    return esperado, obtenido


@_comprobacion("dixon", N_("Prueba de Dixon: valores críticos calculados frente a las tablas publicadas de r10 y estadístico a mano"),
               "Tabla de r10 de Rorabacher (1991) para 90, 95 y 99 %; razón escrita aparte", 6e-3)
def _dixon():
    from .outliers import outlier_test

    publicados = {
        0.10: (0.941, 0.765, 0.642, 0.560, 0.507, 0.468, 0.437, 0.412),
        0.05: (0.970, 0.829, 0.710, 0.625, 0.568, 0.526, 0.493, 0.466),
        0.01: (0.994, 0.926, 0.821, 0.740, 0.680, 0.634, 0.598, 0.568),
    }
    esperado, obtenido = [], []
    for alfa, fila in publicados.items():
        for n, valor in zip(range(3, 11), fila):
            esperado.append(valor)
            x = np.r_[np.arange(n - 1, dtype=float), 3.0 * n]  # el crítico solo depende de n, de la razón y de α
            obtenido.append(outlier_test(x, method="dixon", dixon_ratio="r10", alpha=alfa).steps.iloc[0]["critical"])
    x = np.array([2.1, 2.3, 2.2, 2.4, 2.0, 2.2, 3.9])
    esperado.append((3.9 - 2.4) / (3.9 - 2.0))  # r10 con el máximo como sospechoso
    obtenido.append(outlier_test(x, method="dixon").steps.iloc[0]["statistic"])
    return np.array(esperado), np.array(obtenido)


@_comprobacion("tolerancia-no-parametrica", N_("Intervalo de tolerancia no paramétrico bilateral frente a la cola binomial y al mínimo n = 93"),
               "P(cobertura de [X(r), X(n+1−r)] ≥ p) = P(Bin(n, p) ≤ n − 2r); tamaño mínimo 93 para 95 % / 95 %", 1e-12)
def _tolerancia_no_parametrica():
    from .tolerance import tolerance_interval

    def a_mano(n, r, p=0.95):
        return float(stats.binom.cdf(n - 2 * r, n, p))

    rng = np.random.default_rng(0)
    r93 = tolerance_interval(rng.normal(size=93), coverage=0.95, confidence=0.95, method="nonparametric", sides="two")
    r300 = tolerance_interval(rng.normal(size=300), coverage=0.95, confidence=0.95, method="nonparametric", sides="two")
    minimo = next(n for n in range(30, 200) if a_mano(n, 1) >= 0.95)  # tamaño mínimo según la fórmula binomial
    primero = 0
    for n in range(30, 200):
        try:
            tolerance_interval(rng.normal(size=n), coverage=0.95, confidence=0.95, method="nonparametric", sides="two")
            primero = n
            break
        except ValueError:
            continue
    return (np.array([a_mano(93, 1), a_mano(300, 4), minimo]),
            np.array([r93.achieved_confidence, r300.achieved_confidence, primero]))


@_comprobacion("tolerancia-no-parametrica-unilateral", N_("Intervalo de tolerancia no paramétrico unilateral: cota más ajustada frente a la cola binomial"),
               "P(Bin(n, 1 − p) ≥ r) ≥ confianza con el mayor r; tamaño mínimo 59 para 95 % / 95 % (especificación 001)", 1e-12)
def _tolerancia_no_parametrica_unilateral():
    from .tolerance import tolerance_interval

    rng = np.random.default_rng(1)
    x = rng.normal(size=300)
    xs = np.sort(x)
    r_ref = max(r for r in range(1, 301) if stats.binom.sf(r - 1, 300, 0.05) >= 0.95)  # índice más ajustado
    inf = tolerance_interval(x, coverage=0.95, confidence=0.95, method="nonparametric", sides="lower")
    sup = tolerance_interval(x, coverage=0.95, confidence=0.95, method="nonparametric", sides="upper")
    minimo = next(n for n in range(2, 200) if stats.binom.sf(0, n, 0.05) >= 0.95)
    primero = 0
    for n in range(2, 200):
        try:
            tolerance_interval(rng.normal(size=n), coverage=0.95, confidence=0.95, method="nonparametric", sides="lower")
            primero = n
            break
        except ValueError:
            continue
    esperado = [float(r_ref), stats.binom.sf(r_ref - 1, 300, 0.05), xs[r_ref - 1], xs[300 - r_ref], float(minimo)]
    obtenido = [float(np.searchsorted(xs, inf.lower) + 1), inf.achieved_confidence, inf.lower, sup.upper, float(primero)]
    return np.array(esperado), np.array(obtenido)


@_comprobacion("carta-t-sin-ceros", N_("Carta T con duraciones iguales a 0 excluidas frente al ajuste Weibull de la serie sin ceros"),
               "Weibull de máxima verosimilitud (scipy.stats.weibull_min.fit, loc = 0) y percentiles Φ(±3) escritos aparte (especificación 002)", 1e-4,
               relative=True)
def _carta_t_sin_ceros():
    import warnings

    from .charts.advanced import t_chart

    x = stats.weibull_min.rvs(1.5, scale=20, size=60, random_state=np.random.default_rng(5))
    con_ceros = np.insert(x, [3, 40], 0.0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ch = t_chart(con_ceros, zeros="drop")
    c, _, sc = stats.weibull_min.fit(x, floc=0)
    ref = stats.weibull_min(c, scale=sc)
    pan = ch["T"]
    esperado = [c, sc, ref.ppf(stats.norm.cdf(-3)), ref.ppf(0.5), ref.ppf(stats.norm.cdf(3)), float(x.size)]
    obtenido = [ch.params[0]["shape"], ch.params[0]["scale"], pan.lcl[0], pan.center[0], pan.ucl[0], float(len(pan.values))]
    return np.array(esperado), np.array(obtenido)


@_comprobacion("benneyan-umbral", N_("Carta G: ceros consecutivos que activan la prueba de Benneyan frente al menor c con p^c ≤ 1 − Φ(k)"),
               "c = menor entero con p^c ≤ 1 − Φ(k), buscado por potencias exactas con scipy.stats.norm.sf (especificación 007; "
               "definición propia de pccpy, no contrastada con Minitab)", 0.0)
def _benneyan_umbral():
    from .charts.advanced import g_chart

    esperado, obtenido = [], []
    for p, k in ((0.05, 3.0), (0.3, 3.0), (0.5, 3.0), (0.9, 3.0), (0.05, 2.0), (0.3, 2.0), (1e-9, 3.0)):
        alfa, c = float(stats.norm.sf(k)), 1
        while p ** c > alfa:
            c += 1
        ch = g_chart([0] * (c + 3), p=p, k=k, benneyan=True)
        esperado.append(float(c))
        obtenido.append(float(ch["G"].violations["B"][0] + 1))  # el primer punto marcado completa la racha de c ceros
    return np.array(esperado), np.array(obtenido)


@_comprobacion("benneyan-simulacion", N_("Carta G: tasa de falsas alarmas de la prueba de Benneyan en 20 × 50 000 conteos geométricos (p^c)"),
               "P(c ceros seguidos) = p^c con p = 0,3 y c = 6 (7,29e-4); simulación con 20 semillas fijas; la tolerancia relativa "
               "del 15 % cubre el error de Monte Carlo (≈ 5 % de sd con marcas agrupadas) (especificación 007)", 0.15, relative=True)
def _benneyan_simulacion():
    from .charts.advanced import g_chart

    p, n, marcas = 0.3, 50_000, 0
    for semilla in range(20):
        x = np.random.default_rng(semilla).geometric(p, n) - 1
        marcas += g_chart(x, p=p, benneyan=True)["G"].violations.get("B", np.array([], dtype=int)).size
    return p ** 6, marcas / (20 * n)


@_comprobacion("cpm-descentrado", N_("Cpm con objetivo descentrado y centrado frente a la fórmula de Minitab escrita aparte"),
               "Cpm = min(T − LEI, LES − T) / (3·s_T), con s_T² = Σ(xᵢ − T)²/(n − 1)", 1e-12)
def _cpm_descentrado():
    from .capability import capability_analysis, capability_analysis_summary

    x = np.random.default_rng(3).normal(10.6, 0.6, 60)
    esperado, obtenido = [], []
    for objetivo in (10.0, 10.5):  # descentrado y en el punto medio de [8, 13]
        s_t = np.sqrt(np.sum((x - objetivo) ** 2) / (x.size - 1))
        esperado.append(min(objetivo - 8, 13 - objetivo) / (3 * s_t))
        obtenido.append(capability_analysis(x, 8, 13, objetivo).cpm)
        obtenido.append(capability_analysis_summary(mean=x.mean(), std_overall=x.std(ddof=1), n=x.size, lsl=8, usl=13,
                                                    target=objetivo).cpm)
        esperado.append(esperado[-1])
    return np.array(esperado), np.array(obtenido)


@_comprobacion("sigma-subgrupos-desiguales", N_("Sigma Rbar y Sbar con subgrupos de distinto tamaño frente a los pesos de varianza inversa"),
               "Constantes d2, d3 y c4 de Montgomery (apéndice VI) y los pesos d2²/d3² y c4²/(1 − c4²) escritos aparte", 2e-3,
               relative=True)
def _sigma_desiguales():
    from ._sigma import sigma_subgroups

    d2t, d3t, c4t = {2: 1.128, 9: 2.970, 10: 3.078}, {2: 0.853, 9: 0.820, 10: 0.797}, {2: 0.7979, 9: 0.9693, 10: 0.9727}
    tamanos = [2, 2, 10, 9, 2, 10]
    rng = np.random.default_rng(7)
    g = np.full((len(tamanos), 10), np.nan)
    for i, n in enumerate(tamanos):
        g[i, :n] = rng.normal(50, 2, n)
    r = np.array([np.nanmax(f) - np.nanmin(f) for f in g])
    sd = np.array([np.nanstd(f, ddof=1) for f in g])
    f = np.array([d2t[n] ** 2 / d3t[n] ** 2 for n in tamanos])
    h = np.array([c4t[n] ** 2 / (1 - c4t[n] ** 2) for n in tamanos])
    rbar = np.sum(f * r / np.array([d2t[n] for n in tamanos])) / np.sum(f)
    sbar = np.sum(h * sd / np.array([c4t[n] for n in tamanos])) / np.sum(h)
    return np.array([rbar, sbar]), np.array([sigma_subgroups(g, "rbar"), sigma_subgroups(g, "sbar")])


@_comprobacion("gage-rr-reducido", N_("Gage R&R cruzado con la interacción agrupada frente al modelo reducido calculado aparte"),
               "ANOVA de dos factores sin interacción: MS_err' = (SS_int + SS_err)/(gl_int + gl_err)", 1e-9, relative=True)
def _gage_reducido():
    from .msa import gage_rr

    rng = np.random.default_rng(11)
    d = 50 + rng.normal(0, 2, (10, 1, 1)) + rng.normal(0, 0.4, (1, 3, 1)) + rng.normal(0, 0.5, (10, 3, 2))
    p, o, r = d.shape
    gm, pm, om, cm = d.mean(), d.mean(axis=(1, 2)), d.mean(axis=(0, 2)), d.mean(axis=2)
    ss_int = r * np.sum((cm - pm[:, None] - om[None, :] + gm) ** 2)
    ss_err = np.sum((d - cm[:, :, None]) ** 2)
    ms_e = (ss_int + ss_err) / ((p - 1) * (o - 1) + p * o * (r - 1))
    var_o = max((p * r * np.sum((om - gm) ** 2) / (o - 1) - ms_e) / (p * r), 0.0)
    var_p = max((o * r * np.sum((pm - gm) ** 2) / (p - 1) - ms_e) / (o * r), 0.0)
    res = gage_rr(d, p, o, r)
    return (np.array([ms_e, var_o, var_p, ms_e + var_o + var_p]),
            np.array([res.var_repeatability, res.var_operator, res.var_part, res.var_total]))


@_comprobacion("constantes-aiag", N_("Constantes K2 y K3 del manual MSA de AIAG con d2*"),
               "AIAG MSA 4.ª ed.: K2 = 0,7071 (2 operadores), 0,5231 (3); K3 = 0,3146 (10 partes)", 1e-3)
def _constantes_aiag():
    from ._constants import d2_star

    return (np.array([0.7071, 0.5231, 0.3146]),
            np.array([1 / d2_star(2, 1), 1 / d2_star(3, 1), 1 / d2_star(10, 1)]))


@_comprobacion("fase1-guardar", N_("Fase II tras guardar y cargar una Fase I (JSON) frente a los mismos límites dados a mano"),
               "Límites históricos pasados directamente a imr_chart (mu, sigma, transform) y texto JSON de la biblioteca estándar", 1e-12)
def _fase1_guardar():
    import json

    from .charts import imr_chart
    from .phase1 import PhaseOneResult, phase_one

    rng = np.random.default_rng(7)
    x = rng.gamma(4.0, 2.0, 90) + 1.0
    x[[12, 47]] *= 8.0
    nuevos = rng.gamma(4.0, 2.0, 25) + 1.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = phase_one(imr_chart, x, transform="boxcox", tests=(1,))
        cargado = PhaseOneResult.from_json(json.dumps(r.to_dict()))
        directa = imr_chart(nuevos, mu=r.limits["mu"], sigma=r.limits["sigma"], transform=r.transformation, tests=(1,))
        desde_json = cargado.phase2(nuevos)
        externo = PhaseOneResult.from_limits(imr_chart, mu=r.limits["mu"], sigma=r.limits["sigma"],
                                             transform=r.transformation, tests=(1,)).phase2(nuevos)

    def campos(c):
        return np.concatenate([c.panels[0].values, c.panels[0].ucl, c.panels[0].lcl])

    esperado = campos(directa)
    obtenido = np.concatenate([campos(desde_json), campos(externo)])
    return np.tile(esperado, 2), obtenido


@_comprobacion("resumen-clasico", N_("Intervalos clásicos del resumen (t de Student, chi-cuadrado, estadísticos de orden)"),
               "scipy.stats.t.interval; chi-cuadrado de la varianza; binomial(n, 0,5) para la mediana", 1e-9)
def _resumen_clasico():
    from .bootstrap import bootstrap_summary

    x = np.random.default_rng(1).gamma(2, 1, 60)
    n, m, s = x.size, x.mean(), x.std(ddof=1)
    t_lo, t_hi = stats.t.interval(0.95, n - 1, loc=m, scale=s / np.sqrt(n))
    sd_lo = np.sqrt((n - 1) * s**2 / stats.chi2.ppf(0.975, n - 1))
    sd_hi = np.sqrt((n - 1) * s**2 / stats.chi2.ppf(0.025, n - 1))
    xs = np.sort(x)
    k = max(j for j in range(1, n // 2) if stats.binom.cdf(j - 1, n, 0.5) <= 0.025)  # mayor k con cola ≤ α/2
    r = bootstrap_summary(x, n_boot=200, seed=1)
    esperado = [t_lo, t_hi, xs[k - 1], xs[n - k], sd_lo, sd_hi]
    obtenido = [r.classic_lower[0], r.classic_upper[0], r.classic_lower[1], r.classic_upper[1],
                r.classic_lower[2], r.classic_upper[2]]
    return np.array(esperado), np.array(obtenido)


@_comprobacion("atipicos", N_("Pruebas de atípicos: Grubbs frente a la tabla publicada y ESD generalizada frente al ejemplo de Rosner"),
               "Tabla de valores críticos de Grubbs (bilateral, α = 0,05); ejemplo de Rosner (1983) del manual del NIST", 2e-3)
def _atipicos():
    from .outliers import outlier_test

    rosner = np.array([
        -0.25, 0.68, 0.94, 1.15, 1.20, 1.26, 1.26, 1.34, 1.38, 1.43, 1.49, 1.49, 1.55, 1.56, 1.58, 1.65, 1.69, 1.70,
        1.76, 1.77, 1.81, 1.91, 1.94, 1.96, 1.99, 2.06, 2.09, 2.10, 2.14, 2.15, 2.23, 2.23, 2.26, 2.35, 2.37, 2.40,
        2.47, 2.54, 2.62, 2.64, 2.90, 2.92, 2.92, 2.93, 3.21, 3.26, 3.30, 3.59, 3.68, 4.30, 4.64, 5.34, 5.42, 6.01])
    estadisticos = [3.118, 2.942, 3.179, 2.810, 2.815, 2.848, 2.279, 2.310, 2.101, 2.067]
    criticos = [3.158, 3.151, 3.143, 3.136, 3.128, 3.120, 3.111, 3.103, 3.094, 3.085]
    tabla = {3: 1.153, 5: 1.715, 10: 2.290, 20: 2.709, 30: 2.908}
    r = outlier_test(rosner, method="esd")
    grubbs = [outlier_test(np.random.default_rng(n).normal(size=n)).steps.iloc[0]["critical"] for n in tabla]
    esperado = np.array([*tabla.values(), *estadisticos, *criticos, 3.0])
    obtenido = np.array([*grubbs, *r.steps["statistic"], *r.steps["critical"], float(r.outlier_indices.size)])
    return esperado, obtenido


# ── 7. sistemas de medición ──────────────────────────────────────────────────
@_comprobacion("gage-rr-anova", N_("Componentes de varianza del Gage R&R cruzado (ANOVA de dos factores con interacción)"),
               "Cuadrados medios esperados del ANOVA cruzado; AIAG MSA 4ª ed.", 1e-9)
def _grr():
    from .msa import gage_rr

    rng = np.random.default_rng(7)
    a, b, r = 8, 3, 3
    parte = rng.normal(0, 2, a)[:, None, None]
    oper = rng.normal(0, 0.5, b)[None, :, None]
    inter = rng.normal(0, 0.6, (a, b))[:, :, None]
    y = 10 + parte + oper + inter + rng.normal(0, 0.3, (a, b, r))
    media = y.mean()
    mp, mo = y.mean(axis=(1, 2)), y.mean(axis=(0, 2))
    mpo = y.mean(axis=2)
    ss_p = b * r * ((mp - media) ** 2).sum()
    ss_o = a * r * ((mo - media) ** 2).sum()
    ss_po = r * ((mpo - mp[:, None] - mo[None, :] + media) ** 2).sum()
    ss_e = ((y - mpo[:, :, None]) ** 2).sum()
    ms_p, ms_o = ss_p / (a - 1), ss_o / (b - 1)
    ms_po, ms_e = ss_po / ((a - 1) * (b - 1)), ss_e / (a * b * (r - 1))
    esperado = np.array([ms_e, max((ms_o - ms_po) / (a * r), 0.0), max((ms_po - ms_e) / r, 0.0),
                         max((ms_p - ms_po) / (b * r), 0.0)])
    res = gage_rr(y.ravel(), parts=a, operators=b, replicates=r)
    return esperado, np.array([res.var_repeatability, res.var_operator, res.var_interaction, res.var_part])


@_comprobacion("gage-tipo1", N_("Estudio Tipo 1: sesgo, Cg y Cgk (K = 20 %, 6σ)"),
               "Minitab: Cg = 0,2·T/(6s); Cgk = (0,1·T − |sesgo|)/(3s)", 1e-12)
def _tipo1():
    from .msa import gage_type1

    x = np.array([10.1, 10.0, 10.2, 9.9, 10.05, 10.12, 9.95, 10.08, 10.01, 9.97])
    tol, s = 0.5, x.std(ddof=1)
    esperado = [x.mean() - 10.0, 0.2 * tol / (6 * s), (0.1 * tol - abs(x.mean() - 10.0)) / (3 * s)]
    r = gage_type1(x, reference=10.0, tolerance=tol)
    return np.array(esperado), np.array([r.bias, r.cg, r.cgk])


@_comprobacion("linealidad", N_("Linealidad y sesgo: pendiente, ordenada y R² de datos sin ruido (sesgo = 0,1 + 0,02·ref)"),
               "Regresión lineal exacta", 1e-9)
def _lin():
    from .msa import gage_linearity

    ref = np.repeat(np.array([2.0, 4.0, 6.0, 8.0, 10.0]), 4)
    medicion = ref + 0.1 + 0.02 * ref
    r = gage_linearity(medicion, ref)
    return np.array([0.02, 0.1, 1.0]), np.array([r.slope, r.intercept, r.r_squared])


@_comprobacion("kappa", N_("Kappa de Cohen de un operador frente a la referencia (50 piezas; po = 0,7, pe = 0,5 → κ = 0,4)"),
               "κ = (po − pe)/(1 − pe)", 1e-12)
def _kappa():
    from .msa import attribute_agreement

    ref = np.array(["B"] * 25 + ["M"] * 25)
    op = np.array(["B"] * 20 + ["M"] * 5 + ["B"] * 10 + ["M"] * 15)    # a=20, b=5, c=10, d=15
    r = attribute_agreement(pd.DataFrame({"A": op}), reference=ref, replicates=1)
    return 0.4, float(r.kappa_vs_reference.loc["A", "kappa"])


# ── 8. multivariadas ─────────────────────────────────────────────────────────
@_comprobacion("t2-mahalanobis", N_("T² de Hotelling de observaciones individuales con parámetros históricos"),
               "T² = (x − μ)ᵀ Σ⁻¹ (x − μ) = distancia de Mahalanobis²; scipy.spatial.distance", 1e-9)
def _t2():
    from scipy.spatial.distance import mahalanobis

    from .multivariate import t2_chart

    rng = np.random.default_rng(3)
    cov = np.array([[2.0, 0.6, 0.2], [0.6, 1.0, 0.1], [0.2, 0.1, 1.5]])
    mu = np.array([1.0, 2.0, 3.0])
    x = rng.multivariate_normal(mu, cov, 25)
    inv = np.linalg.inv(cov)
    c = t2_chart(x, mu=mu, cov=cov)
    return np.array([mahalanobis(v, mu, inv) ** 2 for v in x]), c["T2"].values


@_comprobacion("mewma-limite", N_("Límite H de la MEWMA para p = 2, λ = 0,1 y ARL en control = 200"),
               "Prabhu y Runger (1997): H = 8,64", 2e-2)
def _mewma():
    from .multivariate import mewma_limit

    return 8.64, mewma_limit(2, 0.1, 200.0)


# ── ARL de las cartas (especificación 009) ────────────────────────────────────
# Las referencias no usan ``pccpy.arl``: fórmulas cerradas con SciPy, enumeración exacta de la distribución o una simulación
# propia (vectorizada, 20 semillas fijas). Los valores de la literatura se citan de memoria y no son la referencia.
def _arl_mc(kind: str, shift: float, *, h=4.0, k=0.5, headstart=0.0, lam=0.2, L=3.0, exact=False, corridas=1500) -> float:
    """ARL por Monte Carlo (20 semillas x ``corridas``) de una Shewhart (``L``), una CUSUM o una EWMA con estadístico ~ N(shift, 1)."""
    largos = []
    for semilla in range(20):
        rng = np.random.default_rng(1000 + semilla)
        largo = np.zeros(corridas)
        vivo = np.arange(corridas)
        c_mas = np.full(corridas, float(headstart))
        c_menos = np.full(corridas, float(headstart))
        z = np.zeros(corridas)
        t = 0
        while vivo.size:
            t += 1
            x = rng.normal(shift, 1.0, vivo.size)
            if kind == "cusum":
                c_mas, c_menos = np.maximum(0.0, x - k + c_mas), np.maximum(0.0, -x - k + c_menos)
                senal = (c_mas > h) | (c_menos > h)
            else:
                z = (1.0 - lam) * z + lam * x
                var = lam / (2.0 - lam) * ((1.0 - (1.0 - lam) ** (2 * t)) if exact else 1.0)
                senal = np.abs(z) > L * np.sqrt(var)
            largo[vivo[senal]] = t
            vivo, c_mas, c_menos, z = vivo[~senal], c_mas[~senal], c_menos[~senal], z[~senal]
        largos.append(largo)
    return float(np.concatenate(largos).mean())


@_comprobacion("arl-shewhart", N_("ARL de una carta Shewhart (k = 3 y k = 2) en control y con desplazamientos de 1σ y 2σ"),
               "ARL = 1 / P(|Z| > k) con scipy.stats.norm (370,4 y 43,9 en la literatura, de memoria; especificación 009)", 1e-12,
               relative=True)
def _arl_shewhart():
    from .arl import arl_shewhart

    casos = [(3.0, 0.0), (3.0, 1.0), (3.0, 2.0), (2.0, 0.0), (2.0, 1.0)]
    esperado = [1.0 / (stats.norm.cdf(-k - s) + stats.norm.sf(k - s)) for k, s in casos]
    return np.array(esperado), np.array([arl_shewhart(k=k, shift=s) for k, s in casos])


@_comprobacion("arl-cusum", N_("ARL de la CUSUM bilateral (h = 4, k = 0,5) con y sin arranque rápido frente a la simulación"),
               "Monte Carlo propio con 20 semillas fijas (30 000 corridas; error ≈ 1 %); literatura de memoria: 168 y 8,38 "
               "(Hawkins y Olwell); especificación 009", 3e-2, relative=True)
def _arl_cusum():
    from .arl import arl_cusum

    casos = [(0.0, 0.0), (0.5, 0.0), (1.0, 0.0), (0.0, 2.0)]
    esperado = [_arl_mc("cusum", s, headstart=hs) for s, hs in casos]
    return np.array(esperado), np.array([arl_cusum(h=4, k=0.5, shift=s, headstart=hs) for s, hs in casos])


@_comprobacion("arl-ewma", N_("ARL de la EWMA bilateral (λ = 0,2, L = 3) con límites asintóticos y exactos frente a la simulación"),
               "Monte Carlo propio con 20 semillas fijas (30 000 corridas; error ≈ 1 %); L = 2,962 da ≈ 500 en la literatura "
               "(Lucas y Saccucci, de memoria); especificación 009", 3e-2, relative=True)
def _arl_ewma():
    from .arl import arl_ewma

    casos = [(0.0, False), (1.0, False), (0.0, True), (1.0, True)]
    esperado = [_arl_mc("ewma", s, lam=0.2, L=3.0, exact=ex) for s, ex in casos]
    return np.array(esperado), np.array([arl_ewma(weight=0.2, L=3.0, shift=s, exact_limits=ex) for s, ex in casos])


@_comprobacion("arl-sd", N_("ARL de la carta S (n = 5) en control y con la desviación 1,5 y 2 veces mayor"),
               "ARL = 1 / P(señal) con la ji cuadrada de scipy y c4 por la función gamma; especificación 009", 1e-8,
               relative=True)
def _arl_sd():
    from .arl import arl_sd

    n = 5
    c4 = math.sqrt(2.0 / (n - 1)) * math.exp(math.lgamma(n / 2) - math.lgamma((n - 1) / 2))
    c5 = math.sqrt(1.0 - c4**2)
    ucl, lcl = c4 + 3 * c5, max(0.0, c4 - 3 * c5)
    razones = [1.0, 1.5, 2.0]
    esperado = [1.0 / (stats.chi2.sf((n - 1) * (ucl / r) ** 2, n - 1) + stats.chi2.cdf((n - 1) * (lcl / r) ** 2, n - 1))
                for r in razones]
    return np.array(esperado), np.array([arl_sd(n, ratio=r) for r in razones])


@_comprobacion("arl-range", N_("ARL de la carta R (n = 5) en control y con la desviación 1,5 y 2 veces mayor"),
               "Distribución del rango de n normales integrada con Gauss-Legendre (d2 y d3 incluidos); especificación 009", 1e-5,
               relative=True)
def _arl_range():
    from .arl import arl_range

    n = 5
    xs, ps = np.polynomial.legendre.leggauss(400)
    xs, ps = 10.0 * xs, 10.0 * ps
    ws, pw = np.polynomial.legendre.leggauss(400)
    ws, pw = 7.0 * (ws + 1.0), 7.0 * pw

    def fda(w):
        w = np.atleast_1d(np.asarray(w, dtype=float))
        base = stats.norm.cdf(xs[None, :] + w[:, None]) - stats.norm.cdf(xs)[None, :]
        return np.where(w > 0, n * np.sum(ps * stats.norm.pdf(xs) * base ** (n - 1), axis=1), 0.0)

    sup = 1.0 - fda(ws)
    d2 = float(np.sum(pw * sup))
    d3 = math.sqrt(float(np.sum(pw * 2.0 * ws * sup)) - d2**2)
    ucl, lcl = d2 + 3 * d3, max(0.0, d2 - 3 * d3)
    razones = [1.0, 1.5, 2.0]
    esperado = [1.0 / (1.0 - float(fda(ucl / r)[0]) + float(fda(lcl / r)[0])) for r in razones]
    return np.array(esperado), np.array([arl_range(n, ratio=r) for r in razones])


@_comprobacion("arl-binomial", N_("ARL de la carta NP (n = 100, p0 = 0,05) en control y con p = 0,07 y 0,10"),
               "Enumeración exacta de la distribución binomial con math.comb; especificación 009", 1e-9, relative=True)
def _arl_binomial():
    from .arl import arl_binomial

    n, p0 = 100, 0.05
    centro, sigma = n * p0, math.sqrt(n * p0 * (1 - p0))
    ucl, lcl = min(float(n), centro + 3 * sigma), max(0.0, centro - 3 * sigma)
    ps = [0.05, 0.07, 0.10]
    esperado = [1.0 / sum(math.comb(n, x) * p**x * (1 - p) ** (n - x) for x in range(n + 1) if x > ucl or x < lcl) for p in ps]
    return np.array(esperado), np.array([arl_binomial(n, p0, p) for p in ps])


@_comprobacion("arl-poisson", N_("ARL de la carta C (c0 = 9) en control y con c = 12 y 15"),
               "Enumeración exacta de la distribución de Poisson con su recursión; especificación 009", 1e-9, relative=True)
def _arl_poisson():
    from .arl import arl_poisson

    c0 = 9.0
    ucl, lcl = c0 + 3 * math.sqrt(c0), max(0.0, c0 - 3 * math.sqrt(c0))
    esperado = []
    for c in (9.0, 12.0, 15.0):
        pmf, dentro = math.exp(-c), 0.0
        for x in range(int(ucl) + 1):
            if x >= lcl:
                dentro += pmf
            pmf *= c / (x + 1)
        esperado.append(1.0 / (1.0 - dentro))
    return np.array(esperado), np.array([arl_poisson(c0, c) for c in (9.0, 12.0, 15.0)])


@_comprobacion("arl-g", N_("ARL de la carta G (p0 = 0,02) en control y con p = 0,01 y 0,005"),
               "Percentil Φ(3) de la geométrica con la interpolación de Minitab escrita aparte y scipy.stats.geom; "
               "especificación 009", 1e-9, relative=True)
def _arl_g():
    from .arl import arl_g

    p0, q = 0.02, float(stats.norm.cdf(3.0))
    kb = max(1, math.ceil(math.log1p(-q) / math.log1p(-p0)))
    pa, pb = 1 - (1 - p0) ** (kb - 1), 1 - (1 - p0) ** kb
    ucl = (kb - 1) + (q - pa) / (pb - pa) - 1.0
    ps = [0.02, 0.01, 0.005]
    esperado = [1.0 / stats.geom.sf(math.floor(ucl) + 1, p) for p in ps]
    return np.array(esperado), np.array([arl_g(p0, p) for p in ps])


@_comprobacion("arl-t", N_("ARL de la carta T (Weibull de forma 1,5) con la escala sin cambio y 0,7 y 1,3 veces la de diseño"),
               "Percentiles Φ(±3) de la Weibull y scipy.stats.weibull_min; 370,4 en control; especificación 009", 1e-9,
               relative=True)
def _arl_t():
    from .arl import arl_t

    forma = 1.5
    lcl = (-math.log1p(-float(stats.norm.sf(3.0)))) ** (1 / forma)
    ucl = (-math.log(float(stats.norm.sf(3.0)))) ** (1 / forma)
    razones = [1.0, 0.7, 1.3]
    esperado = [1.0 / (stats.weibull_min.cdf(lcl, forma, scale=r) + stats.weibull_min.sf(ucl, forma, scale=r)) for r in razones]
    return np.array(esperado), np.array([arl_t(shape=forma, scale_ratio=r) for r in razones])


# ── informe ──────────────────────────────────────────────────────────────────
@dataclass
class ValidationReport:
    """Resultado de ``run_validation``: las comprobaciones y el entorno en que se ejecutaron."""

    checks: list[Check]
    environment: dict = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        """``True`` si todas las comprobaciones son correctas."""
        return all(c.passed for c in self.checks)

    @property
    def failures(self) -> list[Check]:
        return [c for c in self.checks if not c.passed]

    def to_frame(self, stable: bool = False) -> pd.DataFrame:
        """Una fila por comprobación (con ``stable=True``, columnas con claves en inglés)."""
        col = etiquetas(_COLUMNAS, stable)
        return pd.DataFrame({
            col["id"]: [c.id for c in self.checks], col["description"]: [c.description for c in self.checks],
            col["source"]: [c.source for c in self.checks], col["error"]: [c.error for c in self.checks],
            col["tolerance"]: [c.tolerance for c in self.checks], col["passed"]: [c.passed for c in self.checks],
        })

    def summary(self) -> str:
        """Resumen en texto: comprobaciones correctas y, si las hay, las fallidas."""
        lines = [tr("Validación de pccpy {version}: {ok} de {total} comprobaciones correctas").format(
            version=self.environment.get("pccpy", ""), ok=sum(c.passed for c in self.checks), total=len(self.checks))]
        for c in self.failures:
            lines.append(tr("  FALLA {id}: {description} (error {error:.3g} > tolerancia {tolerance:.3g}) {detail}").format(
                id=c.id, description=c.description, error=c.error, tolerance=c.tolerance, detail=c.detail).rstrip())
        return "\n".join(lines)

    def to_markdown(self) -> str:
        """Informe completo en Markdown: entorno, resultado de cada comprobación y referencias."""
        ent = self.environment
        ok = sum(c.passed for c in self.checks)
        marca = "✔" if self.passed else "✘"
        out = [
            "# " + tr("Informe de validación de pccpy"), "",
            "- " + tr("Fecha (UTC)") + ": " + str(ent.get("fecha", "")), "- pccpy: " + str(ent.get("pccpy", "")),
            "- Python: " + str(ent.get("python", "")) + " (" + str(ent.get("plataforma", "")) + ")",
            "- NumPy " + str(ent.get("numpy", "")) + ", SciPy " + str(ent.get("scipy", "")) + ", pandas "
            + str(ent.get("pandas", "")), "",
            "**" + tr("Resultado") + ": " + marca + " " + str(ok) + "/" + str(len(self.checks)) + "**", "",
            "| id | " + tr("Descripción") + " | " + tr("Referencia") + " | " + tr("Error") + " | " + tr("Tolerancia")
            + " | |", "|---|---|---|---|---|---|",
        ]
        for c in self.checks:
            out.append(f"| {c.id} | {c.description} | {c.source} | {c.error:.3g} | {c.tolerance:.3g} | "
                       f"{'✔' if c.passed else '✘ ' + c.detail} |")
        out += ["", tr("Las referencias son tablas publicadas, fórmulas escritas aparte con NumPy/SciPy o simulaciones con "
                       "semilla fija. No es una comparación con Minitab.")]
        return "\n".join(out) + "\n"

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.summary()


def _entorno() -> dict:
    from . import __version__

    return {"fecha": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "pccpy": __version__,
            "python": platform.python_version(), "plataforma": platform.platform(), "numpy": np.__version__,
            "scipy": scipy.__version__, "pandas": pd.__version__}


@_comprobacion("probabilidad-capacidad", N_("Probabilidad de un valor (capacidad normal y Box-Cox) con la media y la desviación calculadas aparte"),
               "scipy.stats.norm con media y desviación de los datos y Box-Cox escrito aparte; especificación 010", 1e-10,
               relative=True)
def _probabilidad_capacidad():
    from .capability import capability_analysis, capability_boxcox

    x = np.random.default_rng(10).normal(50, 2, 120)
    r = capability_analysis(x, lsl=44, usl=56, subgroup_size=1)
    d = stats.norm(float(np.mean(x)), float(np.std(x, ddof=1)))
    esperado = [d.cdf(47.0), d.sf(53.0), d.cdf(52.0) - d.cdf(48.0), d.cdf(44.0) + d.sf(56.0)]
    obtenido = [r.probability(below=47.0).probability, r.probability(above=53.0).probability,
                r.probability(between=(48.0, 52.0)).probability, r.probability().probability]
    y = np.random.default_rng(11).lognormal(1.0, 0.3, 100)
    b = capability_boxcox(y, lsl=1.0, usl=6.0)
    lam = b.transform["lambda"]
    z = (y ** lam - 1) / lam
    db = stats.norm(float(np.mean(z)), float(np.std(z, ddof=1)))
    esperado.append(db.cdf((2.5 ** lam - 1) / lam))
    obtenido.append(b.probability(below=2.5).probability)
    return np.array(esperado), np.array(obtenido)


@_comprobacion("probabilidad-cartas", N_("Probabilidad de un valor en las cartas de control (normal, rango, S, binomial, Poisson, geométrica y Weibull)"),
               "Fórmulas escritas aparte: normal, integral del rango, gamma incompleta, sumas de la binomial y la Poisson, geométrica y "
               "Weibull cerradas; especificación 011", 1e-8, relative=True)
def _probabilidad_cartas():
    from scipy import integrate, special

    from .charts.advanced import g_chart, t_chart
    from .charts.attributes import c_chart, np_chart
    from .charts.variables import xbar_r_chart, xbar_s_chart

    rng = np.random.default_rng(12)
    g = rng.normal(50, 2, (25, 5))
    esperado, obtenido = [], []
    xr = xbar_r_chart(g, mu=50.0, sigma=2.0)
    esperado.append(float(stats.norm.cdf((49.0 - 50.0) / (2.0 / math.sqrt(5)))))
    obtenido.append(xr.probability(below=49.0).probability)
    # rango de 5 normales: P(R <= r) = n ∫ φ(x) [Φ(x + r) − Φ(x)]^(n−1) dx
    r_ = 6.0 / 2.0
    cdf_rango = 5 * integrate.quad(lambda x: stats.norm.pdf(x) * (stats.norm.cdf(x + r_) - stats.norm.cdf(x)) ** 4, -12, 12,
                                   epsabs=1e-13, epsrel=1e-13)[0]
    esperado.append(1.0 - cdf_rango)
    obtenido.append(xr.probability(panel="R", above=6.0).probability)
    # desviación estándar de 5 observaciones: P(S > b) = Q((n−1)/2, (n−1) b² / (2σ²)) (gamma incompleta regularizada)
    xs = xbar_s_chart(g, mu=50.0, sigma=2.0)
    esperado.append(float(special.gammaincc(2.0, 4 * 3.0 ** 2 / (2 * 2.0 ** 2))))
    obtenido.append(xs.probability(panel="S", above=3.0).probability)
    # binomial y Poisson: sumas de la función de masa escritas a mano
    d = rng.binomial(100, 0.05, 30)
    ucl = np_chart(d, np.full(30, 100), p=0.05)["NP"].ucl[0]
    corte = math.floor(ucl)
    esperado.append(1.0 - sum(math.comb(100, k) * 0.05 ** k * 0.95 ** (100 - k) for k in range(corte + 1)))
    obtenido.append(np_chart(d, np.full(30, 100), p=0.05).probability(above=ucl).probability)
    c = rng.poisson(25, 30)
    esperado.append(sum(math.exp(-25.0) * 25.0 ** k / math.factorial(k) for k in range(10)))   # P(C < 10) = P(C <= 9)
    obtenido.append(c_chart(c, c=25.0).probability(below=10.0).probability)
    # geométrica: P(X > b) = (1 − p)^(⌊b⌋ + 1); Weibull: P(T > b) = exp(−(b/escala)^forma)
    gc = g_chart(rng.geometric(0.02, 30) - 1, p=0.02)
    esperado.append(0.98 ** (math.floor(gc["G"].ucl[0]) + 1))
    obtenido.append(gc.probability(above=gc["G"].ucl[0]).probability)
    tc = t_chart(rng.weibull(1.5, 30) * 10, shape=1.5, scale=10.0)
    esperado.append(math.exp(-((25.0 / 10.0) ** 1.5)))
    obtenido.append(tc.probability(above=25.0).probability)
    return np.array(esperado), np.array(obtenido)


@_comprobacion("limites-k", N_("Ancho de los límites de control (k y alpha) en las cartas de Shewhart"),
               "Fórmulas de Montgomery con las constantes de sus tablas (d2, d3, c4, c5 de n = 5), fórmulas binomial y de Poisson a mano y "
               "tabla normal estándar; especificación 014", 5e-4, relative=True)
def _limites_k():
    from .charts.attributes import c_chart, p_chart
    from .charts.variables import imr_chart, xbar_r_chart, xbar_s_chart

    d2_5, d3_5, c4_5 = 2.326, 0.864, 0.9400            # Montgomery, tabla de factores (n = 5)
    c5_5 = math.sqrt(1.0 - c4_5 ** 2)
    rng = np.random.default_rng(14)
    esperado, obtenido = [], []
    # I-MR con k = (3, 2): UCL = x̄ + 3σ y LCL = x̄ − 2σ, con σ = MR̄ / d2(2) y d2(2) = 2/√π
    x = rng.normal(10, 1, 80)
    s = float(np.mean(np.abs(np.diff(x))) / (2.0 / math.sqrt(math.pi)))
    ci = imr_chart(x, k=(3, 2))["I"]
    esperado += [x.mean() + 3 * s, x.mean() - 2 * s]
    obtenido += [ci.ucl[0], ci.lcl[0]]
    # Xbar-R y Xbar-S (n = 5) con k = 2: x̿ ± 2σ/√5 y límites de R y S con las constantes de la tabla
    g = rng.normal(50, 2, (25, 5))
    sr = float(np.mean(g.max(axis=1) - g.min(axis=1)) / d2_5)
    xr = xbar_r_chart(g, k=2)
    esperado += [g.mean() + 2 * sr / math.sqrt(5), d2_5 * sr + 2 * d3_5 * sr]
    obtenido += [xr["Xbar"].ucl[0], xr["R"].ucl[0]]
    ss = float(np.mean(g.std(axis=1, ddof=1)) / c4_5)
    xs = xbar_s_chart(g, k=2)
    esperado.append(c4_5 * ss + 2 * c5_5 * ss)
    obtenido.append(xs["S"].ucl[0])
    # P con n variable y C: p̄ ± k √(p̄(1−p̄)/nᵢ) y c̄ ± k √c̄
    n = rng.integers(80, 160, 30)
    d = rng.binomial(n, 0.06)
    pbar = d.sum() / n.sum()
    esperado += list(pbar + 2 * np.sqrt(pbar * (1 - pbar) / n))
    obtenido += list(p_chart(d, n, k=2)["P"].ucl)
    c = rng.poisson(6, 30)
    esperado.append(c.mean() + 2.5 * math.sqrt(c.mean()))
    obtenido.append(c_chart(c, k=2.5)["C"].ucl[0])
    # probabilidad de falsa alarma con k = (3, 2): Φ(−3) + Φ(−2); alpha unilateral (0.00135, 0.025) ↔ k = (3, 1.96)
    esperado.append(0.0013498980316301 + 0.0227501319481792)
    obtenido.append(imr_chart(x, mu=10.0, sigma=1.0, k=(3, 2)).probability().probability)
    esperado += [3.0, 1.959964]
    prm = imr_chart(x, alpha=(0.0013498980316301, 0.025)).params[0]
    obtenido += [prm["k_upper"], prm["k_lower"]]
    from . import k_from_confidence
    esperado += [1.959964, 2.575829]                  # tabla normal estándar
    obtenido += [k_from_confidence(0.95), k_from_confidence(0.99)]
    return np.array(esperado), np.array(obtenido)


@_comprobacion("mediana-cartas", N_("Mediana como línea central y carta de medianas de subgrupo (X̃-R)"),
               "Integración numérica de la densidad del estadístico de orden, tabla de Ã2 de Montgomery (recordada de memoria) y beta de la "
               "mediana (scipy.special.betainc); especificación 013", 1.5e-3, relative=True)
def _mediana_cartas():
    from scipy import integrate, special

    from ._constants import cmed, d2
    from .charts.variables import imr_chart, median_r_chart

    esperado, obtenido = [], []
    a2_tilde = {3: 1.187, 5: 0.691, 7: 0.509, 9: 0.412}
    for n, a2 in a2_tilde.items():
        m = (n - 1) // 2
        c = math.factorial(n) / math.factorial(m) ** 2
        f = lambda x, c=c, m=m: x * x * c * stats.norm.cdf(x) ** m * stats.norm.sf(x) ** m * stats.norm.pdf(x)
        integral = math.sqrt(integrate.quad(f, -12, 12, epsabs=1e-13, epsrel=1e-13)[0])
        esperado += [integral, a2]
        obtenido += [cmed(n), 3 * cmed(n) / d2(n)]
    rng = np.random.default_rng(13)
    x = rng.lognormal(1.0, 0.6, 90)
    esperado.append(float(np.median(x)))
    obtenido.append(imr_chart(x, center="median")["I"].center[0])
    g = rng.normal(0, 1, (20, 5))
    c = median_r_chart(g, mu=0.0, sigma=1.0)
    lcl, ucl = c["Median"].lcl[0], c["Median"].ucl[0]
    esperado.append(float(special.betainc(3, 3, stats.norm.cdf(lcl)) + special.betainc(3, 3, stats.norm.sf(ucl))))
    obtenido.append(c.probability().probability)
    return np.array(esperado), np.array(obtenido)


@_comprobacion("auditoria-015", N_("Correcciones de la auditoría 0.15: EWMA-P con n variable, Dodge-Romig, empates en la carta de corridas, Mann-Kendall, kappa, |S| y mssd"),
               "Recursión de la varianza del EWMA, búsqueda exhaustiva con scipy.stats.binom, E y V de las rachas con n = m + 1, scipy.stats.kendalltau, "
               "error estándar de Fleiss, Cohen y Everitt (1969), producto de dos χ² por integración (scipy.integrate) y E|z| = √(2/π); especificación 015", 1e-4, relative=True)
def _auditoria_015():
    from scipy import stats

    from . import diagnose, dodge_romig, ewma_p_chart, generalized_variance_chart, run_chart
    from ._constants import c_mssd
    from .msa import _cohen_kappa

    esperado, obtenido = [], []
    # RF-01: varianza recursiva del EWMA con n variable
    n = np.where(np.arange(20) % 2 == 0, 30, 600)
    v, ref = 0.0, []
    for ni in n:
        v = 0.8**2 * v + 0.2**2 * 0.1 * 0.9 / ni
        ref.append(math.sqrt(v))
    esperado += ref
    obtenido += list(ewma_p_chart(np.full(20, 3), n, p=0.1).panels[0].sigma)
    # RF-02: plan de Dodge-Romig por LTPD = el de la búsqueda exhaustiva de menor ATI
    mejores = []
    for c in range(20):
        for m in range(c + 1, 1001):
            if stats.binom.cdf(c, m, 0.05) <= 0.10:
                mejores.append((m + (1 - stats.binom.cdf(c, m, 0.01)) * (1000 - m), m, c))
                break
    _, m_ref, c_ref = min(mejores)
    plan = dodge_romig(1000, ltpd=0.05, process_avg=0.01)
    esperado += [m_ref, c_ref]
    obtenido += [plan.n, plan.c]
    # RF-03: con empates n = m + 1 en las rachas arriba/abajo
    x = np.array([1, 2, 2, 3, 1, 1, 4, 2, 5, 5, 3, 6, 2, 2, 7], dtype=float)
    d = np.sign(np.diff(x))
    d = d[d != 0]
    nn = len(d) + 1
    r = 1 + np.sum(d[1:] != d[:-1])
    esperado.append(float(stats.norm.cdf((r - (2 * nn - 1) / 3) / math.sqrt((16 * nn - 29) / 90))))
    obtenido.append(run_chart(x).p_trends)
    # RF-04: Mann-Kendall con 40 puntos y una deriva clara (kendalltau contra el índice)
    y = np.random.default_rng(7).normal(size=40) + 0.1 * np.arange(40)
    esperado.append(1.0 if stats.kendalltau(np.arange(40), y).pvalue < 0.05 else 0.0)
    obtenido.append(1.0 if diagnose(y).has_trend else 0.0)
    # RF-05: error estándar bajo H0 de Fleiss, Cohen y Everitt
    rng = np.random.default_rng(5)
    a = rng.choice([0, 1, 2], 60, p=[0.7, 0.2, 0.1])
    b = np.where(rng.random(60) < 0.6, a, rng.choice([0, 1, 2], 60, p=[0.3, 0.3, 0.4]))
    tabla = np.array([[np.sum((a == i) & (b == j)) for j in range(3)] for i in range(3)], float) / 60
    fila, col = tabla.sum(1), tabla.sum(0)
    po, pe = np.trace(tabla), float(fila @ col)
    se0 = math.sqrt((pe + pe**2 - float(np.sum(fila * col * (fila + col)))) / (60 * (1 - pe) ** 2))
    esperado.append(float(stats.norm.sf((po - pe) / (1 - pe) / se0)))   # unilateral desde la 019 (S019-RF-02)
    obtenido.append(_cohen_kappa(a, b, [0, 1, 2])[1])
    # RF-12 (p = 2, n = 5): |S|·(n−1)²/|Σ| = X·Y con X ~ χ²_4 e Y ~ χ²_3 independientes; la probabilidad de cada cola en los límites es Φ(−3)
    from scipy import integrate

    g = np.random.default_rng(3).normal(size=(30, 5, 2))
    lim = generalized_variance_chart(g, cov=np.eye(2))["|S|"]

    def cola_superior(q):  # P(X·Y > q)
        return integrate.quad(lambda y: stats.chi2.pdf(y, 3) * stats.chi2.sf(q / y, 4), 0, np.inf, epsabs=1e-14, epsrel=1e-10)[0]

    esperado += [float(stats.norm.sf(3))] * 2
    obtenido += [cola_superior(lim.ucl[0] * 16), 1.0 - cola_superior(lim.lcl[0] * 16)]
    # RF-14: con n = 2, E|z|·… = √(2/π)
    esperado.append(math.sqrt(2 / math.pi))
    obtenido.append(c_mssd(2))
    return np.array(esperado, dtype=float), np.array(obtenido, dtype=float)


@_comprobacion("z14-niveles-doble", N_("Z1.4: niveles especiales S-1 a S-4, muestreo doble (OC, ASN y AOQ) y guarda del 100 % de inspección"),
               "Tabla I de la norma (transcrita de una captura aportada por la persona responsable, no verificada contra el texto), convolución "
               "binomial con scipy.stats.binom para Pa, ASN y AOQ, y la definición de AOQ de Grant y Leavenworth; especificación 016", 1e-9,
               relative=True)
def _z14_niveles_doble():
    from scipy import stats

    from . import acceptance_sampling_attributes

    esperado, obtenido = [], []
    # tabla I: letra de código de una malla de lotes con los niveles S-1 a S-4 (columnas de la tabla transcritas aparte)
    s_niveles = {
        "S-1": "AAAABBBBCCCCDDD", "S-2": "AAABBBCCCDDDEEE", "S-3": "AABBCCDDEEFFGGH", "S-4": "AABCCDEEFGGHJJK",
    }
    lotes = [8, 15, 25, 50, 90, 150, 280, 500, 1200, 3200, 10000, 35000, 150000, 500000, 10**6]
    from .acceptance import _letra_codigo
    for nivel, letras in s_niveles.items():
        for lote, letra in zip(lotes, letras):
            esperado.append(ord(letra))
            obtenido.append(ord(_letra_codigo(lote, nivel)))
    # plan doble: Pa, ASN y AOQ por convolución binomial
    plan = acceptance_sampling_attributes(1000, 1.0, sampling="double")
    for p in (0.002, 0.01, 0.03, 0.08):
        pa1 = stats.binom.cdf(plan.ac1, plan.n1, p)
        pa2 = sum(stats.binom.pmf(d1, plan.n1, p) * stats.binom.cdf(plan.ac2 - d1, plan.n2, p) for d1 in range(plan.ac1 + 1, plan.re1))
        continuar = stats.binom.cdf(plan.re1 - 1, plan.n1, p) - stats.binom.cdf(plan.ac1, plan.n1, p)
        esperado += [pa1 + pa2, plan.n1 + plan.n2 * continuar,
                     p * (pa1 * (plan.N - plan.n1) + pa2 * (plan.N - plan.n1 - plan.n2)) / plan.N]
        obtenido += [plan.pa(p), plan.asn(p), plan.aoq(p)]
    # un lote de 10 con AQL 0,01 %: la tabla pide 1250 → se inspecciona el 100 % (n = N)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        completo = acceptance_sampling_attributes(10, 0.01)
    esperado += [10, 0]
    obtenido += [completo.n, completo.aoq_max]
    return np.array(esperado, dtype=float), np.array(obtenido, dtype=float)


@_comprobacion("variables-414", N_("MIL-STD-414: letra de la tabla A-2, plan (n, k) de la tabla B-1 con flechas, inspección rigurosa y guarda del 100 %"),
               "Celdas de las tablas A-2 y B-1 leídas aparte de una captura aportada por la persona responsable (no verificadas contra el texto de "
               "la norma ni contra Minitab); especificación 017", 0.0)
def _variables_414():
    from . import acceptance_sampling_variables

    # (lote, nivel, AQL, inspección) → (n, k) de la tabla
    casos = [
        (1000, 4, 1.00, "normal", 35, 1.89),      # A-2: letra K
        (5000, 4, 0.65, "normal", 50, 2.08),      # letra M
        (200, 4, 0.15, "normal", 20, 2.36),       # letra H
        (100, 4, 0.04, "normal", 15, 2.64),       # letra F: flecha → primer plan por debajo (G)
        (1000, 4, 1.00, "tightened", 35, 2.03),   # rigurosa: columna normal 0,65
        (700000, 5, 15.0, "normal", 200, 0.845),  # letra Q
        (50, 1, 2.50, "normal", 3, 1.12),         # letra B
    ]
    esperado, obtenido = [], []
    for lote, nivel, aql, insp, n, k in casos:
        plan = acceptance_sampling_variables(lote, aql, inspection_level=nivel, inspection=insp)
        esperado += [n, k]
        obtenido += [plan.n, plan.k]
    # un lote de 8 con AQL 0,04 %: la flecha lleva a n = 15 > 8 → se inspecciona el 100 % (n = N) con el k de la tabla
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        completo = acceptance_sampling_variables(8, 0.04)
    esperado += [8, 2.64]
    obtenido += [completo.n, completo.k]
    return np.array(esperado, dtype=float), np.array(obtenido, dtype=float)


@_comprobacion("variables-oc-exacta", N_("Curva OC de los planes por variables unilaterales: Pa exacta (t no central) contra la integral numérica y alpha del plan de la tabla"),
               "Integral numérica ∫ Φ(√n·(z_p − k·s)) f_s(s) ds con la densidad de s escrita aparte (scipy.integrate.quad), no la fórmula "
               "de la t no central; no se contrastó con las tablas OC publicadas (Lieberman y Resnikoff, 1955); especificación 018", 1e-9,
               relative=True)
def _variables_oc_exacta():
    import math

    from scipy import stats
    from scipy.integrate import quad

    from . import acceptance_sampling_variables

    def integral(n, k, p):
        zp, gl = stats.norm.isf(p), n - 1

        def integrando(s):
            return stats.norm.cdf(math.sqrt(n) * (zp - k * s)) * 2.0 * s * gl * stats.chi2.pdf(gl * s * s, gl)

        return quad(integrando, 0.0, np.inf, epsabs=1e-13, epsrel=1e-11, limit=200)[0]

    esperado, obtenido = [], []
    for n, k, p in [(3, 1.12, 0.025), (5, 1.65, 0.0065), (10, 1.41, 0.025), (35, 1.89, 0.01), (35, 1.89, 0.05), (100, 2.0, 0.01), (2, 1.0, 0.05)]:
        plan = acceptance_sampling_variables(1000, 1.0, n=n, k=k)
        esperado.append(integral(n, k, p))
        obtenido.append(plan.pa(p))
    plan = acceptance_sampling_variables(1000, 1.0)          # n = 35, k = 1,89
    esperado.append(1.0 - integral(35, 1.89, 0.01))
    obtenido.append(plan.alpha)
    return np.array(esperado, dtype=float), np.array(obtenido, dtype=float)


@_comprobacion("kappa-unilateral", N_("Kappa de Cohen: p-valor unilateral (κ > 0) con el error estándar de Fleiss, Cohen y Everitt, y κ indefinido con una sola categoría"),
               "Definición κ = (po − pe)/(1 − pe), error estándar bajo H0 de Fleiss, Cohen y Everitt (1969) escrito aparte y scipy.stats.norm.sf; "
               "no se contrastó con Minitab (que informe P(vs > 0) se recuerda y no se pudo verificar); especificación 019", 1e-9, relative=True)
def _kappa_unilateral():
    from scipy import stats

    from .msa import _cohen_kappa

    esperado, obtenido = [], []
    rng = np.random.default_rng(11)
    for _ in range(3):
        a = rng.choice([0, 1, 2], 80, p=[0.6, 0.3, 0.1])
        b = np.where(rng.random(80) < 0.5, a, rng.choice([0, 1, 2], 80))
        tabla = np.array([[np.sum((a == i) & (b == j)) for j in range(3)] for i in range(3)], float) / 80
        fila, col = tabla.sum(1), tabla.sum(0)
        po, pe = np.trace(tabla), float(fila @ col)
        se0 = math.sqrt((pe + pe**2 - float(np.sum(fila * col * (fila + col)))) / (80 * (1 - pe) ** 2))
        k, p, _ = _cohen_kappa(a, b, [0, 1, 2])
        esperado += [(po - pe) / (1 - pe), float(stats.norm.sf((po - pe) / (1 - pe) / se0))]
        obtenido += [k, p]
    # una sola categoría en los dos evaluadores: κ = 0/0 (indefinido); se comprueba con 1 − isnan
    k, p, _ = _cohen_kappa(np.zeros(10, int), np.zeros(10, int), [0, 1])
    esperado += [1.0, 1.0]
    obtenido += [float(np.isnan(k)), float(np.isnan(p))]
    return np.array(esperado, dtype=float), np.array(obtenido, dtype=float)


@_comprobacion("k1-xbar-r", N_("Gage R&R Xbar-R: la EV usa K1 = 1/d2(r) con más de 15 combinaciones parte×operador y d2* con 15 o menos"),
               "d2(2) = 2/√π y d2(3) por integración numérica de la media del rango de normales (scipy.integrate.quad); d2* = √(d2² + d3²/g) con "
               "d2(2)² = 4/π y d3(2)² = 2 − 4/π; los K1 del manual de AIAG (0,8862 y 0,5908) se recuerdan y no se pudieron consultar; especificación 019", 1e-9, relative=True)
def _k1_xbar_r():
    from scipy import stats
    from scipy.integrate import quad

    from . import gage_rr

    def d2_ref(m):
        return quad(lambda x: 1.0 - stats.norm.cdf(x) ** m - stats.norm.sf(x) ** m, -np.inf, np.inf, epsabs=1e-13)[0]

    def estudio(p, o, r):
        rng = np.random.default_rng(5)
        return 50 + rng.normal(0, 3, (p, 1, 1)) + rng.normal(0, 0.5, (1, o, 1)) + rng.normal(0, 1.0, (p, o, r))

    esperado, obtenido = [], []
    for p, o, r in [(10, 3, 2), (10, 3, 3)]:                  # 30 combinaciones: d2(r)
        d = estudio(p, o, r)
        rbar = float((d.max(axis=2) - d.min(axis=2)).mean())
        esperado.append((rbar / d2_ref(r)) ** 2)
        obtenido.append(gage_rr(d, p, o, r, method="xbar_r").var_repeatability)
    d = estudio(3, 5, 2)                                       # 15 combinaciones: d2*(2, 15)
    rbar = float((d.max(axis=2) - d.min(axis=2)).mean())
    esperado.append((rbar / math.sqrt(4 / math.pi + (2 - 4 / math.pi) / 15)) ** 2)
    obtenido.append(gage_rr(d, 3, 5, 2, method="xbar_r").var_repeatability)
    return np.array(esperado, dtype=float), np.array(obtenido, dtype=float)


@_comprobacion("capacidad-n-pequeno", N_("Capacidad con pocas observaciones: aviso si y solo si n < 30 y ancho del intervalo de Ppk contra la fórmula de Bissell"),
               "Conteo directo de las observaciones (n < 30 avisa, n ≥ 30 no) y la fórmula de Bissell Ppk ± z·√(1/(9n) + Ppk²/(2(n − 1))) escrita aparte "
               "(Montgomery, Introduction to SQC); el umbral de 30 es una convención práctica, no de una norma; especificación 020", 1e-9, relative=True)
def _capacidad_n_pequeno():
    from scipy import stats

    from . import capability_analysis

    esperado, obtenido = [], []
    for n in (2, 10, 29, 30, 100):
        x = np.random.default_rng(40 + n).normal(10, 1, n)
        with warnings.catch_warnings(record=True) as avisos:
            warnings.simplefilter("always")
            c = capability_analysis(x, lsl=6.0, usl=14.0)
        esperado.append(1.0 if n < 30 else 0.0)
        obtenido.append(float(sum("imprecis" in str(a.message) for a in avisos)))
        if n >= 10:
            z = stats.norm.ppf(0.975)
            ppk = min(14.0 - x.mean(), x.mean() - 6.0) / (3 * x.std(ddof=1))
            medio = z * math.sqrt(1.0 / (9 * n) + ppk**2 / (2 * (n - 1)))
            esperado.append(2 * medio / ppk)                                   # ancho relativo del intervalo
            obtenido.append((c.ppk_ci[1] - c.ppk_ci[0]) / c.ppk)
    return np.array(esperado, dtype=float), np.array(obtenido, dtype=float)


def run_validation(ids=None) -> ValidationReport:
    """Ejecuta las comprobaciones de validación y devuelve el informe.

    Parameters
    ----------
    ids : iterable of str, optional
        Solo las comprobaciones con estos identificadores (por defecto, todas; ver ``ValidationReport.to_frame()``).

    Returns
    -------
    ValidationReport
        ``report.passed`` es ``True`` si todo coincide con las referencias.
    """
    elegidas = [d for d in _REGISTRO if ids is None or d.id in set(ids)]
    checks = []
    for d in elegidas:
        detalle = ""
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                esperado, obtenido = d.funcion()
            e, o = np.atleast_1d(np.asarray(esperado, dtype=float)), np.atleast_1d(np.asarray(obtenido, dtype=float))
            if e.shape != o.shape:
                raise ValueError(tr("formas distintas {e} y {o}").format(e=e.shape, o=o.shape))
            diff = np.abs(e - o)
            if d.relative:
                diff = diff / np.maximum(np.abs(e), 1e-300)
            error = float(np.max(diff)) if diff.size else 0.0
            ok = bool(error <= d.tolerance) and bool(np.all(np.isfinite(o)))
        except Exception as exc:  # noqa: BLE001 - una comprobación rota se informa, no detiene el resto
            e = o = np.array([np.nan])
            error, ok, detalle = float("inf"), False, f"{type(exc).__name__}: {exc}"
        nombre = tr(d.description)
        if d.params:
            nombre = nombre.format(n=d.params[0], t=d.params[0])
        checks.append(Check(d.id, nombre, d.source, e, o, d.tolerance, error, ok, detalle))
    return ValidationReport(checks, _entorno())


def main(argv=None) -> int:
    """Línea de órdenes: ``python -m pccpy.validation [--markdown ARCHIVO]``; devuelve 0 si todo es correcto."""
    ap = argparse.ArgumentParser(prog="python -m pccpy.validation", description=__doc__.split("\n\n")[0])
    ap.add_argument("--markdown", metavar="ARCHIVO", help="escribe el informe completo en Markdown")
    args = ap.parse_args(argv)
    informe = run_validation()
    print(informe.summary())
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as f:
            f.write(informe.to_markdown())
        print(tr("Informe escrito en {path}").format(path=args.markdown))
    return 0 if informe.passed else 1


if __name__ == "__main__":
    sys.exit(main())
