"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Mesure l'optimalité du perceptron par rapport aux coups humains enregistrés.

Chaque partie jouée à la main avec jouer_humain.py est rejouée à l'identique. À chaque décision humaine
(3 cartes gardées parmi 5 pour un robot), on demande au perceptron quelle main il aurait gardée dans
exactement le même état de jeu. Le perceptron est jugé optimal sur une décision s'il garde les mêmes
3 cartes que l'humain (colonne perceptron_optimal). Le résultat, une ligne par décision, est écrit
dans donnees_dashboard/accord_humain.csv.

Lancement depuis la racine du projet :
    python3 scripts/evaluer_humain.py
"""

import argparse
import os
import sys

# Le script est lancé depuis la racine du projet : on rend les dossiers du projet importables.
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RACINE not in sys.path:
    sys.path.insert(0, RACINE)

from ia.controleur import ControleurRobot
from ia.parties_humaines import DOSSIER_PARTIES, charger_parties, comparer_avec_perceptron
from ia.perceptron import charger_perceptron
from scripts.outils import ecrire_csv

CHEMIN_MODELE = os.path.join(RACINE, "modeles", "modele_oracle.json")
CHEMIN_SORTIE = os.path.join(RACINE, "donnees_dashboard", "accord_humain.csv")


def analyser_arguments():
    """
    Role : lit les options de la ligne de commande.
    Entrees : aucune
    Sorties : argparse.Namespace : options lues
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="Optimalité du perceptron par rapport aux coups humains")
    analyseur.add_argument("--modele", default=CHEMIN_MODELE, help="modèle à évaluer")
    analyseur.add_argument("--parties", default=DOSSIER_PARTIES, help="dossier des parties humaines")
    analyseur.add_argument("--sortie", default=CHEMIN_SORTIE, help="fichier CSV produit")
    return analyseur.parse_args()


def lancer_evaluation():
    """
    Role : rejoue les parties humaines, compare chaque décision au choix du perceptron et écrit le CSV.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : au moins une partie enregistrée
    """
    arguments = analyser_arguments()
    parties = charger_parties(arguments.parties)
    if len(parties) == 0:
        sys.exit("Aucune partie dans " + arguments.parties + ". Jouez d'abord avec python3 jouer_humain.py.")

    controleur = ControleurRobot(charger_perceptron(arguments.modele))
    lignes = []
    for nom, enregistrement in parties:
        try:
            for ligne in comparer_avec_perceptron(enregistrement, controleur, nom):
                lignes.append(ligne)
        except ValueError as erreur:
            print("  " + nom + " ignorée : " + str(erreur))
    if len(lignes) == 0:
        sys.exit("Aucune décision comparée.")

    nombre = len(lignes)
    optimales = 0
    memes_sequences = 0
    rangs = 0
    for ligne in lignes:
        optimales = optimales + ligne["perceptron_optimal"]
        memes_sequences = memes_sequences + ligne["meme_sequence"]
        rangs = rangs + ligne["rang_main_humaine"]
    print(f"{nombre} décisions ({len(parties)} parties) : optimalité (mêmes 3 cartes que l'humain) "
          f"{optimales / nombre:.1%}, même séquence d'actions {memes_sequences / nombre:.1%}, "
          f"rang moyen de la main humaine {rangs / nombre:.2f} sur 10")

    os.makedirs(os.path.dirname(os.path.abspath(arguments.sortie)), exist_ok=True)
    ecrire_csv(arguments.sortie, lignes)


if __name__ == "__main__":
    lancer_evaluation()
