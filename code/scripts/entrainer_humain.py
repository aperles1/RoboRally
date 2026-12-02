"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Remplace l'oracle par les coups humains pour corriger le perceptron, et compare ce modèle humain
          au modèle de l'oracle.

Les parties jouées à la main (parties_humaines/) sont rejouées à l'identique. À chaque décision, la main
humaine devient la « bonne » main : si le perceptron en classe une autre en tête, ses poids sont rapprochés
de ceux de la main humaine (règle de classement de Collins, la même que pour l'oracle). Comme le modèle de
l'oracle, le perceptron part des poids initiaux (tous nuls) ; le résultat est modeles/modele_humain.json.

Pour le comparer au modèle de l'oracle, le script mesure :
1. l'optimalité (mêmes 3 cartes que l'humain) sur des parties que le modèle n'a pas vues : validation
   croisée par partie (on apprend sur toutes les parties sauf une, on teste sur celle-ci, et on recommence
   pour chaque partie) ;
2. le jeu : parties d'évaluation où les deux équipes jouent avec le même modèle ;
3. des duels contre le modèle de l'oracle (une équipe par modèle, couleurs échangées).

Lancement depuis la racine du projet (après apprentissage.py et entrainer_plateau.py) :
    python3 scripts/entrainer_humain.py
"""

import argparse
import math
import os
import sys
import time

# Le script est lancé depuis la racine du projet : on rend les dossiers du projet importables.
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RACINE not in sys.path:
    sys.path.insert(0, RACINE)

from ia.caracteristiques import NOMS_CARACTERISTIQUES
from ia.controleur import ControleurRobot
from ia.entrainement import MAX_CARTES_PARTIE, EntraineurPerceptron
from ia.parties_humaines import (
    DOSSIER_PARTIES, charger_parties, comparer_decision, decisions_humaines, entrainer_sur_coups_humains,
)
from ia.perceptron import Perceptron, charger_perceptron, sauvegarder_perceptron
from regles.generation import creer_partie
from scripts.entrainer_plateau import evaluer
from scripts.outils import ecrire_csv

DOSSIER_MODELES = os.path.join(RACINE, "modeles")
DOSSIER_DONNEES = os.path.join(RACINE, "donnees_dashboard")
GRAINE_DUELS = 2_000_000          # graines des duels, différentes de l'entraînement et de l'évaluation
EPOQUES_TESTEES = (1, 2, 3, 5, 10, 20)


def analyser_arguments():
    """
    Role : lit les options de la ligne de commande.
    Entrees : aucune
    Sorties : argparse.Namespace : options lues
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="Corriger le perceptron avec les coups humains et comparer")
    analyseur.add_argument("--epoques", type=int, default=5, help="passages sur les décisions humaines")
    analyseur.add_argument("--evaluation", type=int, default=50, help="parties d'évaluation par modèle")
    analyseur.add_argument("--duels", type=int, default=500,
                           help="graines de duel (chaque graine est jouée avec les deux couleurs)")
    analyseur.add_argument("--parties", default=DOSSIER_PARTIES, help="dossier des parties humaines")
    analyseur.add_argument("--dossier", default=DOSSIER_DONNEES, help="dossier des CSV")
    return analyseur.parse_args()


def optimalite(perceptron, decisions):
    """
    Role : calcule la part des décisions où le perceptron garde les mêmes 3 cartes que l'humain.
    Entrees : perceptron (Perceptron) ; decisions (list) : décisions produites par decisions_humaines
    Sorties : float : entre 0 et 1
    Pré-requis : decisions n'est pas vide
    """
    poids, biais = perceptron.poids_decision()
    optimales = 0
    for decision in decisions:
        optimales = optimales + comparer_decision(decision, poids, biais)["perceptron_optimal"]
    return optimales / len(decisions)


def validation_croisee(depart, decisions_par_partie, epoques):
    """
    Role : mesure l'optimalité sur des parties jamais vues : pour chaque partie, on entraîne sur les autres
           parties et on teste sur elle.
    Entrees : depart (Perceptron) : modèle de départ ; decisions_par_partie (dict) : décisions de chaque partie
              (clé : nom du fichier) ; epoques (int) : passages sur les décisions
    Sorties : tuple : (optimalité en test, optimalité sur les parties d'apprentissage), sur toutes les décisions
    Pré-requis : au moins deux parties
    """
    justes_test = 0
    total_test = 0
    justes_apprentissage = 0
    total_apprentissage = 0
    for partie_test in decisions_par_partie:
        decisions_test = decisions_par_partie[partie_test]
        apprentissage = []
        for nom in decisions_par_partie:
            if nom != partie_test:
                for decision in decisions_par_partie[nom]:
                    apprentissage.append(decision)
        modele = entrainer_sur_coups_humains(depart, apprentissage, epoques)
        justes_test += optimalite(modele, decisions_test) * len(decisions_test)
        total_test += len(decisions_test)
        justes_apprentissage += optimalite(modele, apprentissage) * len(apprentissage)
        total_apprentissage += len(apprentissage)
    return justes_test / total_test, justes_apprentissage / total_apprentissage


def jouer_duel(controleur_1, controleur_2, graine, couleur_1):
    """
    Role : joue une partie où l'équipe couleur_1 suit controleur_1 et l'autre équipe controleur_2.
    Entrees : controleur_1, controleur_2 (ControleurRobot) ; graine (int) ; couleur_1 (str) : "bleu" ou "rouge"
    Sorties : str : "1" ou "2" (contrôleur de l'équipe gagnante), "nul" si personne n'a gagné
    Pré-requis : couleur_1 est une couleur d'équipe de la partie
    """
    jeu = creer_partie(graine)
    equipe_1 = []
    equipe_2 = []
    for robot in jeu.robots:
        if robot.couleur == couleur_1:
            equipe_1.append(robot)
        else:
            equipe_2.append(robot)
    cartes_jouees = 0
    while jeu.equipe_gagnante is None and cartes_jouees < MAX_CARTES_PARTIE:
        if len(jeu.cartes_du_tour) == 0:
            if len(jeu.robots_actifs()) == 0:
                break
            cartes = controleur_1.preparer_cartes(jeu, equipe_1)
            cartes_equipe_2 = controleur_2.preparer_cartes(jeu, equipe_2)
            for cle in cartes_equipe_2:
                cartes[cle] = cartes_equipe_2[cle]
            jeu.installer_cartes(cartes)
            if len(jeu.cartes_du_tour) == 0:
                break
        jeu.jouer_carte_actuelle()
        cartes_jouees = cartes_jouees + 1
    if jeu.equipe_gagnante is None:
        return "nul"
    if jeu.equipe_gagnante == couleur_1:
        return "1"
    return "2"


def duels(modele, adversaire, nombre):
    """
    Role : fait jouer un modèle contre un adversaire sur nombre graines, avec chaque couleur.
    Entrees : modele, adversaire (Perceptron) ; nombre (int) : nombre de graines
    Sorties : dict : duels, victoires, défaites, nuls, part de victoires et son intervalle de confiance à 95 %
    Pré-requis : nombre est positif
    """
    resultats = {"1": 0, "2": 0, "nul": 0}
    for numero in range(nombre):
        for couleur in ("bleu", "rouge"):
            gagnant = jouer_duel(ControleurRobot(modele), ControleurRobot(adversaire), GRAINE_DUELS + numero, couleur)
            resultats[gagnant] = resultats[gagnant] + 1
    total = 2 * nombre
    part = resultats["1"] / total
    # Approximation normale de la loi binomiale : part ± 1,96 * écart-type.
    marge = 1.96 * math.sqrt(part * (1 - part) / total)
    return {
        "duels": total, "victoires": resultats["1"], "defaites": resultats["2"], "nuls": resultats["nul"],
        "part_victoires_duel": round(part, 4),
        "ic95_bas": round(part - marge, 4), "ic95_haut": round(part + marge, 4),
    }


def ligne_comparaison(nom, modele, optimalite_modele, nombre_evaluations):
    """
    Role : évalue un modèle en partie et prépare sa ligne de comparaison_modeles.csv (sans les duels).
    Entrees : nom (str) : nom du modèle ; modele (Perceptron) ; optimalite_modele (float) ;
              nombre_evaluations (int) : parties d'évaluation
    Sorties : dict : ligne du CSV
    Pré-requis : nombre_evaluations est positif
    """
    resume, _ = evaluer(EntraineurPerceptron(ControleurRobot(modele)), nombre_evaluations, MAX_CARTES_PARTIE)
    return {
        "modele": nom, "optimalite": round(optimalite_modele, 4),
        "victoires_drapeaux": round(resume["victoires_drapeaux"], 4),
        "morts_tir_par_partie": round(resume["morts_tir_par_partie"], 4),
        "chutes_par_partie": round(resume["chutes_par_partie"], 4),
        "cartes_par_partie": round(resume["cartes_moyennes"], 2),
    }


def afficher_ligne(ligne):
    """
    Role : affiche le résumé d'une ligne de comparaison_modeles.csv.
    Entrees : ligne (dict)
    Sorties : aucune
    Pré-requis : aucun
    """
    print(f"  {ligne['modele']:8s} optimalité {ligne['optimalite']:.1%}  drapeaux {ligne['victoires_drapeaux']:.0%}  "
          f"tirs/partie {ligne['morts_tir_par_partie']:.2f}  chutes/partie {ligne['chutes_par_partie']:.2f}  "
          f"duels contre l'oracle {ligne['part_victoires_duel']:.1%} "
          f"[{ligne['ic95_bas']:.1%} ; {ligne['ic95_haut']:.1%}]")


def lancer_entrainement_humain():
    """
    Role : construit le modèle corrigé par les coups humains, le compare au modèle de l'oracle,
           puis écrit le modèle et les CSV.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : modele_oracle.json et au moins deux parties humaines
    """
    arguments = analyser_arguments()
    debut = time.time()
    try:
        modele_oracle = charger_perceptron(os.path.join(DOSSIER_MODELES, "modele_oracle.json"))
    except FileNotFoundError:
        sys.exit("Modèle de l'oracle introuvable : lancez d'abord scripts/entrainer_plateau.py.")
    # Poids initiaux, comme pour le modèle de l'oracle : un poids nul par caractéristique et un biais nul.
    poids_initiaux = Perceptron([0.0] * len(NOMS_CARACTERISTIQUES))
    parties = charger_parties(arguments.parties)
    if len(parties) < 2:
        sys.exit("Il faut au moins deux parties humaines pour la validation croisée (python3 jouer_humain.py).")
    controleur = ControleurRobot()
    decisions_par_partie = {}
    toutes = []
    for nom, enregistrement in parties:
        decisions_par_partie[nom] = decisions_humaines(enregistrement, controleur)
        for decision in decisions_par_partie[nom]:
            toutes.append(decision)
    print(f"{len(toutes)} décisions humaines dans {len(parties)} parties.\n")

    # 1. Optimalité sur des parties jamais vues, selon le nombre d'époques.
    print("Validation croisée par partie (optimalité sur la partie non vue) :")
    lignes_validation = []
    for epoques in EPOQUES_TESTEES:
        test, apprentissage = validation_croisee(poids_initiaux, decisions_par_partie, epoques)
        lignes_validation.append({"epoques": epoques, "optimalite_test": round(test, 4),
                                  "optimalite_apprentissage": round(apprentissage, 4)})
        print(f"  {epoques:3d} époques : test {test:.1%}  apprentissage {apprentissage:.1%}")

    # 2. Modèle final, appris sur toutes les parties humaines.
    modele_humain = entrainer_sur_coups_humains(poids_initiaux, toutes, arguments.epoques)
    sauvegarder_perceptron(modele_humain, os.path.join(DOSSIER_MODELES, "modele_humain.json"), {
        "caracteristiques": list(NOMS_CARACTERISTIQUES), "depart": "poids initiaux",
        "reference": "coups humains", "parties_humaines": len(parties),
        "decisions_humaines": len(toutes), "epoques": arguments.epoques,
    })
    print("\nModèle sauvegardé : modeles/modele_humain.json")

    # 3. Comparaison : optimalité, jeu et duels contre le modèle de l'oracle.
    print(f"\nComparaison ({arguments.evaluation} parties d'évaluation, {2 * arguments.duels} duels) :")
    # Le modèle de l'oracle n'a jamais vu les coups humains : on le teste sur toutes les décisions.
    ligne_oracle = ligne_comparaison("oracle", modele_oracle, optimalite(modele_oracle, toutes), arguments.evaluation)
    ligne_oracle["duels"] = 0
    ligne_oracle["victoires"] = 0
    ligne_oracle["defaites"] = 0
    ligne_oracle["nuls"] = 0
    ligne_oracle["part_victoires_duel"] = 0.5
    ligne_oracle["ic95_bas"] = 0.5
    ligne_oracle["ic95_haut"] = 0.5
    # Le modèle humain est testé sur des parties qu'il n'a pas vues (validation croisée).
    optimalite_humain = validation_croisee(poids_initiaux, decisions_par_partie, arguments.epoques)[0]
    ligne_humain = ligne_comparaison("humain", modele_humain, optimalite_humain, arguments.evaluation)
    resultats_duels = duels(modele_humain, modele_oracle, arguments.duels)
    for cle in resultats_duels:
        ligne_humain[cle] = resultats_duels[cle]
    afficher_ligne(ligne_oracle)
    afficher_ligne(ligne_humain)

    os.makedirs(arguments.dossier, exist_ok=True)
    print()
    ecrire_csv(os.path.join(arguments.dossier, "humain_validation.csv"), lignes_validation)
    ecrire_csv(os.path.join(arguments.dossier, "comparaison_modeles.csv"), [ligne_oracle, ligne_humain])
    print(f"Terminé en {time.time() - debut:.0f} s.")


if __name__ == "__main__":
    lancer_entrainement_humain()
