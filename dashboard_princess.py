import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import statsmodels.api as sm
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import FactorAnalysis
from sklearn.cluster import KMeans
from dotenv import load_dotenv
from google import genai

load_dotenv()

st.set_page_config(
    page_title="La Palma Princess — Dashboard de Reputación Online",
    page_icon="🌴",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==============================================================================
# ESTILOS CSS IDÉNTICOS A LA WEB DE LA PALMA PRINCESS
# ==============================================================================
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600&family=Hanken+Grotesk:wght@400;500;700&display=swap');

    /* Fondo general arena claro y tipografía Hanken Grotesk */
    html, body, [data-testid="stAppViewContainer"], .main {
        background-color: #f7f4ee !important;
        color: #12303a !important;
        font-family: 'Hanken Grotesk', sans-serif !important;
    }

    /* Ocultar barra superior por defecto de Streamlit para evitar cortes */
    header[data-testid="stHeader"] {
        background-color: transparent !important;
    }
    .block-container {
        padding-top: 2rem !important;
        max-width: 1400px;
    }

    /* Títulos con fuente Fraunces (igual que "Despierta frente al Atlántico") */
    h1, h2, h3, .princess-serif {
        font-family: 'Fraunces', Georgia, serif !important;
        color: #12303a !important;
        font-weight: 600 !important;
    }

    /* Banner superior estilo Header + Quickbar de tu web */
    .princess-navbar {
        background-color: #12303a;
        color: #ffffff;
        padding: 18px 28px;
        border-radius: 10px 10px 0 0;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .princess-navbar .brand {
        font-family: 'Fraunces', Georgia, serif;
        font-size: 1.55rem;
        color: #ffffff;
        letter-spacing: 0.5px;
    }
    .princess-navbar .badge {
        background-color: #f2b84b;
        color: #12303a;
        font-weight: 700;
        padding: 5px 14px;
        border-radius: 999px;
        font-size: 0.85rem;
    }
    .princess-subbar {
        background-color: #2d7a7e;
        color: #ffffff;
        padding: 12px 28px;
        border-radius: 0 0 10px 10px;
        margin-bottom: 24px;
        font-size: 0.95rem;
        box-shadow: 0 4px 12px rgba(18, 48, 58, 0.12);
    }

    /* Barra lateral (Sidebar) en azul océano oscuro #12303a */
    section[data-testid="stSidebar"] {
        background-color: #12303a !important;
    }
    section[data-testid="stSidebar"] * {
        color: #ffffff !important;
    }
    section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3 {
        color: #f2b84b !important;
    }
    /* Etiquetas multiselect en dorado corporativo #f2b84b en vez de rojo */
    span[data-baseweb="tag"] {
        background-color: #f2b84b !important;
        color: #12303a !important;
        font-weight: 700 !important;
        border-radius: 6px !important;
    }
    span[data-baseweb="tag"] span {
        color: #12303a !important;
    }

    /* Tarjetas de KPIs con contraste limpio */
    div[data-testid="stMetric"] {
        background-color: #ffffff !important;
        border: 1px solid #e4dfd5 !important;
        border-left: 5px solid #2d7a7e !important;
        padding: 16px 20px !important;
        border-radius: 10px !important;
        box-shadow: 0 3px 10px rgba(18, 48, 58, 0.06) !important;
    }
    div[data-testid="stMetricLabel"] p {
        color: #4f666e !important;
        font-weight: 600 !important;
        font-size: 0.9rem !important;
    }
    div[data-testid="stMetricValue"] div {
        color: #12303a !important;
        font-family: 'Fraunces', Georgia, serif !important;
        font-size: 2rem !important;
    }

    /* Pestañas (Tabs) */
    button[data-baseweb="tab"] {
        color: #4f666e !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #12303a !important;
        border-bottom-color: #f2b84b !important;
        border-bottom-width: 3px !important;
    }

    /* Botones estilo "Reservar una habitación" / "Asistente" */
    div.stButton > button {
        background-color: #f2b84b !important;
        color: #12303a !important;
        font-weight: 700 !important;
        border: none !important;
        border-radius: 999px !important;
        padding: 0.55rem 1.5rem !important;
        transition: all 0.2s ease;
    }
    div.stButton > button:hover {
        background-color: #e0a435 !important;
        transform: translateY(-1px);
    }

    /* Selectbox cerrado: fondo oscuro con texto blanco */
    div[data-baseweb="select"] > div {
        background-color: #12303a !important;
        border-color: #f2b84b !important;
    }
    div[data-baseweb="select"] *,
    div[data-baseweb="select"] input {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
    }
    div[data-baseweb="select"] svg {
        fill: #ffffff !important;
    }

    div[data-baseweb="select"] > div {
        background-color: #ffffff !important;
        border: 1px solid #12303a !important;
    }
    div[data-baseweb="select"] *,
    div[data-baseweb="select"] input {
        color: #12303a !important;
        -webkit-text-fill-color: #12303a !important;
    }
    div[data-baseweb="select"] svg {
        fill: #12303a !important;
    }
    
    </style>
""", unsafe_allow_html=True)

# ==============================================================================
# CARGA Y PROCESAMIENTO DE DATOS
# ==============================================================================
@st.cache_data
def cargar_y_procesar():
    archivo = 'Base_Datos_Real_La_Palma_Princess.xlsx'
    df_val = pd.read_excel(archivo, sheet_name='Valoraciones_clientes').iloc[:60].copy()
    df_comp = pd.read_excel(archivo, sheet_name='Competidores_hotel').iloc[:20].copy()

    attrs = ['Limpieza', 'Wifi', 'Piscina', 'Comida', 'Servicio', 'Instalaciones', 'Confort', 'Ubicacion', 'Calidad_Precio']
    indep = ['Limpieza', 'Wifi', 'Piscina', 'Comida', 'Servicio', 'Instalaciones', 'Confort', 'Ubicacion']

    X = sm.add_constant(df_val[indep])
    y = df_val['Calidad_Precio']
    ols = sm.OLS(y, X).fit()

    scaler = StandardScaler()
    X_val_norm = scaler.fit_transform(df_val[attrs])
    fa = FactorAnalysis(n_components=2, rotation='varimax', random_state=42).fit(X_val_norm)
    cargas = pd.DataFrame(fa.components_.T, index=attrs, columns=['Factor 1 (Operativo/Trato)', 'Factor 2 (Infraestructura)'])

    km_cli = KMeans(n_clusters=3, random_state=42, n_init=10).fit(X_val_norm)
    df_val['Cluster_Cliente'] = km_cli.labels_.astype(str)

    X_comp_norm = scaler.fit_transform(df_comp[attrs])
    km_comp = KMeans(n_clusters=3, random_state=42, n_init=10).fit(X_comp_norm)
    df_comp['Cluster_Hotel'] = km_comp.labels_.astype(str)

    pos_words = {'fenomenal', 'atentos', 'diez', 'gran', 'amable', 'atento', 'genial', 'exquisita', 'ejemplar', 'buenas', 'tranquilo', 'detallista', 'amplias', 'maravilla', 'espectaculares', 'fabulosas', 'increíbles', 'excelente', 'perfecto', 'recomendable'}
    neg_words = {'pésima', 'fatal', 'horrorosos', 'espantosos', 'cutres', 'mal', 'timo', 'aislado', 'pesada', 'sucias', 'deficiente', 'baja', 'viejas', 'mala', 'lentísimo', 'lento', 'colas', 'anticuado', 'decepcionante', 'imposible', 'nula', 'atrapado', 'duros', 'incómodos'}

    def pred_py(texto):
        tokens = set(w.strip('.,;:¡!¿?()') for w in str(texto).lower().split())
        p, n = len(tokens & pos_words), len(tokens & neg_words)
        if ('aunque' in tokens or 'pero' in tokens or 'sin embargo' in tokens) and p > 0 and n > 0:
            return 'Neutro'
        return 'Positivo' if p > n else ('Negativo' if n > p else 'Neutro')

    df_val['Sentimiento_Python'] = df_val['Comentario'].apply(pred_py)

    return df_val, df_comp, attrs, ols, cargas

df_val, df_comp, attrs, ols_model, cargas_fa = cargar_y_procesar()

# ==============================================================================
# BARRA LATERAL (FILTROS)
# ==============================================================================
st.sidebar.markdown("## 🌴 La Palma Princess")
st.sidebar.markdown("Filtra la muestra de reseñas en tiempo real:")

perfiles_sel = st.sidebar.multiselect(
    "Perfil de Viajero",
    options=df_val['Perfil_Viajero'].unique(),
    default=list(df_val['Perfil_Viajero'].unique())
)
portales_sel = st.sidebar.multiselect(
    "Portal Fuente",
    options=df_val['Portal_Fuente'].unique(),
    default=list(df_val['Portal_Fuente'].unique())
)
sentimientos_sel = st.sidebar.multiselect(
    "Sentimiento Real",
    options=df_val['Sentimiento_Real'].unique(),
    default=list(df_val['Sentimiento_Real'].unique())
)

df_filtrado = df_val[
    (df_val['Perfil_Viajero'].isin(perfiles_sel)) &
    (df_val['Portal_Fuente'].isin(portales_sel)) &
    (df_val['Sentimiento_Real'].isin(sentimientos_sel))
]

# ==============================================================================
# CABECERA ESTILO CORPORATIVO DE LA WEB
# ==============================================================================
st.markdown("""
    <div class="princess-navbar">
        <span class="brand">La Palma Princess</span>
        <span class="badge">Fuencaliente · Analítica de Reputación Online & IA</span>
    </div>
    <div class="princess-subbar">
        Estudio cuantitativo, multivariante y procesamiento semántico sobre 60 valoraciones reales y 20 establecimientos competidores.
    </div>
""", unsafe_allow_html=True)

# KPIs
col1, col2, col3, col4 = st.columns(4)
col1.metric("Reseñas Seleccionadas", f"{len(df_filtrado)} / 60")
col2.metric("Nota Media Global", f"{df_filtrado[attrs].mean().mean():.2f} / 10")
col3.metric("Líder: Piscinas", f"{df_filtrado['Piscina'].mean():.2f}", "+1,03 vs Sector")
col4.metric("Brecha Crítica: Wifi", f"{df_filtrado['Wifi'].mean():.2f}", "-1,43 vs Sector", delta_color="inverse")

st.write("")

# Función auxiliar para integrar gráficos Plotly en el fondo claro de la web
def estilar_grafico(fig):
    fig.update_layout(
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=dict(family="Hanken Grotesk, sans-serif", color="#12303a"),
        margin=dict(l=20, r=20, t=30, b=20)
    )
    return fig

# ==============================================================================
# PESTAÑAS DEL DASHBOARD
# ==============================================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "1. Benchmarking y Correlaciones",
    "2. Análisis Multivariante (Regresión y Factorial)",
    "3. Segmentación Clúster (K-Means)",
    "4. Python vs. IA y Asistente Humanizado"
])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("La Palma Princess vs. Competencia (9 Atributos)")
        oficial = df_comp[df_comp['ID_Hotel'] == 'HOT-01'][attrs].iloc[0]
        comp_media = df_comp[df_comp['ID_Hotel'] != 'HOT-01'][attrs].mean()
        muestra_media = df_filtrado[attrs].mean()

        df_bench = pd.DataFrame({
            'Atributo': attrs,
            'Oficial Portales': oficial.values,
            'Muestra Filtrada': muestra_media.values,
            'Media Competencia (19 hoteles)': comp_media.values
        }).melt(id_vars='Atributo', var_name='Fuente', value_name='Puntuación')

        fig_bench = px.bar(
            df_bench, x='Atributo', y='Puntuación', color='Fuente', barmode='group',
            color_discrete_sequence=['#12303a', '#f2b84b', '#2d7a7e']
        )
        fig_bench.update_yaxes(range=[0, 10.5], gridcolor="#ece7dd")
        st.plotly_chart(estilar_grafico(fig_bench), use_container_width=True)

    with c2:
        st.subheader("Matriz de Correlación de Pearson")
        corr = df_filtrado[attrs].corr().round(2)
        fig_corr = px.imshow(
            corr, text_auto=True,
            color_continuous_scale=['#f7f4ee', '#2d7a7e', '#12303a'],
            zmin=0.4, zmax=1.0
        )
        st.plotly_chart(estilar_grafico(fig_corr), use_container_width=True)

with tab2:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader(f"Regresión Lineal Múltiple (Y = Calidad/Precio | R² = {ols_model.rsquared:.2%})")
        reg_df = pd.DataFrame({
            'Atributo': ols_model.params.index[1:],
            'Impacto (Beta)': ols_model.params.values[1:],
            'P-Valor': ols_model.pvalues.values[1:]
        }).sort_values('Impacto (Beta)', ascending=True)
        reg_df['Significativo'] = np.where(reg_df['P-Valor'] < 0.05, 'Significativo (p < 0.05)', 'No significativo')

        fig_reg = px.bar(
            reg_df, x='Impacto (Beta)', y='Atributo', orientation='h', color='Significativo',
            color_discrete_map={'Significativo (p < 0.05)': '#2d7a7e', 'No significativo': '#c5cfc9'}
        )
        fig_reg.update_xaxes(gridcolor="#ece7dd")
        st.plotly_chart(estilar_grafico(fig_reg), use_container_width=True)
        st.info("**Clave estratégica:** El **Servicio (β = +0,59)** y la **Comida (β = +0,29)** son las únicas variables estadísticamente significativas que impulsan la percepción Calidad/Precio.")

    with c2:
        st.subheader("Análisis Factorial (Rotación Varimax — 92,45% Varianza)")
        fig_fa = px.scatter(
            cargas_fa.reset_index(), x='Factor 1 (Operativo/Trato)', y='Factor 2 (Infraestructura)',
            text='index'
        )
        fig_fa.update_traces(
            textposition='top center',
            marker=dict(size=14, color='#f2b84b', line=dict(width=2, color='#12303a'))
        )
        fig_fa.update_xaxes(gridcolor="#ece7dd")
        fig_fa.update_yaxes(gridcolor="#ece7dd")
        st.plotly_chart(estilar_grafico(fig_fa), use_container_width=True)
        st.dataframe(cargas_fa.round(3), use_container_width=True)

with tab3:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Clúster K-Means de Clientes (k=3)")
        perfil_cli = df_val.groupby('Cluster_Cliente')[attrs].mean().reset_index().melt(
            id_vars='Cluster_Cliente', var_name='Atributo', value_name='Media'
        )
        fig_cl_cli = px.line_polar(
            perfil_cli, r='Media', theta='Atributo', color='Cluster_Cliente', line_close=True,
            color_discrete_sequence=['#f2b84b', '#c0392b', '#2d7a7e']
        )
        fig_cl_cli.update_polars(radialaxis=dict(range=[0, 10], gridcolor="#e4dfd5"))
        st.plotly_chart(estilar_grafico(fig_cl_cli), use_container_width=True)

    with c2:
        st.subheader("Clúster K-Means de Hoteles Competidores (N=20)")
        fig_cl_hot = px.scatter(
            df_comp, x='Ubicacion', y='Piscina', color='Cluster_Hotel', hover_name='Hotel',
            size='Calidad_Precio', color_discrete_sequence=['#12303a', '#f2b84b', '#2d7a7e']
        )
        fig_cl_hot.update_xaxes(gridcolor="#ece7dd")
        fig_cl_hot.update_yaxes(gridcolor="#ece7dd")
        st.plotly_chart(estilar_grafico(fig_cl_hot), use_container_width=True)
        st.dataframe(df_comp[['Hotel', 'Zona', 'Categoria', 'Piscina', 'Wifi', 'Ubicacion', 'Cluster_Hotel']], use_container_width=True)

with tab4:
    st.subheader("Comparativa de Clasificación de Sentimiento: Python Léxico vs. Realidad")
    acierto = (df_val['Sentimiento_Python'] == df_val['Sentimiento_Real']).mean() * 100
    st.write(f"**Acierto del algoritmo léxico en Python:** `{acierto:.1f}%` (falla principalmente en reseñas neutras con contraste *'buenas piscinas, pero...'*).")

    st.dataframe(
        df_filtrado[['ID_Cliente', 'Perfil_Viajero', 'Portal_Fuente', 'Comentario', 'Sentimiento_Real', 'Sentimiento_Python']],
        use_container_width=True, height=240
    )

    st.subheader("Simulador de Respuesta Humanizada Entrenada (IA Gemini)")
    comentario_sel = st.selectbox("Elige una reseña de cliente para generar respuesta:", df_val['Comentario'].tolist())
    perfil_asociado = df_val[df_val['Comentario'] == comentario_sel]['Perfil_Viajero'].iloc[0]

    if st.button("Generar respuesta humanizada con IA"):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            st.warning("Configura tu GEMINI_API_KEY en el archivo .env para generar respuestas en vivo.")
        else:
            client = genai.Client(api_key=api_key)
            prompt = f"""
            Eres el director de experiencia al cliente del hotel La Palma Princess (Fuencaliente, La Palma).
            Responde de forma cálida, cercana y sin plantillas robóticas a este huésped ({perfil_asociado}).
            Menciona un detalle concreto de su comentario y, si hay queja, ofrece solución real y el WhatsApp 613 48 90 55.
            Comentario: "{comentario_sel}"
            """
            with st.spinner("Redactando respuesta personalizada..."):
                resp = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
                st.success(resp.text)
