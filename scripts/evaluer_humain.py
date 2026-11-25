"""
Auteur : Perles Alexis
Date de dernière modification : 25/11/2026
Contenu : Mesure l'optimalité du perceptron par rapport aux coups humains enregistrés.

Chaque partie jouée à la main avec jouer_humain.py est rejouée à l'identique. À chaque
décision humaine (3 cartes gardées parmi 5 pour un robot), on demande au perceptron
quelle main il aurait gardée dans exactement le même état de jeu. Les coups humains
servent de référence : le perceptron est jugé optimal sur une décision s'il garde les
mêmes 3 cartes que l'humain (colonne perceptron_optimal). Le résultat, une ligne par
décision, est écrit dans donnees_dashboard/accord_humain.csv.

Lancement depuis la racine du projet :
    python3 scripts/evaluer_humain.py
"""

import argparse
import csv
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from ia.controleur import ControleurRobot  # noqa: E402
from ia.parties_humaines import DOSSIER_PARTIES, charger_parties, comparer_avec_perceptron  # noqa: E402
from ia.perceptron import charger_perceptron  # noqa: E402

CHEMIN_MODELE = RACINE / "modeles" / "modele_perceptron.json"
CHEMIN_SORTIE = RACINE / "donnees_dashboard" / "accord_humain.csv"


def analyser_arguments():
    """
    Role : lit les options de la ligne de commande.
    Entrees : aucune
    Sorties : argparse.Namespace
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="Optimalité du perceptron par rapport aux coups humains")
    analyseur.add_argument("--modele", default=str(CHEMIN_MODELE), help="modèle à évaluer")
    analyseur.add_argument("--parties", default=str(DOSSIER_PARTIES), help="dossier des parties humaines")
    analyseur.add_argument("--sortie", default=str(CHEMIN_SORTIE), help="fichier CSV produit")
    return analyseur.parse_args()


def main():
    """
    Role : rejoue les parties humaines, compare chaque décision au choix du perceptron et écrit le CSV.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : au moins une partie enregistrée
    """
    arguments = analyser_arguments()
    parties = charger_parties(arguments.parties)
    if not parties:
        sys.exit(f"Aucune partie dans {arguments.parties}. Jouez d'abord avec python3 jouer_humain.py.")

    controleur = ControleurRobot(charger_perceptron(arguments.modele))
    lignes = []
    for nom, enregistrement in parties:
        try:
            lignes += comparer_avec_perceptron(enregistrement, controleur, nom)
        except ValueError as erreur:
            print(f"  {nom} ignorée : {erreur}")
    if not lignes:
        sys.exit("Aucune décision comparée.")

    n = len(lignes)
    print(f"{n} décisions ({len(parties)} parties) : optimalité (mêmes 3 cartes que vous) "
          f"{sum(l['perceptron_optimal'] for l in lignes) / n:.1%}, même séquence d'actions "
          f"{sum(l['meme_sequence'] for l in lignes) / n:.1%}, rang moyen de votre main "
          f"{sum(l['rang_main_humaine'] for l in lignes) / n:.2f} sur 10")

    sortie = Path(arguments.sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    with open(sortie, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.DictWriter(fichier, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    print(f"{sortie} : {n} lignes")


if __name__ == "__main__":
    main()
