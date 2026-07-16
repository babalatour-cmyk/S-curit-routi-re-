# -*- coding: utf-8 -*-
"""
==============================================================================
 OBSERVATOIRE NATIONAL DE LA SÉCURITÉ ROUTIÈRE ET DE LA MAINTENANCE
 Prototype (MVP) - Application Streamlit
==============================================================================

Description :
    Plateforme double permettant :
    1. Aux citoyens de signaler des anomalies routières (nids-de-poule,
       feux en panne, zones accidentogènes...) avec géolocalisation et photo.
    2. Aux décideurs du Ministère de visualiser, filtrer et suivre le
       traitement de ces signalements via un tableau de bord interactif.

Stack technique :
    - Streamlit (interface web)
    - Folium + streamlit-folium (cartographie interactive)
    - Plotly (graphiques décisionnels)
    - Pandas (manipulation de données)
    - st.session_state (base de données simulée en mémoire)

Auteur : Prototype généré pour présentation institutionnelle
==============================================================================
"""

import random
import uuid
from datetime import datetime, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st
import folium
from streamlit_folium import st_folium

# ==============================================================================
# 1. CONFIGURATION GÉNÉRALE DE LA PAGE
# ==============================================================================

st.set_page_config(
    page_title="Observatoire National de la Sécurité Routière",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------------------
# Palette "institution publique" : bleu nuit, vert, gris sobre
# ------------------------------------------------------------------------------
COULEUR_PRIMAIRE = "#0B3D2E"      # Vert institutionnel foncé
COULEUR_SECONDAIRE = "#123C69"   # Bleu nuit
COULEUR_ACCENT = "#F2A93B"       # Orange doux (alerte)
COULEUR_FOND = "#F5F7F6"         # Gris très clair
COULEUR_TEXTE = "#1C1C1C"

COULEURS_STATUT = {
    "En attente": "#D64545",   # Rouge
    "En cours": "#F2A93B",     # Orange
    "Résolu": "#2E8B57",       # Vert
}

COULEURS_URGENCE = {
    "Faible": "#7FB3D5",
    "Moyenne": "#F2C14E",
    "Élevée": "#D64545",
}

TYPES_ANOMALIES = [
    "Nid-de-poule",
    "Feu de signalisation en panne",
    "Zone accidentogène",
    "Éclairage public défectueux",
    "Signalisation dégradée",
    "Chaussée affaissée / effondrée",
    "Passage piéton effacé",
    "Autre",
]

STATUTS = ["En attente", "En cours", "Résolu"]
NIVEAUX_URGENCE = ["Faible", "Moyenne", "Élevée"]

# Centre de carte par défaut (Dakar, Sénégal) - facilement modifiable
CENTRE_CARTE = (14.6928, -17.4467)


# ------------------------------------------------------------------------------
# CSS personnalisé pour un rendu "institution publique" moderne et épuré
# ------------------------------------------------------------------------------
def injecter_css():
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {COULEUR_FOND};
        }}
        /* En-tête personnalisé */
        .header-container {{
            background: linear-gradient(90deg, {COULEUR_PRIMAIRE} 0%, {COULEUR_SECONDAIRE} 100%);
            padding: 1.6rem 2rem;
            border-radius: 12px;
            color: white;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 14px rgba(0,0,0,0.12);
        }}
        .header-container h1 {{
            color: white !important;
            margin-bottom: 0.2rem;
            font-size: 1.9rem;
        }}
        .header-container p {{
            color: #E6E6E6;
            margin: 0;
            font-size: 0.95rem;
        }}
        /* Cartes KPI */
        div[data-testid="stMetric"] {{
            background-color: white;
            border-radius: 10px;
            padding: 1rem 1rem 0.5rem 1rem;
            border-left: 5px solid {COULEUR_PRIMAIRE};
            box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        }}
        /* Badges de statut dans les tableaux */
        .badge {{
            padding: 3px 10px;
            border-radius: 20px;
            color: white;
            font-size: 0.8rem;
            font-weight: 600;
        }}
        /* Boutons */
        .stButton>button {{
            background-color: {COULEUR_PRIMAIRE};
            color: white;
            border-radius: 8px;
            border: none;
            font-weight: 600;
            padding: 0.5rem 1.2rem;
        }}
        .stButton>button:hover {{
            background-color: {COULEUR_SECONDAIRE};
            color: white;
        }}
        section[data-testid="stSidebar"] {{
            background-color: white;
            border-right: 1px solid #E0E0E0;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 2. BASE DE DONNÉES SIMULÉE (st.session_state)
# ==============================================================================

def generer_signalements_fictifs(n=18):
    """Génère un jeu de signalements fictifs répartis autour du centre carte,
    pour donner un rendu réaliste et impactant dès le lancement du prototype."""
    signalements = []
    for _ in range(n):
        lat = CENTRE_CARTE[0] + random.uniform(-0.06, 0.06)
        lon = CENTRE_CARTE[1] + random.uniform(-0.06, 0.06)
        date_signalement = datetime.now() - timedelta(days=random.randint(0, 45))
        statut = random.choices(STATUTS, weights=[0.45, 0.30, 0.25])[0]
        signalements.append(
            {
                "id": str(uuid.uuid4())[:8],
                "type": random.choice(TYPES_ANOMALIES),
                "description": "Signalement citoyen généré à titre de démonstration.",
                "urgence": random.choice(NIVEAUX_URGENCE),
                "statut": statut,
                "lat": lat,
                "lon": lon,
                "date": date_signalement.strftime("%Y-%m-%d"),
                "auteur": random.choice(
                    ["Citoyen anonyme", "Agent municipal", "Association de quartier"]
                ),
            }
        )
    return signalements


def initialiser_base():
    """Initialise la base simulée en session_state si elle n'existe pas déjà."""
    if "signalements" not in st.session_state:
        st.session_state.signalements = generer_signalements_fictifs()
    if "point_selectionne" not in st.session_state:
        st.session_state.point_selectionne = None
    if "dernier_envoi" not in st.session_state:
        st.session_state.dernier_envoi = None


# ==============================================================================
# 3. EN-TÊTE COMMUN
# ==============================================================================

def afficher_entete(sous_titre):
    st.markdown(
        f"""
        <div class="header-container">
            <h1>🛣️ Observatoire National de la Sécurité Routière et de la Maintenance</h1>
            <p>{sous_titre}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 4. PAGE CITOYENNE — SIGNALER UNE ANOMALIE
# ==============================================================================

def page_citoyenne():
    afficher_entete("Espace citoyen — Signalez une anomalie sur la route en quelques clics")

    col_form, col_carte = st.columns([1, 1.2])

    with col_carte:
        st.markdown("#### 📍 Étape 1 — Localisez l'anomalie")
        st.caption("Cliquez sur la carte à l'endroit exact de l'anomalie.")

        carte = folium.Map(location=CENTRE_CARTE, zoom_start=12, tiles="CartoDB positron")

        # Affiche les signalements existants en fond, pour contexte
        for s in st.session_state.signalements:
            folium.CircleMarker(
                location=[s["lat"], s["lon"]],
                radius=4,
                color=COULEURS_STATUT[s["statut"]],
                fill=True,
                fill_opacity=0.6,
                weight=1,
            ).add_to(carte)

        # Marqueur du point sélectionné par l'utilisateur
        if st.session_state.point_selectionne:
            folium.Marker(
                location=st.session_state.point_selectionne,
                icon=folium.Icon(color="red", icon="exclamation-sign"),
                tooltip="Point sélectionné",
            ).add_to(carte)

        resultat_carte = st_folium(carte, height=430, width=None, key="carte_citoyen")

        if resultat_carte and resultat_carte.get("last_clicked"):
            st.session_state.point_selectionne = (
                resultat_carte["last_clicked"]["lat"],
                resultat_carte["last_clicked"]["lng"],
            )
            st.success(
                f"Position enregistrée : "
                f"{st.session_state.point_selectionne[0]:.5f}, "
                f"{st.session_state.point_selectionne[1]:.5f}"
            )

    with col_form:
        st.markdown("#### 📝 Étape 2 — Décrivez l'anomalie")
        with st.form("formulaire_signalement", clear_on_submit=True):
            type_anomalie = st.selectbox("Type d'anomalie *", TYPES_ANOMALIES)
            urgence = st.select_slider(
                "Niveau d'urgence perçu *", options=NIVEAUX_URGENCE, value="Moyenne"
            )
            description = st.text_area(
                "Description détaillée",
                placeholder="Ex : Nid-de-poule profond sur la voie de droite, "
                "dangereux pour les deux-roues...",
            )
            photo = st.file_uploader(
                "📷 Ajouter une photo (optionnel)", type=["png", "jpg", "jpeg"]
            )
            auteur = st.text_input("Votre nom (optionnel)", placeholder="Anonyme")

            envoyer = st.form_submit_button("🚀 Envoyer le signalement")

            if envoyer:
                if not st.session_state.point_selectionne:
                    st.error(
                        "⚠️ Veuillez d'abord cliquer sur la carte pour indiquer "
                        "la position de l'anomalie."
                    )
                else:
                    nouveau = {
                        "id": str(uuid.uuid4())[:8],
                        "type": type_anomalie,
                        "description": description or "Aucune description fournie.",
                        "urgence": urgence,
                        "statut": "En attente",
                        "lat": st.session_state.point_selectionne[0],
                        "lon": st.session_state.point_selectionne[1],
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "auteur": auteur or "Anonyme",
                    }
                    st.session_state.signalements.append(nouveau)
                    st.session_state.dernier_envoi = nouveau
                    st.session_state.point_selectionne = None

        if st.session_state.dernier_envoi:
            st.markdown("---")
            st.success(
                f"✅ Signalement **{st.session_state.dernier_envoi['id']}** "
                f"envoyé avec succès ! Merci pour votre contribution civique."
            )
            st.caption(
                "Le Ministère a été notifié et traitera votre signalement "
                "selon son niveau d'urgence."
            )


# ==============================================================================
# 5. PAGE ADMINISTRATION — TABLEAU DE BORD DÉCISIONNEL
# ==============================================================================

def page_administration():
    afficher_entete(
        "Espace Administration — Pilotage et suivi des signalements pour le Ministère"
    )

    df = pd.DataFrame(st.session_state.signalements)

    # --------------------------------------------------------------------
    # 5.1 — FILTRES (barre latérale)
    # --------------------------------------------------------------------
    with st.sidebar:
        st.markdown("### 🔎 Filtres du Dashboard")
        filtre_statut = st.multiselect("Statut", STATUTS, default=STATUTS)
        filtre_urgence = st.multiselect("Urgence", NIVEAUX_URGENCE, default=NIVEAUX_URGENCE)
        filtre_type = st.multiselect(
            "Type d'anomalie", TYPES_ANOMALIES, default=TYPES_ANOMALIES
        )

    df_filtre = df[
        df["statut"].isin(filtre_statut)
        & df["urgence"].isin(filtre_urgence)
        & df["type"].isin(filtre_type)
    ]

    if df_filtre.empty:
        st.warning("Aucun signalement ne correspond aux filtres sélectionnés.")
        return

    # --------------------------------------------------------------------
    # 5.2 — INDICATEURS CLÉS (KPI)
    # --------------------------------------------------------------------
    total = len(df_filtre)
    resolus = (df_filtre["statut"] == "Résolu").sum()
    en_cours = (df_filtre["statut"] == "En cours").sum()
    en_attente = (df_filtre["statut"] == "En attente").sum()
    taux_resolution = (resolus / total * 100) if total > 0 else 0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("📌 Total signalements", total)
    k2.metric("🟥 En attente", en_attente)
    k3.metric("🟧 En cours", en_cours)
    k4.metric("🟩 Résolus", resolus)
    k5.metric("✅ Taux de résolution", f"{taux_resolution:.0f}%")

    st.markdown("---")

    # --------------------------------------------------------------------
    # 5.3 — CARTE INTERACTIVE + GRAPHIQUES
    # --------------------------------------------------------------------
    col_carte, col_graphs = st.columns([1.3, 1])

    with col_carte:
        st.markdown("#### 🗺️ Carte des signalements")
        carte_admin = folium.Map(location=CENTRE_CARTE, zoom_start=12, tiles="CartoDB positron")

        for _, s in df_filtre.iterrows():
            popup_html = f"""
            <b>{s['type']}</b><br>
            Urgence : {s['urgence']}<br>
            Statut : {s['statut']}<br>
            Date : {s['date']}<br>
            Réf : {s['id']}
            """
            folium.CircleMarker(
                location=[s["lat"], s["lon"]],
                radius=7,
                color=COULEURS_STATUT[s["statut"]],
                fill=True,
                fill_color=COULEURS_STATUT[s["statut"]],
                fill_opacity=0.85,
                weight=2,
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=s["type"],
            ).add_to(carte_admin)

        st_folium(carte_admin, height=430, width=None, key="carte_admin")

        st.caption(
            "🔴 En attente &nbsp;&nbsp; 🟠 En cours &nbsp;&nbsp; 🟢 Résolu"
        )

    with col_graphs:
        st.markdown("#### 📊 Répartition par type d'anomalie")
        df_types = df_filtre["type"].value_counts().reset_index()
        df_types.columns = ["type", "nombre"]
        fig_types = px.bar(
            df_types,
            x="nombre",
            y="type",
            orientation="h",
            color="nombre",
            color_continuous_scale=["#123C69", "#0B3D2E"],
        )
        fig_types.update_layout(
            showlegend=False,
            height=250,
            margin=dict(l=0, r=0, t=10, b=0),
            coloraxis_showscale=False,
            yaxis_title=None,
            xaxis_title=None,
        )
        st.plotly_chart(fig_types, use_container_width=True)

        st.markdown("#### 🥧 Répartition par statut")
        df_statuts = df_filtre["statut"].value_counts().reset_index()
        df_statuts.columns = ["statut", "nombre"]
        fig_statuts = px.pie(
            df_statuts,
            names="statut",
            values="nombre",
            color="statut",
            color_discrete_map=COULEURS_STATUT,
            hole=0.45,
        )
        fig_statuts.update_layout(
            height=250, margin=dict(l=0, r=0, t=10, b=0), showlegend=True
        )
        st.plotly_chart(fig_statuts, use_container_width=True)

    st.markdown("---")

    # --------------------------------------------------------------------
    # 5.4 — ÉVOLUTION TEMPORELLE (aide à la décision)
    # --------------------------------------------------------------------
    st.markdown("#### 📈 Évolution des signalements (45 derniers jours)")
    df_temps = df_filtre.copy()
    df_temps["date"] = pd.to_datetime(df_temps["date"])
    df_temps_group = df_temps.groupby("date").size().reset_index(name="nombre")
    fig_temps = px.line(
        df_temps_group,
        x="date",
        y="nombre",
        markers=True,
    )
    fig_temps.update_traces(line_color=COULEUR_PRIMAIRE)
    fig_temps.update_layout(height=220, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig_temps, use_container_width=True)

    st.markdown("---")

    # --------------------------------------------------------------------
    # 5.5 — TABLEAU INTERACTIF DE SUIVI (mise à jour des statuts)
    # --------------------------------------------------------------------
    st.markdown("#### 🛠️ Suivi et mise à jour des signalements")
    st.caption(
        "Modifiez directement le statut d'un signalement dans la colonne "
        "**Statut** ci-dessous, puis cliquez sur *Enregistrer les modifications*."
    )

    df_edition = df_filtre[
        ["id", "type", "urgence", "statut", "date", "auteur", "description"]
    ].reset_index(drop=True)

    df_modifie = st.data_editor(
        df_edition,
        column_config={
            "id": st.column_config.TextColumn("Réf.", disabled=True, width="small"),
            "type": st.column_config.TextColumn("Type", disabled=True),
            "urgence": st.column_config.SelectboxColumn(
                "Urgence", options=NIVEAUX_URGENCE
            ),
            "statut": st.column_config.SelectboxColumn(
                "Statut", options=STATUTS, required=True
            ),
            "date": st.column_config.TextColumn("Date", disabled=True, width="small"),
            "auteur": st.column_config.TextColumn("Auteur", disabled=True),
            "description": st.column_config.TextColumn("Description", width="large"),
        },
        hide_index=True,
        use_container_width=True,
        key="editeur_signalements",
    )

    if st.button("💾 Enregistrer les modifications"):
        # Répercute les modifications du tableau vers la base simulée
        maj = df_modifie.set_index("id").to_dict("index")
        for s in st.session_state.signalements:
            if s["id"] in maj:
                s["statut"] = maj[s["id"]]["statut"]
                s["urgence"] = maj[s["id"]]["urgence"]
                s["description"] = maj[s["id"]]["description"]
        st.success("✅ Modifications enregistrées avec succès.")
        st.rerun()

    # --------------------------------------------------------------------
    # 5.6 — EXPORT (bonus démonstration)
    # --------------------------------------------------------------------
    with st.expander("📤 Exporter les données (CSV)"):
        st.download_button(
            "Télécharger les signalements filtrés (.csv)",
            data=df_filtre.to_csv(index=False).encode("utf-8"),
            file_name="signalements_securite_routiere.csv",
            mime="text/csv",
        )


# ==============================================================================
# 6. NAVIGATION PRINCIPALE
# ==============================================================================

def main():
    injecter_css()
    initialiser_base()

    with st.sidebar:
        st.markdown("## 🧭 Navigation")
        page = st.radio(
            "Choisissez un espace :",
            ["🚨 Signaler une anomalie", "📊 Espace Administration & Dashboard"],
            label_visibility="collapsed",
        )
        st.markdown("---")
        st.caption(
            "Prototype MVP — Observatoire National de la Sécurité "
            "Routière et de la Maintenance.\n\n"
            "Démonstration à but institutionnel."
        )

    if page == "🚨 Signaler une anomalie":
        page_citoyenne()
    else:
        page_administration()


if __name__ == "__main__":
    main()
