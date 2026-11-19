"""
Auteur : Perles Alexis
Date de dernière modification : 19/11/2026
Contenu : Compare les choix du perceptron aux choix humains enregistrés.

Chaque partie jouée dans la page « Jouer » du dashboard est rejouée à l'identique.
À chaque décision humaine (3 cartes gardées parmi 5 pour un robot), on demande au
perceptron quelle main il aurait gardée dans exactement le même état de jeu, puis
on compare. Le résultat, une ligne par décision et par modèle, est écrit dans
donnees_dashboard/accord_humain.csv et affiché à la page 4 du dashboard.

Lancement depuis la racine du projet :
    python3 scripts/evaluer_humain.py
    python3 scripts/evaluer_humain.py --modele modeles/modele_perceptron.json --modele autre.json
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

MODELES_PAR_DEFAUT = ("modeles/modele_perceptron.json", "modeles/modele_reference_12.json")


def analyser_arguments():
    """
    Role : lit les options de la ligne de commande.
    Entrees : aucune
    Sorties : argparse.Namespace
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="Accord entre le perceptron et les choix humains")
    analyseur.add_argument("--modele", action="append", default=None,
                           help="modèle à comparer (option répétable ; par défaut le modèle livré et la référence)")
    analyseur.add_argument("--parties", default=str(DOSSIER_PARTIES), help="dossier des parties humaines")
    analyseur.add_argument("--sortie", default=str(RACINE / "donnees_dashboard" / "accord_humain.csv"))
    return analyseur.parse_args()


def main():
    """
    Role : rejoue toutes les parties humaines avec chaque modèle et écrit le CSV de l'accord.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : au moins une partie enregistrée
    """
    arguments = analyser_arguments()
    parties = charger_parties(arguments.parties)
    if not parties:
        sys.exit(f"Aucune partie dans {arguments.parties}. Jouez d'abord dans la page « Jouer » du dashboard "
                 "(streamlit run dashboard/app.py).")

    lignes = []
    for chemin in arguments.modele or MODELES_PAR_DEFAUT:
        chemin = Path(chemin)
        if not chemin.is_absolute():
            chemin = RACINE / chemin
        controleur = ControleurRobot(charger_perceptron(chemin))
        modele = []
        for nom, enregistrement in parties:
            try:
                modele += comparer_avec_perceptron(enregistrement, controleur, nom, chemin.name)
            except ValueError as erreur:
                print(f"  {nom} ignorée : {erreur}")
        lignes += modele
        if modele:
            n = len(modele)
            print(f"{chemin.name:28s} {n} décisions : même séquence d'actions "
                  f"{sum(l['meme_sequence'] for l in modele) / n:.1%}, mêmes cartes "
                  f"{sum(l['meme_main'] for l in modele) / n:.1%}, rang moyen de la main humaine "
                  f"{sum(l['rang_main_humaine'] for l in modele) / n:.2f} sur 10")

    if not lignes:
        sys.exit("Aucune décision comparée.")
    sortie = Path(arguments.sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    with open(sortie, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.DictWriter(fichier, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    print(f"{sortie} : {len(lignes)} lignes ({len(parties)} parties)")


if __name__ == "__main__":
    main()
