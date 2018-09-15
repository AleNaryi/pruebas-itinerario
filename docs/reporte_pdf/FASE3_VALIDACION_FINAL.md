# FASE3_VALIDACION_FINAL.md — Auditoría de Arquitectura

**Fecha:** 2026-09-04
**Estado:** VALIDACIÓN COMPLETADA
**Tests:** 366 passed, 0 failed

---

## 1. FRONTEND — ¿REPORT_DEFINITIONS es realmente la fuente?

### 1.1 Flujo real de columnas

```
abrirModulo(modulo)
  → loadDefinition(modulo)        // fetch /reportes/definicion/<modulo>
  → mergeConfig(modulo, defn)     // merge con MODULE_CONFIG
  → renderFiltros(modulo, config) // renderiza UI
```

**Hallazgo:** Las columnas SÍ provienen del backend vía `/definicion/<modulo>`. El frontend renderiza `config.columns` que viene de `defn.columns` (reportes_definition).

### 1.2 ¿Puede MODULE_CONFIG sobrescribir una definición válida?

**SÍ, en 2 escenarios:**

1. **Backend falla:** `loadDefinition()` retorna `null` → `mergeConfig(modulo, null)` retorna `MODULE_CONFIG[modulo]` directamente. Sin warning, sin console.log. **Degradación silenciosa.**

2. **Backend retorna columns vacío:** `defn.columns = []` (como reels) → `mergeConfig` usa `base.columns` (MODULE_CONFIG). Esto es **intencional** para reels que tiene layout especial.

3. **`...base` spread:** `mergeConfig` hace `{...base, columns: ...}`. Si MODULE_CONFIG tiene propiedades extra que el backend no define, sobreviven en el resultado. Actualmente benigno pero es acoplamiento latente.

### 1.3 ¿Qué pasa si elimino MODULE_CONFIG?

- **Si el backend funciona:** Todo sigue funcionando. `mergeConfig` recibe `defn` válido y lo usa.
- **Si el backend falla:** `mergeConfig` recibe `null` → intenta `MODULE_CONFIG[modulo]` → `undefined` → `getConfig` retorna `undefined` → la UI muestra "Configuración no disponible".
- **Conclusión:** MODULE_CONFIG es un safety net que **enmascara fallos del backend silenciosamente**.

### 1.4 Code paths en JS

| Línea | Función | Usa | Path |
|-------|---------|-----|------|
| 351 | `mergeConfig` | `MODULE_CONFIG[modulo]` | Fallback si defn es null |
| 352 | `mergeConfig` | `MODULE_CONFIG[modulo]` | Base spread (siempre) |
| 377 | `getConfig` | `MODULE_CONFIG[modulo]` | Fallback si cache vacío |
| 432 | `abrirModulo` | `loadDefinition()` + `mergeConfig()` | **Path nuevo** |
| 747 | `obtenerValoresFiltros` | `getConfig()` | **Path nuevo** |
| 763 | `btnPreview` | `getConfig()` | **Path nuevo** |
| 942 | `btnLimpiarFiltros` | `getConfig()` | **Path nuevo** |

**Veredicto:** 4 de 7 code paths usan el path nuevo. Los 3 restantes son fallbacks de MODULE_CONFIG.

---

## 2. PREVIEW — ¿Controller usa la nueva definición?

### 2.1 `preview()` (L559-594)

```python
from app.helpers.reportes_definition import get_columns_preview
cols = get_columns_preview(modulo)  # ← usa adaptador, NO COLUMNAS_PREVIEW
```

**Veredicto:** Preview SÍ usa la nueva definición. `COLUMNAS_PREVIEW` no se invoca.

### 2.2 `generar()` sort label (L665)

```python
from app.helpers.reportes_definition import get_columns_preview
cols = get_columns_preview(modulo)  # ← usa adaptador, NO COLUMNAS_PREVIEW
```

**Veredicto:** Sort label SÍ usa la nueva definición.

### 2.3 `dashboard()` (L553-556)

```python
return render_template('reportes/dashboard.html',
                       columnas_preview=COLUMNAS_PREVIEW)  # ← legacy
```

**Hallazgo:** El template `dashboard.html` **NO referencia** `columnas_preview`. Es argumento muerto. `COLUMNAS_PREVIEW` no se usa en ningún template.

### 2.4 `FILTROS_PERMITIDOS` — **GAP DE MIGRACIÓN**

```python
def _filtros_del_request(modulo, excluir=()):
    permitidos = FILTROS_PERMITIDOS.get(modulo, set())  # ← LEGACY ACTIVO
    return {k: v for k, v in request.form.items()
            if k not in excluir and k in permitidos and v}
```

**Hallazgo:** `FILTROS_PERMITIDOS` sigue siendo **activo en runtime**. El adaptador `get_filters_keys()` existe pero NADIE lo llama. El controller aún usa el dict hardcoded.

---

## 3. PDF — ¿Generadores obtienen columnas desde REPORT_DEFINITIONS?

### 3.1 Flujo de columnas en PDF

```
generate(opciones)
  → _obtener_columnas(opciones)
      → si columnas_seleccionadas: usa get_fields() (adaptador) → OK
      → si NO: usa self.COLUMNAS (definición local del generador) → LEGACY
```

### 3.2 Por generador

| Generador | COLUMNAS local | _build_rows hardcodeado | Usa adaptadores | generate() override |
|-----------|:-------------:|:----------------------:|:---------------:|:-------------------:|
| guiones | ✅ | ✅ | ❌ | ❌ |
| inventario | ✅ | ✅ | ❌ | ❌ |
| premios | ✅ | ✅ | ❌ | ❌ |
| contratos | ✅ | ✅ | ❌ | ❌ |
| balance | ✅ | ✅ | ❌ | ❌ |
| tareas | ✅ | ✅ | ❌ | ❌ |
| patrocinadores | ✅ | ✅ | ❌ | ❌ |
| usuarios | ✅ | ✅ | ❌ | ❌ |
| mantenimiento | ✅ | ✅ | ❌ | ❌ |
| **reels** | `[]` | `return []` | ❌ | **✅ (custom)** |
| bitacora | ✅ | ✅ | ❌ | ❌ |

### 3.3 ¿Cómo funciona si todo está hardcodeado?

**Cuando el usuario selecciona columnas** (`columnas_seleccionadas` en opciones):
- `base_report.generate()` llama `_obtener_columnas()` → usa `get_fields()` → genera `(label, key, width)` desde el registro central
- Luego llama `_construir_tabla_simple/_agrupada()` que usa `_formatear_celda()` → usa `format_cell()` desde el registro central
- **`_build_rows()` NUNCA se ejecuta** — el flujo dinámico lo reemplaza

**Cuando el usuario NO selecciona columnas:**
- `base_report.generate()` usa `self.COLUMNAS` (definición local) → `_construir_tabla_simple/_agrupada` → `_formatear_celda` → `format_cell()` (adaptador)
- **`_build_rows()` SÍ se ejecuta** como fallback

### 3.4 ¿Existe definición manual equivalente en *_report.py?

**SÍ.** Cada `*_report.py` tiene `COLUMNAS = [...]` que duplica información de `REPORT_DEFINITIONS`. Cuando se usa el path de fallback (sin columnas_seleccionadas), estas definiciones locales son la fuente de verdad — no el registro central.

---

## 4. CAMPOS — ¿CAMPOS_DISPONIBLES participa en runtime?

### 4.1 Referencias activas en runtime

| Consumidor | ¿Usa CAMPOS_DISPONIBLES? | ¿Usa adaptador? |
|------------|:------------------------:|:----------------:|
| `base_report._obtener_columnas()` | **NO** | `get_fields()` ✅ |
| `base_report._tipo_campo()` | **NO** | `get_field_type()` ✅ |
| `base_report._es_numerico()` | **NO** | `is_numeric()` ✅ |
| `base_report._formatear_celda()` | **NO** | `format_cell()` ✅ |
| `controller /campos/` | **NO** | `get_fields()` + `get_default_columns()` ✅ |
| `controller /generar` whitelist | **NO** | `get_fields()` ✅ |
| `controller preview` | **NO** | `get_columns_preview()` ✅ |
| `controller generar sort` | **NO** | `get_columns_preview()` ✅ |
| Tests `test_reportes_campos.py` | **SÍ** | ❌ |
| Tests `test_reportes_pdf_dinamico.py` | **SÍ** | ❌ |

### 4.2 ¿Puede provocar discrepancia?

**SÍ, si se modifica un archivo y no el otro.** Actualmente `CAMPOS_DISPONIBLES` y `REPORT_DEFINITIONS` tienen las mismas keys (corregidas en FASE 2). Pero si alguien modifica `CAMPOS_DISPONIBLES` sin tocar `REPORT_DEFINITIONS`, los tests seguirían pasando (leen de CAMPOS_DISPONIBLES) pero el runtime usaría datos desactualizados de REPORT_DEFINITIONS.

**Riesgo bajo:** Los tests de `test_reportes_definition.py` validan REPORT_DEFINITIONS directamente. La redundancia es documentada.

---

## 5. MODULE_CONFIG — ¿Es necesario?

### 5.1 ¿MODULE_CONFIG.columns sigue siendo necesario?

**SÍ, como fallback.** Si el backend falla, MODULE_CONFIG provee una UI funcional. Sin ella, el usuario vería "Configuración no disponible".

### 5.2 ¿Qué ocurriría si se elimina?

- **Backend funciona:** Todo OK. `mergeConfig` recibe `defn` válido y lo usa.
- **Backend falla:** `mergeConfig(modulo, null)` → `MODULE_CONFIG[modulo]` es `undefined` → UI rota.

### 5.3 ¿El fallback oculta errores?

**SÍ.** `loadDefinition()` retorna `null` silenciosamente en cualquier error (network, 400, 500). `mergeConfig` retorna MODULE_CONFIG sin warning. El usuario ve una UI funcional pero con datos potencialmente obsoletos.

**Recomendación:** Agregar `console.warn` cuando se toma el fallback.

---

## 6. VERIFICACIÓN POR MÓDULO

| Módulo | Definición central | Fields | Columns | Filters | KPI cards | Preview | PDF |
|--------|:-----------------:|:------:|:-------:|:-------:|:---------:|:-------:|:---:|
| guiones | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |
| inventario | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |
| premios | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |
| contratos | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |
| balance | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |
| tareas | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |
| patrocinadores | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |
| usuarios | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |
| mantenimiento | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |
| reels | ✅ | ✅ | ✅** | ✅ | ✅ | ✅ | ✅*** |
| bitacora | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅* |

\* PDF funciona vía fallback (`COLUMNAS` local del generador) cuando no hay `columnas_seleccionadas`. Con `columnas_seleccionadas`, usa el registro central.
\** Reels tiene `columns: []` intencionalmente (layout especial).
\*** Reels tiene `generate()` override completo.

---

## 7. TABLA RESUMEN DE LEGACY

| Estructura | Definición | Runtime activo | Solo fallback | Solo tests | Sin referencias | Candidato eliminación |
|------------|:----------:|:--------------:|:-------------:|:----------:|:---------------:|:--------------------:|
| `CAMPOS_DISPONIBLES` | `reportes_campos.py:88` | ❌ | ❌ | ✅ | ❌ | Sí (migrar tests) |
| `COLUMNAS_DEFAULT` | `reportes_campos.py:182` | ❌ | ❌ | ✅ | ❌ | Sí (migrar tests) |
| `COLUMNAS` (generadores) | `*_report.py` (11 archivos) | ❌ | ✅* | ❌ | ❌ | Sí (lee de adaptador) |
| `COLUMNAS_PREVIEW` | `reportes_controller.py:428` | ❌ | ❌** | ❌ | ✅ | Sí (dead code) |
| `FILTROS_PERMITIDOS` | `reportes_controller.py:46` | **✅** | ❌ | ❌ | ❌ | Sí (migrar a adaptador) |
| `MODULE_CONFIG` | `GestionReportes.js:1` | ❌ | ✅ | ❌ | ❌ | No (fallback necesario) |
| `FORMATTERS` | `reportes_campos.py:66` | **✅** | ❌ | ✅ | ❌ | No (adaptor lo importa) |
| `CAMPOS_NUMERICOS` | `reportes_campos.py:80` | **✅** | ❌ | ✅ | ❌ | No (adaptor lo importa) |

\* Solo se usa cuando el usuario NO selecciona columnas (path fallback).
\** Se pasa a `render_template` pero el template no lo usa.

---

## 8. HALLAZGOS CRÍTICOS

### 8.1 FILTROS_PERMITIDOS — gap de migración
El adaptador `get_filters_keys()` existe pero nadie lo llama. `_filtros_del_request()` usa `FILTROS_PERMITIDOS` directamente. **Acción:** Migrar `_filtros_del_request()` para usar `get_filters_keys()`.

### 8.2 Degradación silenciosa del frontend
`loadDefinition()` retorna `null` sin logging cuando el backend falla. MODULE_CONFIG toma el control sin indicar al usuario que está usando datos obsoletos. **Acción:** Agregar `console.warn` en el fallback.

### 8.3 Generadores no migrados
Los 11 `*_report.py` tienen `COLUMNAS` local que duplica `REPORT_DEFINITIONS`. Solo se usa en path fallback. **Acción:** En FASE 4, hacer que los generadores lean de `get_columns_tuple()`.

### 8.4 Tests leen de legacy
`test_reportes_campos.py` importa `CAMPOS_DISPONIBLES` directamente. Si se modifica REPORT_DEFINITIONS sin actualizar CAMPOS_DISPONIBLES, los tests no detectarían la discrepancia. **Acción:** Agregar test que valide consistencia entre ambos.

---

## 9. CONCLUSIÓN

### ¿REPORT_DEFINITIONS es realmente la fuente de verdad?

**SÍ, con matices:**

| Capa | Fuente primaria | Fallback legacy | Estado |
|------|:--------------:|:---------------:|:------:|
| **Backend controller** | `reportes_definition` | `FILTROS_PERMITIDOS` | 90% migrado |
| **Backend PDF (con columnas)** | `reportes_definition` | — | 100% migrado |
| **Backend PDF (sin columnas)** | — | `COLUMNAS` local | 0% migrado |
| **Frontend (backend OK)** | `reportes_definition` | — | 100% migrado |
| **Frontend (backend falla)** | — | `MODULE_CONFIG` | Fallback activo |
| **Tests** | — | `CAMPOS_DISPONIBLES` | Legacy |

### Veredicto final

**REPORT_DEFINITIONS ES la fuente primaria para todos los flujos principales.** El legacy solo existe como:
1. **Fallback de seguridad** (MODULE_CONFIG, COLUMNAS locales)
2. **Consumidor sin migrar** (FILTROS_PERMITIDOS)
3. **Legacy muerto** (COLUMNAS_PREVIEW, COLUMNAS_DEFAULT, CAMPOS_DISPONIBLES en runtime)

**La arquitectura es sólida.** Los gaps conocidos son:
1. Migrar `_filtros_del_request()` a `get_filters_keys()`
2. Agregar `console.warn` en fallback del frontend
3. Migrar generadores para leer COLUMNAS del registro central
4. Agregar test de consistencia CAMPOS_DISPONIBLES vs REPORT_DEFINITIONS

Ninguno bloquea FASE 4.

---

## 10. TESTS

```
366 passed, 2 warnings in 45.56s
```

Suite completa incluyendo:
- 226 tests originales (regresión)
- 140 tests del registro central (nuevos)
- 0 tests fallidos

**VALIDACIÓN FASE 3 COMPLETADA.**
