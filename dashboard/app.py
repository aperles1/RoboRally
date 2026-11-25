"""
Auteur : Perles Alexis
Date de dernière modification : 25/11/2026
Contenu : Dashboard interactif de l'apprentissage du perceptron (Streamlit + Plotly).

Il lit les CSV de donnees_dashboard/ produits par les scripts d'entraînement et
d'évaluation. Les pages sont regroupées en trois sections (niveaux de test, plateau
de base) et chacune montre au plus deux graphiques, expliqués.

L'optimalité est mesurée par rapport aux coups humains : sur une décision, le
perceptron est optimal s'il garde les mêmes 3 cartes que le joueur humain.

Lancement depuis la racine du projet :
    pip install -r requirements-dashboard.txt
    streamlit run dashboard/app.py
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_DONNEES = RACINE / "donnees_dashboard"
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

# Couleurs fixes partout dans le dashboard.
BLEU, GRIS, ROUGE, VERT, ORANGE = "#2f6db5", "#9aa3ad", "#c8423b", "#2e8b57", "#d98a1c"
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
GABARIT = "plotly_white"
# Fichiers produits par scripts/apprentissage.py et scripts/entrainer_plateau.py.
FICHIERS_ENTRAINEMENT = (
    "epoques", "evaluations", "poids", "comparaison", "niveaux",
    "precision_cases", "trajectoires", "plateau_parties", "plateau_poids", "plateau_evaluation",
)


# ----- chargement

@st.cache_data
def lire(nom):
    """
    Role : lit un CSV du dossier donnees_dashboard (avec cache).
    Entrees : nom (str) : nom du fichier sans extension
    Sorties : pandas.DataFrame
    Pré-requis : le fichier existe (voir les scripts d'entraînement)
    """
    return pd.read_csv(DOSSIER_DONNEES / f"{nom}.csv", encoding="utf-8-sig")


def lire_optionnel(nom):
    """
    Role : lit un CSV produit par scripts/evaluer_humain.py, sans cache (il change après chaque partie évaluée).
    Entrees : nom (str) : nom du fichier sans extension
    Sorties : pandas.DataFrame ou None si le fichier n'existe pas encore
    Pré-requis : aucun
    """
    chemin = DOSSIER_DONNEES / f"{nom}.csv"
    return pd.read_csv(chemin, encoding="utf-8-sig") if chemin.exists() else None


def fichiers_manquants():
    """
    Role : liste les CSV d'entraînement attendus qui n'existent pas encore.
    Entrees : aucune
    Sorties : liste de noms de fichiers
    Pré-requis : aucun
    """
    return [f"{nom}.csv" for nom in FICHIERS_ENTRAINEMENT if not (DOSSIER_DONNEES / f"{nom}.csv").exists()]


def resultats_plateau():
    """
    Role : moyennes avant / après l'entraînement sur le plateau, sur les mêmes parties d'évaluation.
    Entrees : aucune
    Sorties : tuple (avant, apres) de pandas.Series
    Pré-requis : plateau_evaluation.csv
    """
    evaluation = lire("plateau_evaluation").copy()
    evaluation["victoire_drapeaux"] = (evaluation.victoire == "drapeaux").astype(float)
    colonnes = ["victoire_drapeaux", "morts_tir", "morts_chute", "cartes_jouees"]
    moyennes = evaluation.groupby("moment")[colonnes].mean()
    return moyennes.loc["avant"], moyennes.loc["apres"]


def message_sans_parties_humaines():
    """
    Role : explique comment obtenir les données d'optimalité quand elles n'existent pas encore.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : aucun
    """
    st.info(
        "Aucune partie humaine évaluée pour l'instant. Jouez quelques parties avec "
        "`python3 jouer_humain.py`, puis lancez `python3 scripts/evaluer_humain.py` et rechargez cette page."
    )


# ----- aides d'affichage

def explication(montre, lire_comment):
    """
    Role : affiche sous un titre ce que montre le graphique et comment le lire.
    Entrees : montre (str), lire_comment (str) : textes en markdown
    Sorties : aucune
    Pré-requis : aucun
    """
    st.markdown(f"**Ce que ça montre.** {montre}")
    st.caption(f"Comment le lire : {lire_comment}")


def tracer(figure, hauteur=380):
    """
    Role : applique la mise en forme commune et affiche une figure Plotly.
    Entrees : figure (plotly Figure), hauteur (int) en pixels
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
    Entrees : figure (plotly Figure), epoques (DataFrame de epoques.csv)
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
    Entrees : poids (DataFrame avec une colonne caracteristique)
    Sorties : DataFrame enrichi
    Pré-requis : aucun
    """
    poids = poids.copy()
    poids["famille"] = poids["caracteristique"].map(FAMILLES).fillna("Habitudes")
    poids["nom"] = poids["caracteristique"].map(NOMS_LISIBLES).fillna(poids["caracteristique"])
    return poids


# ----- accueil

def page_accueil():
    """
    Role : page d'accueil : les quatre chiffres clés et le plan du dashboard.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : epoques.csv, plateau_evaluation.csv ; accord_humain.csv est facultatif
    """
    st.title("Perceptron RoboRally")
    st.write(
        "Un perceptron à une couche apprend à jouer à RoboRally : d'abord seul sur 6 petits niveaux "
        "de test, puis en vraies parties à 4 robots sur le plateau de base. Ses choix sont ensuite "
        "comparés aux vôtres : **une main est optimale si c'est celle que vous avez jouée**."
    )
    fin = lire("epoques").iloc[-1]
    avant, apres = resultats_plateau()
    accord = lire_optionnel("accord_humain")
    c1, c2, c3 = st.columns(3)
    c1.metric("Réussite sur les niveaux", f"{fin.reussite_moyenne_evaluation:.0%}",
              help="part des départs où le robot atteint l'objectif, après l'entraînement")
    c2.metric("Victoires aux drapeaux (plateau)", f"{apres.victoire_drapeaux:.0%}",
              f"{100 * (apres.victoire_drapeaux - avant.victoire_drapeaux):+.0f} points avec l'entraînement")
    if accord is None:
        c3.metric("Optimalité (vos coups)", "–", help="lancez scripts/evaluer_humain.py")
    else:
        c3.metric("Optimalité (vos coups)", f"{accord.perceptron_optimal.mean():.0%}",
                  f"{100 * (accord.perceptron_optimal.mean() - 0.1):+.0f} points par rapport au hasard",
                  help=f"mêmes 3 cartes que vous, sur {len(accord)} décisions")

    st.subheader("Les pages")
    st.markdown(
        "- **Niveaux de test** : la réussite au fil des époques, le transfert d'un niveau à l'autre, "
        "les poids appris et chaque niveau rejoué comme dans le jeu.\n"
        "- **Plateau de base** : les résultats en vraie partie, puis l'optimalité par rapport à vos coups."
    )


# ----- niveaux de test

def page_progression():
    """
    Role : niveaux de test : la réussite au fil des époques et la comparaison aux stratégies de référence.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : epoques.csv, comparaison.csv
    """
    epoques, comparaison = lire("epoques"), lire("comparaison")
    st.title("Le perceptron apprend-il ?")
    st.write(
        "Il s'entraîne sur 6 niveaux de difficulté croissante, l'un après l'autre (époques 1 à 48), "
        "puis sur tous à la fois (révision, époques 49 à 56). Après chaque époque, on le teste sur "
        "les 6 niveaux sans le laisser apprendre."
    )
    debut, fin = epoques.iloc[0], epoques.iloc[-1]
    c1, c2, c3 = st.columns(3)
    c1.metric("Réussite moyenne", f"{fin.reussite_moyenne_evaluation:.0%}",
              f"{100 * (fin.reussite_moyenne_evaluation - debut.reussite_moyenne_evaluation):+.0f} points depuis l'époque 0")
    c2.metric("Actions du plus court chemin", f"{fin.precision_moyenne:.0%}",
              f"{100 * (fin.precision_moyenne - debut.precision_moyenne):+.0f} points depuis l'époque 0",
              help="part des cases où l'action choisie fait partie d'un plus court chemin vers l'objectif")
    c3.metric("Corrections faites", f"{int(fin.erreurs_cumulees)}",
              f"sur {int(fin.exemples_cumules)} coups joués", delta_color="off")

    st.subheader("La réussite passe de 4 % à 100 %")
    explication(
        "la part des départs réussis et la part des cases où il choisit une action du plus court chemin.",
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
        "le perceptron final atteint 100 % partout, alors que la gloutonne échoue dès qu'un mur ou des "
        "trous imposent un détour.",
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
    Pré-requis : evaluations.csv, epoques.csv
    """
    evaluations, epoques = lire("evaluations"), lire("epoques")
    st.title("Transfert et erreurs")

    st.subheader("Ce qu'il apprend sur un niveau sert aux autres")
    explication(
        "la réussite sur chaque niveau (ligne) après chaque époque (colonne).",
        "plus la case est foncée, plus il réussit. Le tapis (niveau 3) est réussi avant d'être entraîné, "
        "et les niveaux 1 à 3 restent foncés : il n'oublie pas.",
    )
    grille = evaluations.pivot_table(index="niveau_evalue", columns="epoque", values="taux_reussite")
    grille = grille.loc[evaluations.sort_values("ordre_niveau")["niveau_evalue"].unique()]
    figure = px.imshow(grille, color_continuous_scale="Blues", zmin=0, zmax=1, aspect="auto",
                       labels=dict(x="Époque", y="", color="Réussite"))
    tracer(figure, 300)

    st.subheader("Chaque nouveau niveau relance les erreurs")
    explication(
        "la part des coups où il s'est trompé pendant l'entraînement (ligne) et les échecs silencieux "
        "(barres) : des parties ratées sans aucune correction.",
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
    Pré-requis : poids.csv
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
        "« tombe dans un trou » reste à 0 tant qu'il n'a pas vu de trou, puis descend à partir du niveau 4 ; "
        "« bute contre un mur » devient négatif dès le niveau 2.",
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
    Role : anime, avec le dessin pygame du jeu, l'épisode d'évaluation d'un départ à une époque (avec cache).
    Entrees : nom_niveau (str), epoque (int) : époque globale, depart (int) : numéro du départ,
              rang, nombre (int) : époque affichée sur ce niveau (rang / nombre)
    Sorties : bytes : animation GIF
    Pré-requis : trajectoires.csv contient cet épisode
    """
    from affichage.rendu_niveau import animer_episode
    from regles.niveaux import NIVEAUX

    trajectoires = lire("trajectoires")
    coups = trajectoires[(trajectoires.niveau == nom_niveau) & (trajectoires.epoque == epoque)
                         & (trajectoires.depart_id == depart)].sort_values("etape")
    niveau = next(n for n in NIVEAUX if n.nom == nom_niveau)
    return animer_episode(niveau, coups.to_dict("records"), coups.issue.iloc[0], rang, nombre, depart)


@st.cache_data
def image_plus_court_chemin(nom_niveau, epoque, rang, nombre):
    """
    Role : plateau du niveau, dessiné comme dans pygame, teinté par la part des actions du plus court chemin.
    Entrees : nom_niveau (str), epoque (int) : époque globale, rang, nombre (int) : époque affichée sur ce niveau
    Sorties : bytes : image PNG
    Pré-requis : precision_cases.csv contient ce niveau à cette époque
    """
    from affichage.rendu_niveau import image_decisions
    from regles.niveaux import NIVEAUX

    precision = lire("precision_cases")
    donnees = precision[(precision.niveau == nom_niveau) & (precision.epoque == epoque)]
    parts = donnees.groupby(["x", "y"]).optimale.mean().to_dict()
    niveau = next(n for n in NIVEAUX if n.nom == nom_niveau)
    return image_decisions(niveau, parts, rang, nombre)


def page_niveaux():
    """
    Role : niveaux de test : un niveau en détail, dessiné comme dans pygame, à l'une de ses 8 époques d'entraînement.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : niveaux.csv, precision_cases.csv, trajectoires.csv, evaluations.csv
    """
    niveaux, evaluations = lire("niveaux"), lire("evaluations")
    st.title("Niveau par niveau")

    c1, c2, c3 = st.columns([2, 2, 1])
    descriptions = dict(zip(niveaux.niveau, niveaux.description))
    niveau = c1.selectbox("Niveau", niveaux.sort_values("ordre").niveau,
                          format_func=lambda n: f"{n} : {descriptions[n]}")
    # Seules les époques où ce niveau est entraîné (8 par niveau, avant la révision) sont proposées.
    epoques = sorted(evaluations[(evaluations.phase == "niveaux")
                                 & (evaluations.niveau_entraine == niveau)].epoque.unique())
    rang = c2.slider("Époque d'entraînement sur ce niveau", 1, len(epoques), len(epoques))
    epoque = int(epoques[rang - 1])
    departs = int(niveaux.set_index("niveau").departs[niveau])
    depart = c3.selectbox("Départ", range(1, departs + 1))

    ligne = evaluations[(evaluations.niveau_evalue == niveau) & (evaluations.epoque == epoque)].iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Départs réussis", f"{ligne.taux_reussite:.0%}")
    c2.metric("Efficacité", f"{ligne.efficacite:.0%}", help="actions minimales ÷ actions jouées")
    c3.metric("Actions du plus court chemin", f"{ligne.precision_decisions:.0%}")

    st.subheader("La partie, comme dans le jeu")
    st.image(animation_episode(niveau, epoque, depart, rang, len(epoques)))
    st.caption("Le robot joue sans apprendre, coup par coup ; le trait orange suit son chemin. "
               "L'animation recommence en boucle.")

    st.subheader("Où il prend le plus court chemin")
    st.image(image_plus_court_chemin(niveau, epoque, rang, len(epoques)))
    st.caption("Pour chaque case, part des 4 orientations où l'action choisie fait partie d'un plus "
               "court chemin : vert = il sait quoi faire, rouge = il s'y trompe.")

    with st.expander("Pourquoi il échoue, époque après époque"):
        donnees = evaluations[(evaluations.niveau_evalue == niveau) & evaluations.epoque.isin(epoques)].copy()
        donnees["rang"] = donnees.epoque.map({e: i for i, e in enumerate(epoques, start=1)})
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
    Pré-requis : plateau_evaluation.csv, plateau_parties.csv, plateau_poids.csv
    """
    parties, poids = lire("plateau_parties"), ajouter_familles(lire("plateau_poids"))
    st.title("Sur le plateau de base")
    st.write(
        "4 robots (2 équipes) jouent de vraies parties sur le plateau 12 × 12 : 5 cartes tirées, 3 gardées, "
        "tapis, trous et tirs. Le perceptron joue les deux équipes et apprend de chaque main qu'il choisit."
    )
    avant, apres = resultats_plateau()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Victoires aux drapeaux", f"{apres.victoire_drapeaux:.0%}",
              f"{100 * (apres.victoire_drapeaux - avant.victoire_drapeaux):+.0f} points")
    c2.metric("Morts par tir / partie", f"{apres.morts_tir:.2f}",
              f"{apres.morts_tir - avant.morts_tir:+.2f}", delta_color="inverse")
    c3.metric("Chutes / partie", f"{apres.morts_chute:.2f}",
              f"{apres.morts_chute - avant.morts_chute:+.2f}", delta_color="inverse")
    c4.metric("Cartes / partie", f"{apres.cartes_jouees:.0f}",
              f"{apres.cartes_jouees - avant.cartes_jouees:+.0f}", delta_color="inverse")
    st.caption("Mesuré sur les mêmes 50 parties, jouées sans apprendre, avant puis après "
               f"l'entraînement de {len(parties)} parties. La flèche compare à « avant ».")

    st.subheader("Il apprend à craindre les tirs")
    explication(
        "l'évolution des poids pendant l'entraînement sur le plateau.",
        "les 4 poids ennemis n'apprennent qu'ici, car le robot était seul dans les niveaux : "
        "« se met dans la ligne de tir » devient le comportement le plus pénalisé après la chute.",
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
    Role : plateau de base : optimalité du perceptron, mesurée par rapport aux coups humains.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : accord_humain.csv produit par scripts/evaluer_humain.py (sinon un message l'explique)
    """
    st.title("Optimalité : joue-t-il comme vous ?")
    st.write(
        "Vos coups servent de référence : **une main est optimale si c'est celle que vous avez jouée**. "
        "Chaque partie jouée à la main est rejouée à l'identique et, à chaque décision, le perceptron "
        "choisit 3 cartes parmi les mêmes 5, dans le même état de jeu."
    )
    accord = lire_optionnel("accord_humain")
    if accord is None:
        message_sans_parties_humaines()
        return
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Optimalité", f"{accord.perceptron_optimal.mean():.0%}",
              help="décisions où le perceptron garde les mêmes 3 cartes que vous ; au hasard : 10 %")
    c2.metric("Même séquence d'actions", f"{accord.meme_sequence.mean():.0%}",
              help="les 3 actions jouées dans le même ordre (les vitesses peuvent différer)")
    c3.metric("Rang moyen de votre main", f"{accord.rang_main_humaine.mean():.1f} / 10",
              help="place de votre main dans le classement des 10 mains par le perceptron "
                   "(1 = son premier choix) ; au hasard : 5,5")
    c4.metric(f"Décisions comparées ({accord.fichier.nunique()} parties)", f"{len(accord)}")

    top3 = (accord.rang_main_humaine <= 3).mean()
    st.subheader(f"{top3:.0%} de vos mains sont dans son top 3")
    explication(
        "la place de votre main dans le classement des 10 mains possibles par le perceptron "
        "(1 = c'est exactement la main qu'il aurait jouée, donc une décision optimale).",
        "plus les barres sont hautes à gauche, plus il pense comme vous ; au hasard, les 10 barres "
        "auraient la même hauteur (ligne pointillée).",
    )
    rangs = accord.rang_main_humaine.value_counts(normalize=True).reindex(range(1, 11), fill_value=0)
    figure = go.Figure(go.Bar(x=rangs.index, y=rangs.values,
                              marker_color=[VERT] + [BLEU] * 9,
                              hovertemplate="rang %{x} : %{y:.0%} des décisions<extra></extra>"))
    figure.add_hline(y=0.1, line_dash="dash", line_color=GRIS, annotation_text="hasard",
                     annotation_position="top right")
    figure.update_xaxes(title="Rang de votre main (1 = premier choix du perceptron)", dtick=1)
    figure.update_yaxes(tickformat=".0%", title=None)
    tracer(figure, 320)

    with st.expander("Voir les décisions où le perceptron n'a pas joué comme vous"):
        st.dataframe(
            accord[accord.perceptron_optimal == 0][
                ["fichier", "tour", "robot", "cartes_tirees", "main_humaine", "main_perceptron", "rang_main_humaine"]
            ],
            hide_index=True,
        )


# ----- application

def main():
    """
    Role : configure la page, déclare la navigation par sections et affiche la page choisie.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : les CSV d'entraînement de donnees_dashboard existent
    """
    st.set_page_config(page_title="Perceptron RoboRally", page_icon="🤖", layout="wide")
    manquants = fichiers_manquants()
    if manquants:
        st.error(
            "Fichiers manquants dans donnees_dashboard : " + ", ".join(manquants) + ". Lancez "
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
            st.Page(page_optimalite, title="Optimalité (vos coups)", icon="🎯", url_path="optimalite"),
        ],
    })
    st.sidebar.caption(
        "Les données viennent des CSV de donnees_dashboard/. Relancez les scripts "
        "puis rechargez la page pour les mettre à jour."
    )
    page.run()


main()
