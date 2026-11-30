# 🌿 Matriz de Obligaciones y Cumplimiento Ambiental (ISO 14001)

Aplicación **Streamlit** para elaborar, evaluar y dar seguimiento a la matriz de requisitos legales y otros requisitos
ambientales (ISO 14001: 6.1.3 y 9.1.2), para cualquier sector o actividad económica.

## Las 5 características
1. **Identificación de requisitos legales**: tipo, norma, jurisdicción, autoridad, artículo, enlace oficial, vigencia y aplicabilidad.
2. **Vinculación ambiental**: proceso → actividad → aspecto → impacto → componente (agua, aire, suelo, residuos, ruido, etc.).
3. **Evaluación del cumplimiento**: Cumple · Cumple parcialmente · No cumple · No evaluado · No aplica, con evidencia.
4. **Riesgos y acciones**: riesgo = probabilidad × severidad (1-25) → Bajo/Medio/Alto/Crítico; medidas, responsable, plazo, indicador y meta.
5. **Seguimiento y reportes**: fechas de verificación/revisión, alertas, panel gráfico y **exportación a Excel** (con gráficos).

## ⚖️ Información legal
La app **no incluye normas ni afirma vigencia**. Todo requisito lo ingresa el usuario, con enlace a la fuente oficial. Los estados
*No verificada* / *No confirmada* generan alertas hasta que se validen. En "Fuentes oficiales" hay portales oficiales de consulta (confirme que las URL sigan activas).
Los datos de ejemplo están marcados `[EJEMPLO]` y no son normas reales.

## Ejecutar localmente
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Publicar en GitHub y desplegar en Streamlit Cloud
1. Cree un repositorio en GitHub y suba el contenido de esta carpeta (`git init`, `git add .`, `git commit`, `git push`).
2. Entre a <https://share.streamlit.io>, inicie sesión con GitHub → **New app**.
3. Seleccione repositorio, rama y archivo principal `app.py` → **Deploy**.

## Almacenamiento
SQLite en `data/matriz.db`. En Streamlit Cloud el disco es **efímero** (se pierde al reiniciar): use *Exportar / Importar* para respaldos,
o reemplace `core/db.py::_connect()` por una base externa (Supabase, Postgres, etc.). Variable opcional: `MATRIZ_DB`.

## Estructura
```
app.py            # interfaz Streamlit
core/constants.py # catálogos, etiquetas y fuentes oficiales
core/logic.py     # riesgo, criticidad, índice, alertas
core/db.py        # persistencia SQLite
core/export.py    # exportación Excel
```
Personalice umbrales de criticidad en `core/logic.py::criticidad` y catálogos en `core/constants.py`.

## Licencia
MIT (o la que elija).
