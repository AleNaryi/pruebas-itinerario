# FASE4D_RESULTADO.md — Analítica por Módulo

**Fecha:** 2026-09-04
**Estado:** COMPLETADA
**Tests:** 600 passed (528 existentes + 72 nuevos)

---

## 1. ARCHIVOS CREADOS

| Archivo | Líneas | Contenido |
|---------|--------|-----------|
| `app/helpers/reportes_module_analytics.py` | ~550 | 11 funciones de analítica por módulo + dispatcher |
| `tests/test_reportes_module_analytics.py` | ~400 | 72 tests (todos los módulos) |

---

## 2. MÉTRICAS POR MÓDULO

### 2.1 Contratos (10 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| vigentes | COUNT WHERE estatus='Vigente' | count |
| vencidos | COUNT WHERE estatus='Vencido' | count |
| borradores | COUNT WHERE estatus='Borrador' | count |
| vigentes_pct | vigentes / total * 100 | percent |
| monto_total | SUM(monto_total) | currency |
| monto_promedio | AVG(monto_total) | currency |
| monto_min | MIN(monto_total) | currency |
| monto_max | MAX(monto_total) | currency |
| monto_vigentes | SUM(monto_total) WHERE Vigente | currency |

**Distribuciones:** tipo, estatus, patrocinador
**Rankings:** Top 5 patrocinadores por monto
**Tendencias:** Contratos por mes de inicio
**Alertas:** vencidos (CRITICAL), ≤7d (CRITICAL), ≤30d (WARNING), ≤60d (WARNING), ≤90d (INFO)
**Insights:** Concentración top 3 patrocinadores

### 2.2 Balance (5 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total_pagos | COUNT(*) | count |
| monto_total | SUM(monto) | currency |
| monto_promedio | AVG(monto) | currency |
| monto_min | MIN(monto) | currency |
| monto_max | MAX(monto) | currency |

**Distribuciones:** tipo_pago, patrocinador
**Rankings:** Top 5 patrocinadores por monto, top 5 contratos por cantidad
**Tendencias:** Pagos por mes, monto por mes
**Insights:** Concentración top 1 patrocinador

### 2.3 Patrocinadores (4 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| activos | COUNT WHERE estado=1 | count |
| inactivos | total - activos | count |
| activos_pct | activos / total * 100 | percent |

**Distribuciones:** tipo_contrato
**Tendencias:** Distribución por tipo

### 2.4 Mantenimiento (8 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| en_espera | COUNT WHERE estado='en_espera' | count |
| en_reparacion | COUNT WHERE estado='en_reparacion' | count |
| reparados | COUNT WHERE estado='reparado' | count |
| dados_baja | COUNT WHERE estado='baja' | count |
| promedio_dias | AVG(dias_en_taller) | days |
| max_dias | MAX(dias_en_taller) | days |
| min_dias | MIN(dias_en_taller) | days |

**Distribuciones:** estado, recurso_nombre
**Rankings:** Top 5 recursos por cantidad, top 5 por días totales
**Tendencias:** Mantenimientos por mes
**Alertas:** Permanencia > 14 días (WARNING)

### 2.5 Tareas (5 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| pendientes | COUNT WHERE Estado='Pendiente' | count |
| en_progreso | COUNT WHERE Estado='En Progreso' | count |
| completadas | COUNT WHERE Estado='Completada' | count |
| completadas_pct | completadas / total * 100 | percent |

**Distribuciones:** estado, asignado_a
**Rankings:** Top 5 responsables con más pendientes
**Tendencias:** Asignaciones por mes
**Alertas:** Pendientes > 14 días (WARNING)

### 2.6 Premios (7 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| total_cantidad | SUM(cantidad) | count |
| total_entregada | SUM(cantidad_entregada) | count |
| pendientes | COUNT WHERE estado='pendiente' | count |
| entregados | COUNT WHERE estado='entregado' | count |
| tasa_entrega | total_entregada / total_cantidad * 100 | percent |
| brecha | total_cantidad - total_entregada | count |

**Distribuciones:** estado, patrocinador_nombre
**Rankings:** Top 5 patrocinadores por cantidad
**Tendencias:** Premios creados por mes
**Insights:** Tasa de entrega < 50%

### 2.7 Inventario (5 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| costo_total | SUM(costo) | currency |
| costo_promedio | AVG(costo) | currency |
| costo_min | MIN(costo) | currency |
| costo_max | MAX(costo) | currency |

**Distribuciones:** tipo_nombre, estado_nombre
**Rankings:** Top 5 tipos por valor total
**Tendencias:** Adquisiciones por mes, inversión por mes

### 2.8 Guiones (11 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| borradores | COUNT WHERE estado='borrador' | count |
| publicados | COUNT WHERE estado='publicado' | count |
| en_vivo | COUNT WHERE estado='en_vivo' | count |
| finalizados | COUNT WHERE estado='finalizado' | count |
| tiempo_total | SUM(tiempo_segundos) | seconds |
| tiempo_promedio | AVG(tiempo_segundos) | seconds |
| tiempo_min | MIN(tiempo_segundos) | seconds |
| tiempo_max | MAX(tiempo_segundos) | seconds |
| total_game | SUM(game) | count |
| total_pregame | SUM(pregame) | count |

**Distribuciones:** estado
**Tendencias:** Guiones creados por mes

### 2.9 Bitácora (4 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| creaciones | COUNT WHERE tipo_accion='create' | count |
| ediciones | COUNT WHERE tipo_accion='update' | count |
| eliminaciones | COUNT WHERE tipo_accion='delete' | count |

**Distribuciones:** tipo_accion, modulo, usuario_nombre
**Rankings:** Top 5 usuarios, top 5 módulos
**Tendencias:** Actividad por mes
**Insights:** Módulo dominante > 50%

### 2.10 Usuarios (4 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| activos | COUNT WHERE activo=1 | count |
| inactivos | total - activos | count |
| activos_pct | activos / total * 100 | percent |

**Distribuciones:** rol, departamento
**Tendencias:** Registros por mes

### 2.11 Reels (5 métricas)

| Métrica | Fórmula | Tipo |
|---------|---------|------|
| total | COUNT(*) | count |
| total_videos | SUM(videos_count) | count |
| duracion_total | SUM(duracion_total * 60) | seconds |
| duracion_promedio | AVG(duracion_total * 60) | seconds |
| videos_por_reel | total_videos / total | decimal |

**Distribuciones:** patrocinado
**Rankings:** Top 5 patrocinadores por reels
**Tendencias:** Reels creados por mes

---

## 3. ALERTAS POR MÓDULO

| Módulo | Alerta | Severidad | Condición |
|--------|--------|-----------|-----------|
| Contratos | Vencidos | CRITICAL | días_restantes < 0 |
| Contratos | Vencer 7d | CRITICAL | 0 ≤ días ≤ 7 |
| Contratos | Vencer 30d | WARNING | 0 < días ≤ 30 |
| Contratos | Vencer 60d | WARNING | 30 < días ≤ 60 |
| Contratos | Vencer 90d | INFO | 60 < días ≤ 90 |
| Mantenimiento | Prolongado | WARNING | días_en_taller > 14 |
| Tareas | Antiguas | WARNING | Pendiente > 14 días |

---

## 4. POLÍTICA DE DUPLICACIÓN DE ALERTAS

Para contratos con vencimiento escalonado:

- Contrato con 5 días → SOLO alerta `vencer_7d` (CRITICAL)
- Contrato con 20 días → SOLO alerta `vencer_30d` (WARNING)
- Contrato con 50 días → SOLO alerta `vencer_60d` (WARNING)

No se generan alertas simultáneas para la misma condición. Cada contrato cae en UN solo bucket.

---

## 5. INSIGHTS FACTUALES

| Módulo | Insight | Condición |
|--------|---------|-----------|
| Contratos | Concentración top 3 | top 3 > 60% del monto total |
| Balance | Concentración top 1 | top 1 > 40% del monto total |
| Premios | Baja entrega | tasa_entrega < 50% |
| Bitácora | Módulo dominante | un módulo > 50% de actividad |

---

## 6. LIMITACIONES DOCUMENTADAS

| Módulo | Limitación |
|--------|-----------|
| Guiones | encargado es texto libre (no FK a usuarios) |
| Inventario | Sin depreciación, rotación, stock mínimo |
| Premios | Tiempo de entrega impreciso (fecha_creacion es date) |
| Contratos | Sin predicción financiera, sin ROI |
| Balance | Sin saldo pendiente, sin cobranza |
| Tareas | Sin fecha de vencimiento |
| Patrocinadores | Sin ROI, sin satisfacción, sin antigüedad |
| Usuarios | Sin productividad, sesiones ≠ horas trabajadas |
| Mantenimiento | Sin costo reparación, sin disponibilidad |
| Reels | Sin visualizaciones, sin engagement |
| Bitácora | Sin incidentes automáticos |

---

## 7. RELACIONES CROSS-MODULE

| Relación | Estado |
|----------|--------|
| patrocinadores → contratos | FK existente, NO integrada en analytics |
| patrocinadores → premios | FK existente, NO integrada |
| patrocinadores → reels | FK existente, NO integrada |
| contrato → pagos | FK existente, NO integrada |
| usuarios → bitácora | FK existente, NO integrada |
| usuarios → tareas | FK existente, NO integrada |
| recursos → mantenimiento | FK existente, NO integrada |

**Nota:** Las relaciones cross-module se integrarán en FASE 4E cuando se conecte con el PDF.

---

## 8. TESTS

```
600 passed, 2 warnings in 61.25s
```

### Cobertura por módulo

| Módulo | Tests |
|--------|-------|
| Contratos | 14 |
| Balance | 8 |
| Patrocinadores | 5 |
| Mantenimiento | 7 |
| Tareas | 6 |
| Premios | 6 |
| Inventario | 6 |
| Guiones | 6 |
| Bitácora | 7 |
| Usuarios | 5 |
| Reels | 5 |
| Dispatcher | 3 |
| **TOTAL** | **72** |

---

## 9. ARCHIVOS MODIFICADOS

| Archivo | Cambio |
|---------|--------|
| `app/helpers/reportes_analytics.py` | `add_alert()` actualizado con nuevos campos |
| `app/helpers/reportes_module_analytics.py` | NUEVO: 11 funciones + dispatcher |
| `tests/test_reportes_module_analytics.py` | NUEVO: 72 tests |

---

**FASE 4D COMPLETADA — Analítica por módulo implementada.**
