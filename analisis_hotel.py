import os
import json
import re
from collections import Counter
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import statsmodels.api as sm
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import FactorAnalysis, PCA
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from dotenv import load_dotenv
from google import genai

# Cargar variables de entorno (.env con GEMINI_API_KEY)
load_dotenv()

# ==============================================================================
# 1. CARGA DE BASES DE DATOS (60 CLIENTES Y 20 HOTELES)
# ==============================================================================
ARCHIVO_EXCEL = 'Base_Datos_Real_La_Palma_Princess.xlsx'

df_clientes = pd.read_excel(ARCHIVO_EXCEL, sheet_name='Valoraciones_clientes').iloc[:60].copy()
df_hoteles = pd.read_excel(ARCHIVO_EXCEL, sheet_name='Competidores_hotel').iloc[:20].copy()

atributos = [
    'Limpieza', 'Wifi', 'Piscina', 'Comida', 'Servicio',
    'Instalaciones', 'Confort', 'Ubicacion', 'Calidad_Precio'
]
independientes = [
    'Limpieza', 'Wifi', 'Piscina', 'Comida',
    'Servicio', 'Instalaciones', 'Confort', 'Ubicacion'
]

# ==============================================================================
# 2. ANÁLISIS DE 9 ATRIBUTOS (NUESTRO HOTEL VS. MUESTRA VS. COMPETENCIA)
# ==============================================================================
print("\n" + "="*70)
print("2. ANÁLISIS DE LOS 9 ATRIBUTOS PRINCIPALES")
print("="*70)

oficial_hotel = df_clientes_oficial = df_hoteles[df_hoteles['ID_Hotel'] == 'HOT-01'][atributos].iloc[0]
media_muestra = df_clientes[atributos].mean()
media_competencia = df_hoteles[df_hoteles['ID_Hotel'] != 'HOT-01'][atributos].mean()

tabla_9_atributos = pd.DataFrame({
    'Oficial_Portales': oficial_hotel.values,
    'Muestra_60_Clientes': media_muestra.values.round(2),
    'Media_Competencia_19': media_competencia.values.round(2),
    'Brecha_vs_Competencia': (oficial_hotel.values - media_competencia.values).round(2)
}, index=atributos)

print(tabla_9_atributos)

# ==============================================================================
# 3. ANÁLISIS DESCRIPTIVO Y MATRIZ DE CORRELACIÓN DE PEARSON
# ==============================================================================
print("\n" + "="*70)
print("3. ANÁLISIS DESCRIPTIVO Y MATRIZ DE CORRELACIÓN DE PEARSON")
print("="*70)

print("\n--- Frecuencias por Perfil de Viajero ---")
print(df_clientes['Perfil_Viajero'].value_counts())

print("\n--- Estadísticos Descriptivos (N=60) ---")
print(df_clientes[atributos].agg(['mean', 'median', 'std', 'min', 'max']).T.round(2))

matriz_pearson = df_clientes[atributos].corr(method='pearson').round(3)
print("\n--- Matriz de Correlación de Pearson ---")
print(matriz_pearson)

# Gráfico Heatmap de Pearson
plt.figure(figsize=(10, 8))
sns.heatmap(matriz_pearson, annot=True, fmt=".2f", cmap="YlGnBu", vmin=0.4, vmax=1.0)
plt.title("Matriz de Correlación de Pearson - La Palma Princess (N=60)")
plt.tight_layout()
plt.savefig("grafico_pearson.png", dpi=300)
plt.close()

# ==============================================================================
# 4. ANÁLISIS MULTIVARIANTE: REGRESIÓN LINEAL MÚLTIPLE
# ==============================================================================
print("\n" + "="*70)
print("4. REGRESIÓN LINEAL MÚLTIPLE (Variable Dependiente: Calidad_Precio)")
print("="*70)

X = sm.add_constant(df_clientes[independientes])
y = df_clientes['Calidad_Precio']
modelo_ols = sm.OLS(y, X).fit()
print(modelo_ols.summary())

# ==============================================================================
# 5. ANÁLISIS MULTIVARIANTE: ANÁLISIS FACTORIAL DE PERFILES
# ==============================================================================
print("\n" + "="*70)
print("5. ANÁLISIS FACTORIAL (ROTACIÓN VARIMAX)")
print("="*70)

scaler = StandardScaler()
X_clientes_norm = scaler.fit_transform(df_clientes[atributos])

# Varianza explicada mediante PCA previo
pca = PCA().fit(X_clientes_norm)
print("Varianza explicada por componente (%):", (pca.explained_variance_ratio_ * 100).round(2))

# Extracción de 2 factores con rotación Varimax
fa = FactorAnalysis(n_components=2, rotation='varimax', random_state=42)
fa.fit(X_clientes_norm)

cargas_factoriales = pd.DataFrame(
    fa.components_.T,
    index=atributos,
    columns=['Factor_1_Experiencia_Operativa', 'Factor_2_Infraestructura_Entorno']
).round(3)
print("\nCargas Factoriales:")
print(cargas_factoriales)

# ==============================================================================
# 6. ANÁLISIS CLÚSTER K-MEANS (CLIENTES Y HOTELES COMPETENCIA)
# ==============================================================================
print("\n" + "="*70)
print("6A. ANÁLISIS CLÚSTER K-MEANS: CLIENTES (N=60, k=3)")
print("="*70)

kmeans_clientes = KMeans(n_clusters=3, random_state=42, n_init=10)
df_clientes['Cluster_Cliente'] = kmeans_clientes.fit_predict(X_clientes_norm)

print(f"Coeficiente Silhouette Clientes: {silhouette_score(X_clientes_norm, df_clientes['Cluster_Cliente']):.3f}")
print("\nMedias por Clúster de Clientes:")
print(df_clientes.groupby('Cluster_Cliente')[atributos].mean().round(2))
print("\nCruce Clúster vs Sentimiento Real:")
print(pd.crosstab(df_clientes['Cluster_Cliente'], df_clientes['Sentimiento_Real']))

print("\n" + "="*70)
print("6B. ANÁLISIS CLÚSTER K-MEANS: HOTELES COMPETENCIA (N=20, k=3)")
print("="*70)

X_hoteles_norm = scaler.fit_transform(df_hoteles[atributos])
kmeans_hoteles = KMeans(n_clusters=3, random_state=42, n_init=10)
df_hoteles['Cluster_Hotel'] = kmeans_hoteles.fit_predict(X_hoteles_norm)

print(f"Coeficiente Silhouette Hoteles: {silhouette_score(X_hoteles_norm, df_hoteles['Cluster_Hotel']):.3f}")
for c in sorted(df_hoteles['Cluster_Hotel'].unique()):
    nombres = df_hoteles[df_hoteles['Cluster_Hotel'] == c]['Hotel'].tolist()
    print(f"Clúster {c}: {', '.join(nombres)}")
print("\nMedias por Clúster de Hoteles:")
print(df_hoteles.groupby('Cluster_Hotel')[atributos].mean().round(2))

# ==============================================================================
# 7. ANÁLISIS DE SENTIMIENTO EN PYTHON (60 COMENTARIOS: POSITIVO/NEUTRO/NEGATIVO)
# ==============================================================================
print("\n" + "="*70)
print("7. CLASIFICACIÓN DE SENTIMIENTO EN PYTHON (LÉXICO + REGLAS)")
print("="*70)

palabras_pos = {
    'fenomenal', 'atentos', 'diez', 'gran', 'amable', 'atento', 'genial',
    'exquisita', 'ejemplar', 'buenas', 'tranquilo', 'detallista', 'amplias',
    'maravilla', 'espectaculares', 'fabulosas', 'increíbles', 'excelente',
    'perfecto', 'recomendable', 'encantados', 'mejor'
}
palabras_neg = {
    'pésima', 'fatal', 'horrorosos', 'espantosos', 'cutres', 'mal', 'timo',
    'aislado', 'pesada', 'sucias', 'deficiente', 'baja', 'viejas', 'mala',
    'lentísimo', 'lento', 'colas', 'anticuado', 'decepcionante', 'imposible',
    'nula', 'atrapado', 'duros', 'incómodos', 'desear', 'aburrido',
    'carretera', 'pendientes', 'escaleras'
}

def clasificar_sentimiento_python(texto):
    t = str(texto).lower()
    tokens = set(w.strip('.,;:¡!¿?()') for w in t.split())
    pos = len(tokens & palabras_pos)
    neg = len(tokens & palabras_neg)
    # Regla adversativa para detectar comentarios neutros
    if ('aunque' in tokens or 'pero' in tokens or 'sin embargo' in tokens) and pos > 0 and neg > 0:
        return 'Neutro'
    if pos > neg:
        return 'Positivo'
    elif neg > pos:
        return 'Negativo'
    return 'Neutro'

df_clientes['Sentimiento_Python'] = df_clientes['Comentario'].apply(clasificar_sentimiento_python)
acierto_python = (df_clientes['Sentimiento_Python'] == df_clientes['Sentimiento_Real']).mean() * 100

print(f"Tasa de acierto de Python frente a Sentimiento_Real: {acierto_python:.1f}%")
print("\nMatriz de confusión (Real vs Python):")
print(pd.crosstab(df_clientes['Sentimiento_Real'], df_clientes['Sentimiento_Python']))

# ==============================================================================
# 8. CONEXIÓN CON IA (GEMINI): ADIVINAR SENTIMIENTO, ESTIMAR MEDIAS Y ENTRENAR
#    RESPUESTAS HUMANIZADAS
# ==============================================================================
print("\n" + "="*70)
print("8. COMPARATIVA CON IA (GEMINI) Y RESPUESTAS HUMANIZADAS")
print("="*70)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("AVISO: No se encontró GEMINI_API_KEY en el archivo .env.")
    print("Añade GEMINI_API_KEY=tu_clave en .env para ejecutar las llamadas a la IA.")
else:
    client = genai.Client(api_key=api_key)

    # 8A. Pedir a la IA que clasifique los 60 comentarios y estime las medias de los 9 atributos
    comentarios_lista = [
        {"id": row['ID_Cliente'], "comentario": row['Comentario']}
        for _, row in df_clientes.iterrows()
    ]

    prompt_analisis = f"""
    Analiza estas 60 reseñas de clientes del hotel La Palma Princess (4 estrellas, Fuencaliente).
    1. Clasifica cada comentario exactamente como 'Positivo', 'Neutro' o 'Negativo'.
    2. Estima la puntuación media (de 0 a 10) del hotel en estos 9 atributos basándote solo en el texto:
       {atributos}

    Devuelve ÚNICAMENTE un JSON válido con esta estructura exacta:
    {{
      "clasificaciones": [{{"id": "CLI-001", "sentimiento": "Positivo"}}],
      "medias_estimadas": {{"Limpieza": 8.0, "Wifi": 6.8, "Piscina": 8.8, "Comida": 7.1, "Servicio": 7.7, "Instalaciones": 8.5, "Confort": 7.7, "Ubicacion": 6.9, "Calidad_Precio": 7.5}}
    }}

    Reseñas:
    {json.dumps(comentarios_lista, ensure_ascii=False)}
    """

    respuesta_ia = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt_analisis,
        config={"response_mime_type": "application/json"}
    )

    resultado_ia = json.loads(respuesta_ia.text)
    df_ia_pred = pd.DataFrame(resultado_ia["clasificaciones"]).rename(
        columns={"id": "ID_Cliente", "sentimiento": "Sentimiento_IA"}
    )
    df_clientes = df_clientes.merge(df_ia_pred, on="ID_Cliente", how="left")

    acierto_ia = (df_clientes['Sentimiento_IA'] == df_clientes['Sentimiento_Real']).mean() * 100
    coincidencia_py_ia = (df_clientes['Sentimiento_IA'] == df_clientes['Sentimiento_Python']).mean() * 100

    print(f"Tasa de acierto IA vs Real: {acierto_ia:.1f}% (vs Python: {acierto_python:.1f}%)")
    print(f"Coincidencia directa IA vs Python: {coincidencia_py_ia:.1f}%")

    # Comparativa de medias Python vs IA
    medias_ia_serie = pd.Series(resultado_ia["medias_estimadas"])
    comparativa_medias = pd.DataFrame({
        'Media_Python_Exacta': media_muestra.round(2),
        'Media_IA_Estimada': medias_ia_serie.round(2),
        'Diferencia': (medias_ia_serie - media_muestra).round(2)
    })
    print("\nComparativa de Valoraciones Medias (Python vs IA):")
    print(comparativa_medias)

    # 8B. Entrenamiento de respuestas humanizadas con Few-Shot Prompting
    def generar_respuesta_humana(comentario, perfil):
        prompt_entrenado = f"""
        Eres el director de experiencia al cliente del hotel La Palma Princess (Fuencaliente, La Palma).
        Responde a la reseña de este huésped siguiendo estas reglas estrictas:
        - Prohibido usar frases robóticas o de plantilla ('Estimado cliente, lamentamos las molestias...').
        - Tono cálido, cercano, canario y profesional.
        - Menciona un detalle específico de su comentario para demostrar que lo has leído.
        - Si hay una queja (Wifi, buffet, ubicación, colchones), ofrece una solución real y nuestro WhatsApp directo (613 48 90 55).
        - Máximo 4 líneas.

        Ejemplos de cómo debes responder:
        Reseña: "Buenas instalaciones en un entorno tranquilo. Personal muy amable y piscinas amplias."
        Respuesta: "¡Qué alegría leer esto! Le pasaremos tu mensaje directamente al equipo, que pone muchísimo mimo en cada detalle. Nos encanta que disfrutaras de la calma de Fuencaliente y nuestras piscinas. ¡Aquí tienes tu casa en La Palma para volver cuando quieras!"

        Reseña: "Wifi gratis muy lento en la habitación y el aire acondicionado apenas enfriaba."
        Respuesta: "Siento de verdad que el descanso y la conexión no estuvieran a la altura de un 4 estrellas. Ya hemos pasado aviso a mantenimiento para revisar la climatización y seguimos ampliando repetidores Wi-Fi en los bloques más alejados del acantilado. Escríbenos por WhatsApp al 613 48 90 55 si vuelves para cuidarte personalmente."

        Ahora responde a esta reseña:
        Perfil del cliente: {perfil}
        Reseña: "{comentario}"
        """
        res = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt_entrenado)
        return res.text.strip()

    print("\n--- Ejemplos de Respuestas Humanizadas Entrenadas (Positivo, Neutro, Negativo) ---")
    for idx in [0, 22, 46]:  # 1 positivo, 1 neutro, 1 negativo
        fila = df_clientes.iloc[idx]
        print(f"\n[{fila['Sentimiento_Real']} - {fila['Perfil_Viajero']}]: {fila['Comentario']}")
        print(f"Respuesta IA: {generar_respuesta_humana(fila['Comentario'], fila['Perfil_Viajero'])}")

# Exportar resultados completos a un nuevo Excel
df_clientes.to_excel("Resultados_Analisis_Python_IA.xlsx", index=False)
print("\n Proceso finalizado. Resultados guardados en 'Resultados_Analisis_Python_IA.xlsx'.")