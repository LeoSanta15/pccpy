# Plan — 020 Aviso de pocas observaciones en el análisis de capacidad

- **Especificación:** [spec.md](spec.md)
- **Respeta la constitución:** sí (principio 3: es un aviso, no cambia resultados; principio 5: texto en español con `tr()`).

## Diseño

| RF | Dónde | Cambio |
|---|---|---|
| 01 | `capability.py` | Función privada `_avisar_n_pequeno(n, hay_limites, stacklevel)` que emite el `UserWarning` con `tr("…").format(n=…, minimo=…)` si `n < _N_MINIMO` (30, constante del módulo) y hay algún límite |
| 02 | `capability.py` | Se llama una vez desde `capability_analysis` tras contar las observaciones finitas; los cálculos no se tocan |
| 03 | `capability.py` | Sin límites no avisa; con `sigma_within=` sí; el aviso de variación cero queda como está |
| 04 | `capability.py` | La misma llamada en `capability_nonnormal` y en `capability_analysis_summary` (con su `n`); `capability_boxcox` y `capability_sixpack` ya llaman a `capability_analysis` y no avisan dos veces |

## Decisiones

| Decisión | Alternativa descartada | Por qué |
|---|---|---|
| Aviso con `warnings.warn` (`UserWarning`) | Parámetro `min_n=` o excepción | Es la convención de la biblioteca (variación cero, subgrupos); el filtro estándar lo silencia |
| Contar observaciones finitas totales | Contar subgrupos | Una sola regla simple; la imprecisión depende sobre todo del total |
| Umbral como constante del módulo | Parámetro público | Evita ampliar la API; si hace falta cambiarlo, es una línea |

## Validación independiente

Test con simulación: el aviso aparece con n = 2, 5, 10 y 29 y no con 30, 100 y 200 (conteo directo de las observaciones finitas); los índices con y sin aviso coinciden (malla de n). Comprobación en
`run_validation()` (`capacidad-n-pequeno`): el aviso sale si y solo si n < 30 (conteo directo, n = 2, 10, 29, 30 y 100) y el ancho relativo del IC de Ppk de la
biblioteca coincide con la fórmula de Bissell escrita aparte en la comprobación (n = 10, 30 y 100). (Se descartó comparar el ancho con los valores medidos por simulación con la propia biblioteca: sería circular.)

## Riesgos

- **Ruido en la propia biblioteca:** tests, ejemplos y documentación que usan muestras pequeñas emitirían el aviso; se revisan en la Fase 1 y, si es una prueba de n pequeño deliberada, se silencia en ese test.
- **Quien trabaja con `warnings.simplefilter("error")`** recibe una excepción nueva con n < 30: se avisa en «Resultados existentes que cambian» del CHANGELOG.
- **Un umbral discutible:** el umbral de 30 lo decidió la persona responsable y la especificación declara que es una convención.

## Documentación y traducciones

Docstrings de `capability_analysis`, `capability_boxcox` y `capability_nonnormal` (nota «Con menos de 30 observaciones avisa»), `docs/source/capacidad_indices.md`, README (es/en),
CHANGELOG, `make i18n-update` y `make docs-update` con los catálogos `.po`.
