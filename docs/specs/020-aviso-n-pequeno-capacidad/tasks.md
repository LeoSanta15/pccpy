# Tareas — 020 Aviso de pocas observaciones en el análisis de capacidad

Orden de ejecución. Cada tarea cita los requisitos que cubre. Los tests de una fase se escriben antes que su código y
deben fallar por el motivo esperado.

## Fase 0 — Tests que fallan

- [x] Test de S020-RF-01: aviso con n = 2, 5, 10 y 29; ninguno con 30, 100 y 200; mensaje con n y umbral (falla hoy: no hay aviso).
- [x] Test de S020-RF-02: los índices con n = 2, 5, 10, 29, 30 y 100 coinciden con los de hoy (valores fijados a mano o por cálculo aparte); con `simplefilter("ignore")` no se emite nada (pasa antes del código).
- [x] Test de S020-RF-03: sin límites no avisa; con `sigma_within=` sí; variación cero no duplica avisos.
- [x] Test de S020-RF-04: `capability_boxcox`, `capability_nonnormal`, `capability_sixpack` y `capability_analysis_summary` avisan una sola vez con n = 20.

## Fase 1 — Implementación

- [x] S020-RF-01: `_avisar_n_pequeno` y su llamada en `capability_analysis`.
- [x] S020-RF-02: comprobar que ningún resultado cambia.
- [x] S020-RF-03: casos sin aviso y sin duplicados.
- [x] S020-RF-04: el aviso en las demás funciones.
- [x] Revisar tests, ejemplos y documentación que usan muestras pequeñas (silenciar el aviso solo donde la muestra pequeña sea deliberada).

## Fase 2 — Verificación y cierre

- [x] Comprobación `capacidad-n-pequeno` en `run_validation()` (S020-RF-01).
- [x] Documentación, README (es/en), traducciones y CHANGELOG.
- [x] `make check` en verde.
- [x] Estado de la especificación → `implementada`.
