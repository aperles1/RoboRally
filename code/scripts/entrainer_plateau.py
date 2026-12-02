"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Entraîne sur le plateau de base, avec l'oracle comme référence, un perceptron parti des poids initiaux.

Chaque partie : 4 robots (2 équipes) joués par le même perceptron, 5 cartes tirées et 3 gardées.
Le perceptron part des poids initiaux (tous nuls), comme le modèle humain, pour que la comparaison
des deux références (oracle et coups humains) soit équitable. À chaque décision, l'oracle
simule les 10 mains possibles et les classe ; si la main choisie n'est pas l'une des meilleures, les
poids sont corrigés (règle de classement de Collins). Le résultat est le modèle de l'oracle
(modeles/modele_oracle.json). Avant et après l'entraînement, le modèle est évalué (sans apprendre)
sur les mêmes parties, pour mesurer le progrès.

Lancement depuis la racine du projet :
    python3 scripts/entrainer_plateau.py --parties 500
"""

import argparse
import os
import sys
import time

# Le script est lancé depuis la racine du projet : on rend les dossiers du projet importables.
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RACINE not in sys.path:
    sys.path.insert(0, RACINE)

from ia.caracteristiques import NOMS_CARACTERISTIQUES
from ia.controleur import ControleurRobot
from ia.entrainement import COUT_DEGAT, GAIN_TOUCHE, MAX_CARTES_PARTIE, EntraineurPerceptron
from ia.perceptron import sauvegarder_perceptron
from regles.generation import creer_partie
from scripts.outils import ecrire_csv

CHEMIN_SORTIE = os.path.join(RACINE, "modeles", "modele_oracle.json")
DOSSIER_DONNEES = os.path.join(RACINE, "donnees_dashboard")
GRAINE_EVALUATION = 1_000_000   # graines des parties d'évaluation, jamais vues à l'entraînement


def evaluer(entraineur, nombre, max_cartes):
    """
    Role : joue des parties d'évaluation sans apprendre et résume les résultats.
    Entrees : entraineur (EntraineurPerceptron) ; nombre (int) : nombre de parties ; max_cartes (int)
    Sorties : tuple : (résumé (dict), liste des statistiques de chaque partie)
    Pré-requis : nombre est positif
    """
    parties = []
    for numero in range(nombre):
        jeu = creer_partie(GRAINE_EVALUATION + numero)
        parties.append(entraineur.jouer_partie(jeu, False, max_cartes))
    victoires = 0
    terminees = 0
    cartes = 0
    drapeaux = 0
    chutes = 0
    morts_tir = 0
    erreurs = 0
    decisions = 0
    for partie in parties:
        victoires = victoires + int(partie["victoire"] == "drapeaux")
        terminees = terminees + int(partie["gagnant"] != "aucun")
        cartes = cartes + partie["cartes_jouees"]
        drapeaux = drapeaux + partie["drapeaux_captures"]
        chutes = chutes + partie["morts_chute"]
        morts_tir = morts_tir + partie["morts_tir"]
        erreurs = erreurs + partie["erreurs"]
        decisions = decisions + partie["decisions"]
    resume = {
        "parties": nombre,
        "victoires_drapeaux": victoires / nombre,
        "parties_terminees": terminees / nombre,
        "cartes_moyennes": cartes / nombre,
        "drapeaux_captures_moyens": drapeaux / nombre,
        "chutes_par_partie": chutes / nombre,
        "morts_tir_par_partie": morts_tir / nombre,
        "taux_erreur": erreurs / max(1, decisions),
    }
    return resume, parties


def relever_poids(perceptron, partie, lignes_poids):
    """
    Role : ajoute à plateau_poids.csv les poids de décision du perceptron après une partie.
    Entrees : perceptron (Perceptron) ; partie (int) : numéro de la partie ; lignes_poids (list) : lignes du CSV
    Sorties : aucune
    Pré-requis : aucun
    """
    poids, biais = perceptron.poids_decision()
    for numero in range(len(NOMS_CARACTERISTIQUES)):
        lignes_poids.append({
            "partie": partie, "caracteristique": NOMS_CARACTERISTIQUES[numero], "poids": round(poids[numero], 5),
        })
    lignes_poids.append({"partie": partie, "caracteristique": "biais", "poids": round(biais, 5)})


def afficher_bloc(lignes_parties, numero, taille_bloc):
    """
    Role : affiche le résumé des dernières parties d'entraînement.
    Entrees : lignes_parties (list) : statistiques des parties jouées ; numero (int) : dernière partie ;
              taille_bloc (int) : nombre de parties résumées
    Sorties : aucune
    Pré-requis : au moins une partie jouée
    """
    bloc = lignes_parties[-taille_bloc:]
    decisions = 0
    erreurs = 0
    victoires = 0
    chutes = 0
    for partie in bloc:
        decisions = decisions + partie["decisions"]
        erreurs = erreurs + partie["erreurs"]
        victoires = victoires + int(partie["victoire"] == "drapeaux")
        chutes = chutes + partie["morts_chute"]
    print(
        f"  parties {numero - len(bloc) + 1:4d}-{numero:4d} : "
        f"taux d'erreur {erreurs / max(1, decisions):.3f}  "
        f"victoires aux drapeaux {victoires}/{len(bloc)}  "
        f"chutes/partie {chutes / len(bloc):.2f}"
    )


def analyser_arguments():
    """
    Role : lit les options de la ligne de commande.
    Entrees : aucune
    Sorties : argparse.Namespace : options lues
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="Entraînement du perceptron sur le plateau de base")
    analyseur.add_argument("--parties", type=int, default=200, help="nombre de parties d'entraînement")
    analyseur.add_argument("--sortie", default=CHEMIN_SORTIE, help="fichier du modèle entraîné")
    analyseur.add_argument("--evaluation", type=int, default=50, help="parties d'évaluation avant/après")
    analyseur.add_argument("--bloc", type=int, default=20, help="parties entre deux relevés des poids")
    analyseur.add_argument("--cartes-max", type=int, default=MAX_CARTES_PARTIE, help="cartes maximum par partie")
    analyseur.add_argument("--graine", type=int, default=0, help="graine de la première partie d'entraînement")
    analyseur.add_argument("--dossier", default=DOSSIER_DONNEES, help="dossier des CSV")
    return analyseur.parse_args()


def lancer_entrainement_plateau():
    """
    Role : évalue, entraîne pendant le nombre de parties demandé, réévalue, puis sauvegarde le modèle et les CSV.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : aucun
    """
    arguments = analyser_arguments()
    if arguments.parties <= 0:
        sys.exit("--parties doit être positif.")
    # Poids initiaux : un poids nul par caractéristique et un biais nul.
    controleur = ControleurRobot()
    entraineur = EntraineurPerceptron(controleur)
    debut = time.time()

    print(f"Évaluation avant entraînement ({arguments.evaluation} parties)...")
    avant, parties_avant = evaluer(entraineur, arguments.evaluation, arguments.cartes_max)

    lignes_parties = []
    lignes_poids = []
    relever_poids(entraineur.perceptron(), 0, lignes_poids)
    print(f"Entraînement sur {arguments.parties} parties :")
    for numero in range(1, arguments.parties + 1):
        jeu = creer_partie(arguments.graine + numero)
        resultat = entraineur.jouer_partie(jeu, True, arguments.cartes_max)
        statistiques = entraineur.perceptron().statistiques
        ligne = {"partie": numero}
        for cle in resultat:
            ligne[cle] = resultat[cle]
        ligne["erreurs_cumulees"] = statistiques["erreurs"]
        ligne["exemples_cumules"] = statistiques["exemples"]
        lignes_parties.append(ligne)
        if numero % arguments.bloc == 0 or numero == arguments.parties:
            relever_poids(entraineur.perceptron(), numero, lignes_poids)
            afficher_bloc(lignes_parties, numero, arguments.bloc)

    print(f"Évaluation après entraînement ({arguments.evaluation} parties)...")
    apres, parties_apres = evaluer(entraineur, arguments.evaluation, arguments.cartes_max)

    print("\n                         avant    après")
    libelles = (
        ("victoires_drapeaux", "victoires aux drapeaux"), ("parties_terminees", "parties terminées"),
        ("cartes_moyennes", "cartes par partie"), ("chutes_par_partie", "chutes par partie"),
        ("morts_tir_par_partie", "morts par tir/partie"), ("taux_erreur", "taux d'erreur"),
    )
    for cle, libelle in libelles:
        print(f"  {libelle:22s} {avant[cle]:7.2f}  {apres[cle]:7.2f}")

    os.makedirs(os.path.dirname(os.path.abspath(arguments.sortie)), exist_ok=True)
    sauvegarder_perceptron(entraineur.perceptron(), arguments.sortie, {
        "caracteristiques": list(NOMS_CARACTERISTIQUES),
        "depart": "poids initiaux",
        "parties_plateau": arguments.parties,
        "regle_plateau": "main",
        "cout_degat": COUT_DEGAT,
        "gain_touche": GAIN_TOUCHE,
        "evaluation_plateau_avant": avant,
        "evaluation_plateau_apres": apres,
    })
    print("\nModèle sauvegardé : " + arguments.sortie)

    os.makedirs(arguments.dossier, exist_ok=True)
    ecrire_csv(os.path.join(arguments.dossier, "plateau_parties.csv"), lignes_parties)
    ecrire_csv(os.path.join(arguments.dossier, "plateau_poids.csv"), lignes_poids)
    lignes_evaluation = []
    for moment, parties in (("avant", parties_avant), ("apres", parties_apres)):
        for numero in range(1, len(parties) + 1):
            ligne = {"moment": moment, "partie_evaluation": numero}
            for cle in parties[numero - 1]:
                ligne[cle] = parties[numero - 1][cle]
            lignes_evaluation.append(ligne)
    ecrire_csv(os.path.join(arguments.dossier, "plateau_evaluation.csv"), lignes_evaluation)
    print(f"Terminé en {time.time() - debut:.0f} s.")


if __name__ == "__main__":
    lancer_entrainement_plateau()
