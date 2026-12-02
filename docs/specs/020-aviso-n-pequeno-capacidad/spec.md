# 020 — Aviso de pocas observaciones en el análisis de capacidad

- **Estado:** implementada
- **Identificador:** S020
- **Responsable de aprobarla:** LeoSanta15
- **Versión objetivo:** 0.16.3 (no cambia ningún número; añade un `UserWarning`; se publica como parche por decisión de la persona responsable, como la 0.16.1 y la 0.16.2; la recomendación era 0.17.0)

## Problema

`capability_analysis` calcula Cp, Cpk, Pp y Ppk con cualquier número de observaciones desde 2, sin ningún aviso. Con pocas observaciones los índices son
muy imprecisos, y quien lee solo el valor puntual puede sacar una conclusión sin base. Con 10 observaciones normales y límites que dan Ppk ≈ 1,33 en la población, el intervalo de confianza de Ppk mide, en mediana, casi el propio índice (tabla de abajo).

Se midió (simulación con datos normales(10, 1), LSL = 6, USL = 14, Ppk real 1,333; 1 000 repeticiones por fila) con el intervalo de confianza que ya da la
biblioteca. La **cobertura es correcta** (≈ 0,95: el intervalo no engaña); lo que crece es su **ancho**:

| n | ancho del IC 95 % de Ppk / Ppk (mediana) | cobertura |
|---|---|---|
| 5 | 1,45 | 0,951 |
| 10 | 0,98 | 0,951 |
| 20 | 0,67 | 0,960 |
| 30 | 0,55 | 0,952 |
| 50 | 0,42 | 0,949 |
| 100 | 0,30 | 0,946 |
| 200 | 0,21 | 0,959 |

Con n = 10 el intervalo mide casi el propio índice; con n = 30, algo más de la mitad. El problema no es un cálculo mal hecho sino que el resultado se presenta con una precisión
que no tiene. Hoy la biblioteca ya avisa de otras limitaciones (variación cero, subgrupos pequeños con datos asimétricos, bootstrap con n < 20), pero no de esta, la más común.
Lo señaló la tercera auditoría (sobre la 0.16.2): «con n = 2, `capability_analysis` devuelve un Cpk sin avisar» (confirmado: con n = 2, 3, 5, 10 y 25 no hay ningún aviso).

## Fuera de alcance

- **Cambiar cualquier cálculo o intervalo:** el aviso no modifica ningún resultado.
- **Rechazar la entrada con n pequeño:** n < 2 ya lanza `ValueError`; entre 2 y el umbral solo se avisa.
- **Parámetro para silenciar el aviso:** se usa el filtro estándar de Python (`warnings.filterwarnings`), como con los demás avisos de la biblioteca.
- **El bootstrap** ya avisa con n < 20 (aviso propio, sin cambios).
- **Afirmar un umbral «correcto» de la norma o de Minitab:** el umbral es una convención práctica (ver «No verificable sin la fuente»).

## Requisitos

### S020-RF-01 — Aviso con pocas observaciones

`capability_analysis` emite un `UserWarning` en español cuando el número de observaciones válidas (finitas, tras excluir NaN e inf) es menor que el umbral (30; pregunta 1) **y** se calculan índices (hay al menos un límite de especificación).

**Aceptación:**
- **Dado** 29 observaciones normales con `lsl=` y `usl=` **entonces** un `UserWarning` que menciona `n = 29`, el umbral (30) y que los índices son imprecisos (sin calcular el ancho del intervalo de Ppk; pregunta 3).
- **Dado** 30 observaciones **entonces** ningún aviso de este tipo.
- **Dado** n = 2 **entonces** el aviso aparece (antes no había ninguno) y los índices no cambian.
- **Referencia independiente:** la simulación de arriba (el ancho relativo del intervalo ≈ 0,55 a n = 30 y ≈ 0,98 a n = 10) y el conteo directo de observaciones finitas.

### S020-RF-02 — Los resultados no cambian

El aviso no altera ningún valor.

**Aceptación:**
- **Dado** el mismo conjunto de datos **entonces** Cp, Cpk, Pp, Ppk, PPM e intervalos son idénticos con y sin el aviso (comparados con los de hoy en una malla de n = 2, 5, 10, 29, 30, 100).
- **Dado** una llamada con `warnings.simplefilter("ignore")` **entonces** el resultado es el mismo y no se emite nada (guarda: pasa antes del código).

### S020-RF-03 — Casos en los que no avisa

**Aceptación:**
- **Dado** que no hay ningún límite de especificación (índices NaN) **entonces** no se avisa (no hay índices con que equivocarse).
- **Dado** una variación cero (ya avisa de eso) **entonces** el aviso nuevo no se duplica: se emite el de variación cero (sin cambios; hoy sale dos veces porque `_indices` se llama para la sigma dentro y la global, fuera de alcance) y, si además n < 30, el de n pequeño **una sola vez**.
- **Dado** que se llama con `sigma_within=` dado por el usuario **entonces** se avisa igualmente (la imprecisión también depende de n).

### S020-RF-04 — Alcance

El aviso se emite también desde `capability_nonnormal` y `capability_analysis_summary` con el mismo criterio (pregunta 2: decidido); `capability_boxcox` y `capability_sixpack` lo heredan porque llaman a `capability_analysis`. Cada función avisa **una sola vez** por llamada. (Corregido al preparar la Fase 0: la propuesta decía que `capability_analysis_summary` lo heredaba, pero recibe estadísticos y no llama a `capability_analysis`; lleva su propia llamada.)

**Aceptación:** una llamada con n = 20 a `capability_boxcox`, `capability_nonnormal`, `capability_sixpack` y `capability_analysis_summary` emite el aviso exactamente una vez (con `n=20` en el resumen).

## Casos borde

| Caso | Comportamiento esperado |
|---|---|
| n = 2 | aviso; los índices son los de hoy |
| n = 29 / 30 | aviso / sin aviso |
| Datos con NaN o inf | se cuentan solo las observaciones finitas |
| Subgrupos (`subgroup_size=`) | se cuentan las observaciones totales |
| Sin `lsl` ni `usl` | sin aviso |
| `transform=` (Box-Cox, Yeo-Johnson, Johnson) | se cuenta el n original |
| Variación cero | el aviso de variación cero de siempre (sin cambios) más el de n pequeño una sola vez si n < 30 |

## Resultados existentes que cambian

Ningún valor numérico. Aparece un `UserWarning` nuevo en las llamadas con menos de 30 observaciones: afecta a quien tenga `warnings.simplefilter("error")` y a los tests o ejemplos de la
propia biblioteca que usan muestras pequeñas (se revisan en la Fase 1: ejemplos, documentación y tests).

## No verificable sin la fuente

- El umbral de 30 es una convención práctica y no se pudo contrastar con una norma o con la guía de Minitab; las recomendaciones habituales (≥ 100 observaciones, o 25 subgrupos de 5) se
  recuerdan y no se pudieron consultar. La medición de arriba es lo único verificado.
- No se midió qué avisa Minitab (si avisa) con pocas observaciones.

## Preguntas abiertas

Ninguna. Decididas por la persona responsable (con las recomendaciones de la propuesta):

1. **Umbral:** 30 observaciones válidas. Alternativas descartadas: 25 (más permisivo), 50 y 100 (la recomendación habitual para estimar capacidad; avisaría casi siempre).
2. **Alcance:** todas las entradas de capacidad: `capability_analysis`, `capability_boxcox`, `capability_nonnormal`, `capability_sixpack` y `capability_analysis_summary` (las dos primeras de esa lista que llaman a `capability_analysis` lo heredan; `capability_nonnormal` y `capability_analysis_summary` llevan su propia llamada). Alternativa descartada: solo `capability_analysis`.
3. **Mensaje:** el n, el umbral y una frase sobre la imprecisión; sin calcular el ancho del intervalo de Ppk. Alternativa descartada: incluir el ancho relativo (exige calcularlo siempre y duplica lo que ya muestra el intervalo).
4. **Versión:** 0.16.3 (parche), por decisión de la persona responsable, aunque añade un aviso visible; la recomendación era la versión menor 0.17.0 (regla de `CLAUDE.md`). Se avisa igualmente en el CHANGELOG. Alternativa descartada: 0.17.0.
