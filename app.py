"""
AgroSPC — Control Estadístico de Calidad
Punto de entrada principal de la aplicación.
"""
import streamlit as st
from views import dashboard, trazabilidad, variables, atributos, reportes
from database.db import init_db

st.set_page_config(
    page_title="AgroSPC · Control de Calidad",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Estilos globales ──────────────────────────────────────────────────
st.markdown("""
<style>
/* Importar fuentes */
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Serif+Display&display=swap');

/* Reset y base */
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Ocultar elementos de Streamlit por defecto */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1rem !important; padding-bottom: 2rem !important; }

/* ── Barra de navegación superior ── */
.nav-bar {
    background: #ffffff;
    border-bottom: 1px solid #E2E5DC;
    padding: 0 2rem;
    display: flex;
    align-items: center;
    gap: 0;
    margin-bottom: 1.5rem;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}
.nav-logo {
    font-family: 'DM Serif Display', serif;
    font-size: 1.3rem;
    color: #3D7A3A;
    margin-right: 2.5rem;
    white-space: nowrap;
    letter-spacing: -0.3px;
}
.nav-logo span { color: #8B4513; }

/* ── Tarjetas KPI ── */
.kpi-card {
    background: #ffffff;
    border: 1px solid #E2E5DC;
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
    transition: box-shadow 0.2s;
}
.kpi-card:hover { box-shadow: 0 4px 16px rgba(61,122,58,0.10); }
.kpi-label {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #7A8A78;
}
.kpi-value {
    font-size: 2rem;
    font-weight: 700;
    color: #1C2B1A;
    line-height: 1;
}
.kpi-sub {
    font-size: 0.78rem;
    color: #9AA698;
}
.kpi-badge-green {
    display: inline-block;
    background: #E8F5E3;
    color: #2E6B2B;
    border-radius: 20px;
    padding: 0.15rem 0.7rem;
    font-size: 0.72rem;
    font-weight: 600;
}
.kpi-badge-red {
    display: inline-block;
    background: #FDECEA;
    color: #B71C1C;
    border-radius: 20px;
    padding: 0.15rem 0.7rem;
    font-size: 0.72rem;
    font-weight: 600;
}
.kpi-badge-orange {
    display: inline-block;
    background: #FFF3E0;
    color: #E65100;
    border-radius: 20px;
    padding: 0.15rem 0.7rem;
    font-size: 0.72rem;
    font-weight: 600;
}

/* ── Secciones con título ── */
.section-header {
    display: flex;
    align-items: baseline;
    gap: 0.75rem;
    margin-bottom: 1rem;
    padding-bottom: 0.5rem;
    border-bottom: 2px solid #E2E5DC;
}
.section-title {
    font-family: 'DM Serif Display', serif;
    font-size: 1.25rem;
    color: #1C2B1A;
    margin: 0;
}
.section-subtitle {
    font-size: 0.82rem;
    color: #9AA698;
}

/* ── Inputs y formularios ── */
.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stSelectbox > div > div > div,
.stTextArea textarea {
    border-radius: 8px !important;
    border-color: #D4D9CF !important;
    background: #ffffff !important;
}
.stButton > button {
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
}
.stButton > button[kind="primary"] {
    background: #3D7A3A !important;
    border-color: #3D7A3A !important;
    color: white !important;
}
.stButton > button[kind="primary"]:hover {
    background: #2E6B2B !important;
    border-color: #2E6B2B !important;
}

/* ── Alertas personalizadas ── */
.alert-success {
    background: #E8F5E3; border-left: 4px solid #3D7A3A;
    border-radius: 0 8px 8px 0; padding: 0.8rem 1rem;
    color: #1C4A1A; font-size: 0.88rem; margin: 0.5rem 0;
}
.alert-warning {
    background: #FFF8E1; border-left: 4px solid #F9A825;
    border-radius: 0 8px 8px 0; padding: 0.8rem 1rem;
    color: #5D4037; font-size: 0.88rem; margin: 0.5rem 0;
}
.alert-error {
    background: #FDECEA; border-left: 4px solid #E53935;
    border-radius: 0 8px 8px 0; padding: 0.8rem 1rem;
    color: #7B1A1A; font-size: 0.88rem; margin: 0.5rem 0;
}
.alert-info {
    background: #E3F2FD; border-left: 4px solid #1976D2;
    border-radius: 0 8px 8px 0; padding: 0.8rem 1rem;
    color: #1A3A5C; font-size: 0.88rem; margin: 0.5rem 0;
}

/* ── Tablas ── */
.dataframe { border-radius: 8px !important; font-size: 0.85rem !important; }

/* ── Divisor decorativo ── */
.divider { border: none; border-top: 1px solid #E2E5DC; margin: 1.5rem 0; }

/* ── Empty state ── */
.empty-state {
    text-align: center;
    padding: 3rem 2rem;
    background: #F7F8F5;
    border: 2px dashed #D4D9CF;
    border-radius: 12px;
    color: #9AA698;
}
.empty-state .icon { font-size: 2.5rem; margin-bottom: 0.75rem; }
.empty-state p { font-size: 0.9rem; margin: 0; }
</style>
""", unsafe_allow_html=True)

# ─── Inicializar base de datos ──────────────────────────────────────────
init_db()

# ─── Navegación superior con pestañas ──────────────────────────────────
def render_navbar():
    st.markdown('''
    <div class="nav-bar">
        <div class="nav-logo">Agro<span>SPC</span> 🌿</div>
    </div>
    ''', unsafe_allow_html=True)

render_navbar()

PAGES = {
    "📊 Dashboard": dashboard,
    "📋 Trazabilidad": trazabilidad,
    "📈 Variables Continuas": variables,
    "🔢 Atributos Discretos": atributos,
    "📁 Reportes": reportes,
}

if "page" not in st.session_state:
    st.session_state.page = "📊 Dashboard"

cols = st.columns(len(PAGES))
for i, (name, _) in enumerate(PAGES.items()):
    with cols[i]:
        active = st.session_state.page == name
        label = f"**{name}**" if active else name
        if st.button(label, key=f"nav_{name}", use_container_width=True,
                     type="primary" if active else "secondary"):
            st.session_state.page = name
            st.rerun()

st.markdown("<hr class='divider'>", unsafe_allow_html=True)

# ─── Renderizar vista activa ────────────────────────────────────────────
PAGES[st.session_state.page].render()
