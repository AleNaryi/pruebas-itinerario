# FASE4C_RESULTADO.md — Motor de Alertas Determinísticas

**Fecha:** 2026-09-04
**Estado:** COMPLETADA
**Tests:** 528 passed (476 existentes + 52 nuevos)

---

## 1. ARCHIVOS MODIFICADOS

| Archivo | Cambio |
|---------|--------|
| `app/helpers/reportes_analytics.py` | +350 líneas: evaluadores, evidencia, deduplicación, registro |
| `tests/test_reportes_analytics.py` | +380 líneas: 52 tests de alertas |

No se crearon archivos nuevos. Todo se agregó al módulo existente.

---

## 2. MODELO DE ALERTA

### 2.1 Alert (clase mejorada)

```python
Alert(
    id='date_expired_fecha_fin',
    module='contratos',
    rule='expiration',
    severity=Severity.CRITICAL,
    title='Fecha vencida: fecha_fin',
    description='6 contratos con fecha_fin vencido',
    value=6,           # valor evaluado
    threshold=0,       # umbral utilizado
    unit='count',      # unidad del valor
    affected_count=6,  # registros afectados
    evidence=AlertEvidence(...),
    data=[],           # backward compat
)
```

### 2.2 AlertEvidence

```python
AlertEvidence(
    affected_count=6,
    sample_records=[{'id': 1, 'dias_restantes': -5}, ...],  # max 10
    aggregate_value=75.5,   # opcional
    aggregate_field='monto_total',  # opcional
)
```

### 2.3 Campos de trazabilidad

| Campo | Propósito |
|-------|-----------|
| `id` | Identificador único de la regla |
| `rule` | Nombre de la regla evaluada |
| `value` | Valor calculado |
| `threshold` | Umbral utilizado |
| `unit` | Unidad del valor |
| `affected_count` | Cantidad de registros afectados |
| `evidence` | Evidencia estructurada |

---

## 3. EVALUADORES GENÉRICOS

### 3.1 Comparadores de campo

| Evaluador | Propósito | Inclusividad |
|-----------|-----------|-------------|
| `eval_field_threshold(field, 'gt', value)` | Mayor que | estricto: `>` |
| `eval_field_threshold(field, 'gte', value)` | Mayor o igual | inclusivo: `>=` |
| `eval_field_threshold(field, 'lt', value)` | Menor que | estricto: `<` |
| `eval_field_threshold(field, 'lte', value)` | Menor o igual | inclusivo: `<=` |
| `eval_field_threshold(field, 'eq', value)` | Igual | exacto: `==` |
| `eval_field_threshold(field, 'neq', value)` | Distinto | estricto: `!=` |

**Ejemplo:**
```python
ev = eval_field_threshold('dias_restantes', 'lte', 7, Severity.WARNING)
alerts = ev(records)  # evalúa cada registro
```

### 3.2 Conteo

```python
ev = eval_count_above(10, Severity.WARNING)
alerts = ev(records)  # True si len(records) > 10
```

### 3.3 Porcentaje

```python
ev = eval_percentage_above('completadas', 'total', 80, Severity.INFO)
alerts = ev(records)  # True si (sum(completadas)/sum(total))*100 > 80
```

### 3.4 Fechas

| Evaluador | Propósito |
|-----------|-----------|
| `eval_date_expired(date_field)` | Fecha < hoy |
| `eval_date_expiring(date_field, days)` | hoy <= fecha <= hoy+días |

### 3.5 Antigüedad

```python
ev = eval_age_above('fecha_asignacion', 14, Severity.WARNING)
# True si (hoy - fecha_asignacion).days > 14
# Agrega _age_days a cada registro afectado
```

### 3.6 Concentración

```python
ev = eval_concentration('patrocinador', 'monto', top_n=3, threshold_pct=60)
# True si sum(top 3) / sum(total) * 100 > 60
```

### 3.7 Rango

```python
ev = eval_range_outside('costo', min_val=10, max_val=1000)
# True si costo < 10 OR costo > 1000
```

### 3.8 Compuestos

| Compuesto | Lógica |
|-----------|--------|
| `eval_and(ev1, ev2, ...)` | TODOS deben activarse |
| `eval_or(ev1, ev2, ...)` | AL MENOS UNO debe activarse |

---

## 4. DEDUPLICACIÓN

```python
alerts = deduplicate_alerts(alerts)
```

- Clave: `(id, module, severity)`
- Si hay duplicados, conserva el de mayor `affected_count`
- No genera 50 alertas idénticas para la misma condición

---

## 5. REGISTRO DE REGLAS POR MÓDULO

```python
# Declarar reglas
register_alert_rules('contratos', [
    AlertRule('vencidos', 'contratos', 'Vencidos', '...', Severity.CRITICAL,
              eval_date_expired('fecha_fin')),
    AlertRule('por_vencer_30', 'contratos', 'Por vencer 30d', '...', Severity.WARNING,
              eval_date_expiring('fecha_fin', 30)),
])

# Evaluar
alerts = evaluate_module_alerts('contratos', records, today=datetime.now())
```

**Estado actual:** Infraestructura lista. Reglas por módulo se declararán en FASE 4D.

---

## 6. BOUNDARIES DOCUMENTADOS

### Inclusividad/Exclusividad

| Operador | Condición | Ejemplo (threshold=7) |
|----------|-----------|----------------------|
| `gt` | estricto | 8 > 7 → True, 7 > 7 → False |
| `gte` | inclusivo | 7 >= 7 → True, 6 >= 7 → False |
| `lt` | estricto | 6 < 7 → True, 7 < 7 → False |
| `lte` | inclusivo | 7 <= 7 → True, 8 <= 7 → False |

### Fechas

| Evaluador | Condición |
|-----------|-----------|
| `date_expired` | fecha < hoy (no incluye hoy) |
| `date_expiring(N)` | hoy <= fecha <= hoy+N (incluye ambos extremos) |
| `age_above(N)` | (hoy - fecha).days > N (estricto) |

### Porcentajes

| Evaluador | Condición |
|-----------|-----------|
| `percentage_above(P)` | (part/total)*100 > P (estricto) |

---

## 7. TESTS

### 7.1 Cobertura

| Componente | Tests | Casos |
|------------|-------|-------|
| `eval_field_threshold` | 9 | gt, lte, boundary, None, empty, eq, neq, invalid op |
| `eval_count_above` | 4 | triggered, not triggered, exact, empty |
| `eval_percentage_above` | 4 | triggered, not triggered, exact, zero denom |
| `eval_date_expired` | 3 | triggered, not triggered, invalid date |
| `eval_date_expiring` | 4 | triggered, not triggered, boundary today, boundary limit |
| `eval_age_above` | 3 | triggered, not triggered, adds age_days |
| `eval_concentration` | 3 | triggered, not triggered, empty |
| `eval_range_outside` | 5 | below, above, not triggered, only min, only max |
| `eval_and` | 2 | all triggered, partial |
| `eval_or` | 3 | one, both, none |
| `deduplicate_alerts` | 3 | no dups, dups, different modules |
| `AlertEvidence` | 2 | basic, with aggregate |
| `AlertRulesRegistry` | 2 | register+get, unknown module |
| `evaluate_module_alerts` | 2 | with rules, no rules |
| `Alert enhanced` | 3 | backward compat, new fields, rule field |
| `AlertThresholdGroup` | 1 | affected_count |
| **TOTAL** | **52** | |

### 7.2 Resultado

```
528 passed, 2 warnings in 61.04s
```

- 476 tests existentes: sin regresiones
- 52 tests nuevos: motor de alertas

---

## 8. EJEMPLOS DE EVALUACIÓN

### Contratos vencidos
```python
ev = eval_date_expired('fecha_fin', Severity.CRITICAL)
alerts = ev(records, today=datetime(2026, 9, 4))
# → Alert(id='date_expired_fecha_fin', value=6, affected_count=6)
```

### Contratos por vencer (30 días)
```python
ev = eval_date_expiring('fecha_fin', 30, Severity.WARNING)
alerts = ev(records, today=datetime(2026, 9, 4))
# → Alert(id='date_expiring_fecha_fin_30d', value=3, affected_count=3)
```

### Concentración de patrocinadores
```python
ev = eval_concentration('nombre_empresa', 'monto_total', top_n=3, threshold_pct=60)
alerts = ev(records)
# → Alert(id='concentration_nombre_empresa_3', value=72.5, unit='percent')
```

### Tareas antiguas
```python
ev = eval_age_above('fecha_asignacion', 14, Severity.WARNING)
alerts = ev(records, today=datetime(2026, 9, 4))
# → Alert con evidence.sample_records[0]['_age_days'] = 34
```

---

## 9. LO QUE NO SE HIZO

- ❌ No se activaron reglas específicas de módulos (FASE 4D)
- ❌ No se integró el PDF
- ❌ No se generaron mensajes de texto interpretativo
- ❌ No se tomaron decisiones "buena/mala" fuera de las reglas

---

## 10. PRÓXIMOS PASOS

1. **FASE 4D:** Implementar reglas de alerta por módulo (contratos, tareas, mantenimiento, etc.)
2. **FASE 4E:** Integración con PDF
3. **FASE 4F:** Preview

---

**FASE 4C COMPLETADA — Motor de alertas determinísticas listo para uso.**
