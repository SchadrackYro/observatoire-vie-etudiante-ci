import io
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="Observatoire Coût de la Vie Étudiante - CI",
    page_icon="🎓",
    layout="wide"
)

# --- CHARGEMENT & NETTOYAGE DE TON FICHIER EXCEL ---
@st.cache_data
def load_data():
    df_raw = pd.read_excel("budget_etudiants_enrichi.xlsx")
    
    # Ton fichier Excel stocke les valeurs CSV dans une seule colonne : on les sépare proprement
    if df_raw.shape[1] == 1:
        csv_text = df_raw.columns[0] + "\n" + "\n".join(df_raw.iloc[:, 0].astype(str))
        df = pd.read_csv(io.StringIO(csv_text))
    else:
        df = df_raw.copy()

    # Uniformisation de la colonne Boursier ("NON" / "Non" -> "Non")
    df["Boursier"] = df["Boursier"].astype(str).str.strip().str.capitalize()

    # Calcul des parts en % par poste
    df["Part_Alimentation_%"] = (df["Alimentation_FCFA"] / df["Budget_Total_FCFA"]) * 100
    df["Part_Transport_%"] = (df["Transport_FCFA"] / df["Budget_Total_FCFA"]) * 100
    df["Part_Loyer_%"] = (df["Loyer_FCFA"] / df["Budget_Total_FCFA"]) * 100
    return df

df = load_data()

# --- BARRE LATÉRALE (FILTRES) ---
st.sidebar.header("🎛️ Filtres d'analyse")

villes_sel = st.sidebar.multiselect(
    "Ville de résidence",
    options=sorted(df["Ville"].unique()),
    default=sorted(df["Ville"].unique())
)

logements_sel = st.sidebar.multiselect(
    "Type de logement",
    options=sorted(df["Type_Logement"].unique()),
    default=sorted(df["Type_Logement"].unique())
)

boursier_sel = st.sidebar.multiselect(
    "Statut boursier",
    options=sorted(df["Boursier"].unique()),
    default=sorted(df["Boursier"].unique())
)

st.sidebar.divider()
seuil_objectif = st.sidebar.slider(
    "🎯 Objectif budget max (FCFA)",
    min_value=40000,
    max_value=120000,
    value=65000,
    step=5000,
    help="Seuil recommandé dans l'étude : 65 000 FCFA/mois"
)

df_filtre = df[
    (df["Ville"].isin(villes_sel)) &
    (df["Type_Logement"].isin(logements_sel)) &
    (df["Boursier"].isin(boursier_sel))
]

# --- EN-TÊTE ---
st.title("🎓 Observatoire du Coût de la Vie Étudiante en Côte d'Ivoire")
st.markdown(
    "*« Il faut étendre ses pieds selon la longueur de sa natte »* — "
    "Analyse interactive sur **50 profils étudiants** (Abidjan, Grand-Bassam, Bonoua)."
)

if df_filtre.empty:
    st.warning("Aucun profil étudiant ne correspond aux filtres sélectionnés.")
    st.stop()

# --- BANDEAU KPIs (4 INDICATEURS CLÉS) ---
c1, c2, c3, c4 = st.columns(4)

budget_moy = df_filtre["Budget_Total_FCFA"].mean()
budget_global = df["Budget_Total_FCFA"].mean()
budget_med = df_filtre["Budget_Total_FCFA"].median()
part_alim = (df_filtre["Alimentation_FCFA"].sum() / df_filtre["Budget_Total_FCFA"].sum()) * 100
pct_sous_seuil = (df_filtre["Budget_Total_FCFA"] <= seuil_objectif).mean() * 100

c1.metric(
    "Budget mensuel moyen",
    f"{budget_moy:,.0f} FCFA",
    f"{budget_moy - budget_global:,.0f} FCFA vs global",
    delta_color="inverse"
)
c2.metric(
    "Budget médian (La « natte »)",
    f"{budget_med:,.0f} FCFA",
    f"Effectif : {len(df_filtre)} / {len(df)} étudiants",
    delta_color="off"
)
c3.metric(
    "Poids de l'alimentation",
    f"{part_alim:.1f} %",
    f"{df_filtre['Alimentation_FCFA'].mean():,.0f} FCFA / mois",
    delta_color="off"
)
c4.metric(
    f"Sous l'objectif ({seuil_objectif:,.0f} F)",
    f"{pct_sous_seuil:.0f} %",
    f"{int((df_filtre['Budget_Total_FCFA'] <= seuil_objectif).sum())} étudiants concernés",
    delta_color="off"
)

st.divider()

# --- LIGNE 1 : RÉPARTITION PAR LOGEMENT & PAR VILLE ---
g1, g2 = st.columns(2)

with g1:
    st.subheader("1. Budget moyen par type de logement et poste")
    df_log = df_filtre.groupby("Type_Logement")[
        ["Alimentation_FCFA", "Transport_FCFA", "Loyer_FCFA"]
    ].mean().reset_index()
    
    df_log_melt = df_log.melt(
        id_vars="Type_Logement",
        var_name="Poste",
        value_name="Montant (FCFA)"
    )
    df_log_melt["Poste"] = df_log_melt["Poste"].str.replace("_FCFA", "")
    
    fig1 = px.bar(
        df_log_melt,
        x="Type_Logement",
        y="Montant (FCFA)",
        color="Poste",
        barmode="stack",
        text_auto=".0f",
        color_discrete_map={
            "Alimentation": "#2E86AB",
            "Transport": "#F18F01",
            "Loyer": "#1B263B"
        }
    )
    fig1.add_hline(
        y=seuil_objectif,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Objectif {seuil_objectif:,.0f} F"
    )
    fig1.update_layout(xaxis_title="", legend_title="Poste de dépense")
    st.plotly_chart(fig1, use_container_width=True)

with g2:
    st.subheader("2. Comparaison des budgets par ville")
    fig2 = px.box(
        df_filtre,
        x="Ville",
        y="Budget_Total_FCFA",
        color="Ville",
        points="all",
        hover_data=["Type_Logement", "Boursier", "Loyer_FCFA", "Transport_FCFA", "Alimentation_FCFA"]
    )
    fig2.update_layout(
        showlegend=False,
        xaxis_title="",
        yaxis_title="Budget Total Mensuel (FCFA)"
    )
    st.plotly_chart(fig2, use_container_width=True)

# --- LIGNE 2 : EFFET VASE COMMUNICANT & SIMULATEUR FINTECH ---
g3, g4 = st.columns(2)

with g3:
    st.subheader("3. L'effet « vase communicant » : Loyer vs Transport")
    fig3 = px.scatter(
        df_filtre,
        x="Loyer_FCFA",
        y="Transport_FCFA",
        color="Type_Logement",
        size="Budget_Total_FCFA",
        symbol="Ville",
        hover_data=["Alimentation_FCFA", "Budget_Total_FCFA", "Boursier"]
    )
    fig3.update_layout(
        xaxis_title="Loyer mensuel (FCFA)",
        yaxis_title="Transport mensuel (FCFA)",
        legend_title="Logement / Ville"
    )
    st.plotly_chart(fig3, use_container_width=True)

with g4:
    st.subheader("4. Synthèse par profil (Paliers FinTech & Décideurs)")
    synthese = df_filtre.groupby(["Ville", "Type_Logement"]).agg(
        Effectif=("Budget_Total_FCFA", "count"),
        Loyer_Moy=("Loyer_FCFA", "mean"),
        Transport_Moy=("Transport_FCFA", "mean"),
        Alim_Moy=("Alimentation_FCFA", "mean"),
        Budget_Moy=("Budget_Total_FCFA", "mean"),
        Budget_Med=("Budget_Total_FCFA", "median")
    ).round(0).reset_index()

    st.dataframe(synthese, use_container_width=True, hide_index=True)

    csv_export = synthese.to_csv(index=False).encode("utf-8")
    st.download_button(
        "📥 Exporter la synthèse (CSV)",
        data=csv_export,
        file_name="synthese_budget_etudiant_ci.csv",
        mime="text/csv"
    )

# --- ENCART INSIGHTS DYNAMIQUES ---
st.info(
    f"💡 **Lecture rapide de la sélection ({len(df_filtre)} étudiants) :** "
    f"L'alimentation représente **{part_alim:.1f} %** des dépenses totales. "
    f"Le transport moyen s'élève à **{df_filtre['Transport_FCFA'].mean():,.0f} FCFA** "
    f"et le loyer moyen à **{df_filtre['Loyer_FCFA'].mean():,.0f} FCFA**."
)