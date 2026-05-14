import streamlit as st
import pandas as pd
import os

# Nastavení vzhledu stránky
st.set_page_config(page_title="IMDb Analytics Dashboard", layout="wide")

st.title("🎬 Filmový Analytický Dashboard")
st.markdown("Interaktivní vizualizace integrovaného datového skladu z DuckDB.")

DIR = "export"

if os.path.exists(f"{DIR}/report_top_actors.csv"):
    df_actors = pd.read_csv(f"{DIR}/report_top_actors.csv", sep=";")
    df_eras = pd.read_csv(f"{DIR}/report_movie_eras.csv", sep=";")
    df_movies = pd.read_csv(f"{DIR}/report_top_movies.csv", sep=";")

    st.sidebar.header("Ovládací panel")
    pohled = st.sidebar.radio(
        "Vyberte analytický pohled:",
        ("TOP Herci", "Analýza Filmových Ér", "Nejlepší Filmy Historie")
    )

    if pohled == "TOP Herci":
        st.subheader("Žebříček herců podle kvality filmové produkce")
        
        # Dva posuvníky vedle sebe
        col1, col2 = st.columns(2)
        with col1:
            min_hlasu = st.slider("Min. celkový počet hlasů:", 0, 20000000, 1000000, step=100000)
        with col2:
            max_rows = st.slider("Kolik herců zobrazit v žebříčku?", 5, 100, 20)

        # Aplikace filtrů
        filtered_df = df_actors[df_actors['total_votes'] >= min_hlasu].head(max_rows)
        
        st.dataframe(filtered_df, width='stretch')
        
    elif pohled == "Analýza Filmových Ér":
        st.subheader("Výkonnost filmů podle historických ér ")
        st.dataframe(df_eras, width='stretch')
        st.bar_chart(data=df_eras, x="filmova_era", y="pocet_filmu")
        
    elif pohled == "Nejlepší Filmy Historie":
        st.subheader("Absolutní filmové megahity (podle popularity a hodnocení)")
        
        # Ovládací prvky pro filmy
        c1, c2 = st.columns(2)
        with c1:
            # Posuvník pro dolní linii hlasů (od 500k do 2.5M)
            min_votes_movie = st.slider(
                "Nastavit minimální hranici hlasů:", 
                500000, 2500000, 1000000, step=100000
            )
        with c2:
            # Posuvník pro počet zobrazených filmů
            max_movies = st.slider("Kolik filmů v žebříčku ukázat?", 5, 100, 10)

        # Filtrování dat na základě posuvníků
        filtered_movies = df_movies[df_movies['pocet_hlasu'] >= min_votes_movie].head(max_movies)
        
        # Zobrazení tabulky
        st.dataframe(filtered_movies, width='stretch')
        
        # Bonus: Malá statistika pod tabulkou
        if not filtered_movies.empty:
            avg_rating = filtered_movies['hodnoceni'].mean()
            st.info(f"Průměrné hodnocení tohoto výběru je: {avg_rating:.2f}")

else:
    st.warning("Data nebyla nalezena. Spusťte nejprve ETL pipeline (main.py).")