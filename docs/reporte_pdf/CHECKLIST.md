# CHECKLIST - Motor de Reportes PDF Dinamico

**Referencia:** `docs/reporte_pdf/PLAN_IMPLEMENTACION.md`
**Ultima actualizacion:** 2026-09-02

---

## FASE 0: Skill reportes-pdf-dynamic
- [x] Crear `.opencode/skills/reportes-pdf-dynamic/SKILL.md`
- [x] Verificar que la skill es utilizable

---

## FASE 1: Limpieza del modulo
- [x] 1a: Eliminar `filtros_bitacora()` duplicada (reportes_controller.py ~L542-550)
- [x] 1b: Eliminar `_serializar_datos()` redundante (reportes_controller.py ~L508-522 + llamada L570)
- [x] 1c: Eliminar `COLUMNAS_PREVIEW` muerto en JS (dashboard.html L377 + GestionReportes.js L1)
- [x] 1d: Migrar resumen al constructor:
  - [x] Eliminar `resumen_report.py`
  - [x] Eliminar `_datos_resumen` de OBTENEDORES
  - [x] Eliminar `'resumen'` de generadores dict
  - [x] Eliminar `COLUMNAS_PREVIEW['resumen']`
  - [ ] Agregar categoria `resumen_general` en reportes_catalogo.py (PENDIENTE - requiere mas analisis)
  - [ ] Agregar queries de resumen en reportes_constructor.py (PENDIENTE)
  - [ ] Ajustar ReportesConstructor.js para resumen via wizard (PENDIENTE)
- [x] 1e: Reemplazar `__import__` lambdas con imports normales
- [x] VERIFICAR: 101 tests pasan

---

## FASE 2: Fundaciones del motor
- [x] 2a: Crear `app/helpers/reportes_campos.py`
  - [x] `CAMPOS_DISPONIBLES` (11 modulos, ~80 campos)
  - [x] `COLUMNAS_DEFAULT` (fallback por modulo)
  - [x] `FORMATTERS` (10 tipos)
  - [x] `CAMPOS_NUMERICOS` (set de tipos sumables)
- [x] 2b: Crear `tests/test_reportes_campos.py` (89 tests)
- [x] 2c: Crear endpoint `GET /reportes/campos/<modulo>`
- [x] VERIFICAR: tests pasan (190 total)

---

## FASE 3: Columnas dinamicas en BaseReportGenerator
- [x] 3a: Agregar metodos nuevos en base_report.py:
  - [x] `_obtener_columnas(opciones)`
  - [x] `_calcular_anchos(columnas, orientacion)`
  - [x] `_determinar_pagina(columnas, orientacion)`
  - [x] `_ajustar_estilo_segun_columnas(n)`
  - [x] `_formatear_celda(item, columna, tipo)`
  - [x] `_construir_tabla_simple(datos, columnas)`
  - [x] `_construir_tabla_agrupada(datos, columnas, campo)`
  - [x] `_calcular_subtotales(items, columnas)` (integrado en tabla_agrupada)
  - [x] `_post_table_sections(kpis, opciones)` hook
- [x] 3b: Modificar `generate()` para columnas dinamicas
- [x] 3c: Simplificar 10 generadores (generate → _post_table_sections):
  - [x] guiones_report.py
  - [x] inventario_report.py
  - [x] premios_report.py
  - [x] contratos_report.py
  - [x] balance_report.py
  - [x] tareas_report.py
  - [x] patrocinadores_report.py
  - [x] usuarios_report.py
  - [x] mantenimiento_report.py
  - [x] bitacora_report.py
  - [x] (reels_report.py MANTIENE su generate custom)
- [x] 3d: Crear `tests/test_reportes_pdf_dinamico.py` (21 tests)
- [x] VERIFICAR: 212 tests pasan

---

## FASE 4: Panel de campos en frontend
- [x] 4a: Agregar `#colPanel` en dashboard.html
- [x] 4b: Agregar funciones en GestionReportes.js:
  - [x] `cargarCampos(modulo)` — fetch desde `/reportes/campos/<modulo>`
  - [x] `renderCampos(modulo, campos)` — checkboxes con defaults
  - [x] `obtenerCamposSeleccionados()` — lee checks activos
  - [x] "Todas" / "Ninguna" buttons
- [x] 4c: Enviar `columnas_seleccionadas` en POST a `/reportes/generar`
- [x] 4d: Dropdowns orientacion/agrupar_por/ordenar_por
- [x] 4e: Validacion server-side contra CAMPOS_DISPONIBLES (whitelist)
- [x] 4f: Ordenamiento dinamico en BaseReportGenerator
- [ ] VERIFICAR: panel funciona, preview refleja cambios

---

## FASE 5: Analisis completo en PDFs
- [x] 5a: Resumen ejecutivo factual funciona (base_report._resumen_ejecutivo)
- [x] 5b: Distribuciones por modulo en _post_table_sections:
  - [x] contratos: tipo + estatus
  - [x] inventario: tipos + estados
  - [x] premios: estados
  - [x] tareas: estados
  - [x] mantenimiento: estados
  - [x] patrocinadores: activos/inactivos
  - [x] usuarios: activos/inactivos
  - [x] balance: tipos_pago
  - [x] reels: (layout custom, sin distribucion)
  - [x] bitacora: acciones + modulos
  - [x] guiones: estados
- [x] 5c: Top-N funciona (base_report._top_destacados)
- [x] 5d: Comparativa de periodos funciona (base_report._comparativa_periodos)
- [x] 5e: Opciones en frontend (resumen, comparar, top_n)
- [x] VERIFICAR: 211 tests pasan

---

## FASE 6: Manejo de muchos campos
- [x] 6a: Orientacion automatica funciona (8+ cols → landscape, >500px width)
- [x] 6b: Reduccion de fuente funciona (8-10 cols → 7pt, 11+ → 6pt)
- [x] 6c: Truncado inteligente funciona (_formatear_celda trunca por ancho de columna)
- [x] 6d: Aviso 15+ columnas aparece en frontend
- [x] VERIFICAR: 211 tests pasan

---

## FASE 7: Ordenamiento dinamico
- [ ] 7a: Extraer `orden_campo` + `orden_direccion` en generar()
- [ ] 7b: Validar contra CAMPOS_DISPONIBLES
- [ ] 7c: Aplicar `_ordenar_datos()` antes de generar
- [ ] 7d: Dropdown "Ordenar por" en frontend
- [ ] VERIFICAR: PDF refleja orden seleccionado

---

## FASE 8: Testing completo
- [x] 8a: Tests de regresion (10 modulos sin opciones) — TestOpcionales
- [x] 8b: Tests de columnas dinamicas (1, 5, 10, todas) — TestMultiplesColumnas
- [x] 8c: Tests de agrupacion + subtotales — TestAgrupacionSubtotales
- [x] 8d: Tests de orientacion auto — TestOrientacion
- [x] 8e: Tests de validacion de entradas — TestValidacion
- [x] 8f: Tests de ordenamiento — TestOrdenamiento
- [x] 8g: Tests de analisis completo (resumen, top-n, comparativa) — TestAnalisisCompleto
- [x] VERIFICAR: 226 tests pasan

---

## FASE 9: Documentacion
- [ ] 9a: Log de tiempos en generar()
- [ ] 9b: Actualizar `.opencode/reportes-context.md`
- [ ] 9c: Actualizar `CHECKLIST.md`
- [ ] 9d: Actualizar `AGENTS.md`
- [ ] VERIFICAR: documentacion refleja estado actual

---

## FASE 2: Estabilización (Refactor Radical)
- [x] Unificar keys en CAMPOS_DISPONIBLES (6 módulos: premios, tareas, usuarios, mantenimiento, reels, bitacora)
- [x] Unificar COLUMNAS en 5 generadores
- [x] KPIs como tipos nativos (no strings)
- [x] tests pasan: 226

---

## FASE 3: Motor Unificado (Refactor Radical)
- [x] 3a: Inventario de referencias (`FASE3_INVENTARIO_REFERENCIAS.md`)
- [x] 3b: Registro central `reportes_definition.py` (11 módulos)
- [x] 3c: Adaptadores (get_fields, get_columns_*, get_filters, get_kpi_cards, is_numeric, format_cell)
- [x] 3d: base_report.py migra a adaptadores
- [x] 3e: controller migra a adaptadores + nuevo endpoint `/definicion/<modulo>`
- [x] 3f: JS carga definiciones desde backend (`loadDefinition`, `mergeConfig`, `getConfig`)
- [x] 3g: 140 tests nuevos (`test_reportes_definition.py`)
- [x] 3h: Todos los tests pasan: 366
- [x] 3i: Documentación (`FASE3_RESULTADO.md`)

---

## ESTADO ACTUAL

**FASE 0-3 completadas (Refactor Radical)**
**Tests:** 366 passed (226 originales + 140 registro central)
**Archivos creados:** reportes_definition.py, test_reportes_definition.py, FASE3_INVENTARIO_REFERENCIAS.md, FASE3_RESULTADO.md, REFACTOR_DIAGNOSTICO.md, AUDITORIA_RADICAL.md
**Archivos modificados:** base_report.py, reportes_controller.py, GestionReportes.js, 5 generadores, reportes_campos.py, reportes_data.py
