# Registro de cambios

## [0.16.3] - 2026-12-02 - Aviso de pocas observaciones en capacidad; correcciones de documentación y del CI

Especificación `docs/specs/020-aviso-n-pequeno-capacidad`. Se publica como parche por decisión de la persona responsable. **No cambia ningún valor numérico**; lo único visible es un `UserWarning` nuevo. Incluye además las correcciones de documentación surgidas de la segunda y la tercera auditoría y el arreglo del CI (al final).

### Cambios que alteran resultados
- Ninguno numérico. **Aparece un `UserWarning` nuevo** en `capability_analysis`, `capability_nonnormal` y `capability_analysis_summary` (y, por tanto, en `capability_boxcox` y `capability_sixpack`) cuando hay **menos de 30 observaciones finitas** y algún límite de especificación: los índices se calculan igual, pero son muy imprecisos (con datos normales, el intervalo de Ppk mide en mediana 0,98 veces el propio índice con n = 10, 0,55 con n = 30 y 0,21 con n = 200; su cobertura es correcta, ≈ 0,95). Quien trabaje con `warnings.simplefilter("error")` recibirá una excepción con n < 30; se silencia con `warnings.filterwarnings("ignore", message=".*imprecis")` (vale en español y en inglés). El umbral de 30 es una convención práctica, no de una norma.

### Añadido
- Una comprobación más en la validación (72 en total): `capacidad-n-pequeno` (el aviso sale si y solo si n < 30; el ancho del intervalo de Ppk contra la fórmula de Bissell).
- `scripts/medir_cobertura.py` (`bootstrap` y `fase2`) para repetir las mediciones de cobertura y de falsa alarma que cita la documentación.

### Documentación
- **Capacidad:** notas en los docstrings de las tres funciones, en la guía de índices de capacidad y en el README (es/en). El aviso de variación cero de `capability_analysis` ya salía dos veces antes de este cambio (`_indices` se llama para la sigma dentro y la general); sigue igual (fuera de alcance).
- **Cobertura de los intervalos bootstrap con datos muy asimétricos** (guía de datos asimétricos y README es/en): con datos exponenciales, los intervalos BCa de Pp y Ppk cubren ≈ 80 % y 78 % con n = 30, ≈ 85 % y 83 % con n = 60 y ≈ 90 % con n = 200 (el clásico, ≈ 70–83 %); con n = 30 el BCa de Ppk no mejora al clásico. No llegan al 95 % con pocas observaciones. (La tercera auditoría daba 0,90 para n = 30 y la media; medido, la media cubre 0,928 y el 0,90 aparece en Pp/Ppk con n = 200.)
- **Falsas alarmas de la Fase II con pocos puntos en la Fase I** (inicio rápido y README es/en): I-MR, prueba 1, datos normales: 1,27 % con 25 puntos, 0,71 % con 50, 0,51 % con 100 y 0,36 % con 300 (nominal 0,27 %). (La auditoría daba 0,0039 con 100; medido, 0,0051 con `phase_one` y 0,0041 sin excluir puntos.)
- **Salto de la EV del Gage R&R Xbar-R entre 15 y 16 combinaciones parte×operador:** la 0.16.2 decía «~0,9 %». Medido, el salto de `K1` (`d2*` con 15 combinaciones frente a `d2` con 16) es **1,9 % con 2 ensayos**, 0,9 % con 3, 0,6 % con 4 y 0,5 % con 5. El comportamiento no cambia: solo las cifras documentadas; la persona responsable mantuvo la regla (`d2` con más de 15 combinaciones) con la cifra corregida.
- **Curva OC por atributos:** `pa`, `alpha`, `ltpd`, AOQ y los planes de Dodge-Romig usan la distribución **binomial** (curva tipo B), no la hipergeométrica de un lote finito aislado (tipo A), que da una `Pa` algo menor (`N = 1000`, `n = 132`, `c = 3` y 5 % defectuosos: 0,0992 frente a 0,0838). Estaba descrito como «exacta»; se aclara el modelo (segunda auditoría).

### CI
- `tests.yml` fija `ubuntu-24.04` en los jobs con Python 3.9 (`test` y `versiones-minimas`): `ubuntu-latest` pasó a Ubuntu 26.04, que no trae Python 3.9.
- `scripts/i18n_check.py` compara el contenido de los mensajes del `.mo` (textos y traducciones) y no sus bytes: la cabecera lleva `Generated-By: Babel X.Y.Z` y la comprobación fallaba cada vez que cambiaba la versión de Babel instalada. Con tests (`tests/test_i18n_check_mo.py`).

### Pendiente de verificar
- El CI de GitHub no se ejecutó entre el 2 de diciembre a las 04:36 y esta versión: los cambios de esta versión se verificaron en local (`make check`), pero no en Python 3.9 ni con las versiones mínimas.

## [0.16.2] - 2026-10-22 - Kappa unilateral e indefinido con una categoría; EV del Gage R&R Xbar-R con d2

Especificación `docs/specs/019-kappa-unilateral-y-ev-xbar-r`, a partir de la segunda auditoría (sobre la 0.16.1). Que Minitab informe `P(vs > 0)` y los `K1` del manual de AIAG (0,8862 y 0,5908) se recuerdan y no se pudieron consultar; no se midió si Minitab usa `d2` o `d2*` en el Xbar-R.

### Cambios que alteran resultados
- **P-valor del kappa de Cohen unilateral** (H₁: κ > 0): `kappa_within` y `kappa_vs_reference` pasan a `norm.sf(κ/SE₀)` con el error estándar de Fleiss, Cohen y Everitt. Con `κ > 0` el p-valor se reduce a la mitad (p. ej. 3 operadores, 60 piezas: κ = 0,700, `p` 5,05·10⁻⁸ → 2,53·10⁻⁸); con `κ < 0` sale `> 0,5`. El valor de κ no cambia. Con marginales 85/15 y n = 100 la prueba z unilateral rechaza el 6,75 % al 5 % (con 50/50, 4,7 %): es un límite de la aproximación normal.
- **Kappa con una sola categoría** (`pₑ = 1`, p. ej. un operador que siempre dice «bueno» frente a una referencia siempre «bueno»): κ y p pasan de `1,0` y `0,0` a `nan`; el acuerdo sigue en 100 %. Igual para el kappa de Fleiss.
- **Gage R&R por Xbar-R, con más de 15 combinaciones parte×operador:** la repetibilidad (EV) usa `K1 = 1/d2(r)` en lugar de `1/d2*(r, p·o)`: la EV sube ≈ 0,5–1 % (10 partes × 3 operadores: `K1` 0,8779 → 0,8862 con 2 ensayos y 0,5881 → 0,5908 con 3) y el AV baja algo; con 15 o menos no cambia. Hay un salto en la EV entre 15 y 16 combinaciones: 1,9 % con 2 ensayos, 0,9 % con 3 y 0,5 % con 5 (esta entrada decía «~0,9 %», cifra que solo vale para 3 ensayos; corregida). `K2`, `K3` y el ANOVA no cambian.

### Añadido
- Dos comprobaciones más en la validación (71 en total): `kappa-unilateral` (p-valor contra `norm.sf` con el error estándar escrito aparte, y κ indefinido con una categoría) y `k1-xbar-r` (EV con `d2(r)` por integración numérica y `d2*` con 15 combinaciones).

### No incluido
- Parámetro `alternative=` para elegir p unilateral o bilateral; p-valor para el kappa de Fleiss.
- La nota de la binomial en la OC por atributos (cambio de docstring aparte).

## [0.16.1] - 2026-10-21 - Curva OC exacta de los planes por variables

Especificación `docs/specs/018-curva-oc-exacta-variables`. Se publica como parche (0.16.1) aunque cambia resultados existentes, por decisión de la persona responsable, como la 0.15.8 y la 0.15.9. La referencia es una integral numérica escrita aparte y simulación con 20 semillas; no se contrastó con las tablas OC publicadas (Lieberman y Resnikoff, 1955), que no se pudieron consultar.

### Cambios que alteran resultados
- **La probabilidad de aceptación de los planes por variables unilaterales** (`pa`, `oc_curve`, `alpha`, `ltpd`, el gráfico OC y `summary()`) es exacta (distribución t no central, calculada por cuadratura sobre la desviación estándar muestral, con error ~1e-13) en lugar de la aproximación normal de Montgomery. `scipy.stats.nct.sf` se descartó porque en scipy 1.9 se desvía hasta ~3·10⁻⁶ de la integral. Diferencias de 0,0005 a 0,018 en la `Pa` en los ejemplos medidos (mayores con muestras pequeñas). Ejemplo, `acceptance_sampling_variables(1000, 1.0)` (n=35, k=1,89): `alpha` 0,0610 → 0,0583 y `ltpd` 6,32 % → 6,50 %. No cambian `n`, `k`, la letra de código, `evaluate` ni la OC bilateral (que ya era exacta con el proceso centrado).

### Añadido
- Una comprobación más en la validación (69 en total): `Pa` de siete planes y `alpha` del plan de la tabla contra la integral numérica independiente.

### No incluido
- OC bilateral con el proceso descentrado, y las tablas OC publicadas como referencia.

## [0.16.0] - 2026-10-21 - Variables: planes de MIL-STD-414 (tablas A-2 y B-1)

Especificación `docs/specs/017-variables-mil-std-414`. Las tablas A-2 y B-1 se transcribieron de capturas de MIL-STD-414 (11 de junio de 1957) que aportó la persona responsable, no del texto de la norma; **no es ANSI/ASQ Z1.9** (sus tablas siguen sin estar disponibles) y no se midió si Minitab devuelve los mismos planes.

### Cambios que alteran resultados
- **Todos los planes de `acceptance_sampling_variables` que salen de la tabla** (no los dados con `n=` y `k=`): antes, una tabla «Z1.9» aproximada que no reproducía la norma; ahora, MIL-STD-414. Ejemplo, `N=1000`, `aql=1.0`: antes `n=20`, `k=0.851`, α=0, LTPD 30,3 %; ahora `n=35`, `k=1.89`, α=0,061, LTPD 6,32 %. El nivel por defecto pasa de 2 a **4** (niveles 1 a 5 = I a V de la tabla A-2, sin el desplazamiento de ±2 sobre la letra de Z1.4) y el método del resultado pasa de `"z1.9"` a `"mil-std-414"`.
- **AQL fuera de la tabla:** `ValueError` (antes se tomaba el más cercano de 0,10 a 4,0 %). Los AQL son 0,04; 0,065; 0,10; 0,15; 0,25; 0,40; 0,65; 1,00; 1,50; 2,50; 4,00; 6,50; 10,00 y 15,00 %. `aql` se valida en (0, 100] (antes (0, 10]).
- **`spec_type="two"` sin `n=` y `k=`** lanza `ValueError` (la Forma 1 no cubre la doble especificación y no hay tablas de la Forma 2). Con `n=` y `k=` funciona como antes. Pasar `n=` sin `k=` (o al revés) lanza `ValueError` (antes se ignoraba).
- **Un plan con muestra igual o mayor que el lote** pasa a inspección al 100 % (`n = N`, con el `k` de la tabla) y avisa con un `UserWarning`, como Z1.4.
- Desaparece el aviso de «aproximación» y la tabla `_Z19_TABLE`.

### Añadido
- **`inspection="tightened"`** (inspección rigurosa: la columna del AQL inmediatamente inferior de la tabla B-1; sin plan con AQL 0,04 %) y **`standard="mil-std-414"`** (`"z1.9"` lanza `ValueError` que propone MIL-STD-414 o `n=` y `k=`).
- Una comprobación más en la validación (68 en total): letras de A-2, celdas de B-1 (con flecha), rigurosa y guarda del 100 %.
- Ficha BUG-26 en `docs/retrospectiva/BUG_CATALOG.md`.

### No incluido
- ANSI/ASQ Z1.9 (sin sus tablas), Forma 2, inspección reducida, método del rango, variabilidad conocida y curva OC exacta (t no central; se mantiene la aproximación normal).

## [0.15.9] - 2026-10-20 - Z1.4: niveles especiales S-1 a S-4, muestreo doble e inspección al 100 %

Especificación `docs/specs/016-z14-niveles-especiales-y-muestreo-doble`. Se publica como parche aunque corrige un resultado existente (el del 100 % de inspección), por decisión de la persona responsable, como la 0.15.8. Además, tests de regresión y guardas del flujo de publicación (al final). Las tablas I, II-A y III-A se transcribieron de capturas de la norma que aportó la persona responsable (no del texto de la norma); no se midió si Minitab devuelve los mismos planes.

### Cambios que alteran resultados
- **Un plan de Z1.4 con muestra mayor o igual que el lote** pasa a inspección al 100 % (`n = N`, con el `Ac` de la tabla) y avisa con un `UserWarning`. Antes devolvía la muestra de la tabla aunque no cupiera en el lote (por ejemplo `n = 1250` con `N = 10`, y AOQL `-0.0`): era un error. Con planes que caben en el lote no cambia nada.

### Añadido
- **`inspection_level="S-1"` a `"S-4"`** (niveles especiales de la tabla I) en `acceptance_sampling_attributes`, además de 1, 2 y 3. Cualquier otro valor lanza `ValueError`.
- **`sampling="double"`** en `acceptance_sampling_attributes`: muestreo doble normal de la tabla III-A, que devuelve el nuevo `DoublePlanAttributes` (`n1`, `n2`, `ac1`, `re1`, `ac2`, `re2`) con la probabilidad de aceptación exacta (convolución binomial), el tamaño medio de muestra (`asn`), el AOQL exacto, `oc_curve`, `aoq_curve`, `asn_curve`, `to_frame(stable=True)`, `summary`, `plot` (`plot_sampling_double`) y `to_excel`. No hay plan doble para AQL 0,010 y 0,015 % (`ValueError`) y la letra A usa el plan de la letra B (con aviso).
- Una comprobación más en la validación (67 en total): letra de código S-1 a S-4 contra la tabla I transcrita aparte, Pa, ASN y AOQ del plan doble por convolución binomial, y la guarda del 100 %.
- Ficha BUG-25 en `docs/retrospectiva/BUG_CATALOG.md`.

### No incluido
- Inspección rigurosa y reducida y sus reglas de cambio, y muestreo múltiple (faltan sus tablas), y la tabla Z1.9 (sigue sin reproducir la norma).

### Tests de regresión del catálogo y guardas del flujo de publicación

No cambia código de la biblioteca ni resultados: solo tests y el flujo de publicación.

- **Tests de regresión de BUG-01 (zonas en los paneles R, S y MR), BUG-07 (`openpyxl` ausente) y BUG-12 (`rcParams` intacto tras `.plot()`)** en `tests/test_regresiones_catalogo.py`; cada uno se probó por mutación (reintroducir el bug los hace fallar). Las fichas del catálogo pasan a «SÍ».
- **`publish.yml` verifica antes de publicar** que el tag del release coincide con la versión del wheel (el fallo de BUG-13: PyPI `400 File already exists`) y corre `twine check` sobre los artefactos. Los pasos se probaron en local, pero no se han ejecutado en Actions: se verán con el próximo release.

## [0.15.8] - 2026-10-19 - correcciones de la auditoría estadística 0.15

Una auditoría estadística de la 0.15.7 (cuatro revisiones independientes, con referencias escritas aparte, `scipy`/`statsmodels` y simulaciones con ≥ 20 semillas) encontró errores que daban resultados incorrectos sin aviso. Esta versión los corrige y **cambia resultados existentes**; se publica como 0.15.8 (parche) por decisión de la persona responsable, como la 0.15.5. Especificación `docs/specs/015-correcciones-auditoria-0-15`. Nada se pudo contrastar con Minitab real: ver «Notas sobre diferencias posibles con Minitab» en el README.

### Cambios que alteran resultados
- **EWMA-P y EWMA-U con `n` variable:** la varianza del estadístico sigue la recursión `Vᵢ = (1−λ)²Vᵢ₋₁ + λ²σ²(nᵢ)`. Antes los límites eran demasiado estrechos (falsas alarmas 0,152 por punto frente a 0,0027 con `n` alternando 30 y 600). Con `n` constante no cambia nada.
- **Dodge-Romig y AOQL de Z1.4:** el ATI es `n + (1−Pa)(N−n)` (antes `Pa`) y el AOQL de un plan es el máximo exacto de la curva AOQ. Los planes por `ltpd` y por `aoql` cambian (p. ej. `dodge_romig(1000, ltpd=0.05, process_avg=0.01)`: n=132, c=3, antes n=45, c=0); el plan por `aoql` cumple el objetivo sin la holgura del 5 %; el AOQL de `acceptance_sampling_attributes(50000, 0.01)` pasa de 0,000255 a 0,000287; el LTPD de un plan a medida con `Pa(AQL) < 0,10` ya no sale `nan`.
- **Carta de corridas con empates:** la prueba de tendencias usa `n = m + 1` (los puntos que quedan al quitar las diferencias nulas); con datos redondeados la tasa de señal bajo H₀ pasa de 0,38 a ≈ 0,05. Sin empates no cambia.
- **Tendencia de `diagnose()` y `wizard()`:** prueba de Mann-Kendall (α = 0,05, al menos 8 observaciones) en lugar de «más del 80 % o menos del 20 % de incrementos». Con n < 8 no se declara tendencia; `has_trend`, las recomendaciones (`run_chart`) y las alertas cambian.
- **Kappa de Cohen:** el p-valor usa el error estándar bajo H₀ de Fleiss, Cohen y Everitt (1969); el kappa no cambia. La repetibilidad del acuerdo por atributos ya no promedia p-valores de pares (queda en `nan` con más de un par de réplicas).
- **Capacidad con huecos:** `capability_boxcox` conserva los NaN como huecos al agrupar con `subgroup_size=` (sigma dentro 0,1897 en vez de 0,3012 en el caso auditado) y la capacidad con individuales ya no cruza los huecos con el rango móvil (0,6077 en vez de 0,9527), como `imr_chart`.
- **Último subgrupo incompleto en EWMA, CUSUM y MA:** su punto usa el `nᵢ` real (`σ/√nᵢ`; en la EWMA, la recursión de la varianza) en lugar del tamaño de subgrupo completo.
- **`sigma_method="mssd"`:** se divide por la constante de insesgamiento `c_mssd(n)` (E[σ̂]/σ pasa de 0,962 a 1,000 con n = 10).
- **%Linealidad y %Sesgo:** `%Linealidad = 100·|pendiente|` y `%Sesgo = 100·|sesgo medio| / variación del proceso` (AIAG, MSA 3.ª ed.; antes se dividía por `6·s_residual`, que mide el instrumento). `%Sesgo` queda en `nan` sin `process_variation=` ni `tolerance=`.
- **Carta de varianza generalizada:** límites por percentiles de la distribución de `|S|` (0,00135 por cola con `k = 3`); antes la aproximación normal `b1 ± k√b2` daba ≈ 0,0197 por encima y un límite inferior en 0.
- **Curva OC de planes de variables bilaterales:** integral exacta con el proceso centrado (Pa = 0,495 en el caso auditado; antes el producto de dos unilaterales daba 0,451).
- **`diagnose()`:** el aviso de la regla del IQR dice «posible(s) valor(es) atípico(s)» (con muestras grandes la regla marca algunos aun en datos normales), sin afirmar «investiga su origen».

### Añadido
- **`gage_rr(tolerance=)` produce `%Tolerancia`** (`100·K·σ/T`): `pct_tolerance_gage`, `pct_tolerance_repeatability` y `pct_tolerance_reproducibility`, también en `to_frame()` y `summary()`. Hasta ahora el parámetro no tenía efecto.
- **`gage_linearity(process_variation=)`** y la constante `c_mssd(n)` (`pccpy._constants`).
- Una comprobación más en la validación (66 en total) con las referencias de las correcciones (recursión de la varianza, búsqueda exhaustiva de Dodge-Romig, rachas con `n = m + 1`, `scipy.stats.kendalltau`, error estándar de FCE, producto de χ² por integración y √(2/π)).
- Fichas BUG-15 a BUG-24 en `docs/retrospectiva/BUG_CATALOG.md` y la clase C-10 («fórmula estadística fuera de su supuesto»).
- Sección «Notas sobre diferencias posibles con Minitab» en `README.md` y `README_en.md`.

### Corregido
- La prueba 1 marca un punto fuera de límites degenerados (`sigma = 0`, antes se descartaba `z = ±inf`); `p_chart` y las demás cartas de atributos validan `p`/`c`/`u` de referencia.
- `phase_one(..., center="median")`: `phase2()` ya no lanza `ValueError` (no vuelve a pasar `center` con `mu` congelado; también con archivos de Fase I guardados antes).
- `precontrol` pasa los datos por `as_1d` (un NaN no es «verde»: se excluye con aviso); `gage_rr` lanza `ValueError` con NaN/inf o con un solo operador; `wizard()` no llama a `normaltest` con n < 8 (sin avisos de scipy).
- Comentario de `diagnose()` que citaba Anderson-Darling (el código usa D'Agostino K²).

## [0.15.7] - metadatos de PyPI, erratas del README y nota «Otras librerías»

No cambia código ni resultados: solo metadatos del paquete, texto del README y documentación.

### Añadido
- **Metadatos del paquete** (`pyproject.toml`): `keywords` con «gráficas de control», «capacidad de proceso», `cpk`, `ewma`, `cusum`, `python` y «statistical process control»; clasificadores `Natural Language :: Spanish` y `English`; `Repository` en `[project.urls]`. La primera frase del README nombra «gráficas (cartas) de control», Cp/Cpk/Pp/Ppk y las cartas principales.
- **Sección «Otras librerías»** en `README.md`, `README_en.md` y en la guía de selección: `pccpy` no incluye diseño de experimentos (DOE) y apunta a `pyDOE` (con sus bifurcaciones `pyDOE2` y `pyDOE3`). No se comprobó qué parte del análisis de los resultados cubre `pyDOE` ni si coincide con Minitab.

### Corregido
- README: la cabecera «Nú» de la tabla de pruebas pasa a «Nº» y «descompone es dos fuentes» a «descompone en dos fuentes». La frase del ARL «detectan mucho mejor que los eventos se espacien que que se acorten» (correcta pero torpe) pasa a «detectan mucho mejor un aumento del espaciado entre eventos que su acortamiento», también en el título de `docs/source/arl.md`.

## [0.15.6] - ancho de los límites de control (`k` y `alpha`), mediana en las cartas, `trend_direction` en inglés y más figuras

Cambio **incompatible** solo en `DiagnoseResult.trend_direction` (sin alias; se publica en 0.15.6 por decisión de la persona responsable). El ancho de los límites es opcional y con `k=3` nada cambia. Especificación `docs/specs/014-diagnose-ingles-y-limites-k`.

Además, opciones y funciones nuevas que no cambian ningún resultado existente (con `k=3` y `center="mean"`, que son los valores por defecto, todo sale igual). Especificaciones `docs/specs/013-mediana-en-cartas` y `docs/specs/014-diagnose-ingles-y-limites-k`.

### Cambios que alteran resultados
- **`DiagnoseResult.trend_direction`** devuelve `'increasing'`/`'decreasing'` (o `''`) en lugar de `'creciente'`/`'decreciente'`, igual que `non_normal_reason` (`'outliers'`, `'skewed'`, `'shape'`): un dato del código está en inglés en cualquier idioma y solo cambia lo que se muestra. `summary()` y el texto «Se detectó tendencia creciente» no cambian; `to_frame()` muestra ahora el valor canónico. Si comparabas con el literal español, cámbialo: `d.trend_direction == "creciente"` → `d.trend_direction == "increasing"` (y `"decreciente"` → `"decreasing"`).

### Añadido
- **`k`, `alpha` y `rescale_zones`** en `imr_chart`, `xbar_r_chart`, `xbar_s_chart`, `p_chart`, `np_chart`, `c_chart`, `u_chart`, `laney_p_chart`, `laney_u_chart`, `zmr_chart` e `imr_rs_chart` (`rescale_zones` solo donde hay zonas). `k` fija el ancho de los límites en sigmas (por defecto 3): un número da límites simétricos y una pareja `(superior, inferior)` límites distintos arriba y abajo. `alpha` lo da como probabilidad de falsa alarma: un número es bilateral (`k = Φ⁻¹(1 − α/2)`) y una pareja es unilateral por lado (`k = Φ⁻¹(1 − α)`); son excluyentes. Es exacto en los paneles normales (I y Xbar) y aproximado en R, S, MR y atributos (`carta.probability()` da la probabilidad real). El LCL de los paneles de dispersión y de atributos se recorta en 0 y el UCL de las proporciones en 1. La prueba 1 marca lo que sale de los límites dibujados; con `test_params={1: …}` gana ese valor y se avisa. Las zonas de las pruebas 2 a 8 siguen en 1σ y 2σ salvo con `rescale_zones=True` (tercios de `k` de cada lado). `params` guarda `k_upper` y `k_lower`; `summary()` los muestra solo si no son los dos 3.
- **`pp.k_from_confidence(confianza)`**: el `k` de unos límites bilaterales (`0.99` → 2,576).
- **`center="median"`** en `imr_chart`, `xbar_r_chart` y `xbar_s_chart` (por defecto `"mean"`, que da lo de siempre): la línea central pasa a la mediana de las observaciones de la etapa (en Xbar, la mediana de las medias de subgrupo de los subgrupos completos); sigma y los límites se calculan igual. No se combina con `mu`. `params` guarda `center` (`summary()` lo muestra solo si no es `"mean"`). Con límites simétricos la mediana **no** elimina las falsas alarmas de la prueba 1 con datos asimétricos (para eso, `transform=`); sí hace que la prueba 2 no dependa de la distribución.
- **`median_r_chart`**: carta de medianas de subgrupo (X̃-R) con límites `centro ± 3·cmed(n)·σ`, `σ = R̄/d2(n)`; el panel R es el de Xbar-R. Subgrupos del mismo tamaño `n ≥ 2`; acepta `stages`, `mu`, `sigma` y `k`/`alpha`/`rescale_zones`. `cmed(n)` (desviación estándar de la mediana de `n` normales) se calcula por integración numérica para cualquier `n`; con `n` = 3, 5, 7, 9 da `Ã2 = 3·cmed/d2` = 1,187 / 0,691 / 0,509 / 0,412, los valores de Montgomery (recordados de memoria, no verificados contra el libro). Con datos normales la mediana varía de 1,3 a 1,5 veces más que la media: es menos sensible que Xbar-R. `carta.probability()` usa la distribución exacta de la mediana (beta con `n` impar; integración con `n` par).
- Dos comprobaciones más en la validación (65 en total): una con las constantes de Montgomery, fórmulas binomial y de Poisson a mano y la tabla normal (ancho de los límites), y otra con la integración del estadístico de orden, la tabla de Ã2 y la beta de la mediana (mediana). No se pudo comprobar si Minitab permite un ancho distinto de 3σ en cada carta, ni si ofrece la mediana o la carta X̃-R, ni qué dice la literatura sobre el centro de una Xbar con mediana (Rocke, 1989, recomienda estadísticos resistentes como la media recortada).
- **12 figuras más en `README.md` y `README_en.md`** (25 por idioma), en las secciones de referencia que no tenían: Xbar-S, C, Laney P', EWMA, CUSUM, media móvil, T, capacidad normal, no normal (Weibull), Box-Cox y binomial, más la carta de medianas. Las genera el nuevo `examples/gallery_example.py` (semilla `default_rng(2026)`) mediante `python scripts/generar_figuras_readme.py`.

### Corregido
- Con `test_params={1: 2}` la prueba 1 marcaba los puntos a más de 2σ pero los límites dibujados seguían en 3σ; ahora `k` resuelve esa incoherencia (el valor de `test_params[1]` sigue ganando si se da).

## [0.15.5] - claves en inglés, probabilidad de un valor en las cartas y figuras en el README

Esta versión tiene un **cambio incompatible** (publicado como 0.15.5 por decisión de la persona responsable): los datos con clave de los
resultados de las cartas (`chart.params`, `chart.kind` y los nombres de panel de las cartas de zona y de varianza generalizada) pasan al inglés, **sin alias**; ver
«Cambios que alteran resultados». No cambia ningún valor numérico, y con el idioma español `summary()` es idéntico al de 0.15.4.
Especificaciones `docs/specs/011-probabilidad-cartas` y `docs/specs/012-claves-en-ingles`.

### Cambios que alteran resultados
- **Claves de `chart.params`** (una por etapa): leer `carta.params[0]["media"]` ahora lanza `KeyError`; usa `carta.params[0]["mean"]`.
  Equivalencias: `media` → `mean`, `centro` → `center`, `objetivo` → `target`, `distribución` → `distribution`, `forma` → `shape`,
  `escala` → `scale`, `longitud` → `length`, `peso` → `weight`, `pesos` → `weights`, `reinicio` → `reset`, `subgrupos` → `subgroups`,
  `tamaño` → `size`, `n_subgrupo` → `subgroup_size`, `MR_prom` → `mr_mean`, `alfa` → `alpha`, `corridas` → `runs`, `fase` → `phase`,
  `método` → `method`, `n_puntos` → `n_points`, `puntos` → `points`, `partes` → `parts`, `sigma_conocida` → `sigma_known`,
  `sigma_dentro` → `sigma_within`, `sigma_entre` → `sigma_between`, `sigma_entre_dentro` → `sigma_between_within`,
  `sigma_mín` → `sigma_min`, `sigma_máx` → `sigma_max` y `LCS` (MEWMA y MCUSUM, el límite superior de control) → `ucl`. Las claves que ya
  eran inglesas (`stage`, `sigma`, `n`, `p`, `k`, `h`, `headstart`, `ARL`, `variables`, `lambda_boxcox`, `sigma_z`, `benneyan_c`, `|S|`) no cambian.
- **Valores de parámetros en texto:** `"histórica"` (Z-MR) es `"historical"` y `"parámetros conocidos"` (fase de la T²) es `"known"`.
- **Nombres de carta y de panel:** la carta de zona es `chart.kind == "Zone"` con los paneles `"Zone"` y `"Score"` (antes `"Zona"` y
  `"Puntaje"`: `chart["Zona"]` lanza `KeyError`) y la de varianza generalizada es `"Generalized variance"` (antes `"Varianza generalizada"`).
  Lo mismo se ve en la columna `panel` de `violations()` y, en `to_frame(stable=True)`, en las columnas `Zone_*` y `Score_*`.
- **Sin cambios:** los valores numéricos, el formato de los archivos de Fase I (`phase_one(...).to_dict()` y `to_json()`; los guardados con
  0.15.x se siguen leyendo, hay un test con dos archivos de 0.15.4) y lo que muestra `summary()` en español.

### Añadido
- **`ControlChart.probability(panel=…, below=…, above=…, between=…, point=…)`**: la probabilidad de un valor del estadístico que grafica una
  carta, con el proceso en control y los parámetros de la carta tratados como conocidos. Cada panel guarda ahora la distribución de su
  estadístico por punto (`Panel.dist`): normal en I, Xbar y EWMA; rango de normales en MR y R (`scipy.stats.studentized_range`);
  σ·√(χ²ₙ₋₁/(n−1)) en S; binomial en P y NP; Poisson en C y U; geométrica en G y Weibull en T. En las cartas de atributos la desigualdad es
  estricta sobre el conteo (en P y U el valor es la proporción o los defectos por unidad). Sin argumentos da la probabilidad de que un punto
  salga de los límites (la falsa alarma de la prueba 1): su inversa coincide con el ARL en control de `arl_shewhart`, `arl_range`, `arl_sd`,
  `arl_binomial`, `arl_poisson`, `arl_g` y `arl_t`. Cuando la distribución cambia de un punto a otro (tamaño de muestra variable, etapas, EWMA)
  hay que indicar `point=` (base 1; un entero o un arreglo) o lanza `ValueError`. Con `transform=` los valores de los paneles I y Xbar van en
  unidades originales. No lo admiten la CUSUM, la media móvil, la carta de zona, las de Laney ni las multivariadas (`ValueError`).
- **`ProbabilityResult` de las cartas:** es el mismo de la capacidad (010) con dos campos opcionales nuevos, `panel` y `point`; en una carta
  `dpmo`, `dpu` y `sigma` valen `None` y `to_frame()` muestra las columnas `panel` y `point`. En capacidad nada cambia.
- Una comprobación más en la validación (63 en total) con fórmulas escritas aparte (integral del rango, gamma incompleta, sumas de la
  binomial y de la Poisson, geométrica y Weibull cerradas), sección en la guía del ARL y en el README (es/en). Que Minitab ofrezca un cálculo
  equivalente no está verificado.
- **Sección «Ejemplos con resultados» en `README.md` y `README_en.md`**: las 13 figuras de `examples/basic_example.py` y `examples/advanced_example.py` (I-MR, Xbar-R, P, Sixpack, Pareto, Z-MR, I-MR-R, G, Zona, T², MEWMA, MCUSUM y varianza generalizada) con el código y la salida real de cada ejemplo, en español y en inglés (semilla `default_rng(2026)`). La página de PyPI no mostraba ninguna figura porque el README no tenía imágenes y PyPI no resuelve rutas relativas: las figuras (`docs/imagenes/<idioma>/*.png`, paleta de 256 colores, unos 340 KB por idioma) se enlazan con URL absolutas a `raw.githubusercontent.com` (se ven en PyPI desde la siguiente versión publicada). Se regeneran con `python scripts/generar_figuras_readme.py`; `tests/test_readme_imagenes.py` comprueba que existen, que son absolutas y que están todas en los dos README. Las salidas del README son extractos de esos archivos.
- **Los ejemplos pasan a inglés** (`examples/ejemplo_basico.py` → `basic_example.py`, `ejemplo_avanzado.py` → `advanced_example.py`; carpeta de salida `output/`): identificadores, comentarios y datos en inglés y sin mensajes propios en español, de modo que el código es el mismo en cualquier idioma y lo que cambia con el idioma de pccpy son las salidas, las etiquetas y los gráficos. En `README.md` los nombres de las variables de los fragmentos van en español y en `README_en.md` en inglés (el resto es igual); un test ejecuta los fragmentos en orden y comprueba que imprimen cada línea de salida que muestra el README, en los dos idiomas. Si enlazabas esos dos archivos, cambia la ruta.

### Corregido
- `summary()`, `to_frame()` y el título del gráfico traducen ahora el nombre de la carta («Zone», «Generalized variance») y de sus paneles:
  antes el título de la carta de varianza generalizada quedaba en español con el idioma inglés.
- Identificadores internos en español que pasan a inglés (no son API): los tipos de entrada de la Fase I y un nodo del asistente.
- **Textos que seguían en español con el idioma inglés** en `summary()` de las cartas: en la Z-MR, `método=histórica`, `sigma_mín` y `sigma_máx` (ahora `method=historical`, `sigma_min`, `sigma_max`); en la carta de zona, el nombre «Zona» del título, del resumen y de las líneas de violaciones (ahora «Zone»); y la etiqueta de `T2.contributions()` («contribución (punto N)» → «contribution (point N)»). Las claves de `params` y los nombres de panel (`chart["Zona"]`, `params["sigma_mín"]`) **no cambian**: son código y solo se traduce lo que se muestra. Con el idioma español todo queda igual. Quedan claves de `params` en español (`media`, `sigma_dentro`, `tamaño`…): llevarlas al inglés cambiaría la API y necesita su propia especificación.

## [0.15.4] - ARL, probabilidad de un valor en la capacidad y leyenda de la CUSUM

No cambia ningún resultado numérico existente: son funciones y un método nuevos, y una leyenda en el gráfico de la CUSUM.

### Añadido
- **Leyenda en el gráfico de la CUSUM** (`cusum_chart` y la CUSUM de atributos): las dos series del panel se nombran «C+ (suma superior)» (azul) y «C- (suma inferior)» (naranja); hasta ahora no se podía saber cuál era cuál sin leer el código. Es la única carta con segunda serie; el resto de cartas no cambia. Se muestra por defecto y se quita con `plot(legend=False)` (parámetro nuevo de `plot_control_chart`, que `ControlChart.plot()` y `save_plot()` reenvían). Traducida al inglés («C+ (upper sum)», «C- (lower sum)», pendiente de revisión experta en SPC). Cambio visual deliberado: el golden `tests/golden/i18n_plots_es.json` incorpora esas dos entradas en `plot_cusum`. Que Minitab dibuje una leyenda así no está verificado. Especificación `docs/specs/008-leyenda-en-cusum`.
- **ARL (longitud media de racha) de las cartas de control** (`pccpy.arl_*`, especificación `docs/specs/009-arl-general`): `arl_shewhart`, `arl_cusum` y `arl_ewma` (núcleo), `arl_sd` y `arl_range` (cartas S y R), `arl_binomial` y `arl_poisson` (cartas NP/P y C/U con tamaño constante) y `arl_g` y `arl_t` (eventos raros). Dan el ARL en control (`shift = 0`) o con la media desplazada (`shift`, en σ del estadístico graficado) o la dispersión, la proporción, etc. cambiada, con `method="numeric"` (por defecto: fórmula cerrada o ecuación integral con cuadratura de Gauss-Legendre), `"markov"` (cadena de Markov con celdas; CUSUM y EWMA) o `"simulation"` (Monte Carlo con `n_runs` y `seed`). Aceptan arreglos. Se suponen parámetros conocidos, observaciones independientes y solo la regla «un punto fuera de los límites» (sin las pruebas 2 a 8). Guía nueva `docs/source/arl.md`. Tres hallazgos de la implementación: (1) la CUSUM bilateral con `headstart = 0` combina los dos lados con `1/ARL = 1/ARL⁺ + 1/ARL⁻` (difiere menos de 0,3 % de la simulación con h = 4 y k = 0,5), pero con `headstart > 0` esa combinación falla (≈ 6 % con `headstart = h/2`) y se resuelve la cadena de Markov bidimensional; (2) la carta G solo detecta una disminución de los eventos y la T detecta mucho mejor tiempos más largos que más cortos, porque su límite inferior está muy cerca de 0; (3) el ARL en control de las cartas de atributos no es 370,4 (distribución discreta). Nueve comprobaciones más en la validación (61 en total). Qué ARL da Minitab no está verificado; las cifras de la literatura (168, 8,38, 500, 370,4) se citan de memoria y solo se usan como contraste de las simulaciones propias.
- **`probability()` en los resultados de capacidad** (`CapabilityResult` y `NonNormalCapabilityResult`, especificación `docs/specs/010-probabilidad-capacidad`): `res.probability(below=a)`, `above=b`, `between=(a, b)` o los dos primeros juntos (fuera de un intervalo) dan la probabilidad de un valor que elija el usuario, con la distribución ya ajustada (normal, normal tras Box-Cox, Yeo-Johnson o Johnson, o la no normal ajustada). Devuelve un `ProbabilityResult` con todas las medidas a la vez: `probability`, `ppm`, `dpmo` y `dpu` (`opportunities · p`); con `between` (la zona buena) `dpmo` y `dpu` valen `None`. Los valores van en unidades originales y pueden ser números o arreglos de una dimensión (elemento a elemento, con difusión); sin argumentos usa `lsl` y `usl` del resultado y reproduce `ppm_overall`, `ppm_within` o `ppm_expected`. `sigma="overall"` (por defecto) o `"within"` (no existe en la no normal). Una comprobación más en la validación (62 en total), sección nueva en la guía de capacidad y en el README. Supone la media y la sigma estimadas como conocidas; que Minitab ofrezca un cálculo equivalente no está verificado. Un valor ≤ 0 con Box-Cox da probabilidad 0 por debajo (no un error): decisión de la implementación.

### Corregido
- **README: cifras del ARL de la EWMA.** Decía «ARL en control con límites exactos: ≈ 570 con λ = 0,2 y L = 3 (Lucas y Saccucci dan ≈ 550 con límites asintóticos)». Una simulación de 200 000 corridas da ≈ 561 con límites asintóticos y ≈ 552 con exactos, y `arl_ewma` da 559,9 y 554,5: las cifras no se sostenían (y parecían tener los dos tipos de límite invertidos). Solo cambia la documentación.

## [0.15.3] - Python 3.14

No cambia código ni resultados.

### Añadido
- **Python 3.14 en la matriz de pruebas del CI y en los clasificadores del paquete.** La suite completa pasa en Python 3.14 (2 628 pruebas pasadas y 15 omitidas en la corrida local sin los extras `docs` y `excel`, y el trabajo `test (3.14)` del CI en verde). `requires-python` no cambia (`>=3.9`). Con Python 3.14 se probaron numpy 2.5, scipy 1.18, pandas 3.0 y matplotlib 3.11; `ruff`, `mypy`, `sphinx` y los ejemplos no se ejecutan en 3.14.

## [0.15.2] - prueba de Benneyan en la carta G

No cambia resultados numéricos: la prueba es opcional y está desactivada por defecto.

### Añadido
- **Prueba de Benneyan en la carta G** (`g_chart(..., benneyan=True, benneyan_marks="from_c"|"run")`): como el límite inferior de la carta G es 0, la prueba 1 no detecta que los eventos se vuelvan más frecuentes; esta prueba señala `c` o más conteos consecutivos iguales a 0, con `c` el menor entero tal que `p^c ≤ 1 − Φ(k)` (el `p` de cada etapa; `c = 3` con `p = 0,05` y `k = 3`). Los puntos marcados llevan la clave `"B"` en `violations()`, en el gráfico y en `summary()`, y `params` guarda `benneyan_c`. Por defecto se marcan el `c`-ésimo cero de la racha y los siguientes (`"from_c"`); con `benneyan_marks="run"`, todos los ceros de la racha. Las rachas no cruzan etapas. **Diferencia con Minitab:** Minitab activa su prueba de Benneyan por defecto; pccpy no, para no cambiar resultados existentes. La fórmula de `c` es una definición propia de pccpy: la documentación pública de Minitab dice que el número de puntos depende de la tasa de falsas alarmas y de la probabilidad del evento, pero no se pudo consultar su fórmula ni el artículo de Benneyan (2001), así que la equivalencia con Minitab no está verificada. Especificación `docs/specs/007-prueba-benneyan-carta-g`. Dos comprobaciones más en la validación (52 en total).

## [0.15.1] - carta T con duraciones iguales a 0

No cambia resultados numéricos: con datos positivos todo sale igual que en 0.15.0.

### Añadido
- **Carta T con duraciones iguales a 0** (`t_chart(..., zeros="error"|"drop")`): dos eventos en la misma unidad de tiempo dan una duración 0, que la Weibull y la exponencial no admiten. Por defecto (`zeros="error"`) se sigue rechazando, ahora con un mensaje que cita las posiciones y sugiere `zeros="drop"`; con `zeros="drop"` se excluyen con un aviso que dice cuántas (no se sustituyen por valores inventados). Las duraciones negativas siempre se rechazan, con su propio mensaje (antes decía «iguales a 0» también para ellas). Con datos positivos el resultado no cambia. Qué hace Minitab con los ceros no está verificado. Especificación `docs/specs/002-carta-t-duraciones-cero`. Una comprobación más en la validación (50 en total).

## [0.15.0] - tolerancia unilateral no paramétrica y desarrollo guiado por especificaciones

Esta versión **cambia resultados numéricos** (sube la versión menor): la cota unilateral de la tolerancia no paramétrica.

### Cambios que alteran resultados
- **Tolerancia no paramétrica unilateral** (`tolerance_interval(method="nonparametric", sides="lower"|"upper")`): la cota ya no es siempre el extremo de la muestra (`r = 1`), sino `X_(r)` / `X_(n+1−r)` con el **mayor `r`** cuya confianza `P(Bin(n, 1 − p) ≥ r)` alcanza la pedida, igual que el bilateral desde 0.14.0. La cota anterior era válida pero la más conservadora (con n = 300, cobertura 0,95 y confianza 0,95: confianza 0,9999998 con `r = 1` frente a 0,966 con `r = 9`). El tamaño mínimo no cambia (59 para 0,95 / 0,95). No hay parámetro para recuperar el comportamiento anterior (especificación `docs/specs/001-tolerancia-unilateral-no-parametrica`, aprobada y cerrada). Una comprobación más en la validación (49 en total).

### Añadido
- **Desarrollo guiado por especificaciones:** `docs/specs/` con el flujo (especificar → aclarar → planificar → tareas → implementar → verificar → cerrar), `CONSTITUCION.md` (los principios que no se negocian, con la regla y la comprobación de cada uno), plantillas de `spec.md`, `plan.md` y `tasks.md`, y una primera especificación real (`001-tolerancia-unilateral-no-parametrica`, ya aprobada e implementada). `scripts/specs_check.py` (`make specs-check`, también en `make check-fast` y en el CI) comprueba la estructura, los estados, que no queden dudas abiertas en una especificación aprobada y que una implementada tenga todas las tareas marcadas y cada requisito citado por un test. `CLAUDE.md`, `AGENTS.md` y la plantilla de PR recogen el flujo; `CLAUDE.md` actualiza además el estado (2 622 pruebas, 97 %) y los pendientes, que seguían diciendo que `stages` en EWMA/CUSUM y Johnson no existían.

## [0.14.0] - correcciones de la auditoría estadística, ajuste robusto y prueba de Dixon

Esta versión **cambia resultados numéricos** (sube la versión menor). Las correcciones salen de una auditoría de 0.13.1; cada hallazgo está fijado con un test que antes fallaba (`tests/test_auditoria_regresion.py`) y cinco de ellos (tolerancia no paramétrica, Cpm, sigma con subgrupos desiguales, Gage R&R reducido y constantes K de AIAG) tienen además una comprobación nueva en `run_validation()` (48 en total).

### Cambios que alteran resultados
- **Tolerancia no paramétrica bilateral** (`tolerance_interval(method="nonparametric", sides="two")`): la confianza usaba una Beta(n−2r+1, 2r−1) en lugar de Beta(n−2r+1, 2r). Con n = 80 declaraba 98,3 % cuando la real es ≈ 91 % y aceptaba 95 % / 95 % desde n = 60 cuando el mínimo es **n = 93**. Además devolvía siempre el intervalo más ancho (r = 1); ahora devuelve el más estrecho que cumple la confianza (con n = 300, r = 4 y confianza 98,4 %). Los intervalos unilaterales no cambian.
- **Cpm** (`capability_analysis` y `capability_analysis_summary`): ahora es `min(T − LEI, LES − T) / (3·s_T)` con `s_T² = Σ(xᵢ − T)²/(n − 1)` (con el objetivo en el punto medio, `(LES − LEI) / (6·s_T)`). Con un objetivo descentrado el valor anterior era hasta un 25 % mayor (LEI = 8, LES = 13, T = 10: 1,688 frente a 1,349), y con el objetivo centrado faltaba el factor `n/(n − 1)`.
- **Gage R&R cruzado (ANOVA):** si la interacción partes×operadores no es significativa (`p > alpha_interaction`, nuevo parámetro, 0,25 por defecto) se quita del modelo y los componentes de varianza, las F y los p-valores de partes y operadores se calculan con el error agrupado `MS_err' = (SS_int + SS_err)/(gl_int + gl_err)`; antes se seguía restando `MS_int`. La tabla del modelo reducido está en `GageRRResult.anova_reduced`. Con `replicates < 2` ahora lanza `ValueError` en lugar de devolver NaN sin avisar.
- **Gage R&R Xbar-R (AIAG):** usa `d2*` (nueva `pccpy._constants.d2_star`) para el rango de medias de operadores y de partes y para la repetibilidad, y no resta la repetibilidad en la variación de partes (AIAG no lo hace). Con 3 operadores la desviación de reproducibilidad salía ≈ 13 % mayor de lo debido.
- **Sigma con subgrupos de distinto tamaño** (`'rbar'` y `'sbar'`): promedio ponderado por varianza inversa (`d2²/d3²` y `c4²/(1 − c4²)`) en lugar del promedio simple; con tamaño constante no cambia. En un caso simulado el estimador anterior tenía 2,3 veces más varianza.
- **Panel MR:** solo aplica la prueba 1 (también en Z-MR y en I-MR-R/S). Los rangos móviles están autocorrelacionados y son asimétricos: con `tests="all"` y 100 puntos estables la prueba 2 saltaba en el 45 % de las series. R y S mantienen las pruebas 1–4 (aproximadas).
- **Huecos en I-MR:** un NaN o inf en `imr_chart` ya no compacta la serie: conserva su posición (en NaN), ningún rango móvil ni racha une observaciones que no eran consecutivas, y las etiquetas de fechas quedan alineadas. `phase_one` con `imr_chart` deja los puntos excluidos como huecos (la carta final conserva todas las posiciones) en lugar de borrarlos. Las pruebas de rachas (`rules.apply_tests`) se aplican por tramos separados por huecos.
- **`phase_one` con `transform=`** ajusta ahora la transformación con recorte robusto (ver «Añadido»).

### Añadido
- **EWMA y CUSUM:** `sigma_method` (`'rbar'`, `'sbar'`, `'pooled'` con subgrupos; `'mr'`, `'median_mr'`, `'mssd'` con individuales), `stages` (objetivo y sigma por etapa; el estadístico se reinicia al empezar cada etapa; antes daba `TypeError`) y, solo en CUSUM, `headstart` (arranque rápido, 0 por defecto). Pruebas de ARL₀ con sigma conocida: CUSUM bilateral h = 4, k = 0,5 ≈ 168; EWMA λ = 0,2, L = 3 ≈ 570 con límites exactos.
- `capability_boxcox` acepta matrices 2-D y DataFrames anchos (con un subgrupo por fila), como decía su docstring, y el docstring explica que lambda se estima por máxima verosimilitud con SciPy y puede diferir del de Minitab.
- Avisos y validaciones: `imr_chart` avisa cuando sigma = 0; `p_chart`, `np_chart` y `laney_p_chart` rechazan tamaños de muestra no enteros (usa `u_chart` con áreas de oportunidad); el IC de Ppk con Ppk infinito ya no emite `RuntimeWarning` (devuelve `(inf, inf)`).
- Documentación: la guía de tolerancia explica el intervalo no paramétrico bilateral (mayor `r`, n ≥ 93 para 95 % / 95 %) con la salida corregida del ejemplo, y el FAQ describe los huecos en `imr_chart`.
- Documentación: la aproximación de Howe del k bilateral normal (error < 0,7 % con n ≥ 10, hasta 3,8 % con n = 3) y la definición de NDC (`√2`, AIAG escribe 1,41) quedan documentadas; el README y la validación corrigen el ARL en control de la CUSUM con h = 4 y k = 0,5 (≈ 168, no ≈ 370) y el ARL fuera de control con un desplazamiento de 1σ (≈ 8).
- CI: un trabajo `versiones-minimas` ejecuta las pruebas con las versiones mínimas declaradas (Python 3.9, numpy 1.22, scipy 1.9, pandas 1.4, matplotlib 3.5). Los valores de referencia de los ajustes por máxima verosimilitud (p. ej. Weibull) se comparan con una tolerancia relativa de 1e-3 en la prueba de i18n porque varían en la quinta cifra entre versiones de SciPy.
- **Prueba de Dixon:** `outlier_test(datos, method="dixon", dixon_ratio="auto"|"r10"|"r11"|"r21"|"r22", alpha=0.05, sides="two"|"upper"|"lower")`. Contrasta un solo atípico con la razón de Dixon (`'auto'` elige `r10` con 3–7 datos, `r11` con 8–10, `r21` con 11–13 y `r22` con 14–30). Los valores críticos **se calculan** en lugar de tabularse: bajo normalidad `P(Q > c)` es una integral doble sobre el mínimo y el (n−m)-ésimo estadístico de orden con una cola binomial, resuelta por cuadratura de Gauss-Legendre e invertida con `brentq`; con `r10` reproduce la tabla publicada de Rorabacher (1991) para 90, 95 y 99 % a menos de 0,006 y las otras razones coinciden con una simulación de Monte Carlo. En la prueba bilateral cada cola usa `α/2` (conservador). Admite 3 ≤ n ≤ 100 y avisa con n > 30 (la prueba está pensada para muestras pequeñas). `OutlierTestResult.ratio` guarda la razón usada. Una comprobación más en la validación (43 en total).
- **Primer ajuste robusto de la transformación en la Fase I:** `fit_transformation(datos, método, robust=True)` ajusta Box-Cox, Yeo-Johnson o Johnson sin los puntos fuera del diagrama de cajas ajustado por asimetría (medcouple; Hubert y Vandervieren, 2008) y aplica después la transformación a todos los datos; si el recorte quitaría más del 25 % o dejaría menos de 8 puntos, se ajusta con todos. `phase_one(..., transform='boxcox'|'yeo-johnson'|'johnson')` lo usa en cada pasada con el parámetro nuevo `robust_fit=True` (por defecto), de modo que un atípico muy grande ya no deforma lambda y se disimula: en simulación (100 datos, dos puntos ×20, Yeo-Johnson) la Fase I los encuentra en el 74 % de los casos con datos lognormales (antes 18 %) y en el 80 % con Weibull (antes 67 %), con falsas alarmas de la Fase II del 0,39 % y 0,22 % (nominal 0,27 %). **Cambio de comportamiento:** `phase_one` con `transform=` por nombre (nuevo en 0.13.0) ajusta ahora con recorte; `robust_fit=False` devuelve el ajuste anterior. Una comprobación más en la validación (frente a un medcouple escrito con bucles).

## [0.13.1] - correcciones de la documentación

### Corregido
- Documentación: `capacidad_indices.md` usaba `res.ppm_total` y `res.z_bench`, que no existen (son `res.ppm_overall[2]`, el PPM total de la tupla (< LEI, > LES, total), y `res.z_bench_overall`), y `guia_seleccion.md` llamaba a `ewma_chart(x, lam=0.2, L=3.0)` (los parámetros son `weight=` y `k=`); ahora los ejemplos funcionan.
- Documentación: `wizard.md` y `diagnose.md` no recogían las recomendaciones con Yeo-Johnson (`capability_analysis(..., transform='yeo-johnson')` e `imr_chart(..., transform=…)`) ni el campo `yeo_johnson_normalizes`; el mapa del código de `CLAUDE.md` no listaba `bootstrap.py`, `transforms.py`, `outliers.py` ni los tests nuevos.
- Documentación en inglés: la descripción del parámetro del nivel de inspección de `acceptance_sampling_attributes` tenía la traducción de otra frase (faltaba «Default 2»).

## [0.13.0] - datos asimétricos: bootstrap, transformaciones, pruebas de atípicos y Fase I reutilizable

### Añadido
- **Guardar y reutilizar una Fase I:** `PhaseOneResult.to_dict()` y `PhaseOneResult.from_dict()` guardan y restauran lo que necesita `phase2()` (función de la carta por nombre, argumentos, límites congelados, transformación) junto con el historial y los puntos excluidos, como un diccionario serializable en JSON (sin pickle). `phase2()` tras cargar da exactamente la misma carta que el original, en las siete cartas soportadas, con y sin `transform=`. El resultado cargado no tiene `chart` (`None`) ni etiquetas. `to_dict()` rechaza con un mensaje que dice cuál es los argumentos que no se pueden guardar y los límites no finitos; `from_dict()` valida el esquema (rechaza uno más nuevo), la carta y que las claves de los límites correspondan a ella. Fases G1 y G2 de `docs/planes/PLAN_FASE1_GUARDAR.md`.
- **`PhaseOneResult.to_json(path=None)` y `PhaseOneResult.from_json(texto_o_ruta)`:** lo mismo en texto JSON o en un archivo UTF-8. **`PhaseOneResult.from_limits(carta, mu=…, sigma=…)`** (o `p=`, `c=`, `u=`; con `transform=` una `Transformation` ya ajustada y el resto de argumentos de la carta, como `tests=`) crea un resultado a partir de límites que ya tienes, sin ejecutar `phase_one`, para pasar a la Fase II con parámetros de otra sesión o de otro programa; valida que los límites correspondan a la carta, sean finitos y `sigma` positiva (`reason='external'`, sin historial).
- Documentación: sección «Reutilizar una Fase I que ya tienes» en el inicio rápido y en el README (es/en), y una comprobación más en la validación (Fase II tras guardar y cargar una Fase I frente a los mismos límites dados a mano). Fase G3 de `docs/planes/PLAN_FASE1_GUARDAR.md`.
- **`phase_one(..., transform=…)`** (I-MR, Xbar-R y Xbar-S): la Fase I con datos asimétricos reajusta la transformación (`'boxcox'`, `'yeo-johnson'` o `'johnson'`) en cada pasada con los puntos que se conservan, de modo que los puntos con causa especial no influyen en el ajuste, y congela la de la última pasada en `PhaseOneResult.transformation`; `phase2()` la aplica sin reajustarla, junto con `mu` y `sigma` (en la escala transformada). Con una `Transformation` ya ajustada no se reajusta. Avisa si lambda cambia más de 0,5 entre la primera y la última pasada (Fase I inestable) y se detiene con `reason='transform_failed'` si no se puede reajustar. `PhaseOneIteration.transformation` guarda la de cada pasada. Fases T1, T2 y T3 de `docs/planes/PLAN_FASE1_TRANSFORMACION.md`; `PhaseOneResult.to_frame()` añade el método de la transformación de cada pasada y su `lambda` (`NaN` en Johnson). Una comprobación más en la validación (Fase I con Box-Cox frente a un cálculo manual) y, en la guía «Datos asimétricos», los resultados de simulación y una limitación: con la transformación ajustada a todos los datos, un atípico muy grande se disimula y la Fase I lo encuentra menos (12 % frente a 100 % sin transformar con lognormal y dos puntos ×20), a cambio de que la Fase II deje de dar falsas alarmas de más (0,2 % frente a 5,0 %).
- **Pruebas formales de atípicos:** `outlier_test(datos, method="grubbs"|"esd", alpha=0.05, sides="two"|"upper"|"lower", max_outliers=None)` aplica la prueba de Grubbs (un atípico) o la ESD generalizada de Rosner (varios, sin enmascaramiento) y devuelve un `OutlierTestResult` con los índices y valores atípicos (los de la entrada original, aunque haya valores no finitos), un paso por fila en `to_frame(stable=)`, `summary()` y el valor p de Shapiro-Wilk de los datos restantes (avisa si no parecen normales). Los valores críticos coinciden con la tabla publicada de Grubbs y con el ejemplo de Rosner (1983) del manual del NIST (3 atípicos); en simulación Grubbs marca ≈ 5 % de las muestras normales y la ESD con 3 atípicos, ≈ 5 %. No es una regla para eliminar datos (la documentación lo advierte). Una comprobación más en la validación.
- **Guía «Datos asimétricos y no normales»** (página nueva de la documentación y tabla en el README) que reúne `diagnose`, `transform=`, `capability_nonnormal`, los intervalos bootstrap y los avisos, con sus límites y los resultados de simulación.
- **Asistente `wizard()`:** nuevas salidas para datos asimétricos (capacidad con Yeo-Johnson o Johnson, capacidad con intervalos bootstrap, I-MR con transformación); el modo automático ya no recomienda Box-Cox con datos con ceros o negativos (recomienda `transform='yeo-johnson'`).
- **`diagnose()`:** campo `yeo_johnson_normalizes`; recomienda `capability_analysis(..., transform='yeo-johnson')` cuando Box-Cox no aplica, no hay una distribución claramente mejor y Yeo-Johnson normaliza, y `imr_chart(datos, transform=…)` sin especificaciones si los datos son asimétricos. Séptima fase de `docs/planes/PLAN_NO_NORMALIDAD.md` (F7); la versión 0.13.0 va en un PR de versión aparte.
- **Resumen con intervalos bootstrap:** `bootstrap_summary(datos, method="bca", n_boot=2000, confidence=0.95, seed=None)` devuelve la media, la mediana y la desviación estándar con su intervalo bootstrap (los tres sobre los mismos remuestreos) y, como referencia, los intervalos clásicos: t de Student (media), chi-cuadrado (desviación estándar; suponen normalidad) y estadísticos de orden (mediana, sin distribución). `to_frame(stable=)`, `summary()` y `ci('mean'|'median'|'std')`. En simulación (gamma(2), n = 60) el intervalo bootstrap de la desviación estándar cubre ≈ 92 % frente a ≈ 83 % del clásico. Sexta fase de `docs/planes/PLAN_NO_NORMALIDAD.md` (F6); una comprobación más en la validación.
- **Cartas con transformación (opt-in):** `imr_chart`, `xbar_r_chart` y `xbar_s_chart` aceptan `transform=` (`'boxcox'`, `'yeo-johnson'`, `'johnson'` o una `Transformation` ya ajustada) y `scale=`. Los límites y las pruebas de causas especiales se calculan en la escala transformada; con `scale='original'` (por defecto) el panel de individuales/medias se guarda y se dibuja en unidades originales (límites y líneas de 1 y 2 sigma asimétricos) y los paneles de dispersión (MR, R, S) quedan en la escala transformada, rotulados como tal; con `scale='transformed'` todo queda en la escala transformada. `carta.transformation` permite aplicar la misma transformación a datos nuevos (`mu`/`sigma` históricos van en la escala transformada). En simulación (lognormal σ = 0,8 bajo control) la carta I normal marca ≈ 1,9 % de puntos por encima del límite superior frente a ≈ 0,3 % con `transform='boxcox'`. `phase_one` todavía no admite `transform`. `Transformation.inverse` lleva los valores fuera del rango alcanzable al extremo del soporte (0 o ±∞). Quinta fase de `docs/planes/PLAN_NO_NORMALIDAD.md` (F4).
- **Transformaciones de normalización (opt-in):** `capability_analysis(..., transform="boxcox"|"yeo-johnson"|"johnson")` normaliza los datos, los límites y el objetivo antes de calcular (índices en la escala transformada; límites, objetivo y PPM observado en unidades originales; también con subgrupos y con `ci_method="bootstrap"`). Yeo-Johnson admite ceros y negativos (Box-Cox no). Johnson ajusta las familias SU, SB y SL y elige la que deja los datos más normales (Anderson-Darling). Nuevo `pp.fit_transformation(datos, método)` → `Transformation` con `forward()`, `inverse()` e `info()`. Un límite fuera del soporte de SB/SL da índices infinitos. `capability_boxcox` no cambia. Cuarta fase de `docs/planes/PLAN_NO_NORMALIDAD.md` (F3); una comprobación más en la validación.
- **Bootstrap:** `bootstrap_ci(datos, estadistico, method="bca"|"percentile", n_boot=2000, confidence=0.95, seed=None)` da un intervalo de confianza para cualquier estadístico (escalar o vector) sin suponer normalidad. BCa con corrección de sesgo y aceleración por jackknife; avisa con muestras pequeñas (n < 20), distribuciones degeneradas y remuestreos no finitos. Es reproducible con `seed=`. Contrastado con `scipy.stats.bootstrap`; en simulación, para la desviación estándar de una gamma(2) con n = 60 cubre ≈ 92 % frente a ≈ 83 % del intervalo chi-cuadrado (para la media el intervalo t ya aguanta bien por el teorema central del límite). Primera fase de `docs/planes/PLAN_NO_NORMALIDAD.md`.
- Una comprobación más en la validación (bootstrap frente a `scipy.stats.bootstrap`).
- **Intervalos de capacidad por bootstrap (opt-in):** `capability_analysis` y `capability_boxcox` aceptan `ci_method="bootstrap"` (con `n_boot`, `bootstrap_method="bca"|"percentile"` y `seed`) para los intervalos de Pp y Ppk sin suponer normalidad. `capability_nonnormal` no daba ningún intervalo: ahora, con `ci_method="bootstrap"`, da intervalos de Pp y Ppk re-ajustando la distribución en cada remuestreo (`pp_ci`, `ppk_ci`; por defecto 1000 remuestreos y percentil, por coste). Sin `ci_method` nada cambia. En simulación (gamma(2), n = 150) el intervalo normal de Pp cubre ≈ 81 % y BCa ≈ 92 %; para Ppk ambos son razonables. Segunda fase de `docs/planes/PLAN_NO_NORMALIDAD.md`.
- **`diagnose()` explica por qué no es normal y recomienda mejor:** nuevos campos `non_normal_reason` (`'outliers'`, `'skewed'`, `'shape'`), `transform_normalizes` (si Box-Cox deja los datos normales) y `best_distribution` (la de menor AIC si mejora a la normal). La recomendación distingue ahora atípicos (investigarlos), asimetría corregible con Box-Cox, asimetría que pide `capability_nonnormal(distribution=…)` y casos sin un modelo mejor (aviso de cautela); avisa de que I-MR supone normalidad con datos asimétricos. Ya no recomienda `capability_boxcox` cuando los datos, los límites o el objetivo no son positivos (el fragmento recomendado fallaba). Los resultados de `diagnose` no cambian en los datos normales; en los no normales se añade la sección «Por qué no es normal». Tercera fase de `docs/planes/PLAN_NO_NORMALIDAD.md` (F5).
- **Aviso con subgrupos pequeños y datos asimétricos:** `xbar_r_chart`, `xbar_s_chart` y `capability_analysis` (con subgrupos) avisan (`UserWarning`, sin cambiar el resultado) cuando los subgrupos tienen 5 observaciones o menos y los datos son claramente asimétricos (al menos 20 observaciones, |asimetría| ≥ 0,5 y prueba de asimetría con p < 0,01): con n = 3 o 4 las medias de datos asimétricos no se aproximan a la normal y los límites de X̄ y R/S pueden dar falsas alarmas. En capacidad el aviso apunta a `capability_nonnormal`/`capability_boxcox` y a `ci_method='bootstrap'`. No avisa con subgrupos de 6 o más, con datos normales ni con individuales.

## [0.12.2] - niveles de inspección de Z1.4 y aviso en Z1.9

### Corregido
- Documentación: el FAQ, la guía de selección y la tabla de equivalencias con Minitab usaban `capability_nonnormal(..., dist="weibull")` (el parámetro es `distribution`) y el FAQ proponía `dist="nonparametric"`, que no existe; ahora los ejemplos funcionan y proponen `capability_analysis(..., ci_method="bootstrap")`. El FAQ decía que I-MR es robusta a la no normalidad: no lo es (con individuales no hay teorema central del límite).
- **Z1.4: niveles de inspección I y III.** Se desplazaba la letra de código ±2 en vez de usar la tabla I de la norma (el nivel III correspondía a +1 letra y los extremos no coincidían). `acceptance_sampling_attributes(inspection_level=1|2|3)` usa ahora la tabla I completa, incluida la letra R (n = 2000) para lotes de más de 500 000 unidades, y rechaza otros niveles. Cambian los planes de los niveles I y III.
- **Z1.9: la tabla incluida no reproduce la norma** (con ella, p. ej. n = 15, k = 0,797 para AQL 1 %, el plan aceptaba casi cualquier lote: riesgo del productor ≈ 0 y LTPD ≈ 34 %). Sin los valores de la norma a mano no se pudo sustituir, así que `acceptance_sampling_variables` ahora **avisa** (`UserWarning`) cuando usa esa tabla y la documentación recomienda pasar `n=` y `k=` de su ejemplar de Z1.9.

### Añadido
- Una comprobación más en la validación: celdas de las tablas I y II-A de Z1.4 para los tres niveles.

## [0.12.1] - enlaces del README en PyPI

### Corregido
- Los enlaces relativos del README (versión en inglés, CHANGELOG, CONTRIBUTING, LICENSE) daban 404 en la página de PyPI; ahora son URLs absolutas al repositorio.

## [0.12.0] - validación, capacidad para atributos y Fase I

### Añadido
- **Fase I iterativa:** `phase_one(chart, data, …)` calcula la carta, excluye los puntos con señal, recalcula los límites y repite hasta que no queda ninguna; devuelve un `PhaseOneResult` con la carta final, el historial de pasadas (`to_frame()`), los puntos excluidos (`excluded`, `excluded_labels`), `summary()` y `phase2(datos_nuevos)`, que aplica los límites congelados a la Fase II. Soporta `imr_chart`, `xbar_r_chart`, `xbar_s_chart`, `p_chart`, `np_chart`, `c_chart` y `u_chart`. Salvaguardas: `max_iterations`, `min_points` y `max_excluded` (si saltan, no converge y avisa). En `imr_chart` solo cuenta el panel I por defecto (`exclude_panels=`).
- **Fechas (y etiquetas) en el eje x:** las cartas conservan el índice de fechas (o de texto) de una serie/DataFrame de pandas (también con `subgroup_size=`, `subgroup=` y formato largo): el gráfico rotula el eje x con ellas («Fecha»), `to_frame()` y `violations()` añaden la columna `etiqueta` (`label` con `stable=True`) y `summary()` muestra la fecha junto al punto. `ControlChart.with_labels()` asocia etiquetas propias. Sin fechas, nada cambia.
- **Validación de la instalación:** `run_validation()` (y `python -m pccpy.validation --markdown informe.md`) comprueba 33 resultados de la biblioteca contra referencias independientes —tablas publicadas, fórmulas escritas aparte con NumPy/SciPy, definiciones y simulaciones con semilla fija— y devuelve un `ValidationReport` (`passed`, `failures`, `to_frame()`, `summary()`, `to_markdown()`). No es una comparación con Minitab. Página nueva «Validación de la instalación».
- **Capacidad para atributos:** `capability_binomial(defectuosas, n)` (% defectivo con intervalo exacto de Clopper-Pearson, PPM y nivel Z) y `capability_poisson(defectos, units, opportunities=)` (DPU con intervalo de Garwood, DPMO y Z), con la prueba chi-cuadrado de tasa constante (`homogeneous`; avisa si el proceso no es estable), `to_frame(stable=)`, `summary()`, `plot()` y `to_excel()`. Dos comprobaciones nuevas en la validación.
- Documentación (es/en) y README: secciones «Fase I iterativa» y «Fechas en el eje x»; página de referencia `fase1`.

### Corregido
- **Muestreo Z1.4 (`acceptance_sampling_attributes`): la tabla de números de aceptación estaba desplazada** respecto a la norma (p. ej. lote 1000, AQL 1,0 %, nivel II daba n = 80, Ac = 3; la tabla II-A da Ac = 2). Se reemplazó por la estructura de la norma, incluidas las flechas (cambio de tamaño de muestra). Los planes y las curvas OC/AOQ cambian en la mayoría de las celdas; revise los planes que ya usaba.
- **Estudio de sesgo Tipo 1: Cg salía la mitad de lo debido** (la fórmula es Cg = 0,2·T/(6s) con K = 20 %; se calculaba 0,1·T/(6s)). Cgk no cambia. `gage_type1()` y `gage_type1_summary()` devuelven ahora el valor correcto.
- README: el comentario de `t1.cg` decía 0,1×tolerancia/6s; la fórmula es 0,2×tolerancia/6s.
- Documentación: los ejemplos de Fase I/II usaban `sigma_within=` (el parámetro es `sigma`) y `params[0]["mu"]` (la clave es `"media"`), y fallaban; ahora usan `phase_one()`.

## [0.11.0] - idioma de los mensajes (español e inglés)

### Añadido
- Mecanismo de idioma basado en `gettext`: `set_language()`, `get_language()`, `language()` (contexto) y `available_languages()`; variable de entorno `PCCPY_LANG`. El idioma fuente es el español y `en` es el primer idioma adicional.
- Infraestructura de traducción: `make i18n-extract/update/compile/check`, `scripts/i18n_check.py` (catálogos al día, sin textos sin traducir ni marcadores distintos) y catálogos `.mo` empaquetados.
- `babel` en el extra `dev` (solo desarrollo; en ejecución se usa `gettext` de la biblioteca estándar).
- Plan completo en `docs/planes/PLAN_MULTILENGUAJE.md`.

- Fase 1: los **151 mensajes de error y aviso** (134 textos únicos) pasan por `tr()` y tienen traducción al inglés; los 34 f-strings se convierten en plantillas con `.format()`. Tests estáticos (AST) comprueban que todo `raise`/`warnings.warn` usa `tr()`, que los marcadores `{…}` coinciden con los argumentos de `.format()` y que nadie ocupa los nombres `tr`/`N_`; otro test detecta palabras españolas en las traducciones.

- Fase 2: los `summary()` de todos los resultados (14 clases), las cabeceras de `to_frame()` (15 métodos) y de `violations()`, las descripciones de las pruebas de causas especiales y las hojas de `to_excel()` pasan por `tr()` con traducción al inglés (428 → 444 textos).
- `to_frame(stable=True)` y `violations(stable=True)`: claves canónicas en inglés que no cambian con el idioma.
- Referencia en español **sin cambios**: 64 resultados de referencia (generados antes de migrar) coinciden byte a byte; tests de invariantes es/en (mismas líneas y números, sin palabras españolas, columnas alineadas) y de claves estables.

- Fase 3: los **textos de todos los gráficos** (títulos, ejes, leyendas, anotaciones, etiquetas de los paneles de las cartas) y el **asistente `wizard()`** completo (árbol de preguntas, justificaciones, fragmentos de código, modos CLI y widget) pasan por `tr()`/`N_()` con traducción al inglés (444 → 742 textos). Los fragmentos de código de ejemplo se muestran con nombres de variable en inglés.
- Referencia en español **sin cambios**: figuras (textos de cada gráfico del corpus) y asistente (árbol, CLI, resultados, widget) coinciden con las referencias generadas antes de migrar; tests es/en de gráficos y asistente (sin palabras españolas, misma estructura, código de ejemplo válido, marco del CLI con el mismo ancho).

- Fase 3b: `pareto()` (`stable=`; el grupo «Otros» usa el idioma activo), `oc_curve()`/`aoq_curve()` (`stable=`), las tablas ANOVA y de kappa mediante los métodos nuevos `anova_frame()`, `kappa_within_frame()` y `kappa_vs_reference_frame()` (los atributos `anova_table`, `kappa_within` y `kappa_vs_reference` no cambian: siguen en español), y las hojas de `to_excel()` (`KappaVsReferencia` → `KappaVsReference` en inglés). 742 → 767 textos. Español sin cambios (20 tablas de referencia generadas antes de migrar).
- `plot_pareto()` acepta tablas de cualquier idioma o con `stable=True` (usa las columnas por posición).

- Fase 5: guía «Cómo traducir» (`docs/source/traducir.md`) con el glosario español → inglés, test que comprueba que el glosario se aplica en todo el catálogo (`tests/test_i18n_glosario.py`) y `scripts/i18n_revision.py` (tabla español | inglés para la revisión humana).

- Fase 4: **documentación y README en inglés.** Catálogos `gettext` de Sphinx en `docs/locales/en` (todas las páginas y la referencia de la API, salvo el historial de versiones), `README_en.md`, `make docs-en` / `docs-update` / `docs-check`, `scripts/docs_i18n_check.py` (catálogos al día, sin textos vacíos, mismas referencias y código, sin español sin traducir) y CI que construye ambos idiomas con `-W`. `sphinx-intl` en el extra `docs`. Read the Docs: ver el comentario de `.readthedocs.yaml`.

### Corregido
- README: 6 ejemplos que no se ejecutaban (`ewma_chart`/`cusum_chart`/`ma_chart` sin parámetro `tests`, `t_chart(dist=…)`, `generalized_variance_chart(mu=…)`, `normality_test(method="ad")` y los atributos de `NormalityResult`); el número de pruebas automatizadas.
- `multivariate`: el párrafo final del docstring de `t2_chart` pasa a una sección `Notes` (no se extraía para la traducción).

### Nota
- El comportamiento por defecto (español) **no cambia**. El inglés (mensajes: 767 textos; documentación y README) está completo pero **pendiente de revisión por una persona del dominio SPC**.
- Los atributos `anova_table`, `kappa_within` y `kappa_vs_reference` siguen siempre en español; usa `anova_frame()`, `kappa_within_frame()` y `kappa_vs_reference_frame()` para el idioma activo.

## [0.10.8] - documentación de referencia completa

### Añadido
- Páginas de referencia API para `diagnose()` / `DiagnoseResult` y `wizard()` / `WizardResult` / `WidgetSession`.
- Nota en la documentación de `capability_analysis()` sobre uso sin límites de especificación (LSL/USL opcionales).

### Corregido
- 18 advertencias de Sphinx tratadas como errores en CI (descripciones duplicadas y referencia cruzada ambigua).

---

## [0.10.7] - compatibilidad con datos reales y dependencias externas

### Añadido
- `_excel_writer(path)`: helper interno centralizado para abrir `pd.ExcelWriter`
  con openpyxl. Todos los métodos `to_excel()` (en `results.py`, `capability.py`,
  `tolerance.py`, `msa.py`, `acceptance.py` y `_diagnose.py`) usan este helper y
  ahora dan el mensaje `pip install pccpy[excel]` si openpyxl no está instalado.

### Mejorado
- `as_1d()`: ya **no** lanza `ValueError` cuando los datos contienen `NaN` o
  `inf`. En su lugar emite un `UserWarning` indicando cuántos valores no finitos
  se encontraron y en qué posiciones, y los excluye del análisis. El error solo
  se lanza si no quedan valores válidos.
- `to_subgroups()`: filtra automáticamente las columnas no numéricas de un
  DataFrame ancho emitiendo un `UserWarning`. Antes, `np.asarray()` fallaba con
  un error de tipo opaco al encontrar texto en el DataFrame.
- `to_subgroups()`: el error `subgroup_size=1` ahora describe la situación y
  apunta explícitamente a `imr_chart()` como alternativa correcta. Parámetro
  interno `_allow_size_1` para el uso legítimo de `zone_chart`.
- `capability_analysis()`: ya no requiere `lsl` o `usl`. Sin límites de
  especificación los índices Cp/Cpk/Pp/Ppk/… se devuelven como `NaN` y
  `summary()` los marca con `*`; los estadísticos descriptivos y las sigmas
  se calculan con normalidad.
- `capability_analysis()`: con datos de variación cero (desviación estándar = 0)
  emite un `UserWarning` y devuelve `NaN` en todos los índices, en vez de lanzar
  `ZeroDivisionError`.
- Todas las funciones `plot_*`, `DiagnoseResult.plot()` y `plot_pareto()` están
  ahora envueltas en `plt.rc_context({})`, aislando los estilos internos de pccpy
  de cambios globales de matplotlib introducidos por seaborn u otras librerías.

### Corregido
- `zone_chart` fallaba internamente con el nuevo error `subgroup_size=1` al
  llamar a `to_subgroups(arr, 1)` para datos individuales. Corregido con el
  parámetro `_allow_size_1=True`.
- `_expected_ppm()`, `_z_bench()` y el cálculo del intervalo de confianza de Ppk
  manejaban incorrectamente el caso `sigma=0`, produciendo `ZeroDivisionError`
  o resultados sin sentido.
- `instalacion.md`: corregidas las referencias al nombre anterior en los comandos de
  desarrollo (`pytest --cov`, `mypy src/...` → `pccpy`).

## [0.10.6] - diagnose(), WidgetSession y docs del wizard

### Añadido
- `diagnose(x, lsl=None, usl=None, target=None)` — diagnóstico rápido de proceso:
  estadísticos básicos, prueba de normalidad, detección de tendencia (Mann-Kendall
  simplificado), valores atípicos (IQR × 1.5), Cp/Cpk estimados y función recomendada.
  `DiagnoseResult` incluye `.summary()` (texto al estilo Minitab) y `.plot()` (histograma
  + gráfico de secuencia con matplotlib).
- `WidgetSession` — objeto retornado por `wizard(mode='widget')`. El atributo `.result`
  es `None` mientras la sesión está abierta y se llena con el `WizardResult` al navegar
  hasta una hoja. Reemplaza la lista mutable anterior; la API es ahora consistente con
  los otros modos.
- Página de documentación `wizard.md` en Sphinx (incluida en el TOC de `index.md`).
- 54 tests nuevos en `tests/test_diagnose.py`; 306 pruebas en total.

### Mejorado
- `wizard(mode='widget')` ahora muestra números de opción en cada botón (`1. …`, `2. …`)
  y breadcrumbs con el texto de la pregunta en lugar del ID del nodo.
- Tipo de retorno de `wizard()` en la firma y docstring alineado con la implementación.

## [0.10.5] - correcciones de CI y bump de versión

### Corregido
- CI `publish.yml`: job `publish-pypi` faltaban `checkout` y `setup-python`;
  la acción `pypa/gh-action-pypi-publish` los requiere en el mismo job.
- CI: todas las acciones actualizadas a v6 (`checkout`, `setup-python`,
  `upload-artifact`, `download-artifact`) para eliminar advertencias de Node 20.
- Bump de versión `0.10.4` → `0.10.5`.

## [0.10.4] - wizard de selección de análisis SPC

### Añadido
- `wizard(x=None, mode='cli'|'auto'|'widget')` — asistente de selección de análisis con tres modos:
  - **`'auto'`**: inspecciona el array de datos (dimensiones, normalidad, tendencia) y
    devuelve automáticamente un `WizardResult` con la función recomendada.
  - **`'cli'`**: menú interactivo de preguntas con opciones numeradas en la terminal.
    El árbol de decisión cubre cartas de control, capacidad, MSA, muestreo de aceptación,
    intervalos de tolerancia, normalidad, Pareto y pre-control.
  - **`'widget'`**: interfaz gráfica para Jupyter con botones de selección (requiere
    `ipywidgets`; degrada automáticamente a `cli` si no está instalado).
- `WizardResult` — objeto retornado con `.function`, `.params`, `.rationale`,
  `.alternatives`, `.snippet()`, `.summary()` y `.run(data)`.
- 32 tests en `tests/test_wizard.py`.

## [0.10.3] - cobertura de tests completa y README actualizado

### Añadido
- 4 nuevos módulos de tests (252 pruebas en total, +66 respecto a v0.10.2):
  - `tests/test_tolerance.py`: intervalos de tolerancia normal, unilateral y no paramétrico,
    y `tolerance_interval_summary`.
  - `tests/test_acceptance.py`: Z1.4, Z1.9 y Dodge-Romig.
  - `tests/test_msa.py`: Crossed Gage R&R (ANOVA y Xbar-R), Nested, Tipo 1,
    `gage_type1_summary`, linealidad y concordancia por atributos.
  - `tests/test_run_precontrol.py`: carta de corridas y pre-control.

### Corregido
- `gage_rr_nested`: `MS_ops` se computaba solo dentro de la rama `crossed`, pero se usaba
  en la rama `nested`, causando `UnboundLocalError`.

### Documentación
- README: secciones completas para carta de corridas y pre-control, EWMA/CUSUM para
  atributos, intervalos de tolerancia, muestreo de aceptación y MSA/Gage R&R.
- `inicio_rapido.md`: ejemplos de `tolerance_interval_summary`, `gage_type1_summary`
  y `capability_analysis_summary`.
- Contador de pruebas actualizado: 186 → 252.

## [0.10.2] - documentación completa de referencia Sphinx

### Documentación
- Referencia Sphinx cubre ahora el 100 % de los símbolos públicos (`__all__`).
  Se agregan `plot_capability`, `plot_control_chart`, `capability_analysis_summary`,
  `tolerance_interval_summary` y `gage_type1_summary` a sus páginas RST.

## [0.10.1] - funciones de entrada por estadísticos resumen y documentación completa

### Añadido
- `tolerance_interval_summary(mean, std, n, ...)`: intervalo de tolerancia
  normal a partir de estadísticos resumen, sin necesidad de datos crudos.
- `gage_type1_summary(mean, std, n, reference, ...)`: estudio Tipo 1 (sesgo,
  Cg, Cgk) a partir de estadísticos resumen.

### Documentación
- Referencia Sphinx ahora cubre el 100 % de los símbolos públicos (`__all__`).
  Se agregan `plot_capability`, `plot_control_chart`, `capability_analysis_summary`,
  `tolerance_interval_summary` y `gage_type1_summary` a sus páginas RST.

## [0.10.0] - MSA / Gage R&R

### Añadido
- `gage_rr`: Crossed Gage R&R completo. Soporta `method='anova'` (con tabla
  ANOVA, prueba de interacción parte×operador y agrupación automática cuando
  p-valor>0.25) y `method='xbar_r'` (método clásico AIAG). Devuelve
  `GageRRResult` con %Contribución, %Variación de estudio, NDC, tabla ANOVA,
  `.summary()`, `.to_frame()` y `.plot()`.
- `gage_rr_nested`: Nested Gage R&R (partes anidadas dentro de operadores),
  solo método ANOVA.
- `gage_type1`: Estudio Tipo 1 (sesgo y repetibilidad de una fuente). Calcula
  sesgo, t-test, Cg y Cgk. Devuelve `Type1Result`.
- `gage_linearity`: Estudio de linealidad y sesgo. Regresión sesgo~referencia,
  Linealidad (|pendiente|×rango), R², p-valor. Devuelve `LinearityResult`.
- `attribute_agreement`: Análisis de concordancia por atributos. Kappa de Cohen
  (dentro del operador y vs referencia) y Kappa de Fleiss. Devuelve
  `AttributeAgreementResult`.
- Funciones de graficación: `plot_gage_rr`, `plot_type1`, `plot_linearity`,
  `plot_attribute_agreement`.

## [0.9.0] - Muestreo de aceptación

### Añadido
- `acceptance_sampling_attributes`: plan de muestreo por atributos según
  ANSI/ASQ Z1.4. Devuelve `SamplingPlanAttributes` con `.pa()`, `.oc_curve()`,
  `.aoq_curve()`, `.summary()`, `.to_frame()` y `.plot()`. Calcula
  automáticamente α, β (0.10), LTPD y AOQL del plan.
- `acceptance_sampling_variables`: plan de muestreo por variables según
  ANSI/ASQ Z1.9 (método k). Devuelve `SamplingPlanVariables` con
  `.evaluate()` para decidir aceptación dado un vector de muestra.
- `dodge_romig`: plan Dodge-Romig por atributos, minimizando el ATI.
  Soporta dos modos: protección al consumidor (`ltpd=`) y calidad media
  de salida máxima (`aoql=`). Devuelve `DodgeRomigPlan`.
- `plot_sampling_attributes`: curva OC + curva AOQ para planes por atributos.
- `plot_sampling_variables`: curva OC para planes por variables.

## [0.8.0] - Intervalos de tolerancia

### Añadido
- `tolerance_interval`: calcula intervalos de tolerancia estadísticos. Con
  `method='normal'` usa la aproximación de Howe (1969) para bilateral y la
  distribución t no central exacta para unilateral. Con
  `method='nonparametric'` usa estadísticos de orden (libre de distribución).
  Soporta `sides='two'`, `'lower'` y `'upper'`.
- `ToleranceResult`: objeto de resultado con `.summary()`, `.to_frame()` y
  `.plot()` (histograma con el intervalo superpuesto).
- `plot_tolerance`: función de graficación disponible también como método
  `.plot()` del resultado.

## [0.7.0] - EWMA y CUSUM para cartas de atributos

### Añadido
- `ewma_p_chart`, `ewma_c_chart`, `ewma_u_chart`: EWMA para las cartas de
  atributos P, C y U. Límites exactos que se ensanchan al inicio de la serie
  usando el factor √(1−(1−λ)^{2i}), igual que el EWMA de variables.
- `cusum_p_chart`, `cusum_c_chart`, `cusum_u_chart`: CUSUM tabular estandarizado
  para atributos. Cada observación se convierte a z-score antes de acumular,
  lo que permite tamaños de muestra variables en P y U. ``h`` y ``k`` en
  unidades de σ (por defecto h=4, k=0.5 como en Minitab).

## [0.6.0] - run chart, pre-control y DPMO en capacidad

### Añadido
- `run_chart`: carta de corridas con las 4 pruebas de aleatoriedad de Minitab
  (agrupamiento, mezclas, tendencias y oscilación; p-valor con aproximación normal
  de Wald-Wolfowitz). Devuelve `RunChartResult` con `.summary()`, `.to_frame()` y
  `.plot()`.
- `precontrol`: análisis de pre-control (semáforo de Shainin). Divide la tolerancia
  en zonas verde/amarillo/rojo y detecta señales (punto rojo, dos amarillas en el
  mismo lado, dos amarillas en lados opuestos). Devuelve `PreControlResult` con
  `.summary()`, `.to_frame()` y `.plot()`.
- `plot_run_chart`, `plot_precontrol`: funciones de graficación disponibles también
  como métodos `.plot()` de los resultados correspondientes.
- `CapabilityResult.dpmo`: propiedad que devuelve el DPMO esperado (= PPM general).
- `CapabilityResult.sigma_level`: propiedad que devuelve el nivel sigma del proceso
  (= Z.bench general). Ambos aparecen ahora en `.to_frame()` y `.summary()`.

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/).
pccpy usa versionado semántico mientras esté en desarrollo (0.x): un incremento en
el segundo número puede incluir cambios que no son compatibles hacia atrás.

## [0.5.1] - formato largo extendido a todos los gráficos de subgrupos

### Cambiado
- `ewma_chart`, `cusum_chart`, `ma_chart`: aceptan ahora DataFrame largo con
  ``subgroup`` + ``value``, y vector 1-D con ``subgroup_size`` con resto (el
  subgrupo incompleto se grafica pero no entra en la estimación de sigma).
- `imr_rs_chart`, `zone_chart`: ídem.
- `capability_analysis`, `capability_sixpack`: ídem; la sigma dentro se estima
  solo con los subgrupos completos.

## [0.5.0] - entrada de datos en formato largo para cartas Xbar

### Añadido
- `xbar_r_chart` y `xbar_s_chart` aceptan tres formatos de entrada:
  1. **Matriz 2-D** (una fila por subgrupo) — comportamiento anterior, sin cambios.
  2. **Vector 1-D + `subgroup_size`** — si el total de observaciones no es divisible
     por el tamaño, el último subgrupo incompleto se **grafica** con sus propios
     límites (calculados con las constantes de su tamaño real) pero **no entra** en
     la estimación de sigma ni media; se emite un `UserWarning` describiendo la
     situación.
  3. **DataFrame en formato largo + `subgroup` + `value`** — `subgroup` es el nombre
     de la columna de identificadores de subgrupo y `value` el de la columna de
     valores; si hay una sola columna numérica, `value` se detecta automáticamente.

### Cambiado
- `to_subgroups` ahora devuelve `(mat, n_complete)` en vez de solo `mat`.
  `n_complete` indica cuántos subgrupos se usan para el cálculo de límites.

## [0.4.9] - README exhaustivo

### Cambiado
- `README.md`: reescrito con explicaciones detalladas de todas las cartas de
  control, parámetros, ejemplos de uso, tablas de Cp/Cpk vs Pp/Ppk, las 8
  pruebas de causas especiales, acceso a datos del resultado e instrucciones
  de desarrollo.

## [0.4.8] - zonas sigma en cartas asimétricas

### Corregido
- `_draw_panel`: se eliminó la condición `panel.symmetric` que impedía dibujar
  las líneas de ±1σ y ±2σ en cartas asimétricas (MR, R, S, atributos). Ahora
  todos los paneles muestran las zonas cuando `zones=True`, igual que Minitab.
  Las líneas que quedan por debajo de cero no son visibles (matplotlib las
  recorta al rango de los datos).

## [0.4.7] - zonas sigma visibles por defecto

### Cambiado
- `plot_control_chart` y `_draw_panel`: el parámetro `zones` ahora es `True` por
  defecto. Las líneas de ±1σ y ±2σ se muestran automáticamente en todas las cartas
  simétricas, igual que Minitab. Para ocultar las zonas usa `zones=False`.

## [0.4.4] - correcciones de documentación y empaquetado

### Corregido
- Eliminado classifier de licencia duplicado (`License :: OSI Approved :: MIT License`)
  incompatible con PEP 639 en setuptools ≥ 77.
- Corregidas todas las URLs y referencias de `TU_USUARIO/<nombre anterior>` a `LeoSanta15/pccpy`
  en README.md, docs/ y CONTRIBUTING.md.
- Nombre del proyecto actualizado del nombre anterior a `pccpy` en pyproject.toml, conf.py
  e index.md.
- Modernizadas anotaciones de tipo con ruff (UP006, UP035, UP045).

## [0.4.3] - contexto para Claude Code

### Añadido
- `CLAUDE.md`: contexto de arranque para continuar el desarrollo desde Claude
  Code (reglas de trabajo, mapa del código, cómo verificar cambios, pendientes
  conocidos y pasos para subir el repositorio a GitHub).

### Corregido
- Faltaba la etiqueta de git `v0.1.0` en el primer commit; se agregó.

## [0.4.2] - documentación con Sphinx

### Añadido
- Documentación en `docs/`, construida con Sphinx (tema `sphinx-rtd-theme`,
  `napoleon` para los docstrings estilo NumPy, `myst-parser` para las páginas en
  Markdown): portada, instalación, inicio rápido, una página de referencia por
  grupo de cartas (generada con `autofunction`/`autoclass` a partir del código,
  no copiada a mano) y el changelog embebido.
- `docs = [...]` en `pyproject.toml` con las dependencias para construirla.
- `.readthedocs.yaml`, listo para conectar el repositorio en readthedocs.org una
  vez esté en GitHub.
- Job `documentacion` en el CI: construye la documentación con `-W` (cualquier
  advertencia de Sphinx hace fallar el build).

### Corregido
- Docstring de `generalized_variance_chart` (usaba `|S|` sin escapar, que RST
  interpreta como una referencia de sustitución y rompía la documentación).

## [0.4.1] - herramientas de calidad y changelog

### Añadido
- `CHANGELOG.md` (este archivo).
- `ruff` y `mypy` como dependencias de desarrollo, con configuración en
  `pyproject.toml`, y un job de "calidad" en el workflow de CI que los ejecuta.
- `pytest-cov` como dependencia de desarrollo; el CI ahora corre las pruebas con
  reporte de cobertura (97% de líneas al momento de esta versión).

### Corregido
- Import sin usar en `multivariate.py`.
- Varias anotaciones de tipo incompletas señaladas por mypy (`run_sigma` en
  `zmr_chart`, `tests_at` en el graficador); sin cambios de comportamiento.
- `MultivariateChart.contributions()` ahora valida explícitamente que la media y
  la covarianza de la etapa existan antes de usarlas, en vez de fallar más abajo
  con un error de numpy menos claro.

## [0.4.0] - etapas y Box-Cox en cartas multivariadas

### Añadido
- `stages` en `t2_chart`, `generalized_variance_chart`, `mewma_chart` y
  `mcusum_chart`: sin parámetros históricos, cada etapa reestima su media y
  covarianza; con parámetros históricos se usan los mismos en todas. MEWMA y
  MCUSUM reinician su acumulador al empezar cada etapa.
- `boxcox` en las mismas 4 cartas: transforma cada variable con su propio lambda
  (estimado por máxima verosimilitud) antes de calcular la carta.
- `MultivariateChart.stage_mean`, `.stage_cov`, `.stage_scale`: para que
  `contributions()` use la media/covarianza de la etapa del punto consultado.

## [0.3.0] - carta de zona y MCUSUM

### Añadido
- `zone_chart`: carta de zona (Davis, Homer y Woodall, 1990), puntaje acumulado
  con pesos 0-2-4-8 en vez de las pruebas de causas especiales.
- `mcusum_chart` y `mcusum_limit`: CUSUM multivariada de Crosier (1988), con el
  límite calculado por ARL mediante una cadena de Markov.

## [0.2.0] - cartas avanzadas y multivariadas

### Añadido
- Univariadas: `ma_chart` (media móvil), `zmr_chart` (Z-MR, corridas cortas),
  `imr_rs_chart` (I-MR-R/S, variación entre/dentro), `g_chart` y `t_chart`
  (eventos raros).
- Multivariadas: `t2_chart` (T² de Hotelling, Fase I/II, con
  `.contributions()`), `generalized_variance_chart` (|S|), `mewma_chart` y
  `mewma_limit` (límite por ARL vía cadena de Markov).

## [0.1.0] - primera versión

### Añadido
- Cartas de variables: I-MR, Xbar-R, Xbar-S.
- Cartas de atributos: P, NP, C, U, Laney P′, Laney U′.
- Cartas de tiempo ponderado: EWMA, CUSUM.
- Las 8 pruebas de causas especiales de Minitab, con parámetros ajustables.
- Capacidad del proceso: normal, no normal (9 distribuciones) y Box-Cox;
  `capability_sixpack`.
- `normality_test` (Anderson-Darling, Shapiro, D'Agostino), `probability_plot`.
- `pareto` / `plot_pareto`.
- Constantes SPC (`d2`, `d3`, `c4`, `c5`, `control_chart_constants`) calculadas
  por integración numérica para cualquier n ≥ 2, no solo tablas finitas.
