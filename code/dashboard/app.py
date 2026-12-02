"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Dashboard interactif de l'apprentissage du perceptron (Streamlit + Plotly).

Il lit les CSV de donnees_dashboard/ produits par les scripts d'entraînement et d'évaluation. Les pages
sont regroupées en deux sections (niveaux de test, plateau de base) et chacune montre au plus deux
graphiques, expliqués. L'optimalité est mesurée par rapport à mes coups : sur une décision, le perceptron
est optimal s'il garde les mêmes 3 cartes que moi.

Lancement depuis la racine du projet :
    pip install -r requirements-dashboard.txt
    streamlit run dashboard/app.py
"""

import math
import os
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Streamlit lance ce fichier depuis dashboard/ : on rend les dossiers du projet importables.
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER_DONNEES = os.path.join(RACINE, "donnees_dashboard")
if RACINE not in sys.path:
    sys.path.insert(0, RACINE)

# Couleurs fixes partout dans le dashboard.
BLEU = "#2f6db5"
GRIS = "#9aa3ad"
ROUGE = "#c8423b"
VERT = "#2e8b57"
ORANGE = "#d98a1c"
TEXTE_ERREUR = "#444444"
FAMILLES = {
    "rapprochement": "Progression", "alignement": "Progression", "avance": "Progression",
    "tapis_favorable": "Progression", "vitesse": "Progression",
    "chute": "Danger plateau", "bloque": "Danger plateau", "obstacle_devant": "Danger plateau",
    "expose_tir": "Ennemis", "tir_mortel": "Ennemis", "cible_en_ligne": "Ennemis", "case_occupee": "Ennemis",
    "rotation_opposee": "Habitudes", "position_deja_visee": "Habitudes",
    "action_repetee": "Habitudes", "rotation_sans_avancer": "Habitudes",
    "biais": "Biais",
}
COULEURS_FAMILLES = {
    "Progression": VERT, "Danger plateau": ROUGE, "Ennemis": ORANGE, "Habitudes": BLEU, "Biais": GRIS,
}
NOMS_LISIBLES = {
    "rapprochement": "Se rapproche de l'objectif", "alignement": "S'aligne sur l'objectif",
    "avance": "Avance", "vitesse": "Vitesse de la carte", "bloque": "Bute contre un mur",
    "chute": "Tombe dans un trou", "tapis_favorable": "Tapis qui l'aide",
    "obstacle_devant": "Obstacle devant", "rotation_opposee": "Annule la rotation précédente",
    "position_deja_visee": "Revient sur une case déjà visée", "action_repetee": "Répète la même action",
    "rotation_sans_avancer": "Tourne en rond", "expose_tir": "Se met dans la ligne de tir",
    "tir_mortel": "Tir qui le détruirait", "cible_en_ligne": "Vise un ennemi",
    "case_occupee": "Pousse un robot", "biais": "Biais",
}
NOMS_MODELES = {"oracle": "Modèle de l'oracle", "humain": "Modèle humain"}
GABARIT = "plotly_white"
# Fichiers produits par scripts/apprentissage.py et scripts/entrainer_plateau.py.
FICHIERS_ENTRAINEMENT = (
    "epoques", "evaluations", "poids", "comparaison", "niveaux",
    "trajectoires", "plateau_parties", "plateau_poids", "plateau_evaluation",
)


# ----- chargement des données

@st.cache_data
def lire(nom):
    """
    Role : lit un CSV du dossier donnees_dashboard (le résultat est gardé en mémoire par Streamlit).
    Entrees : nom (str) : nom du fichier sans extension
    Sorties : pandas.DataFrame : contenu du fichier
    Pré-requis : le fichier existe (voir les scripts d'entraînement)
    """
    return pd.read_csv(os.path.join(DOSSIER_DONNEES, nom + ".csv"), encoding="utf-8-sig")


def lire_optionnel(nom):
    """
    Role : lit un CSV produit à partir des parties humaines, sans le garder en mémoire (il change après
           chaque nouvelle évaluation).
    Entrees : nom (str) : nom du fichier sans extension
    Sorties : pandas.DataFrame ou None : contenu du fichier, None s'il n'existe pas encore
    Pré-requis : aucun
    """
    chemin = os.path.join(DOSSIER_DONNEES, nom + ".csv")
    if not os.path.exists(chemin):
        return None
    return pd.read_csv(chemin, encoding="utf-8-sig")


def fichiers_manquants():
    """
    Role : liste les CSV d'entraînement attendus qui n'existent pas encore.
    Entrees : aucune
    Sorties : list : noms des fichiers manquants
    Pré-requis : aucun
    """
    manquants = []
    for nom in FICHIERS_ENTRAINEMENT:
        if not os.path.exists(os.path.join(DOSSIER_DONNEES, nom + ".csv")):
            manquants.append(nom + ".csv")
    return manquants


def resultats_plateau():
    """
    Role : calcule les moyennes avant et après l'entraînement sur le plateau, sur les mêmes parties d'évaluation.
    Entrees : aucune
    Sorties : tuple : (avant, après), deux pandas.Series
    Pré-requis : plateau_evaluation.csv existe
    """
    evaluation = lire("plateau_evaluation").copy()
    evaluation["victoire_drapeaux"] = (evaluation.victoire == "drapeaux").astype(float)
    colonnes = ["victoire_drapeaux", "morts_tir", "morts_chute", "cartes_jouees"]
    moyennes = evaluation.groupby("moment")[colonnes].mean()
    return moyennes.loc["avant"], moyennes.loc["apres"]


# ----- aides d'affichage

def explication(montre, lire_comment):
    """
    Role : affiche sous un titre ce que montre le graphique et comment le lire.
    Entrees : montre (str), lire_comment (str) : textes en markdown
    Sorties : aucune
    Pré-requis : aucun
    """
    st.markdown("**Ce que montre le graphique.** " + montre)
    st.caption("Comment le lire : " + lire_comment)


def tracer(figure, hauteur=380):
    """
    Role : applique la mise en forme commune et affiche une figure Plotly.
    Entrees : figure (plotly Figure) ; hauteur (int) : hauteur en pixels
    Sorties : aucune
    Pré-requis : aucun
    """
    figure.update_layout(
        template=GABARIT, height=hauteur, margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    st.plotly_chart(figure, width="stretch")


def bande_revision(figure, epoques):
    """
    Role : grise la phase de révision (tous les niveaux à chaque époque) sur un graphique par époque.
    Entrees : figure (plotly Figure) ; epoques (pandas.DataFrame) : contenu de epoques.csv
    Sorties : aucune
    Pré-requis : la colonne phase existe
    """
    revision = epoques[epoques["phase"] == "revision"]["epoque"]
    if not revision.empty:
        figure.add_vrect(
            x0=revision.min() - 0.5, x1=revision.max() + 0.5, fillcolor=BLEU, opacity=0.07,
            line_width=0, annotation_text="révision", annotation_position="top left",
        )


def ajouter_familles(poids):
    """
    Role : ajoute à un tableau de poids la famille et le nom lisible de chaque caractéristique.
    Entrees : poids (pandas.DataFrame) : tableau avec une colonne caracteristique
    Sorties : pandas.DataFrame : copie enrichie des colonnes famille et nom
    Pré-requis : aucun
    """
    poids = poids.copy()
    poids["famille"] = poids["caracteristique"].map(FAMILLES).fillna("Habitudes")
    poids["nom"] = poids["caracteristique"].map(NOMS_LISIBLES).fillna(poids["caracteristique"])
    return poids


def message_sans_parties_humaines():
    """
    Role : explique comment produire les données d'optimalité quand elles n'existent pas encore.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : aucun
    """
    st.info(
        "Aucune partie humaine évaluée pour l'instant : il faut jouer quelques parties avec "
        "`python3 jouer_humain.py`, lancer `python3 scripts/evaluer_humain.py`, puis recharger cette page."
    )


# ----- accueil

def page_accueil():
    """
    Role : page d'accueil : les chiffres clés et le plan du dashboard.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : epoques.csv et plateau_evaluation.csv existent ; accord_humain.csv est facultatif
    """
    st.title("Perceptron RoboRally")
    st.write(
        "J'ai entraîné un perceptron à une couche à jouer à RoboRally : seul sur 6 petits niveaux de test, "
        "puis, en repartant des poids initiaux, en vraies parties à 4 robots sur le plateau de base. "
        "J'ai ensuite comparé ses choix aux miens : **une main est jugée optimale si c'est celle que j'ai jouée**."
    )
    fin = lire("epoques").iloc[-1]
    avant, apres = resultats_plateau()
    accord = lire_optionnel("accord_humain")
    colonne_1, colonne_2, colonne_3 = st.columns(3)
    colonne_1.metric("Réussite sur les niveaux", f"{fin.reussite_moyenne_evaluation:.0%}",
                     help="part des départs où le robot atteint l'objectif, après l'entraînement")
    colonne_2.metric("Victoires aux drapeaux (plateau)", f"{apres.victoire_drapeaux:.0%}",
                     f"{100 * (apres.victoire_drapeaux - avant.victoire_drapeaux):+.0f} points avec l'entraînement")
    if accord is None:
        colonne_3.metric("Optimalité (coups humains)", "–", help="lancer scripts/evaluer_humain.py")
    else:
        colonne_3.metric("Optimalité (coups humains)", f"{accord.perceptron_optimal.mean():.0%}",
                         f"{100 * (accord.perceptron_optimal.mean() - 0.1):+.0f} points par rapport au hasard",
                         help=f"mêmes 3 cartes que moi, sur {len(accord)} décisions")

    st.subheader("Les pages")
    st.markdown(
        "- **Niveaux de test** : la réussite au fil des époques, le transfert d'un niveau à l'autre, "
        "les poids appris et chaque niveau rejoué comme dans le jeu.\n"
        "- **Plateau de base** : les résultats en vraie partie, l'optimalité par rapport à mes coups, "
        "et la comparaison entre le modèle corrigé par l'oracle et celui corrigé par mes coups."
    )


# ----- niveaux de test

def page_progression():
    """
    Role : niveaux de test : la réussite au fil des époques et la comparaison aux stratégies de référence.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : epoques.csv et comparaison.csv existent
    """
    epoques = lire("epoques")
    comparaison = lire("comparaison")
    st.title("Le perceptron apprend-il ?")
    st.write(
        "Le perceptron s'entraîne sur 6 niveaux de difficulté croissante, l'un après l'autre (époques 1 à 48), "
        "puis sur tous à la fois (révision, époques 49 à 56). Après chaque époque, je le teste sur les 6 niveaux "
        "sans le laisser apprendre."
    )
    debut = epoques.iloc[0]
    fin = epoques.iloc[-1]
    colonne_1, colonne_2, colonne_3 = st.columns(3)
    colonne_1.metric(
        "Réussite moyenne", f"{fin.reussite_moyenne_evaluation:.0%}",
        f"{100 * (fin.reussite_moyenne_evaluation - debut.reussite_moyenne_evaluation):+.0f} points depuis l'époque 0")
    colonne_2.metric(
        "Actions du plus court chemin", f"{fin.precision_moyenne:.0%}",
        f"{100 * (fin.precision_moyenne - debut.precision_moyenne):+.0f} points depuis l'époque 0",
        help="part des cases où l'action choisie fait partie d'un plus court chemin vers l'objectif")
    colonne_3.metric("Corrections faites", f"{int(fin.erreurs_cumulees)}",
                     f"sur {int(fin.exemples_cumules)} coups joués", delta_color="off")

    st.subheader("La réussite passe de 4 % à 100 %")
    explication(
        "la part des départs réussis et la part des cases où le perceptron choisit une action du plus court chemin.",
        "la réussite stagne vers 70 % tant que les niveaux 4 à 6 (trous, tapis piège) sont vus un par un ; "
        "la révision (zone bleutée), qui les mélange, les débloque.",
    )
    figure = go.Figure()
    figure.add_scatter(x=epoques.epoque, y=epoques.reussite_moyenne_evaluation, name="Réussite",
                       line=dict(color=BLEU, width=3))
    figure.add_scatter(x=epoques.epoque, y=epoques.precision_moyenne, name="Actions du plus court chemin",
                       line=dict(color=VERT, width=2, dash="dot"))
    bande_revision(figure, epoques)
    figure.update_yaxes(tickformat=".0%", range=[0, 1.05], title=None)
    figure.update_xaxes(title="Époque")
    tracer(figure, 340)

    st.subheader("Il fait aussi bien que le plus court chemin")
    explication(
        "la réussite par niveau du perceptron avant et après apprentissage, d'une stratégie gloutonne "
        "(toujours vers l'objectif) et du plus court chemin.",
        "le perceptron final atteint 100 % partout, alors que la stratégie gloutonne échoue dès qu'un mur ou "
        "des trous imposent un détour.",
    )
    noms = {"perceptron_initial": "Perceptron avant", "gloutonne": "Gloutonne",
            "perceptron_final": "Perceptron après", "optimale": "Plus court chemin"}
    donnees = comparaison.assign(strategie=comparaison.strategie.map(noms))
    figure = px.bar(donnees, x="niveau", y="taux_reussite", color="strategie", barmode="group",
                    category_orders={"strategie": list(noms.values())},
                    color_discrete_sequence=[GRIS, ORANGE, BLEU, VERT],
                    labels=dict(niveau="", taux_reussite="Réussite", strategie=""))
    figure.update_yaxes(tickformat=".0%")
    tracer(figure, 320)


def page_transfert():
    """
    Role : niveaux de test : le transfert entre niveaux et les erreurs d'entraînement.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : evaluations.csv et epoques.csv existent
    """
    evaluations = lire("evaluations")
    epoques = lire("epoques")
    st.title("Transfert et erreurs")

    st.subheader("Ce qu'il apprend sur un niveau sert aux autres")
    explication(
        "la réussite sur chaque niveau (ligne) après chaque époque (colonne).",
        "plus la case est foncée, plus le perceptron réussit. Le tapis (niveau 3) est réussi avant d'être "
        "entraîné, et les niveaux 1 à 3 restent foncés : il n'oublie pas.",
    )
    grille = evaluations.pivot_table(index="niveau_evalue", columns="epoque", values="taux_reussite")
    grille = grille.loc[evaluations.sort_values("ordre_niveau")["niveau_evalue"].unique()]
    figure = px.imshow(grille, color_continuous_scale="Blues", zmin=0, zmax=1, aspect="auto",
                       labels=dict(x="Époque", y="", color="Réussite"))
    tracer(figure, 300)

    st.subheader("Chaque nouveau niveau relance les erreurs")
    explication(
        "la part des coups où le perceptron s'est trompé pendant l'entraînement (ligne) et les échecs "
        "silencieux (barres) : des parties ratées sans aucune correction.",
        "les pics marquent l'arrivée d'un niveau nouveau, puis l'erreur retombe. Les échecs silencieux "
        "disparaissent à la révision.",
    )
    figure = go.Figure()
    figure.add_bar(x=epoques.epoque, y=epoques.echecs_silencieux, name="Échecs silencieux",
                   marker_color=ROUGE, opacity=0.5, yaxis="y2")
    figure.add_scatter(x=epoques.epoque, y=epoques.taux_erreur_entrainement, name="Taux d'erreur",
                       line=dict(color=BLEU, width=2))
    bande_revision(figure, epoques)
    figure.update_layout(yaxis=dict(tickformat=".0%", title=None),
                         yaxis2=dict(overlaying="y", side="right", showgrid=False, title="Échecs silencieux",
                                     dtick=1, rangemode="tozero"))
    figure.update_xaxes(title="Époque")
    tracer(figure, 320)


def page_poids():
    """
    Role : niveaux de test : l'évolution des poids et les poids finaux.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : poids.csv existe
    """
    poids = ajouter_familles(lire("poids"))
    st.title("Ce qu'il apprend : les poids")
    st.write(
        "Le perceptron donne un score à chaque action : a = b + w₁x₁ + … + w₁₆x₁₆, où les xᵢ décrivent "
        "la situation. Quand il se trompe, il corrige : wᵢ ← wᵢ + 0,1 × étiquette × xᵢ."
    )

    st.subheader("Chaque obstacle fait bouger « son » poids")
    explication(
        "la valeur des poids choisis au fil des époques : positif = action encouragée, négatif = découragée.",
        "« tombe dans un trou » reste à 0 tant que le robot n'a pas vu de trou, puis descend à partir du "
        "niveau 4 ; « bute contre un mur » devient négatif dès le niveau 2.",
    )
    choix = st.multiselect(
        "Caractéristiques", sorted(poids.nom.unique()),
        default=["Se rapproche de l'objectif", "Tombe dans un trou", "Bute contre un mur", "Tapis qui l'aide"],
    )
    figure = px.line(poids[poids.nom.isin(choix)], x="epoque", y="poids", color="nom",
                     labels=dict(epoque="Époque", poids="Poids", nom=""))
    figure.add_hline(y=0, line_color=GRIS)
    tracer(figure, 340)

    st.subheader("Ce qu'il a retenu à la fin des niveaux")
    explication(
        "les poids finaux, du plus encouragé au plus pénalisé, colorés par famille.",
        "les poids « ennemis » valent 0 ici car le robot est seul dans les niveaux ; ils s'apprennent "
        "sur le plateau de base.",
    )
    finaux = poids[poids.epoque == poids.epoque.max()].sort_values("poids")
    figure = px.bar(finaux, x="poids", y="nom", color="famille", orientation="h",
                    color_discrete_map=COULEURS_FAMILLES,
                    labels=dict(poids="Poids final", nom="", famille=""))
    figure.add_vline(x=0, line_color=GRIS)
    tracer(figure, 440)


@st.cache_data
def animation_episode(nom_niveau, epoque, depart, rang, nombre):
    """
    Role : anime, avec le dessin pygame du jeu, l'épisode d'évaluation d'un départ à une époque
           (le résultat est gardé en mémoire par Streamlit).
    Entrees : nom_niveau (str) ; epoque (int) : époque globale ; depart (int) : numéro du départ ;
              rang, nombre (int) : époque affichée sur ce niveau (rang / nombre)
    Sorties : bytes : animation GIF
    Pré-requis : trajectoires.csv contient cet épisode
    """
    from affichage.rendu_niveau import animer_episode
    from regles.niveaux import trouver_niveau

    trajectoires = lire("trajectoires")
    coups = trajectoires[(trajectoires.niveau == nom_niveau) & (trajectoires.epoque == epoque)
                         & (trajectoires.depart_id == depart)].sort_values("etape")
    return animer_episode(trouver_niveau(nom_niveau), coups.to_dict("records"), coups.issue.iloc[0],
                          rang, nombre, depart)


@st.cache_data
def image_des_departs(nom_niveau, epoque, rang, nombre):
    """
    Role : plateau du niveau, dessiné comme dans pygame, avec chaque départ en vert (objectif atteint)
           ou en rouge (échec) à l'époque choisie (le résultat est gardé en mémoire par Streamlit).
    Entrees : nom_niveau (str) ; epoque (int) : époque globale ; rang, nombre (int) : époque affichée sur ce niveau
    Sorties : bytes : image PNG
    Pré-requis : trajectoires.csv contient ce niveau à cette époque
    """
    from affichage.rendu_niveau import image_departs
    from regles.niveaux import trouver_niveau

    trajectoires = lire("trajectoires")
    donnees = trajectoires[(trajectoires.niveau == nom_niveau) & (trajectoires.epoque == epoque)]
    # Tous les coups d'un même départ portent l'issue de l'épisode : on en garde un par départ.
    issues = donnees.groupby("depart_id").issue.first().sort_index()
    return image_departs(trouver_niveau(nom_niveau), list(issues), rang, nombre)


def page_niveaux():
    """
    Role : niveaux de test : un niveau en détail, dessiné comme dans pygame, à l'une de ses 8 époques
           d'entraînement.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : niveaux.csv, trajectoires.csv et evaluations.csv existent
    """
    niveaux = lire("niveaux").sort_values("ordre")
    evaluations = lire("evaluations")
    st.title("Niveau par niveau")

    colonne_1, colonne_2, colonne_3 = st.columns([2, 2, 1])
    # Liste déroulante : on affiche « nom : description » et on retrouve le nom du niveau choisi.
    libelles = []
    nom_par_libelle = {}
    for nom, description in niveaux[["niveau", "description"]].itertuples(index=False):
        libelle = nom + " : " + description
        libelles.append(libelle)
        nom_par_libelle[libelle] = nom
    niveau = nom_par_libelle[colonne_1.selectbox("Niveau", libelles)]
    # Seules les époques où ce niveau est entraîné (8 par niveau, avant la révision) sont proposées.
    epoques = sorted(evaluations[(evaluations.phase == "niveaux")
                                 & (evaluations.niveau_entraine == niveau)].epoque.unique())
    rang = colonne_2.slider("Époque d'entraînement sur ce niveau", 1, len(epoques), len(epoques))
    epoque = int(epoques[rang - 1])
    departs = int(niveaux.set_index("niveau").departs[niveau])
    depart = colonne_3.selectbox("Départ", range(1, departs + 1))

    ligne = evaluations[(evaluations.niveau_evalue == niveau) & (evaluations.epoque == epoque)].iloc[0]
    colonne_1, colonne_2, colonne_3 = st.columns(3)
    colonne_1.metric("Départs réussis", f"{ligne.taux_reussite:.0%}")
    colonne_2.metric("Efficacité", f"{ligne.efficacite:.0%}", help="actions minimales ÷ actions jouées")
    colonne_3.metric("Actions du plus court chemin", f"{ligne.precision_decisions:.0%}")

    st.subheader("La partie, comme dans le jeu")
    st.image(animation_episode(niveau, epoque, depart, rang, len(epoques)))
    st.caption("Le robot joue sans apprendre, coup par coup ; le trait orange suit son chemin. "
               "L'animation recommence en boucle.")

    st.subheader("Les départs réussis et les départs ratés")
    st.image(image_des_departs(niveau, epoque, rang, len(epoques)))
    st.caption("Chaque disque est un départ, numéroté comme dans la liste « Départ » ; la flèche indique "
               "l'orientation du robot au départ. Vert : le robot atteint l'objectif ; rouge : il tombe dans "
               "un trou ou n'arrive pas en 30 coups.")

    with st.expander("Pourquoi il échoue, époque après époque"):
        donnees = evaluations[(evaluations.niveau_evalue == niveau) & evaluations.epoque.isin(epoques)].copy()
        rang_par_epoque = {}
        for position in range(len(epoques)):
            rang_par_epoque[epoques[position]] = position + 1
        donnees["rang"] = donnees.epoque.map(rang_par_epoque)
        donnees = donnees.melt(id_vars="rang", value_vars=["chutes", "temps_depasse", "blocages"],
                               var_name="cause", value_name="nombre")
        donnees["cause"] = donnees.cause.map({"chutes": "Chutes", "temps_depasse": "Temps dépassé",
                                              "blocages": "Coups bloqués (mur ou bord)"})
        figure = px.bar(donnees, x="rang", y="nombre", color="cause",
                        color_discrete_sequence=[ROUGE, GRIS, ORANGE],
                        labels=dict(rang="Époque sur ce niveau", nombre="Nombre", cause=""))
        figure.update_xaxes(dtick=1)
        figure.add_vline(x=rang, line_dash="dash", line_color=BLEU)
        tracer(figure, 300)


# ----- plateau de base

def page_plateau():
    """
    Role : plateau de base : les résultats en vraie partie, avant et après l'entraînement, et les poids appris.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : plateau_evaluation.csv, plateau_parties.csv et plateau_poids.csv existent
    """
    parties = lire("plateau_parties")
    poids = ajouter_familles(lire("plateau_poids"))
    st.title("Sur le plateau de base")
    st.write(
        "4 robots (2 équipes) jouent de vraies parties sur le plateau 12 × 12 : 5 cartes tirées, 3 gardées, "
        "tapis, trous et tirs. Le perceptron part des poids initiaux (tous nuls) et joue les deux équipes ; "
        "à chaque main qu'il choisit, un oracle simule les 10 mains possibles et le corrige si la sienne "
        "n'était pas l'une des meilleures."
    )
    avant, apres = resultats_plateau()
    colonne_1, colonne_2, colonne_3, colonne_4 = st.columns(4)
    colonne_1.metric("Victoires aux drapeaux", f"{apres.victoire_drapeaux:.0%}",
                     f"{100 * (apres.victoire_drapeaux - avant.victoire_drapeaux):+.0f} points")
    colonne_2.metric("Morts par tir / partie", f"{apres.morts_tir:.2f}",
                     f"{apres.morts_tir - avant.morts_tir:+.2f}", delta_color="inverse")
    colonne_3.metric("Chutes / partie", f"{apres.morts_chute:.2f}",
                     f"{apres.morts_chute - avant.morts_chute:+.2f}", delta_color="inverse")
    colonne_4.metric("Cartes / partie", f"{apres.cartes_jouees:.0f}",
                     f"{apres.cartes_jouees - avant.cartes_jouees:+.0f}", delta_color="inverse")
    st.caption("Mesuré sur les mêmes 50 parties, jouées sans apprendre, avant puis après "
               f"l'entraînement de {len(parties)} parties. La flèche compare à « avant ».")

    st.subheader("Il apprend à éviter les trous et les tirs")
    explication(
        "l'évolution des poids pendant l'entraînement sur le plateau, à partir de poids nuls.",
        "dès les premières parties, « tombe dans un trou » et « se met dans la ligne de tir » deviennent "
        "fortement négatifs : ce sont les deux comportements les plus pénalisés à la fin.",
    )
    familles = st.multiselect("Familles", list(COULEURS_FAMILLES), default=["Ennemis", "Danger plateau"])
    donnees = poids[poids.famille.isin(familles)].copy()
    donnees["courbe"] = donnees.famille + " : " + donnees.nom
    figure = px.line(donnees, x="partie", y="poids", color="courbe",
                     labels=dict(partie="Partie d'entraînement", poids="Poids", courbe=""))
    figure.add_hline(y=0, line_color=GRIS)
    figure.update_layout(legend=dict(orientation="v", x=1.02, y=1))
    tracer(figure, 420)


def page_optimalite():
    """
    Role : plateau de base : optimalité du perceptron, mesurée par rapport à mes coups.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : accord_humain.csv produit par scripts/evaluer_humain.py (sinon un message l'explique)
    """
    st.title("Optimalité : joue-t-il comme moi ?")
    st.write(
        "Mes coups servent de référence : **une main est optimale si c'est celle que j'ai jouée**. "
        "Chaque partie que j'ai jouée à la main est rejouée à l'identique et, à chaque décision, le perceptron "
        "choisit 3 cartes parmi les mêmes 5, dans le même état de jeu."
    )
    accord = lire_optionnel("accord_humain")
    if accord is None:
        message_sans_parties_humaines()
        return
    colonne_1, colonne_2, colonne_3, colonne_4 = st.columns(4)
    colonne_1.metric("Optimalité", f"{accord.perceptron_optimal.mean():.0%}",
                     help="décisions où le perceptron garde les mêmes 3 cartes que moi ; au hasard : 10 %")
    colonne_2.metric("Même séquence d'actions", f"{accord.meme_sequence.mean():.0%}",
                     help="les 3 actions jouées dans le même ordre (les vitesses peuvent différer)")
    colonne_3.metric("Rang moyen de ma main", f"{accord.rang_main_humaine.mean():.1f} / 10",
                     help="place de ma main dans le classement des 10 mains par le perceptron "
                          "(1 = son premier choix) ; au hasard : 5,5")
    colonne_4.metric(f"Décisions comparées ({accord.fichier.nunique()} parties)", f"{len(accord)}")

    top3 = (accord.rang_main_humaine <= 3).mean()
    st.subheader(f"{top3:.0%} de mes mains sont dans son top 3")
    explication(
        "la place de ma main dans le classement des 10 mains possibles par le perceptron "
        "(1 = c'est exactement la main qu'il aurait jouée, donc une décision optimale).",
        "plus les barres sont hautes à gauche, plus il pense comme moi ; au hasard, les 10 barres "
        "auraient la même hauteur (ligne pointillée).",
    )
    rangs = accord.rang_main_humaine.value_counts(normalize=True).reindex(range(1, 11), fill_value=0)
    figure = go.Figure(go.Bar(x=rangs.index, y=rangs.values,
                              marker_color=[VERT] + [BLEU] * 9,
                              hovertemplate="rang %{x} : %{y:.0%} des décisions<extra></extra>"))
    figure.add_hline(y=0.1, line_dash="dash", line_color=GRIS, annotation_text="hasard",
                     annotation_position="top right")
    figure.update_xaxes(title="Rang de ma main (1 = premier choix du perceptron)", dtick=1)
    figure.update_yaxes(tickformat=".0%", title=None)
    tracer(figure, 320)

    with st.expander("Les décisions où le perceptron n'a pas joué comme moi"):
        differentes = accord[accord.perceptron_optimal == 0]
        st.dataframe(
            differentes[["fichier", "tour", "robot", "cartes_tirees", "main_humaine", "main_perceptron",
                         "rang_main_humaine"]]
            .rename(columns={"fichier": "Partie", "tour": "Tour", "robot": "Robot",
                             "cartes_tirees": "Cartes tirées", "main_humaine": "Ma main",
                             "main_perceptron": "Main du perceptron", "rang_main_humaine": "Rang de ma main"}),
            hide_index=True,
        )


def page_oracle_humain():
    """
    Role : plateau de base : compare le modèle corrigé par l'oracle et le modèle corrigé par mes coups.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : comparaison_modeles.csv produit par scripts/entrainer_humain.py (sinon un message l'explique)
    """
    st.title("Oracle ou coups humains ?")
    st.write(
        "Les deux modèles partent des mêmes poids initiaux (tous nuls) et suivent la même règle de correction ; "
        "seule la référence change. Le modèle de l'oracle est corrigé, sur 500 parties, par une simulation qui "
        "classe les 10 mains possibles. Pour le modèle humain, **mes coups remplacent l'oracle** : à chaque "
        "décision humaine rejouée, si le perceptron préfère une autre main que la mienne, ses poids sont "
        "rapprochés de ceux de ma main."
    )
    comparaison = lire_optionnel("comparaison_modeles")
    if comparaison is None:
        st.info("Il faut lancer `python3 scripts/entrainer_humain.py` puis recharger cette page.")
        return
    comparaison = comparaison.assign(nom=comparaison.modele.map(NOMS_MODELES)).set_index("modele")
    humain = comparaison.loc["humain"]
    oracle = comparaison.loc["oracle"]
    colonne_1, colonne_2, colonne_3 = st.columns(3)
    colonne_1.metric("Optimalité du modèle humain", f"{humain.optimalite:.0%}",
                     f"{100 * (humain.optimalite - oracle.optimalite):+.0f} points par rapport à l'oracle",
                     help="mêmes 3 cartes que moi, mesuré sur une partie que le modèle n'a pas vue")
    colonne_2.metric("Duels gagnés contre l'oracle", f"{humain.part_victoires_duel:.0%}",
                     help=f"sur {int(humain.duels)} duels ; 50 % = aussi fort que l'oracle")
    accord = lire_optionnel("accord_humain")
    if accord is None:
        decisions = "–"
    else:
        decisions = f"{len(accord)}"
    colonne_3.metric("Décisions humaines utilisées", decisions,
                     help="au lieu des décisions de 500 parties corrigées par l'oracle")

    ecart = humain.optimalite - oracle.optimalite
    if abs(ecart) < 0.03:
        titre = "Les deux modèles jouent presque autant comme moi"
    elif ecart > 0:
        titre = "Le modèle humain joue davantage comme moi"
    else:
        titre = "Le modèle de l'oracle joue davantage comme moi"
    st.subheader(titre)
    explication(
        "la part des décisions où chaque modèle garde les mêmes 3 cartes que moi. Pour le modèle humain, "
        "chaque partie est testée par un modèle qui ne l'a pas vue (validation croisée).",
        f"l'écart est de {100 * ecart:+.1f} points pour le modèle humain, qui n'a appris que sur "
        f"{decisions} de mes décisions, contre 500 parties corrigées par l'oracle.",
    )
    modeles = comparaison.loc[["oracle", "humain"]]
    textes = []
    for valeur in modeles.optimalite:
        textes.append(f"{valeur:.0%}")
    figure = go.Figure(go.Bar(
        x=modeles.nom, y=modeles.optimalite, marker_color=[BLEU, VERT], text=textes, textposition="outside",
        hovertemplate="%{x} : %{y:.1%}<extra></extra>"))
    figure.add_hline(y=0.1, line_dash="dash", line_color=GRIS, annotation_text="hasard",
                     annotation_position="top left")
    figure.update_yaxes(tickformat=".0%", range=[0, 0.6], title=None)
    tracer(figure, 320)

    if humain.ic95_haut < 0.5:
        titre = "En duel, le modèle de l'oracle est un peu plus fort"
    elif humain.ic95_bas > 0.5:
        titre = "En duel, le modèle humain est un peu plus fort"
    else:
        titre = "En duel, les deux modèles font jeu égal"
    st.subheader(titre)
    explication(
        f"la part des {int(humain.duels)} duels gagnés par chaque modèle (une équipe par modèle, chaque tirage "
        "joué avec les deux couleurs), avec l'intervalle de confiance à 95 %.",
        "si l'intervalle contient 50 % (ligne pointillée), aucun des deux modèles n'est significativement "
        "plus fort que l'autre.",
    )
    part_humain = humain.victoires / humain.duels
    part_oracle = humain.defaites / humain.duels
    # Intervalle de confiance à 95 % (approximation normale de la loi binomiale), comme dans le script.
    marge_humain = 1.96 * math.sqrt(part_humain * (1 - part_humain) / humain.duels)
    marge_oracle = 1.96 * math.sqrt(part_oracle * (1 - part_oracle) / humain.duels)
    figure = go.Figure(go.Bar(
        x=[NOMS_MODELES["humain"], NOMS_MODELES["oracle"]], y=[part_humain, part_oracle],
        marker_color=[VERT, BLEU], text=[f"{part_humain:.1%}", f"{part_oracle:.1%}"], textposition="inside",
        error_y=dict(type="data", array=[marge_humain, marge_oracle], color=TEXTE_ERREUR),
        hovertemplate="%{x} : %{y:.1%} des duels gagnés<extra></extra>"))
    figure.add_hline(y=0.5, line_dash="dash", line_color=GRIS, annotation_text="égalité",
                     annotation_position="top right")
    figure.update_yaxes(tickformat=".0%", range=[0, 0.7], title=None)
    tracer(figure, 320)

    with st.expander("Détail : résultats en partie (les deux équipes jouent avec le même modèle)"):
        st.dataframe(
            modeles[["nom", "victoires_drapeaux", "morts_tir_par_partie", "chutes_par_partie", "cartes_par_partie"]]
            .rename(columns={"nom": "Modèle", "victoires_drapeaux": "Victoires aux drapeaux",
                             "morts_tir_par_partie": "Morts par tir / partie",
                             "chutes_par_partie": "Chutes / partie", "cartes_par_partie": "Cartes / partie"}),
            hide_index=True,
        )


# ----- application

def afficher_dashboard():
    """
    Role : configure la page, déclare la navigation par sections et affiche la page choisie.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : les CSV d'entraînement de donnees_dashboard existent
    """
    st.set_page_config(page_title="Perceptron RoboRally", page_icon="🤖", layout="wide")
    manquants = fichiers_manquants()
    if len(manquants) > 0:
        st.error(
            "Fichiers manquants dans donnees_dashboard : " + ", ".join(manquants) + ". Il faut lancer "
            "`python3 scripts/apprentissage.py` puis `python3 scripts/entrainer_plateau.py` (voir le README)."
        )
        st.stop()

    page = st.navigation({
        "": [st.Page(page_accueil, title="Accueil", icon="🏠", default=True)],
        "Niveaux de test": [
            st.Page(page_progression, title="Progression", icon="📈", url_path="progression"),
            st.Page(page_transfert, title="Transfert et erreurs", icon="🔁", url_path="transfert"),
            st.Page(page_poids, title="Les poids", icon="⚖️", url_path="poids"),
            st.Page(page_niveaux, title="Niveau par niveau", icon="🔍", url_path="niveaux"),
        ],
        "Plateau de base": [
            st.Page(page_plateau, title="Résultats", icon="🎲", url_path="plateau"),
            st.Page(page_optimalite, title="Optimalité (coups humains)", icon="🎯", url_path="optimalite"),
            st.Page(page_oracle_humain, title="Oracle ou coups humains", icon="🧑", url_path="oracle-humain"),
        ],
    })
    st.sidebar.caption(
        "Les données viennent des CSV de donnees_dashboard/. Pour les mettre à jour, il suffit de relancer "
        "les scripts puis de recharger la page."
    )
    page.run()


afficher_dashboard()
