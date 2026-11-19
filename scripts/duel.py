"""
Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Duel entre deux modèles : l'équipe A joue avec le modèle 1, l'équipe B avec le modèle 2.

C'est la mesure la plus juste pour comparer deux perceptrons : dans les parties
d'évaluation de entrainer_plateau.py, les deux équipes ont le même modèle. Ici, chaque
graine est jouée deux fois en échangeant les couleurs, pour annuler l'avantage du côté.
Aucun apprentissage pendant le duel.

Lancement depuis la racine du projet :
    python3 scripts/duel.py modeles/modele_perceptron.json autre_modele.json --graines 200
    python3 scripts/duel.py modeles/modele_perceptron.json modeles/modele_reference_12.json --csv donnees_dashboard/duels.csv
"""

import argparse
import csv
import math
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from ia.controleur import ControleurRobot  # noqa: E402
from ia.entrainement import MAX_CARTES_PARTIE  # noqa: E402
from ia.perceptron import charger_perceptron  # noqa: E402
from main import creer_jeu  # noqa: E402

GRAINE_DUEL = 3_000_000   # graines jamais utilisées à l'entraînement ni à l'évaluation


def jouer_duel(controleur_1, controleur_2, graine, couleur_1, max_cartes=MAX_CARTES_PARTIE):
    """
    Role : joue une partie où les robots de couleur_1 suivent controleur_1 et les autres controleur_2.
    Entrees : controleur_1, controleur_2 (ControleurRobot), graine (int), couleur_1 (str), max_cartes (int)
    Sorties : dict : gagnant ("1", "2" ou "nul"), type de victoire, cartes jouées,
              drapeaux détenus et robots détruits par chaque modèle
    Pré-requis : couleur_1 est une couleur d'équipe de la partie
    """
    jeu, _ = creer_jeu(graine)
    cartes_jouees = 0
    while jeu.equipe_gagnante is None and cartes_jouees < max_cartes:
        if not jeu.cartes_du_tour:
            if all(robot.est_detruit for robot in jeu.robots):
                break
            equipe_1 = [robot for robot in jeu.robots if robot.couleur == couleur_1]
            equipe_2 = [robot for robot in jeu.robots if robot.couleur != couleur_1]
            jeu.installer_cartes({
                **controleur_1.preparer_cartes(jeu, equipe_1),
                **controleur_2.preparer_cartes(jeu, equipe_2),
            })
            if not jeu.cartes_du_tour:
                break
        robot, _ = jeu.carte_actuelle()
        jeu.jouer_carte_actuelle(not robot.est_detruit)
        cartes_jouees += 1
    gagnant = jeu.equipe_gagnante
    par_drapeaux = gagnant is not None and all(d.couleur == gagnant for d, _, _ in jeu.drapeaux)
    return {
        "gagnant": "nul" if gagnant is None else ("1" if gagnant == couleur_1 else "2"),
        "victoire": "drapeaux" if par_drapeaux else ("elimination" if gagnant else "aucune"),
        "cartes_jouees": cartes_jouees,
        "drapeaux_modele_1": sum(d.equipe_capture == couleur_1 for d, _, _ in jeu.drapeaux),
        "drapeaux_modele_2": sum(
            d.equipe_capture not in (None, couleur_1) for d, _, _ in jeu.drapeaux
        ),
        "robots_perdus_modele_1": sum(r.est_detruit and r.couleur == couleur_1 for r in jeu.robots),
        "robots_perdus_modele_2": sum(r.est_detruit and r.couleur != couleur_1 for r in jeu.robots),
    }


def main():
    """
    Role : lit les deux modèles, joue les duels et affiche la part de victoires du modèle 1 avec son intervalle de confiance.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : les deux modèles ont le même nombre de poids que de caractéristiques
    """
    analyseur = argparse.ArgumentParser(description="Duel entre deux modèles de perceptron")
    analyseur.add_argument("modele_1")
    analyseur.add_argument("modele_2")
    analyseur.add_argument("--graines", type=int, default=200, help="graines jouées (2 parties chacune)")
    analyseur.add_argument("--csv", default=None, help="fichier CSV : une ligne par partie (pour Tableau)")
    arguments = analyseur.parse_args()

    controleur_1 = ControleurRobot(charger_perceptron(arguments.modele_1))
    controleur_2 = ControleurRobot(charger_perceptron(arguments.modele_2))
    resultats = {"1": 0, "2": 0, "nul": 0}
    lignes = []
    for i in range(arguments.graines):
        for couleur_1 in ("bleu", "rouge"):
            partie = jouer_duel(controleur_1, controleur_2, GRAINE_DUEL + i, couleur_1)
            resultats[partie["gagnant"]] += 1
            lignes.append({
                "partie": len(lignes) + 1, "graine": GRAINE_DUEL + i, "couleur_modele_1": couleur_1,
                "modele_1": Path(arguments.modele_1).name, "modele_2": Path(arguments.modele_2).name,
                **partie, "victoire_modele_1": int(partie["gagnant"] == "1"),
            })
    if arguments.csv:
        with open(arguments.csv, "w", newline="", encoding="utf-8-sig") as fichier:
            ecrivain = csv.DictWriter(fichier, fieldnames=list(lignes[0]))
            ecrivain.writeheader()
            ecrivain.writerows(lignes)
        print(f"{arguments.csv} : {len(lignes)} lignes")

    decisives = resultats["1"] + resultats["2"]
    print(f"Modèle 1 : {resultats['1']} victoires, modèle 2 : {resultats['2']}, nuls : {resultats['nul']}")
    if decisives:
        # p = part de victoires du modèle 1 ; sous l'hypothèse « modèles égaux », p vaut 0,5
        # et son écart-type vaut sqrt(0,25 / n) ; z mesure l'écart en nombre d'écarts-types.
        p = resultats["1"] / decisives
        marge = 1.96 * math.sqrt(p * (1 - p) / decisives)
        z = (p - 0.5) / math.sqrt(0.25 / decisives)
        print(f"Part de victoires du modèle 1 : {p:.3f} (IC 95 % : {p - marge:.3f} - {p + marge:.3f}), z = {z:.2f}")
        print("Écart significatif" if abs(z) >= 1.96 else "Écart non significatif (|z| < 1,96)")


if __name__ == "__main__":
    main()
