"""Pruebas de la especificación 020: aviso de pocas observaciones en el análisis de capacidad.

El aviso no cambia ningún valor: los índices se comparan con el cálculo manual (`Pp = (U − L)/(6s)`, `Ppk = min(U − x̄, x̄ − L)/(3s)`,
sigma dentro por rango móvil con `d2(2) = 2/√π`) y el aviso se reconoce por la palabra «imprecis» del mensaje.
"""
from __future__ import annotations

import math
import warnings

import matplotlib
import numpy as np
import pytest

import pccpy as pp

matplotlib.use("Agg")

LSL, USL = 6.0, 14.0
UMBRAL = 30


def _datos(n: int, semilla: int = 3) -> np.ndarray:
    return np.random.default_rng(semilla).normal(10, 1, n)


def _avisos_de_n_pequeno(funcion, *args, **kw) -> list[warnings.WarningMessage]:
    """Llama a ``funcion`` y devuelve los avisos que son el de pocas observaciones (los reconoce la palabra «imprecis»)."""
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        funcion(*args, **kw)
    return [a for a in w if issubclass(a.category, UserWarning) and "imprecis" in str(a.message)]


# ── S020-RF-01: aviso con pocas observaciones ────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("n", [2, 5, 10, 29])
def test_s020_rf01_avisa_con_menos_de_30_observaciones(n):
    """S020-RF-01: con n < 30 y límites de especificación, `capability_analysis` avisa con el n y el umbral."""
    avisos = _avisos_de_n_pequeno(pp.capability_analysis, _datos(n), lsl=LSL, usl=USL)
    assert len(avisos) == 1
    texto = str(avisos[0].message)
    assert f"n = {n}" in texto and str(UMBRAL) in texto


@pytest.mark.parametrize("n", [30, 100, 200])
def test_s020_rf01_no_avisa_con_30_o_mas(n):
    """S020-RF-01: con n ≥ 30 no hay aviso de pocas observaciones."""
    assert _avisos_de_n_pequeno(pp.capability_analysis, _datos(n), lsl=LSL, usl=USL) == []


def test_s020_rf01_cuenta_solo_las_observaciones_finitas():
    """S020-RF-01: 40 datos con 15 NaN/inf dejan 25 válidos → aviso con n = 25."""
    x = _datos(40)
    x[:10] = np.nan
    x[10:15] = np.inf
    avisos = _avisos_de_n_pequeno(pp.capability_analysis, x, lsl=LSL, usl=USL)
    assert len(avisos) == 1 and "n = 25" in str(avisos[0].message)


def test_s020_rf01_con_subgrupos_cuenta_las_observaciones_totales():
    """S020-RF-01: 6 subgrupos de 4 (24 observaciones) avisan con n = 24; 10 subgrupos de 4 (40) no."""
    chico = _datos(24).reshape(6, 4)
    grande = _datos(40).reshape(10, 4)
    avisos = _avisos_de_n_pequeno(pp.capability_analysis, chico, lsl=LSL, usl=USL)
    assert len(avisos) == 1 and "n = 24" in str(avisos[0].message)
    assert _avisos_de_n_pequeno(pp.capability_analysis, grande, lsl=LSL, usl=USL) == []


def test_s020_rf01_el_aviso_apunta_al_codigo_del_usuario():
    """S020-RF-01: el aviso se atribuye a la línea del usuario (stacklevel), como los demás avisos de la biblioteca."""
    with pytest.warns(UserWarning, match="imprecis") as w:
        pp.capability_analysis(_datos(10), lsl=LSL, usl=USL)
    assert w[0].filename.endswith("test_aviso_n_pequeno_capacidad.py")


# ── S020-RF-02: los resultados no cambian ────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("n", [2, 5, 10, 29, 30, 100])
def test_s020_rf02_los_indices_son_los_del_calculo_manual(n):
    """S020-RF-02 (guarda: pasa antes del código): Pp, Ppk, Cp y Cpk coinciden con el cálculo manual."""
    x = _datos(n)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c = pp.capability_analysis(x, lsl=LSL, usl=USL)
    s, m = x.std(ddof=1), x.mean()
    sw = float(np.mean(np.abs(np.diff(x)))) / (2 / math.sqrt(math.pi))      # d2(2) = 2/√π
    assert c.pp == pytest.approx((USL - LSL) / (6 * s), rel=1e-9)
    assert c.ppk == pytest.approx(min(USL - m, m - LSL) / (3 * s), rel=1e-9)
    assert c.cp == pytest.approx((USL - LSL) / (6 * sw), rel=1e-9)
    assert c.cpk == pytest.approx(min(USL - m, m - LSL) / (3 * sw), rel=1e-9)


def test_s020_rf02_con_los_avisos_ignorados_no_se_emite_nada():
    """S020-RF-02 (guarda: pasa antes del código): con `simplefilter("ignore")` no se emite ni se lanza nada."""
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("ignore")
        pp.capability_analysis(_datos(10), lsl=LSL, usl=USL)
    assert w == []


# ── S020-RF-03: casos en los que no avisa ───────────────────────────────────────────────────────────────────────────
def test_s020_rf03_sin_limites_no_avisa():
    """S020-RF-03 (guarda: pasa antes del código): sin `lsl` ni `usl` los índices son NaN y no se avisa."""
    assert _avisos_de_n_pequeno(pp.capability_analysis, _datos(10)) == []


def test_s020_rf03_con_sigma_within_dada_avisa_igualmente():
    """S020-RF-03: aunque la sigma dentro la dé el usuario, la imprecisión depende del n: se avisa."""
    avisos = _avisos_de_n_pequeno(pp.capability_analysis, _datos(10), lsl=LSL, usl=USL, sigma_within=1.0)
    assert len(avisos) == 1


def test_s020_rf03_variacion_cero_no_duplica_el_aviso_nuevo():
    """S020-RF-03: con datos constantes (n = 10) sale el aviso de variación cero (como hoy: `_indices` lo emite dos veces, fuera
    de alcance) y el aviso de n pequeño exactamente una vez."""
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        pp.capability_analysis(np.full(10, 10.0), lsl=LSL, usl=USL)
    textos = [str(a.message) for a in w if issubclass(a.category, UserWarning)]
    assert sum("variación del proceso es cero" in t for t in textos) >= 1
    assert sum("imprecis" in t for t in textos) == 1


# ── S020-RF-04: alcance ───────────────────────────────────────────────────────────────────────────────────────────────
def test_s020_rf04_capability_boxcox_avisa_una_vez():
    """S020-RF-04: `capability_boxcox` (que llama a `capability_analysis`) avisa una sola vez."""
    x = np.random.default_rng(4).lognormal(2, 0.3, 20)
    assert len(_avisos_de_n_pequeno(pp.capability_boxcox, x, lsl=3.0, usl=20.0)) == 1


def test_s020_rf04_capability_nonnormal_avisa_una_vez():
    """S020-RF-04: `capability_nonnormal` avisa una sola vez con n = 20."""
    x = np.random.default_rng(5).weibull(2.0, 20) * 5
    assert len(_avisos_de_n_pequeno(pp.capability_nonnormal, x, lsl=0.1, usl=14.0, distribution="weibull")) == 1


def test_s020_rf04_capability_sixpack_avisa_una_vez():
    """S020-RF-04: `capability_sixpack` (que llama a `capability_analysis`) avisa una sola vez."""
    import matplotlib.pyplot as plt

    avisos = _avisos_de_n_pequeno(pp.capability_sixpack, _datos(20), lsl=LSL, usl=USL)
    plt.close("all")
    assert len(avisos) == 1


def test_s020_rf04_capability_analysis_summary_avisa_una_vez():
    """S020-RF-04: `capability_analysis_summary` (estadísticos, no datos) lleva su propio aviso con su n."""
    avisos = _avisos_de_n_pequeno(pp.capability_analysis_summary, 10.0, 1.0, 20, lsl=LSL, usl=USL)
    assert len(avisos) == 1 and "n = 20" in str(avisos[0].message)
    assert _avisos_de_n_pequeno(pp.capability_analysis_summary, 10.0, 1.0, 30, lsl=LSL, usl=USL) == []
