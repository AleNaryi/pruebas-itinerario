# FASE3_INVENTARIO_REFERENCIAS.md — Inventario de referencias

**Fecha:** 2026-09-04
**Estado:** PASO 1 completado

---

## 1. FUENTES DE DEFINICIONES (4 duplicadas)

### 1.1 `CAMPOS_DISPONIBLES` — `app/helpers/reportes_campos.py:88`
**Estructura:** `{modulo: {key: {label, type, width, order, groupable, sortable, aggregate}}}`
**Consumidores:**
- `base_report.py:48-49` — `_obtener_columnas()` para columnas dinámicas
- `base_report.py:93-94` — `_obtener_tipo()` para tipo de campo
- `base_report.py:99-101` — `_es_numerico()` para aggregates
- `base_report.py:105-108` — `_formatear_celda()` para formato
- `reportes_controller.py:515-519` — endpoint `/campos/<modulo>` para frontend
- `reportes_controller.py:602-604` — whitelist server-side en `generar()`
- Tests: `test_reportes_campos.py`, `test_reportes_pdf_dinamico.py`

### 1.2 `COLUMNAS` — `app/helpers/generators/*_report.py` (11 archivos)
**Estructura:** `[(label, key, width), ...]`
**Consumidores:**
- `base_report.py:300-310` — `generate()` cuando NO hay `columnas_seleccionadas`
- Cada generador override: `guiones_report.py:9`, `inventario_report.py:9`, etc.
- Solo se usa como fallback cuando el usuario NO selecciona columnas

### 1.3 `COLUMNAS_PREVIEW` — `app/controller/reportes_controller.py:428`
**Estructura:** `{modulo: [{key, label}, ...]}`
**Consumidores:**
- `reportes_controller.py:538` — renderiza template preview
- `reportes_controller.py:554` — preview individual por módulo
- `reportes_controller.py:646` — preview en `/generar`

### 1.4 `MODULE_CONFIG.columns` — `app/static/js/GestionReportes.js:1`
**Estructura:** `{modulo: {columns: [{key, label}, ...], filters: [...], kpiCards: [...]}}`
**Consumidores:**
- `GestionReportes.js:384` — carga filtros del módulo
- `GestionReportes.js:698` — renderiza checkboxes de columnas
- `GestionReportes.js:714` — renderiza preview
- `GestionReportes.js:893` — renderiza KPI cards

---

## 2. FUENTES AUXILIARES

### 2.1 `COLUMNAS_DEFAULT` — `app/helpers/reportes_campos.py:182`
**Estructura:** `{modulo: [key, ...]}`
**Consumidores:**
- `reportes_controller.py:515,520` — endpoint `/campos/<modulo>` como defaults
- Tests: `test_reportes_campos.py:106-121`

### 2.2 `CAMPOS_NUMERICOS` — `app/helpers/reportes_campos.py:80`
**Estructura:** `{'entero', 'moneda', 'decimal', 'porcentaje'}`
**Consumidores:**
- `base_report.py:99-101` — `_es_numerico()`
- Tests: `test_reportes_campos.py:126-138`

### 2.3 `FORMATTERS` — `app/helpers/reportes_campos.py:66`
**Estructura:** `{type: callable}`
**Consumidores:**
- `base_report.py:105-108` — `_formatear_celda()`
- Tests: `test_reportes_campos.py:14-65`

### 2.4 `FILTROS_PERMITIDOS` — `app/controller/reportes_controller.py:46`
**Estructura:** `{modulo: set(keys)}`
**Consumidores:**
- `reportes_controller.py:64-68` — `_filtros_del_request()` whitelist server-side
- Solo controller, no se comparte

---

## 3. ENDPOINTS RELACIONADOS

| Endpoint | Método | Función |.consume |
|----------|--------|---------|---------|
| `/reportes/campos/<modulo>` | GET | `campos_modulo()` | CAMPOS_DISPONIBLES, COLUMNAS_DEFAULT |
| `/reportes/preview` | POST | `preview()` | COLUMNAS_PREVIEW, FILTROS_PERMITIDOS |
| `/reportes/generar` | POST | `generar()` | CAMPOS_DISPONIBLES (whitelist), COLUMNAS_PREVIEW |
| `/reportes/filtros/<modulo>` | GET | `filtros_modulo()` | FILTROS_PERMITIDOS |
| `/reportes/filtros-opciones/<modulo>` | GET | `filtros_opciones()` | Modelos directamente |

---

## 4. FLUJO ACTUAL (fragmentado)

```
Frontend (GestionReportes.js)
  MODULE_CONFIG.columns  ──────────────────────────>  checkboxes de columnas
  MODULE_CONFIG.filters  ──────────────────────────>  filtros UI
  
Backend (reportes_controller.py)
  FILTROS_PERMITIDOS     ──>  whitelist server-side
  COLUMNAS_PREVIEW       ──>  preview HTML
  CAMPOS_DISPONIBLES     ──>  whitelist columnas_seleccionadas
  
Generador PDF (base_report.py)
  CAMPOS_DISPONIBLES     ──>  columnas dinámicas, tipo, formato
  COLUMNAS (fallback)    ──>  cuando no hay columnas_seleccionadas
```

**Problema:** 4 definiciones paralelas, 3 de ellas manuales.

---

## 5. ARCHIVOS QUE CONSUMEN CADA DEFINICIÓN

| Archivo | Lee CAMPOS_DISPONIBLES | Lee COLUMNAS | Lee COLUMNAS_PREVIEW | Lee MODULE_CONFIG |
|---------|:---------------------:|:------------:|:--------------------:|:-----------------:|
| `base_report.py` | ✅ | ✅ (fallback) | ❌ | ❌ |
| `reportes_controller.py` | ✅ | ❌ | ✅ | ❌ |
| `GestionReportes.js` | ❌ | ❌ | ❌ | ✅ (definición propia) |
| `guiones_report.py` | ❌ | ✅ | ❌ | ❌ |
| `inventario_report.py` | ❌ | ✅ | ❌ | ❌ |
| `premios_report.py` | ❌ | ✅ | ❌ | ❌ |
| `contratos_report.py` | ❌ | ✅ | ❌ | ❌ |
| `balance_report.py` | ❌ | ✅ | ❌ | ❌ |
| `tareas_report.py` | ❌ | ✅ | ❌ | ❌ |
| `patrocinadores_report.py` | ❌ | ✅ | ❌ | ❌ |
| `usuarios_report.py` | ❌ | ✅ | ❌ | ❌ |
| `mantenimiento_report.py` | ❌ | ✅ | ❌ | ❌ |
| `reels_report.py` | ❌ | ✅ (vacío) | ❌ | ❌ |
| `bitacora_report.py` | ❌ | ✅ | ❌ | ❌ |
| `test_reportes_campos.py` | ✅ | ❌ | ❌ | ❌ |
| `test_reportes_pdf_dinamico.py` | ✅ | ❌ | ❌ | ❌ |

---

*Inventario completado. Siguiente: PASO 2 — Diseñar registro central.*
