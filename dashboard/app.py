"""
Auteur : Perles Alexis
Date de dernière modification : 19/11/2026
Contenu : Dashboard interactif de l'apprentissage du perceptron (Streamlit + Plotly).

Il lit les CSV de donnees_dashboard/ produits par les scripts d'entraînement et
les affiche sur 4 pages, chaque graphique étant accompagné de son explication.

Lancement depuis la racine du projet :
    pip install -r requirements-dashboard.txt
    streamlit run dashboard/app.py
"""

import random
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

PAGES = (
    "1. Le perceptron apprend-il ?",
    "2. Comment il apprend",
    "3. Niveau par niveau",
    "4. Plateau de base",
    "5. Jouer (parties humaines)",
)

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


def fichiers_manquants():
    """
    Role : liste les CSV attendus qui n'existent pas encore.
    Entrees : aucune
    Sorties : liste de noms de fichiers
    Pré-requis : aucun
    """
    attendus = (
        "epoques", "evaluations", "poids", "comparaison", "niveaux", "plateaux",
        "precision_cases", "trajectoires", "plateau_parties", "plateau_poids",
        "plateau_evaluation", "duels", "experiences_plateau",
    )
    return [f"{nom}.csv" for nom in attendus if not (DOSSIER_DONNEES / f"{nom}.csv").exists()]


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


# ----- page 1

def page_vue_ensemble():
    """
    Role : page 1 : preuve que le perceptron apprend sur les 6 niveaux de test.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : epoques.csv, evaluations.csv, comparaison.csv
    """
    epoques, evaluations, comparaison = lire("epoques"), lire("evaluations"), lire("comparaison")
    st.title("Le perceptron apprend-il ?")
    st.write(
        "Le perceptron s'entraîne sur 6 petits niveaux de difficulté croissante, l'un après "
        "l'autre (époques 1 à 48), puis sur tous à la fois (révision, époques 49 à 56). "
        "Après chaque époque, on le teste sur les 6 niveaux sans le laisser apprendre."
    )

    debut, fin = epoques.iloc[0], epoques.iloc[-1]
    c1, c2, c3 = st.columns(3)
    c1.metric("Réussite moyenne", f"{fin.reussite_moyenne_evaluation:.0%}",
              f"{100 * (fin.reussite_moyenne_evaluation - debut.reussite_moyenne_evaluation):+.0f} points depuis l'époque 0")
    c2.metric("Décisions optimales", f"{fin.precision_moyenne:.0%}",
              f"{100 * (fin.precision_moyenne - debut.precision_moyenne):+.0f} points depuis l'époque 0")
    c3.metric("Corrections faites", f"{int(fin.erreurs_cumulees)}",
              f"sur {int(fin.exemples_cumules)} coups joués", delta_color="off")

    st.subheader("La réussite passe de 4 % à 100 %")
    explication(
        "la part des départs où le robot atteint l'objectif (réussite) et la part des cases "
        "où il choisit la meilleure action (décisions optimales), à chaque époque.",
        "la réussite monte vite sur les 3 premiers niveaux, puis stagne vers 70 % : les "
        "niveaux 4 à 6 (trous, tapis piège, complet) restent à moitié réussis même pendant "
        "leur propre entraînement. La révision (zone bleutée), qui mélange tous les niveaux, "
        "les débloque et amène la réussite à 100 %.",
    )
    figure = go.Figure()
    figure.add_scatter(x=epoques.epoque, y=epoques.reussite_moyenne_evaluation, name="Réussite",
                       line=dict(color=BLEU, width=3))
    figure.add_scatter(x=epoques.epoque, y=epoques.precision_moyenne, name="Décisions optimales",
                       line=dict(color=VERT, width=2, dash="dot"))
    bande_revision(figure, epoques)
    figure.update_yaxes(tickformat=".0%", range=[0, 1.05], title=None)
    figure.update_xaxes(title="Époque")
    tracer(figure)

    gauche, droite = st.columns(2)
    with gauche:
        st.subheader("Ce qu'il apprend sur un niveau sert aux autres")
        explication(
            "la réussite sur chaque niveau (ligne) après chaque époque (colonne).",
            "plus la case est foncée, plus il réussit. Le tapis (niveau 3) est réussi avant "
            "d'être entraîné : il réutilise ce qu'il sait. Les niveaux 1 à 3 restent foncés, "
            "donc il n'oublie pas ; les niveaux 4 à 6 ne foncent qu'à la révision.",
        )
        grille = evaluations.pivot_table(index="niveau_evalue", columns="epoque", values="taux_reussite")
        grille = grille.loc[evaluations.sort_values("ordre_niveau")["niveau_evalue"].unique()]
        figure = px.imshow(grille, color_continuous_scale="Blues", zmin=0, zmax=1, aspect="auto",
                           labels=dict(x="Époque", y="", color="Réussite"))
        tracer(figure, 320)
    with droite:
        st.subheader("Il fait aussi bien que la stratégie parfaite")
        explication(
            "la réussite de 4 joueurs sur chaque niveau : le perceptron avant et après "
            "apprentissage, une stratégie gloutonne (toujours vers l'objectif) et la stratégie optimale.",
            "le perceptron final (bleu) atteint 100 % partout comme l'optimale, alors que la "
            "gloutonne échoue dès qu'un mur ou des trous imposent un détour.",
        )
        noms = {"perceptron_initial": "Perceptron avant", "gloutonne": "Gloutonne",
                "perceptron_final": "Perceptron après", "optimale": "Optimale"}
        donnees = comparaison.assign(strategie=comparaison.strategie.map(noms))
        figure = px.bar(donnees, x="niveau", y="taux_reussite", color="strategie", barmode="group",
                        category_orders={"strategie": list(noms.values())},
                        color_discrete_sequence=[GRIS, ORANGE, BLEU, VERT],
                        labels=dict(niveau="", taux_reussite="Réussite", strategie=""))
        figure.update_yaxes(tickformat=".0%")
        tracer(figure, 320)


# ----- page 2

def page_apprentissage():
    """
    Role : page 2 : erreurs, convergence et poids appris.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : epoques.csv, poids.csv
    """
    epoques, poids = lire("epoques"), ajouter_familles(lire("poids"))
    st.title("Comment il apprend")
    st.write(
        "Le perceptron donne un score à chaque action : a = b + w₁x₁ + … + w₁₆x₁₆, où les xᵢ "
        "décrivent la situation (se rapprocher, tomber, buter contre un mur…). Il joue "
        "l'action de plus grand score. Quand il se trompe, il corrige ses poids : "
        "wᵢ ← wᵢ + 0,1 × étiquette × xᵢ."
    )

    gauche, droite = st.columns(2)
    with gauche:
        st.subheader("Chaque nouveau niveau relance les erreurs")
        explication(
            "la part des coups où le perceptron s'est trompé pendant l'entraînement (ligne) "
            "et les échecs silencieux (barres) : des parties ratées sans qu'aucune correction n'ait lieu.",
            "les pics marquent l'arrivée d'un niveau nouveau, puis l'erreur retombe. Les échecs "
            "silencieux, sur les trous et le tapis piège, disparaissent à la révision.",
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
        tracer(figure)
    with droite:
        st.subheader("Les poids se stabilisent")
        explication(
            "de combien les poids ont bougé pendant chaque époque (échelle logarithmique).",
            "la courbe descend dans chaque niveau : le perceptron a de moins en moins à "
            "corriger. Un saut = un niveau nouveau ou le début de la révision.",
        )
        donnees = epoques[epoques.variation_poids > 0]
        figure = px.line(donnees, x="epoque", y="variation_poids", log_y=True,
                         labels=dict(epoque="Époque", variation_poids="Variation des poids"))
        figure.update_traces(line_color=BLEU)
        figure.update_yaxes(dtick=1, exponentformat="power")
        bande_revision(figure, epoques)
        tracer(figure)

    st.subheader("Chaque obstacle fait bouger « son » poids")
    explication(
        "la valeur de chaque poids au fil des époques. Un poids positif encourage l'action "
        "qui présente cette caractéristique ; un poids négatif la décourage.",
        "choisissez les caractéristiques à afficher. Le poids « tombe dans un trou » reste à 0 "
        "tant que le robot n'a jamais vu de trou, puis descend à partir du niveau 4 "
        "(époque 25) et continue pendant la révision. « Bute contre un mur » devient négatif "
        "dès le niveau 2, celui du mur.",
    )
    choix = st.multiselect(
        "Caractéristiques", sorted(poids.nom.unique()),
        default=["Se rapproche de l'objectif", "Tombe dans un trou", "Bute contre un mur",
                 "Tapis qui l'aide", "Biais"],
    )
    donnees = poids[poids.nom.isin(choix)]
    figure = px.line(donnees, x="epoque", y="poids", color="nom",
                     labels=dict(epoque="Époque", poids="Poids", nom=""))
    figure.add_hline(y=0, line_color=GRIS)
    tracer(figure, 420)

    st.subheader("Ce qu'il a retenu à la fin")
    explication(
        "les poids finaux, du plus encouragé au plus pénalisé, colorés par famille.",
        "les barres vers la droite sont des comportements qu'il recherche, vers la gauche "
        "ceux qu'il évite. Les poids « ennemis » valent 0 ici : le robot est seul dans les niveaux. "
        "Un poids peut aussi refléter une corrélation propre à ces niveaux : « revient sur une "
        "case déjà visée » est encouragé, ce qui est à interpréter avec prudence.",
    )
    finaux = poids[poids.epoque == poids.epoque.max()].sort_values("poids")
    figure = px.bar(finaux, x="poids", y="nom", color="famille", orientation="h",
                    color_discrete_map=COULEURS_FAMILLES,
                    labels=dict(poids="Poids final", nom="", famille=""))
    figure.add_vline(x=0, line_color=GRIS)
    tracer(figure, 480)


# ----- page 3

def dessiner_plateau(figure, cases):
    """
    Role : dessine sur une figure les éléments d'un niveau : trous, tapis, murs, objectif, départs.
    Entrees : figure (plotly Figure), cases (DataFrame de plateaux.csv filtré sur un niveau)
    Sorties : aucune
    Pré-requis : l'axe y de la figure est inversé (ligne 0 en haut)
    """
    fleches = {"NORD": "↑", "SUD": "↓", "EST": "→", "OUEST": "←"}
    for case in cases.itertuples():
        x, y = case.x, case.y
        if case.type_case == "trou":
            figure.add_shape(type="rect", x0=x - 0.45, x1=x + 0.45, y0=y - 0.45, y1=y + 0.45,
                             fillcolor="black", line_width=0)
        if case.type_case == "tapis":
            figure.add_annotation(x=x, y=y, text=fleches.get(case.direction_tapis, "·"),
                                  showarrow=False, font=dict(size=22, color=ORANGE))
        murs = (("mur_nord", x - 0.5, x + 0.5, y - 0.5, y - 0.5), ("mur_sud", x - 0.5, x + 0.5, y + 0.5, y + 0.5),
                ("mur_ouest", x - 0.5, x - 0.5, y - 0.5, y + 0.5), ("mur_est", x + 0.5, x + 0.5, y - 0.5, y + 0.5))
        for colonne, x0, x1, y0, y1 in murs:
            if getattr(case, colonne):
                figure.add_shape(type="line", x0=x0, x1=x1, y0=y0, y1=y1, line=dict(color="black", width=5))
        if case.objectif:
            figure.add_annotation(x=x, y=y, text="★", showarrow=False, font=dict(size=26, color=VERT))
    taille = cases.x.max() + 1
    figure.update_xaxes(range=[-0.5, taille - 0.5], dtick=1, showgrid=False, zeroline=False, title=None)
    figure.update_yaxes(range=[taille - 0.5, -0.5], dtick=1, showgrid=False, zeroline=False,
                        scaleanchor="x", title=None)


def page_niveaux():
    """
    Role : page 3 : un niveau en détail, à une époque choisie.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : niveaux.csv, plateaux.csv, precision_cases.csv, trajectoires.csv, evaluations.csv
    """
    niveaux, plateaux = lire("niveaux"), lire("plateaux")
    precision, trajectoires, evaluations = lire("precision_cases"), lire("trajectoires"), lire("evaluations")
    st.title("Niveau par niveau")

    c1, c2 = st.columns([1, 2])
    descriptions = dict(zip(niveaux.niveau, niveaux.description))
    niveau = c1.selectbox("Niveau", niveaux.sort_values("ordre").niveau,
                          format_func=lambda n: f"{n} : {descriptions[n]}")
    epoque = c2.slider("Époque", 0, int(evaluations.epoque.max()), int(evaluations.epoque.max()))
    ligne = evaluations[(evaluations.niveau_evalue == niveau) & (evaluations.epoque == epoque)].iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Départs réussis", f"{ligne.taux_reussite:.0%}")
    c2.metric("Efficacité", f"{ligne.efficacite:.0%}", help="actions minimales ÷ actions jouées")
    c3.metric("Décisions optimales", f"{ligne.precision_decisions:.0%}")
    st.caption("Légende des plateaux : ★ objectif, carré noir = trou, flèche orange = tapis roulant, "
               "trait noir épais = mur.")

    cases = plateaux[plateaux.niveau == niveau]
    gauche, droite = st.columns(2)
    with gauche:
        st.subheader("Où il décide bien")
        explication(
            "pour chaque case, la part des orientations (nord, sud, est, ouest) où le "
            "perceptron choisit la meilleure action.",
            "vert = il sait quoi faire depuis cette case ; rouge = il s'y trompe. "
            "Bougez le curseur d'époque pour voir les cases s'améliorer.",
        )
        donnees = precision[(precision.niveau == niveau) & (precision.epoque == epoque)]
        grille = donnees.groupby(["y", "x"]).optimale.mean().unstack()
        figure = go.Figure(go.Heatmap(
            z=grille.values, x=grille.columns, y=grille.index, zmin=0, zmax=1,
            colorscale=[[0, ROUGE], [0.5, "#f3e6b3"], [1, VERT]],
            colorbar=dict(title="Optimal", tickformat=".0%"),
            hovertemplate="case (%{x}, %{y})<br>décisions optimales : %{z:.0%}<extra></extra>",
        ))
        dessiner_plateau(figure, cases)
        tracer(figure, 460)
    with droite:
        st.subheader("Le chemin de chaque robot")
        explication(
            "le trajet des 8 robots de test (un par départ) à l'époque choisie.",
            "vert = objectif atteint, rouge = chute, gris = temps dépassé (il tourne en rond). "
            "Le gros point marque le départ.",
        )
        donnees = trajectoires[(trajectoires.niveau == niveau) & (trajectoires.epoque == epoque)]
        figure = go.Figure()
        couleurs = {"objectif": VERT, "chute": ROUGE, "temps_depasse": GRIS}
        for depart, chemin in donnees.groupby("depart_id"):
            chemin = chemin.sort_values("etape")
            dernier = chemin.iloc[-1]
            xs = list(chemin.x) + [dernier.x_apres]
            ys = list(chemin.y) + [dernier.y_apres]
            couleur = couleurs.get(dernier.issue, GRIS)
            decalage = (depart - 4.5) * 0.04   # écarte un peu les chemins superposés
            figure.add_scatter(
                x=[v + decalage for v in xs], y=[v + decalage for v in ys], mode="lines+markers",
                line=dict(color=couleur, width=2), marker=dict(size=5), opacity=0.8,
                name=f"départ {depart} ({dernier.issue})", showlegend=False,
                hovertemplate=f"départ {depart} : {dernier.issue}<extra></extra>",
            )
            figure.add_scatter(x=[xs[0]], y=[ys[0]], mode="markers", showlegend=False,
                               marker=dict(size=12, color=couleur), hoverinfo="skip")
        dessiner_plateau(figure, cases)
        tracer(figure, 460)

    st.subheader("Pourquoi il échoue, époque après époque")
    explication(
        "sur ce niveau, le nombre de chutes, de dépassements de temps et de coups bloqués "
        "contre un mur ou le bord pendant le test de chaque époque.",
        "les barres doivent disparaître : d'abord les blocages et les dépassements, plus "
        "tard les chutes.",
    )
    donnees = evaluations[evaluations.niveau_evalue == niveau].melt(
        id_vars="epoque", value_vars=["chutes", "temps_depasse", "blocages"], var_name="cause", value_name="nombre")
    donnees["cause"] = donnees.cause.map({"chutes": "Chutes", "temps_depasse": "Temps dépassé",
                                          "blocages": "Coups bloqués (mur ou bord)"})
    figure = px.bar(donnees, x="epoque", y="nombre", color="cause",
                    color_discrete_sequence=[ROUGE, GRIS, ORANGE],
                    labels=dict(epoque="Époque", nombre="Nombre", cause=""))
    figure.add_vline(x=epoque, line_dash="dash", line_color=BLEU)
    tracer(figure, 320)


# ----- page 4

def section_accord_humain():
    """
    Role : section « optimalité » de la page 4 : accord entre les choix du perceptron et les choix humains.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : accord_humain.csv produit par scripts/evaluer_humain.py (sinon un message l'explique)
    """
    st.header("Optimalité : le perceptron joue-t-il comme un humain ?")
    st.write(
        "Une main est jugée optimale si c'est celle qu'un joueur humain a choisie. Des parties ont été "
        "jouées à la main (page 5) ; chacune est rejouée à l'identique et, à chaque décision, on demande "
        "au perceptron quelle main il aurait gardée parmi les mêmes 5 cartes, dans le même état de jeu."
    )
    chemin = DOSSIER_DONNEES / "accord_humain.csv"
    if not chemin.exists():
        st.info(
            "Aucune partie humaine évaluée pour l'instant. Jouez quelques parties à la page 5, puis lancez "
            "`python3 scripts/evaluer_humain.py` et rechargez cette page."
        )
        return
    accord = pd.read_csv(chemin, encoding="utf-8-sig")
    modeles = list(accord.modele.unique())
    modele = st.selectbox("Modèle", modeles, index=modeles.index("modele_perceptron.json")
                          if "modele_perceptron.json" in modeles else 0)
    donnees = accord[accord.modele == modele]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Même séquence d'actions", f"{donnees.meme_sequence.mean():.0%}",
              help="les 3 actions jouées dans le même ordre (les vitesses peuvent différer)")
    c2.metric("Mêmes 3 cartes", f"{donnees.meme_main.mean():.0%}", help="un joueur au hasard : 10 %")
    c3.metric("Rang moyen de la main humaine", f"{donnees.rang_main_humaine.mean():.1f} / 10",
              help="place de la main humaine dans le classement des 10 mains par le perceptron "
                   "(1 = son premier choix) ; au hasard : 5,5")
    c4.metric(f"Décisions comparées ({donnees.fichier.nunique()} parties)", f"{len(donnees)}")
    st.caption("Repères : un joueur qui choisirait au hasard aurait 10 % de mains identiques et un rang moyen de 5,5.")

    gauche, droite = st.columns(2)
    with gauche:
        st.subheader("Le perceptron classe-t-il votre main en tête ?")
        explication(
            "pour chaque décision, la place de la main humaine dans le classement des 10 mains possibles "
            "par le perceptron : 1 = c'est exactement la main qu'il aurait jouée.",
            "plus les barres sont hautes à gauche, plus le perceptron pense comme le joueur. Un perceptron "
            "qui jouerait au hasard donnerait 10 barres de même hauteur (ligne pointillée).",
        )
        rangs = donnees.rang_main_humaine.value_counts(normalize=True).reindex(range(1, 11), fill_value=0)
        figure = go.Figure(go.Bar(x=rangs.index, y=rangs.values, marker_color=BLEU,
                                  hovertemplate="rang %{x} : %{y:.0%} des décisions<extra></extra>"))
        figure.add_hline(y=0.1, line_dash="dash", line_color=GRIS, annotation_text="hasard",
                         annotation_position="top left")
        figure.update_xaxes(title="Rang de la main humaine (1 = premier choix du perceptron)", dtick=1)
        figure.update_yaxes(tickformat=".0%", title=None)
        tracer(figure, 360)
    with droite:
        st.subheader("Accord selon le modèle")
        explication(
            "les trois mesures d'accord pour chaque modèle évalué.",
            "« au moins 2 cartes en commun » vaut 70 % par pur hasard, « mêmes 3 cartes » 10 % : "
            "seule la partie au-dessus de ces niveaux montre que le perceptron a appris à jouer comme vous.",
        )
        resume = accord.groupby("modele").agg(
            sequence=("meme_sequence", "mean"), cartes=("meme_main", "mean"),
            deux=("cartes_communes", lambda v: (v >= 2).mean()),
        ).reset_index().melt(id_vars="modele", var_name="mesure", value_name="part")
        resume["mesure"] = resume.mesure.map({"sequence": "Même séquence d'actions", "cartes": "Mêmes 3 cartes",
                                              "deux": "Au moins 2 cartes en commun"})
        figure = px.bar(resume, x="mesure", y="part", color="modele", barmode="group",
                        color_discrete_sequence=[BLEU, GRIS, VERT, ORANGE],
                        labels=dict(mesure="", part="", modele=""))
        figure.update_yaxes(tickformat=".0%", range=[0, 1])
        tracer(figure, 360)

    st.subheader("L'oracle et l'humain ne sont pas d'accord sur ce qui est optimal")
    explication(
        "la part des mains que l'oracle (la simulation de 3 cartes qui sert à l'entraînement) juge "
        "optimales, pour les mains humaines et pour celles du perceptron.",
        "si les mains humaines sont souvent « non optimales » pour l'oracle, c'est que l'oracle ne mesure "
        "pas tout ce que voit un joueur (anticiper les adversaires, préparer le tour suivant) : "
        "c'est pourquoi l'optimalité est mesurée ici par rapport aux choix humains.",
    )
    oracle = pd.DataFrame({
        "main": ["Mains humaines", f"Mains du perceptron ({modele})"],
        "part": [donnees.humain_optimal_oracle.mean(), donnees.perceptron_optimal_oracle.mean()],
    })
    figure = px.bar(oracle, x="part", y="main", orientation="h", color="main",
                    color_discrete_sequence=[VERT, BLEU], labels=dict(part="Jugées optimales par l'oracle", main=""))
    figure.update_xaxes(tickformat=".0%", range=[0, 1])
    figure.update_layout(showlegend=False)
    tracer(figure, 220)
    with st.expander("Voir les décisions où le perceptron n'a pas joué comme vous"):
        st.dataframe(
            donnees[donnees.meme_sequence == 0][
                ["fichier", "tour", "robot", "cartes_tirees", "main_humaine", "main_perceptron", "rang_main_humaine"]
            ],
            hide_index=True,
        )


def page_plateau():
    """
    Role : page 4 : le perceptron sur le plateau de base, en vraie partie, et ses limites.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : plateau_evaluation.csv, plateau_parties.csv, plateau_poids.csv,
                 duels.csv, experiences_plateau.csv
    """
    evaluation, parties = lire("plateau_evaluation"), lire("plateau_parties")
    poids, duels, experiences = ajouter_familles(lire("plateau_poids")), lire("duels"), lire("experiences_plateau")
    st.title("Sur le plateau de base")
    st.write(
        "Ici, 4 robots (2 équipes) jouent de vraies parties sur le plateau 12 × 12 : cartes "
        "tirées au hasard (5 tirées, 3 gardées), tapis, trous et tirs. Le perceptron joue "
        "les deux équipes et apprend de chaque main de 3 cartes qu'il choisit."
    )

    evaluation["victoire_drapeaux"] = (evaluation.victoire == "drapeaux").astype(float)
    moyennes = evaluation.groupby("moment")[["victoire_drapeaux", "morts_tir", "morts_chute", "cartes_jouees"]].mean()
    avant, apres = moyennes.loc["avant"], moyennes.loc["apres"]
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

    section_accord_humain()

    st.header("Apprentissage pendant l'entraînement (critère de l'oracle)")
    st.caption("Les courbes suivantes jugent les mains avec l'oracle : la simulation des 3 cartes qui sert "
               "d'étiquette pendant l'entraînement. C'est le signal d'apprentissage, pas la mesure d'optimalité "
               "(voir ci-dessus).")
    st.subheader("Il apprend vite à éviter les mains mortelles, puis plafonne")
    explication(
        "à chaque tour, le perceptron choisit une main parmi 10 possibles. On compare son choix "
        "à la meilleure main selon l'oracle (calculée par simulation). Trois courbes, lissées sur 20 parties : "
        "le taux de mains non optimales selon l'oracle, le rang moyen de la main choisie (1 = la meilleure) "
        "et la part de mains dangereuses (qui font tomber ou détruire le robot alors qu'une main sûre existait).",
        "les mains dangereuses chutent dans les 150 premières parties ; le taux d'erreur reste "
        "ensuite vers 30 % : c'est la limite d'un modèle linéaire qui ne voit qu'une main d'avance.",
    )
    lissage = parties.sort_values("partie").rolling(20, min_periods=1)
    somme = lissage[["erreurs", "decisions", "mains_dangereuses"]].sum()
    courbes = pd.DataFrame({
        "partie": parties.partie,
        "Mains non optimales (oracle)": somme.erreurs / somme.decisions,
        "Mains dangereuses (×10)": 10 * somme.mains_dangereuses / somme.decisions,
    })
    figure = go.Figure()
    for nom, couleur in (("Mains non optimales (oracle)", BLEU), ("Mains dangereuses (×10)", ROUGE)):
        figure.add_scatter(x=courbes.partie, y=courbes[nom], name=nom, line=dict(color=couleur, width=2))
    figure.add_scatter(x=parties.partie, y=lissage.rang_moyen_main.mean(), name="Rang moyen (axe de droite)",
                       line=dict(color=GRIS, dash="dot"), yaxis="y2")
    figure.update_layout(yaxis=dict(tickformat=".0%", title=None, rangemode="tozero"),
                         yaxis2=dict(overlaying="y", side="right", showgrid=False, title="Rang", range=[1, 3], dtick=0.5))
    figure.update_xaxes(title="Partie d'entraînement")
    tracer(figure)

    st.subheader("Il apprend à craindre les tirs")
    explication(
        "l'évolution des poids pendant l'entraînement sur le plateau.",
        "les 4 poids ennemis n'apprennent qu'ici, car le robot était seul dans les niveaux : "
        "« se met dans la ligne de tir » devient le comportement le plus pénalisé après la chute.",
    )
    familles = st.multiselect("Familles", list(COULEURS_FAMILLES),
                              default=["Ennemis", "Danger plateau"], key="familles_plateau")
    donnees = poids[poids.famille.isin(familles)].copy()
    donnees["courbe"] = donnees.famille + " : " + donnees.nom
    figure = px.line(donnees, x="partie", y="poids", color="courbe",
                     labels=dict(partie="Partie d'entraînement", poids="Poids", courbe=""))
    figure.add_hline(y=0, line_color=GRIS)
    figure.update_layout(legend=dict(orientation="v", x=1.02, y=1))
    tracer(figure, 420)

    st.subheader("Ce qui améliore vraiment le jeu, et ce qui n'est que du bruit")
    explication(
        "les comparaisons faites en duel : une équipe joue avec le modèle testé, l'autre avec "
        "un modèle de référence, en échangeant les couleurs. Chaque point est la part de "
        "parties gagnées par le modèle testé, la barre son intervalle de confiance à 95 %.",
        "si la barre coupe la ligne des 50 %, la différence n'est pas prouvée. Seul le modèle "
        "sans coût des tirs (en rouge) est nettement moins bon que sa référence.",
    )
    donnees = experiences[experiences.type == "duel"].iloc[::-1]
    etiquettes = donnees.modele_teste + " contre " + donnees.adversaire
    figure = go.Figure(go.Scatter(
        x=donnees.part_victoires, y=etiquettes, mode="markers",
        marker=dict(size=10, color=[ROUGE if h < 0.5 else (VERT if b > 0.5 else BLEU)
                                    for b, h in zip(donnees.ic95_bas, donnees.ic95_haut)]),
        error_x=dict(type="data", symmetric=False, array=donnees.ic95_haut - donnees.part_victoires,
                     arrayminus=donnees.part_victoires - donnees.ic95_bas, color=GRIS),
        customdata=donnees[["parties", "z"]],
        hovertemplate="%{x:.1%} sur %{customdata[0]} parties, z = %{customdata[1]}<extra></extra>",
    ))
    figure.add_vline(x=0.5, line_dash="dash", line_color=GRIS)
    figure.update_xaxes(tickformat=".0%", title="Part de victoires du modèle testé",
                        range=[0.38, 0.62], dtick=0.04)
    tracer(figure, 360)

    st.subheader("Le duel final : nouveau modèle contre ancien")
    explication(
        f"la part de victoires du modèle livré (16 caractéristiques) contre le modèle à 12 "
        f"caractéristiques, cumulée partie après partie sur {len(duels)} parties, avec sa bande de confiance à 95 %.",
        "la courbe oscille au début puis se stabilise ; tant que la bande contient 50 %, "
        "aucun des deux modèles n'est meilleur.",
    )
    duels = duels.sort_values("partie")
    n = pd.Series(range(1, len(duels) + 1), index=duels.index)
    part = duels.victoire_modele_1.cumsum() / n
    marge = 1.96 * (part * (1 - part) / n) ** 0.5
    figure = go.Figure()
    figure.add_scatter(x=duels.partie, y=part + marge, line=dict(width=0), showlegend=False, hoverinfo="skip")
    figure.add_scatter(x=duels.partie, y=part - marge, fill="tonexty", fillcolor="rgba(47,109,181,0.15)",
                       line=dict(width=0), name="IC 95 %", hoverinfo="skip")
    figure.add_scatter(x=duels.partie, y=part, line=dict(color=BLEU, width=2), name="Part de victoires")
    figure.add_hline(y=0.5, line_dash="dash", line_color=GRIS)
    figure.update_yaxes(tickformat=".0%", range=[0.2, 0.8])
    figure.update_xaxes(title="Parties jouées")
    tracer(figure, 340)


# ----- page 5

SYMBOLES_ACTIONS = {"AVANCER": "↑", "TOURNER_DROITE": "↻", "TOURNER_GAUCHE": "↺"}
COULEURS_EQUIPES = {"bleu": BLEU, "rouge": ROUGE}
FLECHES = {"NORD": "↑", "SUD": "↓", "EST": "→", "OUEST": "←"}


def nom_court(robot):
    """
    Role : nom court d'un robot, par exemple « B1 » pour « Robot Bleu 1 ».
    Entrees : robot (Robot)
    Sorties : str
    Pré-requis : aucun
    """
    return robot.couleur[0].upper() + robot.nom.split()[-1]


def dessiner_partie(jeu):
    """
    Role : dessine le plateau de base dans son état courant : cases spéciales, murs, drapeaux, robots.
    Entrees : jeu (Jeu)
    Sorties : plotly Figure
    Pré-requis : aucun
    """
    figure = go.Figure()
    for y, ligne in enumerate(jeu.cases):
        for x, case in enumerate(ligne):
            nom = case.type_case.name
            if nom == "TROU":
                figure.add_shape(type="rect", x0=x - 0.45, x1=x + 0.45, y0=y - 0.45, y1=y + 0.45,
                                 fillcolor="black", line_width=0)
            elif nom.startswith("TAPIS"):
                figure.add_shape(type="rect", x0=x - 0.5, x1=x + 0.5, y0=y - 0.5, y1=y + 0.5,
                                 fillcolor="rgba(217,138,28,0.18)", line_width=0)
                figure.add_annotation(x=x, y=y, text=FLECHES[nom.split("_")[1]], showarrow=False,
                                      font=dict(size=18, color=ORANGE))
            elif nom in ("REPARATION", "BONUS"):
                figure.add_annotation(x=x, y=y, text="+" if nom == "REPARATION" else "B", showarrow=False,
                                      font=dict(size=15, color=VERT))
            for direction in case.murs:
                dx, dy = direction.value
                if dx == 0:
                    figure.add_shape(type="line", x0=x - 0.5, x1=x + 0.5, y0=y + dy / 2, y1=y + dy / 2,
                                     line=dict(color="black", width=5))
                else:
                    figure.add_shape(type="line", x0=x + dx / 2, x1=x + dx / 2, y0=y - 0.5, y1=y + 0.5,
                                     line=dict(color="black", width=5))
    for drapeau, x, y in jeu.drapeaux:
        figure.add_scatter(x=[x], y=[y], mode="markers", showlegend=False,
                           marker=dict(symbol="star", size=24, color=COULEURS_EQUIPES.get(drapeau.couleur, GRIS),
                                       line=dict(color="white", width=1)),
                           hovertemplate=f"drapeau {drapeau.couleur_origine}, tenu par {drapeau.couleur}<extra></extra>")
    for robot in jeu.robots:
        if robot.est_detruit:
            continue
        couleur = COULEURS_EQUIPES.get(robot.couleur, GRIS)
        dx, dy = robot.orientation.value
        pointe = {"NORD": "triangle-up", "SUD": "triangle-down", "EST": "triangle-right", "OUEST": "triangle-left"}
        figure.add_scatter(x=[robot.x + 0.36 * dx], y=[robot.y + 0.36 * dy], mode="markers", showlegend=False,
                           hoverinfo="skip", marker=dict(symbol=pointe[robot.orientation.name], size=12, color=couleur))
        figure.add_scatter(x=[robot.x], y=[robot.y], mode="markers+text", text=[nom_court(robot)],
                           textfont=dict(color="white", size=11), showlegend=False,
                           marker=dict(size=26, color=couleur, line=dict(color="white", width=2)),
                           hovertemplate=f"{robot.nom} : {robot.pv} PV, regarde {robot.orientation.name.lower()}<extra></extra>")
    figure.update_xaxes(range=[-0.5, jeu.largeur - 0.5], dtick=1, showgrid=True, gridcolor="#eee", zeroline=False,
                        constrain="domain")
    figure.update_yaxes(range=[jeu.hauteur - 0.5, -0.5], dtick=1, showgrid=True, gridcolor="#eee", zeroline=False,
                        scaleanchor="x", constrain="domain")
    return figure


def page_jouer():
    """
    Role : page 5 : jouer des parties en choisissant les cartes de tous les robots, et les enregistrer.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : aucun
    """
    from ia.parties_humaines import DOSSIER_PARTIES, PartieHumaine, charger_parties

    st.title("Jouer : enregistrer des choix humains")
    st.write(
        "Vous choisissez les cartes des 4 robots : à chaque tour, chaque robot reçoit 5 cartes et vous "
        "en gardez 3. Les cartes sont ensuite jouées par vitesse décroissante (le plus grand nombre "
        "d'abord), une carte par robot et par manche, comme pour le perceptron. Chaque tour est "
        "enregistré dans `parties_humaines/` (on peut aussi jouer dans la fenêtre pygame : "
        "`python3 jouer_humain.py`). Lancez ensuite "
        "`python3 scripts/evaluer_humain.py` : le perceptron est replacé dans chacun de vos états de "
        "jeu et on compare ses choix aux vôtres (page 4)."
    )
    parties = charger_parties(DOSSIER_PARTIES)
    decisions = sum(len(t["mains"]) for _, p in parties for t in p["tours"])
    st.caption(f"Déjà enregistré : {len(parties)} partie(s), {decisions} décision(s).")

    c1, c2 = st.columns([1, 3])
    if "graine_proposee" not in st.session_state:
        st.session_state.graine_proposee = random.randint(1, 999_999)
    graine = c1.number_input("Graine de la partie", min_value=0, value=st.session_state.graine_proposee, step=1)
    c2.write("")
    if c2.button("Nouvelle partie", type="primary"):
        st.session_state.partie = PartieHumaine(int(graine))
        st.session_state.graine_proposee = random.randint(1, 999_999)
        st.rerun()

    partie = st.session_state.get("partie")
    if partie is None:
        st.info("Choisissez une graine (ou gardez celle proposée) puis cliquez sur « Nouvelle partie ».")
        return

    resultat = partie.resultat()
    jeu = partie.jeu
    gauche, droite = st.columns([1, 1])
    with gauche:
        tenus = {e: sum(d.couleur == e for d, _, _ in jeu.drapeaux) for e in ("bleu", "rouge")}
        st.subheader(f"Tour {len(partie.tours) + 1} · drapeaux tenus : bleu {tenus['bleu']}, rouge {tenus['rouge']}")
        tracer(dessiner_partie(jeu), 560)
        st.caption("Légende : ★ drapeau (couleur de l'équipe qui le tient), carré noir = trou, flèche orange = "
                   "tapis, trait noir = mur, + = réparation, B = bonus. La flèche d'un robot montre où il regarde.")
    with droite:
        if partie.terminee:
            texte = {"drapeaux": "par les drapeaux", "elimination": "par élimination"}.get(resultat["victoire"], "")
            if resultat["gagnant"] != "aucun":
                st.success(f"Partie terminée : l'équipe {resultat['gagnant']} gagne {texte}, "
                           f"en {resultat['cartes_jouees']} cartes. Elle est enregistrée.")
            else:
                st.warning("Partie terminée sans vainqueur. Elle est enregistrée.")
            return
        choix = {}
        for i, cartes in partie.mains.items():
            robot = jeu.robots[i]
            st.markdown(
                f"<span style='color:{COULEURS_EQUIPES.get(robot.couleur, GRIS)};font-weight:600'>"
                f"{robot.nom} ({nom_court(robot)})</span> · {robot.pv} PV · regarde "
                f"{robot.orientation.name.lower()} · case ({robot.x}, {robot.y})",
                unsafe_allow_html=True,
            )
            choix[i] = st.pills(
                f"Cartes de {robot.nom}", list(range(len(cartes))), selection_mode="multi",
                format_func=lambda k, cartes=cartes: f"{SYMBOLES_ACTIONS[cartes[k].action.name]} {cartes[k].vitesse}",
                key=f"choix_{partie.graine}_{len(partie.tours)}_{i}", label_visibility="collapsed",
            ) or []
        incomplets = [f"{jeu.robots[i].nom} ({len(c)}/3)" for i, c in choix.items() if len(c) != 3]
        if st.button("Jouer le tour", type="primary", disabled=bool(incomplets)):
            partie.jouer_tour(choix)
            partie.sauvegarder(DOSSIER_PARTIES)
            st.rerun()
        if incomplets:
            st.caption("Choisir exactement 3 cartes pour : " + ", ".join(incomplets) + ".")
        st.caption("↑ avancer d'une case, ↻ tourner à droite, ↺ tourner à gauche. Le nombre est la vitesse : "
                   "la carte la plus rapide est jouée en premier. Pour gagner, "
                   "une équipe doit tenir les 4 drapeaux ou détruire les robots adverses.")


# ----- application

def main():
    """
    Role : configure la page, affiche la navigation et la page choisie.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : les CSV de donnees_dashboard existent
    """
    st.set_page_config(page_title="Perceptron RoboRally", page_icon="🤖", layout="wide")
    manquants = fichiers_manquants()
    if manquants:
        st.error(
            "Fichiers manquants dans donnees_dashboard : " + ", ".join(manquants) + ". Lancez "
            "`python3 scripts/tests_apprentissage.py`, `python3 scripts/entrainer_plateau.py` et "
            "`python3 scripts/duel.py ... --csv donnees_dashboard/duels.csv` (voir le README)."
        )
        st.stop()

    # La page peut être choisie dans l'adresse (?page=2), pratique pour partager un lien.
    try:
        defaut = min(max(int(st.query_params.get("page", 1)) - 1, 0), len(PAGES) - 1)
    except ValueError:
        defaut = 0
    st.sidebar.title("Perceptron RoboRally")
    page = st.sidebar.radio("Pages", PAGES, index=defaut)
    st.query_params["page"] = str(PAGES.index(page) + 1)
    st.sidebar.caption(
        "Les données viennent des CSV de donnees_dashboard/. Relancez les scripts "
        "d'entraînement puis rechargez la page pour les mettre à jour."
    )

    {
        PAGES[0]: page_vue_ensemble,
        PAGES[1]: page_apprentissage,
        PAGES[2]: page_niveaux,
        PAGES[3]: page_plateau,
        PAGES[4]: page_jouer,
    }[page]()


main()
