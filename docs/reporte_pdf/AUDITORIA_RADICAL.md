# REPORTE: Auditoría del Sistema de Reportes PDF — Itinerario

**Fecha:** 2026-09-04
**Propósito:** Documentar TODO el estado actual para que otra IA diseñe un cambio radical al módulo de reportes PDF.

---

## 1. CONTEXTO DEL SISTEMA

### Qué es Itinerario
Sistema web de gestión operativa del **Estadio Antonio Herrera Gutiérrez** (béisbol): guiones de shows en vivo, estado on-air, inventario, contratos/patrocinadores, premios, balance, tareas, mantenimiento, reels, usuarios/roles/permisos, bitácora, reportes PDF y chat asistente.

### Stack
- Python 3 + Flask 3, PyMySQL crudo (sin ORM), Flask-Login, Flask-SocketIO
- BD MySQL: `estadio_db` (negocio) + `seguridad` (usuarios)
- PDFs: reportlab (sin dependencias nuevas permitidas)
- Frontend: Jinja2 + vanilla JS (sin frameworks)

### Módulos con reportes (11)
guiones, inventario, premios, contratos, balance, tareas, patrocinadores, usuarios, mantenimiento, reels, bitácora

---

## 2. ARQUITECTURA ACTUAL DE REPORTES

### Dos flujos paralelos

```
FLUJO CLÁSICO (el que hay que arreglar):
  Frontend → POST /reportes/preview → POST /reportes/generar
  → controller → reportes_data.py → *_report.py → PDF

FLUJO CONSTRUCTOR (wizard visual):
  Frontend → POST /reportes/construir → POST /reportes/construir/exportar
  → controller → reportes_constructor.py → ConstructorReport → PDF
```

### Capas del flujo clásico

| Capa | Archivo | Función |
|------|---------|---------|
| Frontend | `GestionReportes.js` | MODULE_CONFIG (filtros, columnas, kpiCards), checkboxes de columnas, dropdowns |
| Template | `dashboard.html` | Card grid + panel filtros + panel columnas + preview |
| Controller | `reportes_controller.py` | Whitelist filtros, despacho a data, opciones PDF, endpoint `/campos/<modulo>` |
| Campos | `reportes_campos.py` | ~80 campos definidos, formateadores, defaults |
| Data | `reportes_data.py` | 11 funciones `_datos_*()` que retornan `(datos, kpis)` |
| Generadores | `*_report.py` (11 archivos) | MODULO, TITULO, COLUMNAS, `_build_rows()`, `_post_table_sections()` |
| Base | `base_report.py` | Motor: header, KPIs, tabla dinámica, agrupación, subtotales, distribuciones, footer |

---

## 3. MAPEO COMPLETO POR MÓDULO

### 3.1 GUIONES

**Tablas BD:** `guiones` (id, nombre, estado, inicio_show, creado_en, modificado_en, tiempo_inning, grupo_id, status), `elementos_guion` (guion_id, tipo, duracion_estimada, encargado), `guion_fechas` (guion_id, fecha)

**Datos que entrega `_datos_guiones()`:**
```python
{
    'nombre': str,
    'game': int,        # conteo elementos tipo 'game'
    'pregame': int,     # conteo elementos tipo 'pregame'
    'fecha_ejecucion': str,  # de guion_fechas
    'estado': str,
    'tiempo_total': str,     # formateado "Xh Ym"
    'tiempo_segundos': int,
    'encargado': str,
    'creado_en': str
}
```

**KPIs:** total, borradores, publicados, en_vivo, finalizados, tiempo_total, promedio_seg

**Distribución PDF:** Distribución por Estado

**CAMPOS_DISPONIBLES:** nombre, game, pregame, fecha_ejecucion, estado, tiempo_total, creado_en, encargado (8)

**Campos EN BD pero NO expuestos:** `tiempo_inning`, `grupo_id`, `inicio_show`, `elementos_guion.contenido`, `elementos_guion.hora`, `elementos_guion.inning`

---

### 3.2 INVENTARIO

**Tablas BD:** `recursos` (id, nombre, descripcion, tipo_id, estado_id, fecha_compra, costo, eliminado), `tipo_recurso`, `estado_recurso`

**Datos que entrega `_datos_inventario()`:**
```python
{
    'id': int,
    'nombre': str,
    'tipo_nombre': str,    # resuelto por JOIN
    'estado_nombre': str,  # resuelto por JOIN
    'fecha_compra': str,
    'costo': float,
    'descripcion': str
}
```

**KPIs:** total, costo_total, costo_promedio

**Distribuciones PDF:** tipos, estados

**CAMPOS_DISPONIBLES:** id, nombre, tipo_nombre, estado_nombre, fecha_compra, costo, descripcion (7)

**Campos EN BD pero NO expuestos:** `recursos.creado_en`, `recursos.modificado_en`

---

### 3.3 PREMIOS

**Tablas BD:** `premios` (id, id_patrocinador, nombre, descripcion, estado, fecha_creacion, fecha_entrega, entregado_por, hora_creacion, foto, cantidad, cantidad_entregada, estatus)

**Datos que entrega `_datos_premios()`:**
```python
{
    'nombre': str,
    'patrocinador_nombre': str,  # resuelto por _sanitizar
    'estado': str,               # 'Pendiente' o 'Entregado'
    'cantidad': int,
    'cantidad_entregada': int,
    'fecha_creacion': str,
    'fecha_entrega': str
}
```

**KPIs:** total, pendientes, entregados, tasa_entrega, por_patrocinador

**Distribución PDF:** Distribución por Estado

**CAMPOS_DISPONIBLES:** nombre, patrocinador, estado, total, entregados, fecha_creacion, fecha_entrega (7)

**⚠️ DESFASE:** CAMPOS usa key `patrocinador` pero dato real es `patrocinador_nombre`. CAMPOS usa `total` pero dato es `cantidad`. CAMPOS usa `entregados` pero dato es `cantidad_entregada`.

**Campos EN BD pero NO expuestos:** `descripcion`, `foto`, `hora_creacion`, `entregado_por`

---

### 3.4 CONTRATOS

**Tablas BD:** `contrato` (id_contrato, id_patrocinador, fecha_inicio, fecha_fin, estado, estatus, tipo, monto_total)

**Datos que entrega `_datos_contratos()`:**
```python
{
    'nombre_empresa': str,  # patrocinador resuelto
    'tipo': str,            # 'Bronce'/'Plata'/'Oro'
    'estatus': str,         # 'Vigente'/'Vencido'/'Borrador'
    'fecha_inicio': str,
    'fecha_fin': str,
    'dias_restantes': int,
    'monto_total': float
}
```

**KPIs:** total, vigentes, vencidos, borradores, bronce, plata, oro, monto_total, monto_promedio, monto_min, monto_max, vigentes_porcentaje, top_patrocinadores

**Distribuciones PDF:** tipo + estatus

**CAMPOS_DISPONIBLES:** nombre_empresa, tipo, estatus, fecha_inicio, fecha_fin, dias_restantes, monto_total (7)

**Este módulo NO tiene desfases de keys** — es el más limpio.

---

### 3.5 BALANCE (Pagos)

**Tablas BD:** `pagos` (id_pago, id_contrato, monto, tipo_pago, referencia, fecha_pago, hora_pago, registrado_por, Descripcion, fecha_registro, estado) + JOIN con `contrato` y `patrocinadores`

**Datos que entrega `_datos_balance()`:**
```python
{
    'id_pago': int,
    'id_contrato': int,
    'id_patrocinador': int,
    'monto': float,
    'tipo_pago': str,
    'referencia': str,
    'fecha_pago': str,
    'hora_pago': str,
    'descripcion': str,
    'fecha_registro': str,
    'nombre_patrocinador': str
}
```

**KPIs:** total_pagos, monto_total, promedio, monto_min, monto_max, tipos_pago

**Distribución PDF:** Distribución por Tipo de Pago

**CAMPOS_DISPONIBLES:** nombre_patrocinador, tipo_pago, monto, referencia, fecha_pago (5)

**Campos EN BD pero NO expuestos:** `hora_pago`, `Descripcion`, `fecha_registro`, `estado`

---

### 3.6 TAREAS

**Tablas BD:** `tareas` (id_tarea, Nombre_Tarea, Instruccion, id_usuario_creador, Estatus), `tareas_asignadas` (id_asignacion, id_tarea, id_usuario, Estado, fecha_asignacion_tarea, Estatus)

**Datos que entrega `_datos_tareas()`:**
```python
{
    'nombre_tarea': str,
    'estado': str,           # 'Pendiente'/'En Progreso'/'Completada'
    'asignado_a': str,       # nombre resuelto
    'fecha_asignacion_tarea': str
}
```

**KPIs:** total, pendientes, en_progreso, completadas, completadas_pct

**Distribución PDF:** Distribución por Estado

**CAMPOS_DISPONIBLES:** tarea, estado, asignado, fecha (4)

**⚠️ DESFASE GRAVE:** CAMPOS usa `tarea` pero dato es `nombre_tarea`. CAMPOS usa `asignado` pero dato es `asignado_a`. CAMPOS usa `fecha` pero dato es `fecha_asignacion_tarea`. **Las columnas dinámicas NO funcionan para este módulo.**

**Campos EN BD pero NO expuestos:** `tareas.Instruccion`, `tareas.id_usuario_creador`

---

### 3.7 PATROCINADORES

**Tablas BD:** `patrocinadores` (id_patrocinador, nombre_empresa, rif, tipo_contrato, nombre_contacto, telefono, email, estado, encargado_id)

**Datos que entrega `_datos_patrocinadores()`:**
```python
{
    'nombre_empresa': str,
    'rif': str,
    'telefono': str,
    'tipo_contrato': str,  # 'Vigente'/'Vencido'
    'estado': int          # 1/0
}
```

**KPIs:** total, activos, inactivos, por_tipo

**Distribución PDF:** Distribución por Estado (Activos/Inactivos)

**CAMPOS_DISPONIBLES:** nombre_empresa, rif, telefono, tipo_contrato, estado (5)

**Campos EN BD pero NO expuestos:** `nombre_contacto`, `email`, `encargado_id`

---

### 3.8 USUARIOS

**Tablas BD (seguridad):** `usuarios` (id, nombre, email, password_hash, cedula, rol, departamento, telefono, activo, fecha_registro, ultimo_acceso)

**Datos que entrega `_datos_usuarios()`:**
```python
{
    'nombre': str,
    'email': str,
    'rol': str,
    'departamento': str,
    'activo': int  # 1/0
}
```

**KPIs:** total, activos, inactivos, roles, departamentos

**Distribución PDF:** Distribución por Estado

**CAMPOS_DISPONIBLES:** nombre, email, rol, depto, estado (5)

**⚠️ DESFASE:** CAMPOS usa `depto` pero dato es `departamento`. CAMPOS usa `estado` pero dato es `activo`.

**Campos EN BD pero NO expuestos:** `cedula`, `telefono`, `fecha_registro`, `ultimo_acceso`

---

### 3.9 MANTENIMIENTO

**Tablas BD:** `mantenimientos` (id, recurso_id, usuario_id, estado, fecha_ingreso, fecha_salida, diagnostico, observaciones, creado_en), `recursos` (nombre via JOIN)

**Datos que entrega `_datos_mantenimiento()`:**
```python
{
    'recurso_nombre': str,
    'estado': str,
    'fecha_ingreso': str,
    'diagnostico': str,
    'dias_en_taller': int
}
```

**KPIs:** total, en_espera, en_reparacion, reparados, dados_baja, promedio_dias, top_recursos

**Distribución PDF:** Distribución por Estado

**CAMPOS_DISPONIBLES:** recurso, estado, ingreso, diagnostico, dias_en_taller (5)

**⚠️ DESFASE:** CAMPOS usa `recurso` pero dato es `recurso_nombre`. CAMPOS usa `ingreso` pero dato es `fecha_ingreso`.

**Campos EN BD pero NO expuestos:** `observaciones`, `creado_en`, `usuario_id`, `fecha_salida`

---

### 3.10 REELS

**Tablas BD:** `reels` (id, nombre, id_patrocinador, duracion_total, creado_en), `videos` (nombre, duracion_segundos, reel_id, id_patrocinador)

**Datos que entrega `_datos_reels()`:**
```python
{
    'nombre': str,
    'patrocinado': str,      # NO 'patrocinador'
    'videos_count': int,
    'duracion': str,          # formateada
    'creado_en': str
}
```

**KPIs:** total, total_videos, duracion_total, duracion_promedio

**Layout CUSTOM:** ReelsReport NO usa tabla genérica — renderiza cada reel como bloque KeepTogether con tabla de videos embebida.

**CAMPOS_DISPONIBLES:** nombre, patrocinador, videos, duracion_total, creado_en (5)

**⚠️ DESFASE:** CAMPOS usa `patrocinador` pero dato es `patrocinado`. CAMPOS usa `videos` pero dato es `videos_count`.

**Campos EN BD pero NO expuestos:** `videos.orden`, `videos.id_patrocinador`

---

### 3.11 BITÁCORA

**Tablas BD (seguridad):** `actividad_usuario` (id, sesion_id, usuario_id, tipo_accion, modulo, accion, detalle, pagina, ip_address, created_at) + JOIN con `usuarios`

**Datos que entrega `_datos_bitacora()`:**
```python
{
    'id': int,
    'usuario_nombre': str,
    'tipo_accion': str,
    'modulo': str,
    'accion': str,
    'created_at': str
}
```

**KPIs:** total, creaciones, ediciones, eliminaciones, modulos, top_usuarios

**Distribución PDF:** Distribución por Acción

**CAMPOS_DISPONIBLES:** id, usuario, accion, modulo, detalle, fecha (6)

**⚠️ DESFASE:** CAMPOS usa `usuario` pero dato es `usuario_nombre`. CAMPOS usa `accion` pero dato es `tipo_accion`. CAMPOS usa `fecha` pero dato es `created_at`.

---

## 4. HALLAZGOS CRÍTICOS

### 4.1 DESFASES DE KEYS (ROTO)

Las columnas dinámicas NO funcionan en 6 de 11 módulos porque `CAMPOS_DISPONIBLES` usa keys que no coinciden con los datos reales:

| Módulo | Key en CAMPOS | Key real en datos | Estado |
|--------|--------------|-------------------|--------|
| guiones | ✅ correcto | — | OK |
| inventario | ✅ correcto | — | OK |
| contratos | ✅ correcto | — | OK |
| balance | ✅ correcto | — | OK |
| patrocinadores | ✅ correcto | — | OK |
| **premios** | `patrocinador`, `total`, `entregados` | `patrocinador_nombre`, `cantidad`, `cantidad_entregada` | ROTO |
| **tareas** | `tarea`, `asignado`, `fecha` | `nombre_tarea`, `asignado_a`, `fecha_asignacion_tarea` | ROTO |
| **usuarios** | `depto`, `estado` | `departamento`, `activo` | ROTO |
| **mantenimiento** | `recurso`, `ingreso` | `recurso_nombre`, `fecha_ingreso` | ROTO |
| **reels** | `patrocinador`, `videos` | `patrocinado`, `videos_count` | ROTO |
| **bitacora** | `usuario`, `accion`, `fecha` | `usuario_nombre`, `tipo_accion`, `created_at` | ROTO |

### 4.2 TRES DEFINICIONES DE COLUMNAS (duplicación)

Cada módulo tiene 3-4 copias de sus columnas que no coinciden:

1. `CAMPOS_DISPONIBLES` en `reportes_campos.py` — keys inconsistentes
2. `COLUMNAS` en `*_report.py` — tuplas `(label, key, width)` con keys correctas
3. `COLUMNAS_PREVIEW` en `reportes_controller.py` — dict para preview HTML
4. `MODULE_CONFIG.columns` en `GestionReportes.js` — keys del frontend

### 4.3 REELS ES SPECIAL-CASE

`ReelsReport` sobrescribe `generate()` completamente. No usa `_construir_tabla_simple` ni columnas dinámicas. Layout: bloques KeepTogether por reel con tabla de videos.

### 4.4 `_sanitizar_para_reporte()` hace transformaciones ad-hoc

Agrega campos con nombres inconsistentes: `patrocinado` (no `patrocinador`), `patrocinador_nombre`, `usuario_nombre`, `recurso_nombre`. Convierte fechas a string con formato `%d/%m/%Y`.

### 4.5 KPIs como strings formateados

Varios KPIs vienen como `"$500,000"` o `"85%"` desde `_datos_*()`. `_resumen_ejecutivo()` intenta parsearlos para comparar, lo que puede fallar.

### 4.6 Constructor y Clásico son mundos separados

No comparten `CAMPOS_DISPONIBLES` ni `_datos_*()`. El constructor tiene SQL directo con su propio catálogo.

---

## 5. CAMPOS EN BD SIN MÓDULO DE REPORTE

| Tabla | Columnas no expuestas |
|-------|----------------------|
| `guiones` | `tiempo_inning`, `grupo_id`, `inicio_show` |
| `elementos_guion` | `contenido`, `hora`, `inning`, `medio_inning` |
| `contrato` | `estado` (numérico) |
| `pagos` | `hora_pago`, `Descripcion`, `fecha_registro`, `estado` |
| `recursos` | `descripcion`, `creado_en`, `modificado_en` |
| `mantenimientos` | `observaciones`, `creado_en`, `usuario_id`, `fecha_salida` |
| `patrocinadores` | `nombre_contacto`, `email`, `encargado_id` |
| `usuarios` | `cedula`, `telefono`, `fecha_registro`, `ultimo_acceso` |
| `premios` | `descripcion`, `foto`, `hora_creacion`, `entregado_por` |
| `tareas` | `Instruccion`, `id_usuario_creador` |
| `videos` | `orden`, `id_patrocinador` |
| `asignaciones_recursos` | tabla completa sin reporte |
| `historial_mantenimiento` | tabla completa sin reporte |
| `departamentos` | tabla completa sin reporte |

---

## 6. QUÉ SÍ FUNCIONA BIEN

- Filtros progresivos (estado → patrocinador, departamento → rol)
- Whitelist server-side de filtros y opciones
- BaseReportGenerator extensible y limpio
- Resumen ejecutivo factual (no inventa texto)
- Comparativa de períodos funcional
- Distribuciones por módulo
- Validación de columnas inválidas
- Orientación automática (landscape para 8+ columnas)
- Agrupación con subtotales
- Suite de tests: 226 pasan

---

## 7. LO QUE EL USUARIODice QUE ESTÁ MAL

> "No está haciendo los reportes pertinentes"

Esto significa que los PDFs generados NO muestran la información que el operador del estadio necesita para tomar decisiones. Los reportes actuales son básicamente tablas de datos crudos con KPIs simples. Falta:

1. **Análisis de tendencias** — cómo cambian los contratos/pagos/inventario en el tiempo
2. **Alertas inteligentes** — contratos por vencer, tareas atrasadas, inventario bajo
3. **Vistas por patrocinador** — resumen consolidado de todo lo que involucra a cada patrocinador
4. **Reportes operativos** — qué pasó anoche (guiones ejecutados, problemas,tiempos)
5. **Reportes financieros** — flujo de caja, proyecciones, comparativas mensuales/anuales
6. **Cross-module** — inventario asignado a guiones, tareas por departamento con métricas
7. **Gráficos visuales** — el PDF actual solo tiene tablas y texto, necesita charts
8. **Exportación selectiva** — poder elegir EXACTAMENTE qué columns y en qué orden
9. **Reportes guardados** — plantillas reutilizables
10. **Programación** — reportes automáticos por email

---

## 8. ARCHIVOS CLAVE PARA EL NUEVO DISEÑO

| Archivo | Por qué importa |
|---------|-----------------|
| `app/helpers/reportes_campos.py` | Definición de campos — HAY QUE REESCRIBIR con keys correctas |
| `app/helpers/reportes_data.py` | Datos y KPIs — HAY QUE EXTENDER con más análisis |
| `app/helpers/generators/base_report.py` | Motor PDF — HAY QUE MEJORAR con gráficos y layouts |
| `app/helpers/generators/*_report.py` (11) | Generadores — HAY QUE REESCRIBIR con análisis real |
| `app/controller/reportes_controller.py` | Controller — HAY QUE SIMPLIFICAR |
| `app/static/js/GestionReportes.js` | Frontend — HAY QUE MEJORAR UX |
| `app/view/reportes/dashboard.html` | Template — HAY QUE DISEÑAR mejor |
| `app/model/*.py` (12 modelos) | Modelos — contienen la lógica de negocio real |
| `estadio_db.sql` | Esquema BD — fuente de verdad de qué datos existen |
| `docs/reporte_pdf/` (14 archivos) | Documentación actual del sistema |

---

## 9. RESTRICCIONES

1. **NO cambiar la apariencia visual actual** del dashboard (solo interno)
2. **NO agregar dependencias nuevas** — solo reportlab (ya instalado)
3. **NO tocar backend/API/modelos/DB** para mejoras de vista/UX
4. **Mantener MVT** — Flask controller + Python helpers + Jinja2 templates
5. **Mantener compatibilidad** con el flujo del constructor (no romperlo)
6. **Tests corren contra BDs de test** (`*_test`), nunca contra las reales
7. **UI en español** (así está todo el proyecto)

---

*Este reporte fue generado el 2026-09-04 por auditoría del código fuente.*
