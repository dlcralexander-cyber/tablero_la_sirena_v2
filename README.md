# Tablero de gestión de inventarios · Corporación La Sirena S.A.C. (CD Lurín) · versión 2

GEESOP 2026-2 · Equipo 8 · Analítica de Operaciones y Dashboards

Tablero en Python (Streamlit + Plotly) que compara la situación actual (As-Is) con la propuesta (To-Be)
del objetivo general, los 5 objetivos específicos y el flujo de caja del proyecto.

## Cómo ejecutarlo

Windows: doble clic en `ejecutar_tablero.bat`.

Manual (desde esta carpeta):

```bash
python -m pip install -r requirements.txt
python -m streamlit run app_streamlit.py     # se abre en http://localhost:8501
```

## Cómo publicarlo (Streamlit Community Cloud)

Reemplazar en el repositorio de GitHub los archivos de la versión anterior por los de esta carpeta
(incluida la carpeta oculta `.streamlit`) y borrar `app_dash.py` y `nucleo/graficos.py`, que ya no se usan.
Streamlit Cloud vuelve a desplegar solo, en el mismo enlace.

## Pestañas

| Pestaña | Contenido |
|---|---|
| Resumen general | Índice de vejez As-Is vs To-Be y su composición, mejora de cada objetivo, tarjetas de los 5 objetivos, evaluación económica y recomendaciones |
| OE1 · Kanban | Días de inventario por producto, tarjetas Kanban, parámetros SS / ROP / EOQ recalculables y recomendaciones |
| OE2 · FEFO | Índice de vencido mes a mes (2025 vs 2026), adopción del FEFO por semana, beneficio / costo |
| OE3 · ABC y antigüedad | Días sin movimiento por producto con umbral editable, % sin rotación y estrategias |
| OE4 · Distribución SLP | Análisis P-Q con cortes editables, índice de dañado e indicadores del layout |
| OE5 · Exactitud (ERI) | ERI semanal, ERI por clase y causas de las diferencias |
| Flujo de caja | Flujo de caja económico a 5 años, VAN, TIR, B/C, PRC con semáforo, sensibilidad del VAN y supuestos editables (incluido el COK con CAPM) |
| Indicadores operativos | OEE logístico, semáforo Kanban, stock diario y lotes por vencer (datos simulados) |

## Características

- Pestañas arriba, colores de la empresa y tarjetas con íconos por objetivo.
- Mismos colores en todos los gráficos: gris = As-Is, azul = To-Be, línea roja punteada = meta.
- Cada gráfico tiene un recuadro **Cómo leer este gráfico** para que cualquier persona lo entienda.
- **Ajustar supuestos** en cada pestaña: al cambiar un dato todo se recalcula. El ahorro del Kanban (OE1)
  alimenta el flujo de caja. Botones para restaurar los valores del Excel.
- Recomendaciones que cambian según los resultados.
- Validaciones: los campos no aceptan valores que rompan los cálculos (por ejemplo, demanda o costo en cero).
- Botón **Descargar resumen (Excel)** con el cuadro de objetivos, el flujo de caja y los indicadores.

## Archivos

| Archivo | Qué hace |
|---|---|
| `app_streamlit.py` | La aplicación (interfaz, gráficos y recomendaciones) |
| `nucleo/kpis.py` | Carga de datos e indicadores del diagnóstico y de los objetivos |
| `nucleo/kanban.py` | Modelo del OE1: SS, ROP, EOQ, lote Q, tarjetas y días de inventario |
| `nucleo/finanzas.py` | Flujo de caja, COK (CAPM), VAN, TIR, B/C, PRC y semáforo financiero |
| `data/` | Datos extraídos del Excel del proyecto (los archivos `sim_` son simulados) |
| `preparar_datos.py` | Vuelve a generar `data/` si cambia el Excel del proyecto |

## Origen de los datos

Cifras del Excel del proyecto final (hojas CUANTITATIVO, Datos, Desarrollo Obj1, objetivos 2 a 5,
SEMAFORO y ANALISIS FINANCIERO GENERAL). Con los supuestos por defecto, el tablero reproduce los resultados
del Excel: días de inventario 51.7 → 9.9, VAN USD 3,126.80, TIR 15.59 %, B/C 1.37 y COK 5.84 %.
La pestaña de indicadores operativos usa datos simulados, porque la empresa aún no registra esa información a diario.
