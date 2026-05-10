# AgroSPC — Control Estadístico de Calidad

Aplicación web para el Control Estadístico de Calidad (SPC) en frutas,
hortalizas y plantas medicinales. Desarrollada con Streamlit.

## Instalación y Ejecución Local

```bash
# 1. Crea y activa un entorno virtual (recomendado)
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
.venv\Scripts\activate           # Windows

# 2. Instala dependencias
pip install -r requirements.txt

# 3. Lanza la aplicación
streamlit run app.py
```

## Estructura del Proyecto

```
agrospc/
├── app.py                  # Punto de entrada + navegación
├── requirements.txt
├── README.md
├── .streamlit/
│   └── config.toml         # Tema visual corporativo
├── database/
│   ├── __init__.py
│   └── db.py               # SQLite — lotes, mediciones, atributos
├── views/
│   ├── __init__.py
│   ├── dashboard.py        # Panel de control y KPIs
│   ├── trazabilidad.py     # Registro y carga de lotes
│   ├── variables.py        # Análisis de variables continuas
│   ├── atributos.py        # Análisis de atributos discretos
│   └── reportes.py         # Exportación a Excel
└── utils/
    ├── __init__.py
    └── estadistica.py      # Núcleo estadístico puro (SPC)
```

## Funcionalidades

- **Dashboard**: KPIs globales, filtros por producto, estado de capacidad.
- **Trazabilidad**: Registro de cualquier producto y variable/atributo,
  carga de subgrupos manualmente.
- **Variables Continuas**:
  - Pruebas de normalidad: Shapiro-Wilk, Anderson-Darling
  - Histograma + curva normal, Q-Q Plot
  - Cartas de control X̄-R y X̄-S con constantes reales
  - Detección de violaciones a Reglas de Western Electric
  - Índices Cp, Cpk, Pp, Ppk con gráfico de distribución vs. especificaciones
  - Detección de outliers por IQR + Boxplot
- **Atributos Discretos**: Cartas p, np, c, u + Diagrama de Pareto
- **Reportes**: Exportación a `.xlsx` con formato corporativo

## Despliegue en Streamlit Community Cloud

1. Sube el proyecto a un repositorio GitHub.
2. Ve a [share.streamlit.io](https://share.streamlit.io).
3. Conecta el repositorio y selecciona `app.py` como punto de entrada.
