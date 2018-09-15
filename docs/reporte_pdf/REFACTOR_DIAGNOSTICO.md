# REFACTOR_DIAGNOSTICO.md — Fase 1: Diagnóstico

**Fecha:** 2026-09-04
**Estado:** Completado (sin modificar código)

---

## 1. ESTADO ACTUAL DE TESTS

```
226 passed, 2 warnings in 36.70s
```

Todos los tests pasan. No hay tests fallidos.

---

## 2. HALLAZGOS VALIDADOS CONTRA CÓDIGO REAL

### 2.1 DESFASES DE KEYS — CONFIRMADO

Comparación directa: qué key usa `CAMPOS_DISPONIBLES` vs qué key entrega `_datos_*()`:

| Módulo | Key en CAMPOS_DISPONIBLES | Key real en datos (después de _sanitizar) | ¿Funciona? |
|--------|--------------------------|------------------------------------------|------------|
| guiones | `nombre`, `game`, `pregame`, `fecha_ejecucion`, `estado`, `tiempo_total` | `nombre`, `game`, `pregame`, `fecha_ejecucion`, `estado`, `tiempo_total` | ✅ |
| inventario | `id`, `nombre`, `tipo_nombre`, `estado_nombre`, `fecha_compra`, `costo` | `id`, `nombre`, `tipo_nombre`, `estado_nombre`, `fecha_compra`, `costo` | ✅ |
| contratos | `nombre_empresa`, `tipo`, `estatus`, `fecha_inicio`, `fecha_fin`, `dias_restantes`, `monto_total` | `nombre_empresa`, `tipo`, `estatus`, `fecha_inicio`, `fecha_fin`, `dias_restantes`, `monto_total` | ✅ |
| balance | `nombre_patrocinador`, `tipo_pago`, `monto`, `referencia`, `fecha_pago` | `nombre_patrocinador`, `tipo_pago`, `monto`, `referencia`, `fecha_pago` | ✅ |
| patrocinadores | `nombre_empresa`, `rif`, `telefono`, `tipo_contrato`, `estado` | `nombre_empresa`, `rif`, `telefono`, `tipo_contrato`, `estado` | ✅ |
| **premios** | `patrocinador`, `total`, `entregados` | `patrocinador_nombre`, `cantidad`, `cantidad_entregada` | ❌ ROTO |
| **tareas** | `tarea`, `asignado`, `fecha` | `nombre_tarea`, `asignado_a`, `fecha_asignacion_tarea` | ❌ ROTO |
| **usuarios** | `depto`, `estado` | `departamento`, `activo` | ❌ ROTO |
| **mantenimiento** | `recurso`, `ingreso` | `recurso_nombre`, `fecha_ingreso` | ❌ ROTO |
| **reels** | `patrocinador`, `videos` | `patrocinado`, `videos_count` | ❌ ROTO |
| **bitacora** | `usuario`, `accion`, `fecha` | `usuario_nombre`, `tipo_accion`, `created_at` | ❌ ROTO |

**6 de 11 módulos tienen columnas dinámicas rotas.**

### 2.2 TRES DEFINICIONES DE COLUMNAS — CONFIRMADO

Ejemplo con **tareas**:

```python
# CAMPOS_DISPONIBLES (reportes_campos.py)
{'tarea': ..., 'asignado': ..., 'fecha': ...}

# COLUMNAS del generador (tareas_report.py)
[('Tarea', 'tarea', 150), ('Estado', 'estado', 65), ('Asignado a', 'asignado', 80), ('Fecha', 'fecha', 75)]

# COLUMNAS_PREVIEW (reportes_controller.py)
[{'key': 'nombre_tarea', ...}, {'key': 'asignado_a', ...}, {'key': 'fecha_asignacion_tarea', ...}]

# MODULE_CONFIG.columns (GestionReportes.js)
[{'key': 'nombre_tarea', ...}, {'key': 'asignado_a', ...}, {'key': 'fecha_asignacion_tarea', ...}]
```

Los 3 últimos coinciden entre sí pero NO con CAMPOS_DISPONIBLES ni COLUMNAS del generador.

### 2.3 REELS SPECIAL-CASE — CONFIRMADO

`ReelsReport` sobrescribe `generate()` completamente (108 líneas). Renderiza bloques `KeepTogether` por reel con tabla de videos embebida. No usa `_construir_tabla_simple`. Las columnas dinámicas NO aplican.

### 2.4 `_sanitizar_para_reporte()` TRANSFORMACIONES AD-HOC — CONFIRMADO

Líneas 93-131 de `reportes_data.py`:

- **reels:** agrega `patrocinado` (nombre resuelto), `duracion` (formateada)
- **premios:** agrega `patrocinador_nombre` (desde `id_patrocinador`)
- **bitacora:** agrega `usuario_nombre` (desde objeto `usuario`)
- **mantenimiento:** agrega `recurso_nombre` (desde objeto `recurso`)

### 2.5 KPIs COMO STRINGS — CONFIRMADO

Ejemplos en `_datos_*()`:
- `completadas_pct = f"{completadas * 100 // len(datos)}%"` (tareas, línea 505)
- `duracion_total = f"{duracion_total_min:.0f} min"` (reels, línea 657)
- `monto_total = f"${total:,.0f}"` (balance, línea 452)

Estos strings formateados se pasan como KPIs. `_resumen_ejecutivo()` intenta parsearlos con `float(str(actual).replace('$', '').replace(',', ''))` — frágil.

### 2.6 DUPLICACIÓN ENTRE GENERADORES — CONFIRMADO

Cada `*_report.py` define:
- `MODULO`, `TITULO` — únicos por módulo
- `COLUMNAS` — tuplas `(label, key, width)` con keys propias
- `_build_rows()` — formateo manual de cada celda
- `_post_table_sections()` — distribuciones

Pero `CAMPOS_DISPONIBLES` ya tiene label, type, width, order, groupable, sortable, aggregate para cada campo. Las `COLUMNAS` del generador son una copia parcial con keys potencialmente diferentes.

### 2.7 CAMPOS EN BD SIN EXPONER — CONFIRMADO

Revisando `estadio_db.sql` y los modelos:

| Tabla | Columnas sin reporte |
|-------|---------------------|
| `guiones` | `tiempo_inning`, `grupo_id`, `inicio_show` |
| `elementos_guion` | `contenido`, `hora`, `inning`, `medio_inning` |
| `pagos` | `hora_pago`, `Descripcion`, `fecha_registro`, `estado` |
| `recursos` | `descripcion`, `creado_en`, `modificado_en` |
| `mantenimientos` | `observaciones`, `creado_en`, `usuario_id`, `fecha_salida` |
| `patrocinadores` | `nombre_contacto`, `email`, `encargado_id` |
| `usuarios` | `cedula`, `telefono`, `fecha_registro`, `ultimo_acceso` |
| `premios` | `descripcion`, `foto`, `hora_creacion`, `entregado_por` |
| `tareas` | `Instruccion`, `id_usuario_creador` |

---

## 3. ANÁLISIS DE LO QUE SÍ FUNCIONA

| Componente | Estado |
|------------|--------|
| Filtros progresivos | ✅ Funcional (estado→patrocinador, depto→rol, etc.) |
| Whitelist server-side | ✅ Funcional |
| BaseReportGenerator | ✅ Extensible, limpio |
| Resumen ejecutivo | ✅ Factual, no inventa texto |
| Comparativa períodos | ✅ Funcional |
| Distribuciones | ✅ 10/11 módulos (falta balance, patrocinadores, usuarios — ya agregados) |
| Orientación auto | ✅ Landscape para 8+ columnas |
| Agrupación subtotales | ✅ Funcional |
| Tests | ✅ 226 pasan |

---

## 4. DIAGNÓSTICO DEL PROBLEMA CENTRAL

El usuario dice: **"No está haciendo los reportes pertinentes"**

### Causa raíz:
Los reportes actuales son **exportadores de datos crudos** con:
- Una tabla plana de registros
- KPIs simples (conteos, sumas)
- Distribuciones básicas (conteos por estado/tipo)

### Lo que falta:
1. **Análisis de tendencias** — evolución en el tiempo
2. **Alertas** — contratos por vencer, tareas atrasadas
3. **Concentración** — qué patrocinador/tipo/depto concentra más actividad
4. **Comparativas** — período anterior, variaciones
5. **Rankings** — top patrocinadores, top tareas, top recursos
6. **Gráficos** — barras, tortas, líneas de tendencia
7. **Vistas cross-module** — inventario asignado a guiones
8. **Reportes financieros** — flujo de caja, proyecciones
9. **Detalle selectivo** — elegir exactamente qué ver
10. **Reportes guardados** — plantillas reutilizables

---

## 5. PLAN DE CORRECCIÓN INMEDIATA (FASE 2)

### 5.1 Unificar keys de CAMPOS_DISPONIBLES

Usar las keys que realmente entrega `_sanitizar_para_reporte()`:

```python
# CAMPOS_DISPONIBLES correctos:
premios: patrocinador_nombre, cantidad, cantidad_entregada  # NO: patrocinador, total, entregados
tareas: nombre_tarea, asignado_a, fecha_asignacion_tarea     # NO: tarea, asignado, fecha
usuarios: departamento, activo                                # NO: depto, estado
mantenimiento: recurso_nombre, fecha_ingreso                 # NO: recurso, ingreso
reels: patrocinado, videos_count                             # NO: patrocinador, videos
bitacora: usuario_nombre, tipo_accion, created_at            # NO: usuario, accion, fecha
```

### 5.2 Unificar COLUMNAS de generadores

Cada generador debe usar las MISMAS keys que CAMPOS_DISPONIBLES.

### 5.3 Eliminar COLUMNAS_PREVIEW del controller

Usar CAMPOS_DISPONIBLES como fuente única.

### 5.4 KPIs como tipos nativos

Devolver `int`, `float`, `bool` — NO strings formateados.

---

## 6. ARCHIVOS QUE SE MODIFICARÁN EN FASE 2

| Archivo | Cambio |
|---------|--------|
| `app/helpers/reportes_campos.py` | Reescribir keys para 6 módulos |
| `app/helpers/reportes_data.py` | KPIs como tipos nativos |
| `app/helpers/generators/*_report.py` (6) | Unificar keys de COLUMNAS y _build_rows |
| `app/controller/reportes_controller.py` | Eliminar COLUMNAS_PREVIEW, usar CAMPOS_DISPONIBLES |
| `app/static/js/GestionReportes.js` | Coordinar con keys unificadas |

---

*Diagnóstico completado. Pendiente: FASE 2 — Estabilización.*
