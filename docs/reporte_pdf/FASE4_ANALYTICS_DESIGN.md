# FASE4_ANALYTICS_DESIGN.md — Diseño Analítico por Módulo

**Fecha:** 2026-09-04
**Estado:** DISEÑO (sin implementar)
**Objetivo:** Transformar reportes de "tabla + KPIs" a "análisis operativo basado en datos reales"

---

## 0. PRINCIPIOS

1. **Cada módulo tiene un modelo analítico apropiado a su naturaleza.**
2. **No inventar indicadores.** Todo debe ser sustentable por datos reales.
3. **No inferir información que la BD no pueda sustentar.**
4. **Reproducibilidad:** toda métrica debe poder responder: ¿de dónde salió? ¿qué registros utilizó? ¿qué fórmula? ¿qué filtros?
5. **No mostrar secciones vacías.** Si no hay datos suficientes, la sección no aparece.
6. **Tipos nativos.** KPIs como `int/float/bool/datetime`, NO como strings formateados.
7. **Determinismo.** Sin IA generativa, sin especulación, sin conclusiones arbitrarias.

---

## 1. COMPONENTES REUTILIZABLES

### 1.1 Motor de Tendencias

**Entrada:** lista de registros, campo fecha, campo valor, granularidad (día/semana/mes).

**Proceso:**
1. Extraer `(fecha, valor)` de cada registro.
2. Parsear fechas a datetime.
3. Agrupar por granularidad (truncar fecha al inicio del período).
4. Agregar valores por grupo (SUM para numéricos, COUNT para registros).
5. Calcular variación absoluta: `actual - anterior`.
6. Calcular variación porcentual: `(actual - anterior) / anterior * 100` cuando `anterior != 0`.

**Salida:** lista de dicts ordenada cronológicamente:
```python
[
    {"periodo": "2026-01", "valor": 150, "variacion_abs": None, "variacion_pct": None},
    {"periodo": "2026-02", "valor": 180, "variacion_abs": 30, "variacion_pct": 20.0},
]
```

**Reglas:**
- Primer período: `variacion_abs = None`, `variacion_pct = None`.
- División por cero: si `anterior == 0` y `actual > 0`, `variacion_pct = None` (no infinito).
- Períodos sin datos: no se generan filas vacías; solo períodos con datos aparecen.
- Fechas inválidas: se excluyen del cálculo.

### 1.2 Motor de Rankings

**Entrada:** lista de registros, campo de agrupación, campo de ordenamiento, top_n.

**Proceso:**
1. Agrupar por campo de agrupación.
2. Agregar valores por grupo (SUM o COUNT según métrica).
3. Ordenar descendente.
4. Retornar top_n primeros.

**Salida:** lista de dicts:
```python
[
    {"item": "Patrocinador A", "valor": 150000, "posicion": 1},
    {"item": "Patrocinador B", "valor": 95000, "posicion": 2},
]
```

### 1.3 Motor de Distribuciones

**Entrada:** lista de registros, campo categórico.

**Proceso:**
1. Contar frecuencia de cada valor único.
2. Calcular porcentaje respecto al total.

**Salida:** lista de dicts:
```python
[
    {"categoria": "Vigente", "cantidad": 12, "porcentaje": 54.5},
    {"categoria": "Vencido", "cantidad": 6, "porcentaje": 27.3},
    {"categoria": "Borrador", "cantidad": 4, "porcentaje": 18.2},
]
```

### 1.4 Motor de Alertas

**Entrada:** lista de registros, regla (función booleana), severidad.

**Proceso:**
1. Evaluar regla contra cada registro.
2. Si la regla es verdadera, generar alerta.
3. Agregar registros que activaron la alerta como datos de respaldo.

**Salida:** lista de dicts:
```python
[
    {
        "id": "contrato_vencido",
        "modulo": "contratos",
        "severidad": "CRITICAL",
        "titulo": "Contratos vencidos",
        "descripcion": "6 contratos han superado su fecha de fin",
        "cantidad": 6,
        "datos": [{"nombre_empresa": "...", "fecha_fin": "...", "dias_vencido": 45}],
    }
]
```

**Severidades:** `INFO` (informativo), `WARNING` (requiere atención), `CRITICAL` (requiere acción inmediata).

**Umbrales configurables:** Cada regla puede recibir parámetros (ej. días para vencimiento próximo: 7, 30, 60, 90).

### 1.5 Motor de Comparativa de Períodos

**Entrada:** datos actuales, datos del período anterior (mismos KPIs).

**Proceso:**
1. Para cada métrica scalar, calcular variación.
2. `variacion = (actual - anterior) / anterior * 100` cuando `anterior != 0`.
3. Si `anterior == 0` y `actual > 0`: etiquetar como "Nuevo".
4. Si `anterior == 0` y `actual == 0`: etiquetar como "Sin cambio".

**Salida:** lista de dicts:
```python
[
    {"indicador": "Total contratos", "actual": 22, "anterior": 18, "variacion": 22.2},
    {"indicador": "Monto total", "actual": 500000, "anterior": 420000, "variacion": 19.0},
]
```

---

## 2. MODELO ANALÍTICO POR MÓDULO

### 2.1 GUIONES

**Naturaleza:** Operativo — gestión de shows programados.

**Preguntas que responde:**
- ¿Cuántos guiones hay por estado?
- ¿Cuánto tiempo total de show está programado?
- ¿Cuánto dura en promedio un guion?
- ¿Cuál es la relación Game/Pregame?
- ¿Cuántos guiones se crearon por período?

**Datos reales disponibles:**
- `guiones`: nombre, estado (borrador/publicado/en_vivo/finalizado), creado_en, inicio_show, tiempo_inning
- `guion_fechas`: fecha (programación)
- `elementos_guion`: tipo (pregame/game/postgame), duracion_estimada (segundos), encargado, estado (pendiente/en_curso/completado)

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_guiones | COUNT(*) | guiones | entero |
| borradores | COUNT WHERE estado='borrador' | guiones | entero |
| publicados | COUNT WHERE estado='publicado' | guiones | entero |
| en_vivo | COUNT WHERE estado='en_vivo' | guiones | entero |
| finalizados | COUNT WHERE estado='finalizado' | guiones | entero |
| tiempo_total_seg | SUM(duracion_estimada) | elementos_guion | entero |
| tiempo_promedio_seg | AVG(duracion_estimada) | elementos_guion | decimal |
| duracion_min_seg | MIN(duracion_estimada) | elementos_guion | entero |
| duracion_max_seg | MAX(duracion_estimada) | elementos_guion | entero |
| total_game | COUNT WHERE tipo='game' | elementos_guion | entero |
| total_pregame | COUNT WHERE tipo='pregame' | elementos_guion | entero |
| ratio_game_pregame | total_game / total_pregame | derivado | decimal |
| guiones_por_fecha | COUNT por fecha de programación | guion_fechas | tendencia |

**Tendencias con sentido:**
- Guiones creados por mes (creado_en)
- Shows programados por mes (guion_fechas.fecha)
- Duración total de shows por mes

**Distribuciones con sentido:**
- Por estado (borrador/publicado/en_vivo/finalizado)
- Por tipo de elemento (pregame/game/postgame) — a nivel de elementos

**Rankings con sentido:**
- Top encargados por cantidad de elementos asignados

**Alertas justificadas:**
- WARNING: Guiones publicados sin fecha de ejecución programada
- INFO: Guiones en estado borrador por más de X días (si创建_en disponível)

**NO se puede calcular (sin datos):**
- Eficiencia de guiones (no hay métrica de calidad)
- Comparación de duración real vs estimada (no hay campo duracion_real en elementos)
- Carga de trabajo por usuario (encargado es texto libre, no FK a usuarios)

**Gráficos útiles:**
- Barras: distribución por estado
- Líneas: guiones creados por mes
- Barras horizontales: relación Game/Pregame

---

### 2.2 INVENTARIO

**Naturaleza:** Activo fijo — composición, estado y valor del inventario.

**Preguntas que responde:**
- ¿Cuántos recursos hay y cuánto valen?
- ¿Cómo se distribuyen por tipo y estado?
- ¿Cuánto cuesta cada tipo de recurso?
- ¿Qué recursos se han adquirido por período?

**Datos reales disponibles:**
- `recursos`: nombre, tipo_id, estado_id, fecha_compra, costo
- `tipo_recurso`: nombre (8 tipos)
- `estado_recurso`: nombre (5 estados)
- `asignaciones_recursos`: recurso_id, usuario_id, fecha_asignacion, estado_asignacion_id

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_recursos | COUNT(*) | recursos | entero |
| costo_total | SUM(costo) | recursos | moneda |
| costo_promedio | AVG(costo) | recursos | moneda |
| costo_min | MIN(costo) | recursos | moneda |
| costo_max | MAX(costo) | recursos | moneda |
| recursos_por_tipo | COUNT por tipo_recurso.nombre | JOIN | distribución |
| recursos_por_estado | COUNT por estado_recurso.nombre | JOIN | distribución |
| valor_por_tipo | SUM(costo) por tipo | JOIN | distribución |
| adquisiciones_por_mes | COUNT por fecha_compra (mes) | recursos | tendencia |
| inversion_por_mes | SUM(costo) por fecha_compra (mes) | recursos | tendencia |

**Tendencias con sentido:**
- Adquisiciones por mes (fecha_compra)
- Inversión mensual en inventario (costo por mes)

**Distribuciones con sentido:**
- Por tipo de recurso (Equipo de PC, Video, Iluminación, etc.)
- Por estado (Disponible, Asignado, En Mantenimiento, Dañado, Baja)

**Rankings con sentido:**
- Top 5 tipos por valor total (costo)
- Top 5 recursos más costosos

**Alertas justificadas:**
- WARNING: Recursos en estado "Dañado" o "Baja" (requieren atención)
- INFO: Recursos asignados con devolución vencida (estado_asignacion = 3)
- WARNING: Tipo con más del 30% del inventario en "Dañado"

**NO se puede calcular (sin datos):**
- Depreciación (no hay campo de vida útil ni tasa de depreciación)
- Obsolescencia (no hay campo de antigüedad vs ciclo de vida)
- Rotación de inventario (no hay histórico de asignaciones lo suficientemente largo)
- Stock mínimo (no hay definición de nivel óptimo)

**Gráficos útiles:**
- Torta/donut: distribución por tipo
- Barras: distribución por estado
- Barras: valor por tipo
- Líneas: adquisiciones por mes

---

### 2.3 PREMIOS

**Naturaleza:** Logística — gestión de premios a patrocinadores.

**Preguntas que responde:**
- ¿Cuántos premios hay pendientes vs entregados?
- ¿Cuál es la tasa de entrega?
- ¿Qué patrocinadores tienen más premios?
- ¿Cuántos premios se han entregado por período?

**Datos reales disponibles:**
- `premios`: nombre, id_patrocinador, estado (pendiente/entregado), cantidad, cantidad_entregada, fecha_creacion, fecha_entrega

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_premios | COUNT(*) | premios | entero |
| total_cantidad | SUM(cantidad) | premios | entero |
| total_entregada | SUM(cantidad_entregada) | premios | entero |
| pendientes | COUNT WHERE estado='pendiente' | premios | entero |
| entregados | COUNT WHERE estado='entregado' | premios | entero |
| tasa_entrega_pct | (total_entregada / total_cantidad) * 100 | derivado | porcentaje |
| brecha | total_cantidad - total_entregada | derivado | entero |
| brecha_pct | (brecha / total_cantidad) * 100 | derivado | porcentaje |
| premios_por_patrocinador | COUNT por patrocinador | JOIN | distribución |
| entregas_por_mes | COUNT WHERE entregado por fecha_entrega (mes) | premios | tendencia |

**Tendencias con sentido:**
- Premios creados por mes (fecha_creacion)
- Premios entregados por mes (fecha_entrega)
- Evolución de la brecha (cantidad pendiente por mes)

**Distribuciones con sentido:**
- Por estado (pendiente/entregado)
- Por patrocinador

**Rankings con sentido:**
- Top 5 patrocinadores por cantidad de premios
- Top 5 patrocinadores por cantidad entregada

**Alertas justificadas:**
- WARNING: Premios con brecha > 50% (cantidad pendiente / cantidad total)
- WARNING: Premios creados hace más de 30 días sin entrega
- INFO: Patrocinador con más de 5 premios pendientes

**NO se puede calcular (sin datos):**
- Tiempo promedio de entrega (fecha_entrega puede ser NULL, fecha_creacion es date no datetime en algunos casos)
- Eficiencia de entrega por persona (entregado_por no está en REPORT_DEFINITIONS.fields)

**Gráficos útiles:**
- Barras: distribución por estado
- Torta: distribución por patrocinador
- Líneas: entregas por mes

---

### 2.4 CONTRATOS

**Naturaleza:** Comercial — uno de los módulos analíticos principales.

**Preguntas que responde:**
- ¿Cuántos contratos están vigentes, vencidos o en borrador?
- ¿Cuál es el monto total contratado?
- ¿Cuánto falta por pagar?
- ¿Qué patrocinadores tienen más contratos?
- ¿Qué contratos están por vencer?

**Datos reales disponibles:**
- `contrato`: id_patrocinador, fecha_inicio, fecha_fin, estado (0/1), estatus (Borrador/Vigente/Vencido), tipo (1=Bronce/2=Plata/3=Oro), monto_total

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_contratos | COUNT(*) | contrato | entero |
| vigentes | COUNT WHERE estatus='Vigente' | contrato | entero |
| vencidos | COUNT WHERE estatus='Vencido' | contrato | entero |
| borradores | COUNT WHERE estatus='Borrador' | contrato | entero |
| vigentes_pct | (vigentes / total) * 100 | derivado | porcentaje |
| monto_total | SUM(monto_total) | contrato | moneda |
| monto_promedio | AVG(monto_total) | contrato | moneda |
| monto_min | MIN(monto_total) | contrato | moneda |
| monto_max | MAX(monto_total) | contrato | moneda |
| monto_vigentes | SUM(monto_total) WHERE estatus='Vigente' | contrato | moneda |
| monto_vencidos | SUM(monto_total) WHERE estatus='Vencido' | contrato | moneda |
| duracion_promedio_dias | AVG(DATEDIFF(fecha_fin, fecha_inicio)) | contrato | decimal |
| contratos_por_tipo | COUNT por tipo (Bronce/Plata/Oro) | JOIN | distribución |
| contratos_por_estatus | COUNT por estatus | JOIN | distribución |
| contratos_por_patrocinador | COUNT por patrocinador | JOIN | distribución |
| monto_por_patrocinador | SUM(monto_total) por patrocinador | JOIN | distribución |
| monto_por_tipo | SUM(monto_total) por tipo | JOIN | distribución |
| contratos_por_mes_inicio | COUNT por fecha_inicio (mes) | contrato | tendencia |
| monto_por_mes_inicio | SUM(monto_total) por fecha_inicio (mes) | contrato | tendencia |

**Tendencias con sentido:**
- Contratos creados por mes (fecha_inicio)
- Monto contratado por mes (fecha_inicio)
- Distribución de montos por trimestre

**Distribuciones con sentido:**
- Por tipo (Bronce/Plata/Oro)
- Por estatus (Vigente/Vencido/Borrador)
- Por patrocinador (top 10)

**Rankings con sentido:**
- Top 5 patrocinadores por monto total
- Top 5 contratos por monto

**Alertas justificadas (determinísticas):**
- CRITICAL: Contratos vencidos (estatus='Vencido') — cantidad y monto afectado
- WARNING: Contratos por vencer en 7 días (DATEDIFF(fecha_fin, TODAY) <= 7 AND estatus='Vigente')
- WARNING: Contratos por vencer en 30 días
- WARNING: Contratos por vencer en 60 días
- WARNING: Contratos por vencer en 90 días
- INFO: Concentración de monto — 3 patrocinadores con > 60% del monto total
- WARNING: Contratos en borrador con más de 30 días desde fecha_inicio

**Umbrales configurables:**
```python
ALERTAS_CONTRATOS = {
    'vencimiento_proximo': [7, 30, 60, 90],  # días
    'concentracion_top_n': 3,                 # patrocinadores
    'concentracion_umbral_pct': 60,           # porcentaje del monto total
    'borrador_antiguedad_dias': 30,
}
```

**NO se puede calcular (sin datos):**
- Predictión financiera (no hay histórico suficiente para forecast)
- ROI por patrocinador (no hay métrica de retorno)
- Comparación monto contratado vs monto pagado (requiere JOIN con pagos — ver sección cross-module)

**Gráficos útiles:**
- Barras: distribución por tipo y por estatus
- Torta: concentración por patrocinador
- Líneas: contratos nuevos por mes
- Barras: monto por tipo

---

### 2.5 BALANCE / PAGOS

**Naturaleza:** Financiero — registro de pagos recibidos.

**Preguntas que responde:**
- ¿Cuántos pagos se han registrado?
- ¿Cuál es el monto total recibido?
- ¿Cómo se distribuyen por tipo de pago?
- ¿Qué contratos tienen más pagos?

**Datos reales disponibles:**
- `pagos`: id_contrato, monto, tipo_pago (Transferencia/Efectivo), referencia, fecha_pago, registrado_por

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_pagos | COUNT(*) | pagos | entero |
| monto_total | SUM(monto) | pagos | moneda |
| monto_promedio | AVG(monto) | pagos | moneda |
| monto_min | MIN(monto) | pagos | moneda |
| monto_max | MAX(monto) | pagos | moneda |
| pagos_por_tipo | COUNT por tipo_pago | pagos | distribución |
| monto_por_tipo | SUM(monto) por tipo_pago | pagos | distribución |
| pagos_por_mes | COUNT por fecha_pago (mes) | pagos | tendencia |
| monto_por_mes | SUM(monto) por fecha_pago (mes) | pagos | tendencia |
| pagos_por_patrocinador | COUNT por patrocinador (vía contrato) | JOIN | distribución |
| monto_por_patrocinador | SUM(monto) por patrocinador (vía contrato) | JOIN | distribución |
| top_contratos_por_pago | COUNT pagos por contrato, top N | JOIN | ranking |

**Tendencias con sentido:**
- Pagos registrados por mes (fecha_pago)
- Monto cobrado por mes (fecha_pago)
- Distribución mensual por tipo de pago

**Distribuciones con sentido:**
- Por tipo de pago (Transferencia/Efectivo)
- Por patrocinador

**Rankings con sentido:**
- Top 5 contratos por cantidad de pagos
- Top 5 contratos por monto total pagado
- Top 5 patrocinadores por monto pagado

**Alertas justificadas:**
- INFO: Mes con monto cobrado significativamente inferior al promedio ( > 2 desviaciones)
- INFO: Contrato con más del 20% del monto total pagado (concentración)

**NO se puede calcular (sin datos):**
- "Deuda" o "saldo pendiente" (no hay monto total del contrato vs monto pagado en la misma tabla; requiere JOIN cross-module)
- "Cobranza" (no hay concepto de mora o fecha límite de pago)
- Días promedio de cobro (no hay fecha de factura vs fecha de pago)

**Gráficos útiles:**
- Barras: pagos por tipo
- Líneas: monto cobrado por mes
- Torta: distribución por tipo de pago

---

### 2.6 TAREAS

**Naturaleza:** Operativo — gestión de trabajo asignado.

**Preguntas que responde:**
- ¿Cuántas tareas hay pendientes vs completadas?
- ¿Quién tiene más tareas asignadas?
- ¿Cuánto tiempo llevan pendientes las tareas?
- ¿Cuál es la tasa de completado?

**Datos reales disponibles:**
- `tareas`: Nombre_Tarea, Instruccion, id_usuario_creador, Estatus
- `tareas_asignadas`: id_tarea, id_usuario, Estado (Pendiente/En Progreso/Completada), fecha_asignacion_tarea

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_tareas | COUNT(*) | tareas_asignadas | entero |
| pendientes | COUNT WHERE Estado='Pendiente' | tareas_asignadas | entero |
| en_progreso | COUNT WHERE Estado='En Progreso' | tareas_asignadas | entero |
| completadas | COUNT WHERE Estado='Completada' | tareas_asignadas | entero |
| completadas_pct | (completadas / total) * 100 | derivado | porcentaje |
| pendientes_antiguedad_promedio | AVG(dias_desde_asignacion) WHERE Pendiente | derivado | decimal |
| pendientes_antiguedad_max | MAX(dias_desde_asignacion) WHERE Pendiente | derivado | entero |
| tareas_por_usuario | COUNT por usuario (asignado_a) | JOIN | distribución |
| tareas_por_estado | COUNT por Estado | tareas_asignadas | distribución |
| asignaciones_por_mes | COUNT por fecha_asignacion_tarea (mes) | tareas_asignadas | tendencia |
| completadas_por_mes | COUNT WHERE Completada por mes | tareas_asignadas | tendencia |

**Tendencias con sentido:**
- Tareas asignadas por mes
- Tareas completadas por mes
- Tasa de completado mensual

**Distribuciones con sentido:**
- Por estado (Pendiente/En Progreso/Completada)
- Por usuario asignado

**Rankings con sentido:**
- Top 5 usuarios por cantidad de tareas pendientes
- Top 5 usuarios por cantidad de tareas completadas

**Alertas justificadas:**
- WARNING: Tareas pendientes con más de 14 días desde asignación
- WARNING: Tareas pendientes con más de 30 días desde asignación
- WARNING: Usuario con más de 10 tareas pendientes simultáneamente

**NO se puede calcular (sin datos):**
- "Tareas vencidas" (NO existe fecha de vencimiento en la BD)
- Tiempo real de ejecución (no hay fecha de inicio ni fin de ejecución)
- Eficiencia por tarea (no hay métrica de calidad)

**Gráficos útiles:**
- Barras: distribución por estado
- Barras horizontales: tareas por usuario
- Líneas: asignaciones y completados por mes

---

### 2.7 PATROCINADORES

**Naturaleza:** Comercial — vista consolidada de relaciones comerciales.

**Preguntas que responde:**
- ¿Cuántos patrocinadores hay activos vs inactivos?
- ¿Cómo se distribuyen por tipo de contrato?
- ¿Qué patrocinadores tienen más actividad comercial?

**Datos reales disponibles:**
- `patrocinadores`: nombre_empresa, rif, tipo_contrato (1/2/3), telefono, email, estado (0/1), encargado_id

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_patrocinadores | COUNT(*) | patrocinadores | entero |
| activos | COUNT WHERE estado=1 | patrocinadores | entero |
| inactivos | COUNT WHERE estado=0 | patrocinadores | entero |
| activos_pct | (activos / total) * 100 | derivado | porcentaje |
| por_tipo | COUNT por tipo_contrato | patrocinadores | distribución |

**Tendencias con sentido:**
- Patrocinadores registrados por período (si se usa encargado_id o se infiere de actividad)

**Distribuciones con sentido:**
- Por tipo de contrato
- Por estado (activo/inactivo)

**Rankings con sentido:**
- Top patrocinadores por número de contratos (cross-module)
- Top patrocinadores por monto total contratado (cross-module)
- Top patrocinadores por premios (cross-module)

**Alertas justificadas:**
- INFO: Patrocinadores inactivos con contratos vigentes (inconsistencia)
- WARNING: Patrocinador con más del 30% del monto total (concentración de riesgo)

**Cross-module (requiere JOINs reales):**
```python
# Tabla de relación comercial por patrocinador
{
    "nombre_empresa": "...",
    "contratos_count": N,          # COUNT(contrato)
    "monto_total_contratado": X,   # SUM(contrato.monto_total)
    "pagos_count": N,              # COUNT(pagos vía contrato)
    "monto_total_pagado": X,       # SUM(pagos.monto vía contrato)
    "premios_count": N,            # COUNT(premios)
    "reels_count": N,              # COUNT(reels)
}
```

**NOTA:** Estos JOINs son posibles porque las FK existen en la BD:
- `contrato.id_patrocinador` → `patrocinadores.id_patrocinador`
- `premios.id_patrocinador` → `patrocinadores.id_patrocinador`
- `reels.id_patrocinador` → `patrocinadores.id_patrocinador`
- `pagos.id_contrato` → `contrato.id_contrato` (cadena: patrocinador → contrato → pagos)

**NO se puede calcular (sin datos):**
- ROI por patrocinador (no hay métrica de retorno sobre inversión)
- Satisfacción del patrocinador (no hay encuestas)
- Antigüedad del patrocinador (no hay campo fecha_registro en patrocinadores)

**Gráficos útiles:**
- Barras: distribución por tipo
- Donut: activos vs inactivos
- Tabla cruzada: patrocinadores × contratos × premios

---

### 2.8 USUARIOS

**Naturaleza:** Administrativo — composición del equipo.

**Preguntas que responde:**
- ¿Cuántos usuarios hay activos vs inactivos?
- ¿Cómo se distribuyen por rol y departamento?
- ¿Quiénes son los usuarios más activos en el sistema?

**Datos reales disponibles:**
- `seguridad.usuarios`: nombre, email, rol, departamento, activo, fecha_registro, ultimo_acceso
- `seguridad.sesiones_usuario`: usuario_id, inicio_sesion, fin_sesion, duracion_segundos

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_usuarios | COUNT(*) | usuarios | entero |
| activos | COUNT WHERE activo=1 | usuarios | entero |
| inactivos | COUNT WHERE activo=0 | usuarios | entero |
| por_rol | COUNT por rol | usuarios | distribución |
| por_departamento | COUNT por departamento | usuarios | distribución |
| duracion_sesion_promedio | AVG(duracion_segundos) | sesiones | decimal |
| usuarios_por_mes_registro | COUNT por fecha_registro (mes) | usuarios | tendencia |

**Tendencias con sentido:**
- Usuarios registrados por mes (fecha_registro)
- Actividad por usuario (desde bitácora — cross-module)

**Distribuciones con sentido:**
- Por rol (Superadmin/Administrador/Usuario)
- Por departamento

**Rankings con sentido:**
- Top 5 usuarios por actividad en bitácora (cross-module)
- Top 5 usuarios por sesiones registradas

**Alertas justificadas:**
- INFO: Usuarios activos sin sesión en los últimos 30 días (ultimo_acceso)

**NO se puede calcular (sin datos):**
- Productividad por usuario (no hay métrica de productividad)
- Horas trabajadas (sesiones no representan tiempo de trabajo completo)

**Gráficos útiles:**
- Barras: distribución por rol
- Torta: distribución por departamento
- Líneas: registros de usuarios por mes

---

### 2.9 MANTENIMIENTO

**Naturaleza:** Operativo — gestión de reparaciones y维护.

**Preguntas que responde:**
- ¿Cuántos recursos están en mantenimiento?
- ¿Cuánto tiempo promedio llevan en taller?
- ¿Qué recursos fallan más?
- ¿Cuántos recursos han sido dados de baja?

**Datos reales disponibles:**
- `mantenimientos`: recurso_id, usuario_id, estado (en_espera/en_reparacion/reparado/baja), fecha_ingreso, fecha_salida, diagnostico
- `historial_mantenimiento`: mantenimiento_id, usuario_id, accion, descripcion, creado_en
- `recursos`: nombre, tipo_id, estado_id

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_mantenimientos | COUNT(*) | mantenimientos | entero |
| en_espera | COUNT WHERE estado='en_espera' | mantenimientos | entero |
| en_reparacion | COUNT WHERE estado='en_reparacion' | mantenimientos | entero |
| reparados | COUNT WHERE estado='reparado' | mantenimientos | entero |
| dados_baja | COUNT WHERE estado='baja' | mantenimientos | entero |
| dias_en_taller_promedio | AVG(fecha_salida - fecha_ingreso) | mantenimientos | decimal |
| dias_en_taller_max | MAX(fecha_salida - fecha_ingreso) | mantenimientos | entero |
| dias_en_taller_min | MIN(fecha_salida - fecha_ingreso) | mantenimientos | entero |
| recursos_por_estado_mant | COUNT por estado | mantenimientos | distribución |
| mantenimientos_por_recurso | COUNT por recurso (recurso_nombre) | JOIN | ranking |
| mantenimientos_por_mes | COUNT por fecha_ingreso (mes) | mantenimientos | tendencia |

**Tendencias con sentido:**
- Mantenimientos ingresados por mes (fecha_ingreso)
- Reparaciones completadas por mes (fecha_salida)
- Tiempo promedio de reparación por mes

**Distribuciones con sentido:**
- Por estado (en_espera/en_reparacion/reparado/baja)
- Por tipo de recurso

**Rankings con sentido:**
- Top 5 recursos con más mantenimientos (recurrencia)
- Top 5 recursos con más días en taller (permanencia)

**Alertas justificadas:**
- CRITICAL: Recursos en "en_espera" por más de 7 días (sin atención)
- WARNING: Recursos en "en_reparacion" por más de 14 días (reparación prolongada)
- WARNING: Recursos con 3 o más mantenimientos (recurrencia — posible problema crónico)
- INFO: Recursos dados de baja este período

**Umbrales configurables:**
```python
ALERTAS_MANTENIMIENTO = {
    'en_espera_dias': 7,
    'en_reparacion_dias': 14,
    'recurrencia_umbral': 3,
}
```

**NO se puede calcular (sin datos):**
- Costo de reparación (no hay campo de costo en mantenimientos)
- Disponibilidad del recurso (no hay histórico de asignaciones vs mantenimiento)
- Tiempo de respuesta (no hay fecha de solicitud vs fecha de ingreso)

**Gráficos útiles:**
- Barras: distribución por estado
- Barras horizontales: top recursos por recurrencia
- Líneas: mantenimientos por mes

---

### 2.10 REELS

**Naturaleza:** Contenido — gestión de videos y reels.

**Preguntas que responde:**
- ¿Cuántos reels y videos hay?
- ¿Cuánta duración total de contenido hay?
- ¿Qué patrocinadores tienen más contenido?

**Datos reales disponibles:**
- `reels`: nombre, id_patrocinador, duracion_total (minutos), creado_en
- `videos`: nombre, duracion_segundos, orden, reel_id, id_patrocinador

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_reels | COUNT(*) | reels | entero |
| total_videos | COUNT(*) | videos | entero |
| duracion_total_seg | SUM(duracion_total * 60) | reels | entero |
| duracion_promedio_seg | AVG(duracion_total * 60) | reels | decimal |
| videos_por_reel_promedio | AVG(videos_count) | derivado | decimal |
| duracion_video_promedio | AVG(duracion_segundos) | videos | decimal |
| reels_por_patrocinador | COUNT por patrocinador | JOIN | distribución |
| videos_por_patrocinador | COUNT por patrocinador | JOIN | distribución |
| duracion_por_patrocinador | SUM por patrocinador | JOIN | distribución |
| reels_por_mes | COUNT por creado_en (mes) | reels | tendencia |

**Tendencias con sentido:**
- Reels creados por mes
- Videos creados por mes
- Duración total de contenido por mes

**Distribuciones con sentido:**
- Por patrocinador
- Por duración (rangos: <1min, 1-3min, 3-5min, >5min)

**Rankings con sentido:**
- Top 5 patrocinadores por cantidad de videos
- Top 5 patrocinadores por duración total de contenido
- Top 5 reels con más videos

**Alertas justificadas:**
- INFO: Reels con duración total > 10 minutos (contenido extenso)

**NO se puede calcular (sin datos):**
- Visualizaciones o engagement (no hay métricas de audiencia)
- Calidad del contenido (no hay métricas de calidad)

**Gráficos útiles:**
- Torta: distribución de reels por patrocinador
- Barras: top patrocinadores por duración
- Líneas: reels creados por mes

---

### 2.11 BITÁCORA

**Naturaleza:** Auditoría — actividad del sistema.

**Preguntas que responde:**
- ¿Qué módulos se usan más?
- ¿Quiénes son los usuarios más activos?
- ¿Qué tipos de acciones predominan?
- ¿Hay picos de actividad?

**Datos reales disponibles:**
- `actividad_usuario`: usuario_id, tipo_accion (create/update/delete), modulo, created_at, detalle
- `cambios_por_modulo`: actividad_id, tabla_afectada, campo, valor_anterior, valor_nuevo

| Métrica | Fórmula | Fuente | Tipo |
|---------|---------|--------|------|
| total_acciones | COUNT(*) | actividad_usuario | entero |
| creaciones | COUNT WHERE tipo_accion='create' | actividad_usuario | entero |
| ediciones | COUNT WHERE tipo_accion='update' | actividad_usuario | entero |
| eliminaciones | COUNT WHERE tipo_accion='delete' | actividad_usuario | entero |
| acciones_por_modulo | COUNT por modulo | actividad_usuario | distribución |
| acciones_por_usuario | COUNT por usuario | JOIN | distribución |
| acciones_por_tipo | COUNT por tipo_accion | actividad_usuario | distribución |
| acciones_por_mes | COUNT por created_at (mes) | actividad_usuario | tendencia |
| acciones_por_dia_semana | COUNT por DOW(created_at) | actividad_usuario | distribución |
| acciones_por_hora | COUNT por HOUR(created_at) | actividad_usuario | distribución |
| campos_modificados_mas | COUNT por campo | cambios_por_modulo | ranking |

**Tendencias con sentido:**
- Acciones por mes
- Acciones por día de la semana
- Acciones por hora del día

**Distribuciones con sentido:**
- Por módulo (guiones, inventario, etc.)
- Por tipo de acción (create/update/delete)
- Por usuario
- Por día de la semana
- Por hora del día

**Rankings con sentido:**
- Top 5 usuarios por actividad
- Top 5 módulos más utilizados
- Top 10 campos más modificados

**Alertas justificadas:**
- INFO: Día con actividad > 2 desviaciones estándar del promedio (pico estadístico — NO etiquetar como incidente)
- WARNING: Usuario con más de 100 eliminaciones en un período (patrón inusual — requiere verificación manual)
- INFO: Módulo sin actividad en 30 días (posible abandono)

**NO se puede calcular (sin datos):**
- "Incidentes de seguridad" (NO etiquetar picos automáticamente)
- Intentos de acceso no autorizado (no hay campo de éxito/fallo en actividad_usuario)
- Horas pico productivas (actividad ≠ productividad)

**Gráficos útiles:**
- Barras: acciones por módulo
- Torta: distribución por tipo de acción
- Líneas: actividad por mes
- Heatmap conceptual: actividad por hora × día de semana

---

## 3. ANÁLISIS CROSS-MODULE

### 3.1 Vista Comercial de Patrocinador

**Relaciones reales en BD:**
```
patrocinadores
  ├── contrato (1:N by id_patrocinador)
  │     └── pagos (1:N by id_contrato)
  ├── premios (1:N by id_patrocinador)
  └── reels (1:N by id_patrocinador)
```

**Métricas por patrocinador:**
```python
{
    "nombre_empresa": str,
    "estado": str,
    "contratos_count": int,
    "monto_total_contratado": float,    # SUM(contrato.monto_total)
    "pagos_count": int,                 # COUNT(pagos via contrato)
    "monto_total_pagado": float,        # SUM(pagos.monto via contrato)
    "premios_count": int,               # COUNT(premios)
    "premios_cantidad_total": int,      # SUM(premios.cantidad)
    "reels_count": int,                 # COUNT(reels)
}
```

**Posible solo con JOINs reales.** Todas las FK existen.

### 3.2 Inventario vs Mantenimiento

**Relación:** `mantenimientos.recurso_id` → `recursos.id`

**Métricas:**
```python
{
    "recurso_nombre": str,
    "tipo": str,
    "mantenimientos_count": int,        # historial de mantenimiento
    "dias_total_taller": int,           # suma de días en mantenimiento
    "estado_actual": str,               # estado actual del recurso
}
```

### 3.3 Tareas vs Usuarios vs Departamentos

**Relaciones:**
```
tareas_asignadas.id_usuario → usuarios.id
usuarios.departamento (texto libre)
```

**Métricas por departamento:**
```python
{
    "departamento": str,
    "usuarios_count": int,
    "tareas_pendientes": int,
    "tareas_completadas": int,
    "completadas_pct": float,
}
```

**NOTA:** `departamento` es texto libre en `usuarios`, NO FK. Los valores existentes son: Produccion, Tecnica, Comercial, Administracion, Operaciones, Medios, Palco de Operaciones.

---

## 4. CONTRATO DE DATOS

### 4.1 Estructura de resultado analítico

```python
analytics_result = {
    "modulo": str,
    "kpis": [
        {
            "key": str,
            "label": str,
            "value": int | float | bool,
            "unit": "count" | "currency" | "percent" | "seconds" | "days",
            "precision": int,  # decimales a mostrar
        }
    ],
    "metrics": [
        {
            "key": str,
            "label": str,
            "description": str,
            "formula": str,  # documentación de la fórmula
            "source_fields": [str],
            "value": int | float,
            "unit": str,
        }
    ],
    "distributions": [
        {
            "key": str,
            "label": str,
            "items": [
                {"categoria": str, "cantidad": int, "porcentaje": float}
            ]
        }
    ],
    "trends": [
        {
            "key": str,
            "label": str,
            "data": [
                {"periodo": str, "valor": float, "variacion_abs": float|None, "variacion_pct": float|None}
            ]
        }
    ],
    "rankings": [
        {
            "key": str,
            "label": str,
            "items": [
                {"item": str, "valor": float, "posicion": int}
            ]
        }
    ],
    "alerts": [
        {
            "id": str,
            "modulo": str,
            "severidad": "INFO" | "WARNING" | "CRITICAL",
            "titulo": str,
            "description": str,
            "cantidad": int,
            "datos": [dict],  # registros que activaron la alerta
        }
    ],
    "insights": [
        {
            "key": str,
            "text": str,  # "El 68% de los contratos corresponde a 3 patrocinadores"
            "severity": "INFO" | "WARNING",
        }
    ],
}
```

### 4.2 Reglas de vacío

- Si `kpis` está vacío: no renderizar sección de KPIs.
- Si `distributions` tiene items vacíos: no renderizar esa distribución.
- Si `trends` tiene < 2 períodos: no renderizar tendencia (no hay comparación posible).
- Si `alerts` está vacío: no renderizar sección de alertas.
- Si `rankings` está vacío: no renderizar ranking.
- Si `insights` está vacío: no renderizar insights.

---

## 5. INTEGRACIÓN CON REPORT_DEFINITIONS

Los placeholders `analytics` en `REPORT_DEFINITIONS` deben convertirse en:

```python
'analytics': {
    'tendencias': [
        {
            'key': 'creados_por_mes',
            'label': 'Guiones creados por mes',
            'date_field': 'creado_en',
            'value_field': None,  # COUNT
            'granularity': 'month',
        }
    ],
    'alertas': [
        {
            'id': 'guion_sin_fecha',
            'severity': 'WARNING',
            'title': 'Guiones sin fecha de ejecución',
            'condition': lambda g: g.get('fecha_ejecucion') == '--',
            'description': '{cantidad} guiones publicados sin fecha programada',
        }
    ],
    'rankings': [
        {
            'key': 'top_encargados',
            'label': 'Top encargados',
            'group_field': 'encargado',
            'value_field': None,  # COUNT
            'top_n': 5,
        }
    ],
    'distributions': [
        {
            'key': 'por_estado',
            'label': 'Distribución por estado',
            'field': 'estado',
        }
    ],
}
```

---

## 6. INTEGRACIÓN CON PDF

### 6.1 Estructura del PDF analítico

```
1. Encabezado (título, fecha, filtros)
2. KPIs principales (tarjetas)
3. Resumen ejecutivo (párrafo factual)
4. Tendencias (gráfico de líneas + tabla)
5. Distribuciones (barras horizontales + tabla)
6. Rankings (top N items)
7. Alertas (sección coloreada por severidad)
8. Insights (párrafos con reglas determinísticas)
9. Análisis cross-module (si aplica)
10. Detalle de registros (tabla configurable)
11. Footer (generado por, número de página)
```

### 6.2 Secciones condicionales

Cada sección solo aparece si tiene datos:
- Sin tendencias con 2+ períodos → sección omitida
- Sin distribuciones → sección omitida
- Sin rankings → sección omitida
- Sin alertas → sección omitida
- Sin insights → sección omitida

---

## 7. TESTS ANALÍTICOS

### 7.1 Por componente reutilizable

| Componente | Tests |
|------------|-------|
| Tendencias | datos vacíos, un período, dos períodos, división por cero, períodos sin datos, granularidad día/semana/mes |
| Rankings | top N, bottom N, empates, datos vacíos, un solo registro |
| Distribuciones | datos vacíos, una categoría, todas iguales, porcentaje exacto |
| Alertas | sin alertas, una alerta, múltiples alertas, umbrales configurables |
| Comparativa | mismo valor, aumento, disminución, de cero a positivo, de positivo a cero |

### 7.2 Por módulo

| Módulo | Tests |
|--------|-------|
| Guiones | métricas básicas, distribución por estado, tendencia por mes |
| Inventario | valor total, distribución por tipo, adquisiciones por mes |
| Premios | tasa de entrega, brecha, distribución por patrocinador |
| Contratos | alertas de vencimiento, concentración, métricas por tipo |
| Balance | monto total, distribución por tipo, tendencia mensual |
| Tareas | antigüedad de pendientes, distribución por usuario |
| Patrocinadores | métricas cross-module, concentración |
| Usuarios | distribución por rol/departamento |
| Mantenimiento | días en taller, alertas de permanencia |
| Reels | duración total, distribución por patrocinador |
| Bitácora | distribución por módulo, actividad por usuario |

### 7.3 Integración

- Cada módulo produce un `analytics_result` válido
- PDF se genera sin errores con datos reales
- PDF se genera sin errores con datos vacíos
- PDF se genera sin errores con un solo registro

---

## 8. MÓDULO → PREGUNTAS → MÉTRICAS → TENDENCIAS → RANKINGS → ALERTAS → GRÁFICOS → DATOS NECESARIOS → LIMITACIONES

| Módulo | Preguntas | Métricas | Tendencias | Rankings | Alertas | Gráficos | Datos necesarios | Limitaciones |
|--------|-----------|----------|------------|----------|---------|----------|-----------------|-------------|
| **Guiones** | Cuántos por estado, duración total, relación game/pregame | 14 métricas | Guiones/Shows por mes | Top encargados | Sin fecha, borradores antiguos | Barras estado, líneas creación, barras game/pregame | guiones + elementos_guion + guion_fechas | encargado es texto libre (no FK), sin duración real |
| **Inventario** | Cuántos, cuánto valen, composición | 10 métricas | Adquisiciones e inversión por mes | Top tipos por valor, top recursos costosos | Dañados, devoluciones vencidas, concentración | Torta tipo, barras estado, barras valor, líneas adquisiciones | recursos + tipo_recurso + estado_recurso | Sin depreciación, sin stock mínimo, sin rotación |
| **Premios** | Pendientes vs entregados, tasa entrega, patrocinadores | 11 métricas | Creaciones y entregas por mes | Top patrocinadores por cantidad | Brecha > 50%, sin entrega > 30 días | Barras estado, torta patrocinador, líneas entregas | premios + patrocinadores | Tiempo de entrega impreciso |
| **Contratos** | Vigentes/vencidos, monto total, concentración | 18 métricas | Nuevos contratos y monto por mes | Top patrocinadores por monto | Vencidos, vencimiento 7/30/60/90 días, concentración, borradores | Barras tipo/estatus, torta patrocinador, líneas creación, barras monto | contrato + patrocinadores | Sin predicción financiera, sin ROI |
| **Balance** | Pagos registrados, monto total, distribución | 12 métricas | Pagos y monto por mes | Top contratos por pagos, top patrocinadores | Mes inferior al promedio, concentración | Barras tipo, líneas monto, torta tipo | pagos + contrato + patrocinadores | Sin saldo pendiente, sin cobranza, sin días de cobro |
| **TareAs** | Pendientes vs completadas, quién tiene más, antigüedad | 11 métricas | Asignaciones y completados por mes | Top usuarios por pendientes | Pendientes > 14/30 días, usuario > 10 pendientes | Barras estado, barras horizontales usuarios, líneas | tareas_asignadas + usuarios | Sin fecha vencimiento, sin tiempo real ejecución |
| **Patrocinadores** | Activos/inactivos, composición, relación comercial | 5 + cross-module | Registro por período | Top por contratos/monto/premios/reels | Inactivos con contratos, concentración | Barras tipo, donut activos, tabla cruzada | patrocinadores + contrato + premios + reels + pagos | Sin ROI, sin satisfacción, sin antigüedad |
| **Usuarios** | Activos/inactivos, distribución, actividad | 7 métricas | Registros por mes | Top por actividad (bitácora) | Sin sesión > 30 días | Barras rol, torta departamento, líneas registros | usuarios + sesiones + bitácora | Sin productividad, sesiones ≠ horas trabajadas |
| **Mantenimiento** | En taller, tiempo promedio, recurrencia | 11 métricas | Ingresos y reparaciones por mes, tiempo promedio por mes | Top recursos por recurrencia/permanencia | En espera > 7 días, reparación > 14 días, recurrencia ≥ 3 | Barras estado, barras recurrencia, líneas | mantenimientos + recursos + historial | Sin costo reparación, sin disponibilidad |
| **Reels** | Cuántos, duración, patrocinadores | 11 métricas | Reels y videos por mes, duración por mes | Top patrocinadores por videos/duración | Reels > 10 min | Torta patrocinador, barras duración, líneas creación | reels + videos + patrocinadores | Sin visualizaciones, sin engagement |
| **BitáCora** | Qué módulos se usan, quiénes son activos, tipos de acción | 14 métricas | Acciones por mes/día/hora | Top usuarios, top módulos, top campos | Pico > 2σ, eliminaciones altas, módulo inactivo | Barras módulo, torta tipo, líneas actividad, heatmap conceptual | actividad_usuario + cambios_por_modulo + usuarios | Sin incidentes automáticos, actividad ≠ productividad |

---

## 9. ORDEN DE IMPLEMENTACIÓN (FASE 4B-4G)

1. **4B:** Motores reutilizables (tendencias, rankings, distribuciones, comparativa, alertas)
2. **4C:** Alertas determinísticas (contratos vencimiento, mantenimiento permanencia, tareas antigüedad)
3. **4D:** Implementación analítica por módulo (empezando por contratos como módulo principal)
4. **4E:** Integración PDF (nuevas secciones condicionales)
5. **4F:** Preview (KPIs + alertas + tendencias)
6. **4G:** Tests completas

---

**FIN DEL DISEÑO — Esperando revisión del usuario antes de implementar.**
