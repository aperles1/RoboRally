"""
Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Entraîne le perceptron sur le plateau de base (partie complète, sans affichage) pendant un nombre de parties choisi.

Chaque partie : 4 robots (2 équipes) joués par le même perceptron, 5 cartes tirées et 3 gardées.
Le perceptron apprend de ses propres coups, sans exploration : chaque carte jouée est
étiquetée +1 si le robot se rapproche de son objectif ou capture un drapeau, -1 s'il
tombe, est détruit, bute ou s'éloigne ; il corrige ses poids seulement s'il s'est trompé.

Avant et après l'entraînement, le modèle est évalué (sans apprendre) sur les mêmes
parties, pour mesurer le progrès.

Lancement depuis la racine du projet :
    python3 scripts/entrainer_plateau.py --parties 200
    python3 scripts/entrainer_plateau.py --parties 500 --depart zeros --sortie modeles/modele_plateau.json
"""

import argparse
import csv
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from ia.caracteristiques import NOMS_CARACTERISTIQUES  # noqa: E402
from ia.controleur import ControleurRobot  # noqa: E402
import ia.entrainement as entrainement  # noqa: E402
from ia.entrainement import MAX_CARTES_PARTIE, REGLE_MAIN, REGLES, EntraineurPerceptron  # noqa: E402
from ia.perceptron import charger_perceptron, sauvegarder_perceptron  # noqa: E402
from main import creer_jeu  # noqa: E402

CHEMIN_MODELE = RACINE / "modeles" / "modele_perceptron.json"
DOSSIER_DONNEES = RACINE / "donnees_dashboard"
GRAINE_EVALUATION = 1_000_000   # graines des parties d'évaluation, jamais vues à l'entraînement


def evaluer(entraineur, nombre, max_cartes, regle):
    """
    Role : joue des parties d'évaluation sans apprendre et résume les résultats.
    Entrees : entraineur (EntraineurPerceptron), nombre (int), max_cartes (int), regle (str)
    Sorties : tuple : (résumé dict, liste des parties)
    Pré-requis : nombre est positif
    """
    parties = [
        entraineur.jouer_partie(creer_jeu(GRAINE_EVALUATION + i)[0], False, max_cartes, regle)
        for i in range(nombre)
    ]
    terminees = [p for p in parties if p["gagnant"] != "aucun"]
    return {
        "parties": nombre,
        "victoires_drapeaux": sum(p["victoire"] == "drapeaux" for p in parties) / nombre,
        "parties_terminees": len(terminees) / nombre,
        "cartes_moyennes": sum(p["cartes_jouees"] for p in parties) / nombre,
        "drapeaux_captures_moyens": sum(p["drapeaux_captures"] for p in parties) / nombre,
        "chutes_par_partie": sum(p["morts_chute"] for p in parties) / nombre,
        "morts_tir_par_partie": sum(p["morts_tir"] for p in parties) / nombre,
        "taux_erreur": sum(p["erreurs"] for p in parties) / max(1, sum(p["decisions"] for p in parties)),
    }, parties


def ecrire_csv(chemin, lignes):
    """
    Role : écrit une liste de dictionnaires dans un fichier CSV (UTF-8, virgule).
    Entrees : chemin (Path), lignes (list[dict])
    Sorties : aucune
    Pré-requis : lignes n'est pas vide
    """
    with open(chemin, "w", newline="", encoding="utf-8-sig") as fichier:
        ecrivain = csv.DictWriter(fichier, fieldnames=list(lignes[0]))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    print(f"  {chemin.name} : {len(lignes)} lignes")


def analyser_arguments():
    """
    Role : lit les options de la ligne de commande.
    Entrees : aucune
    Sorties : argparse.Namespace
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="Entraînement du perceptron sur le plateau de base")
    analyseur.add_argument("--parties", type=int, default=200, help="nombre de parties d'entraînement")
    analyseur.add_argument(
        "--depart", choices=("modele", "zeros"), default="modele",
        help="poursuivre le modèle existant (modele) ou partir de poids nuls (zeros)",
    )
    analyseur.add_argument(
        "--regle", choices=REGLES, default=REGLE_MAIN,
        help="main : juger la main de 3 cartes entière (défaut) ; carte : juger chaque carte seule",
    )
    analyseur.add_argument(
        "--cout-degat", type=float, default=entrainement.COUT_DEGAT,
        help="règle main : coût d'un dégât reçu, en actions de détour",
    )
    analyseur.add_argument(
        "--gain-touche", type=float, default=entrainement.GAIN_TOUCHE,
        help="règle main : gain d'un tir réussi sur un ennemi, en actions",
    )
    analyseur.add_argument("--modele", default=str(CHEMIN_MODELE), help="modèle de départ")
    analyseur.add_argument("--sortie", default=None, help="fichier du modèle entraîné (par défaut : --modele)")
    analyseur.add_argument("--evaluation", type=int, default=50, help="parties d'évaluation avant/après")
    analyseur.add_argument("--bloc", type=int, default=20, help="parties entre deux relevés des poids")
    analyseur.add_argument("--cartes-max", type=int, default=MAX_CARTES_PARTIE, help="cartes maximum par partie")
    analyseur.add_argument("--graine", type=int, default=0, help="graine de la première partie d'entraînement")
    analyseur.add_argument("--dossier", default=str(DOSSIER_DONNEES), help="dossier des CSV")
    return analyseur.parse_args()


def main():
    """
    Role : évalue, entraîne pendant le nombre de parties demandé, réévalue puis sauvegarde.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : le modèle de départ existe si --depart vaut modele
    """
    arguments = analyser_arguments()
    entrainement.COUT_DEGAT = arguments.cout_degat
    entrainement.GAIN_TOUCHE = arguments.gain_touche
    if arguments.parties <= 0:
        sys.exit("--parties doit être positif.")
    if arguments.depart == "modele":
        try:
            controleur = ControleurRobot(charger_perceptron(arguments.modele))
        except FileNotFoundError:
            sys.exit(f"Modèle introuvable : {arguments.modele} (utilisez --depart zeros "
                     "ou lancez d'abord scripts/tests_apprentissage.py)")
    else:
        controleur = ControleurRobot()
    entraineur = EntraineurPerceptron(controleur)
    debut = time.time()

    print(f"Évaluation avant entraînement ({arguments.evaluation} parties)...")
    avant, parties_avant = evaluer(entraineur, arguments.evaluation, arguments.cartes_max, arguments.regle)

    lignes_parties, lignes_poids = [], []

    def relever_poids(partie):
        poids, biais = entraineur.perceptron.poids_decision()
        for nom, valeur in zip((*NOMS_CARACTERISTIQUES, "biais"), (*poids, biais)):
            lignes_poids.append({"partie": partie, "caracteristique": nom, "poids": round(valeur, 5)})

    relever_poids(0)
    print(f"Entraînement sur {arguments.parties} parties (règle : {arguments.regle}) :")
    for numero in range(1, arguments.parties + 1):
        jeu, _ = creer_jeu(arguments.graine + numero)
        resultat = entraineur.jouer_partie(jeu, True, arguments.cartes_max, arguments.regle)
        stats = entraineur.perceptron.statistiques
        lignes_parties.append({
            "partie": numero, **resultat,
            "erreurs_cumulees": stats["erreurs"], "exemples_cumules": stats["exemples"],
        })
        if numero % arguments.bloc == 0 or numero == arguments.parties:
            relever_poids(numero)
            bloc = lignes_parties[-arguments.bloc:]
            decisions = sum(p["decisions"] for p in bloc)
            print(
                f"  parties {numero - len(bloc) + 1:4d}-{numero:4d} : "
                f"taux d'erreur {sum(p['erreurs'] for p in bloc) / max(1, decisions):.3f}  "
                f"victoires aux drapeaux {sum(p['victoire'] == 'drapeaux' for p in bloc)}/{len(bloc)}  "
                f"chutes/partie {sum(p['morts_chute'] for p in bloc) / len(bloc):.2f}"
            )

    print(f"Évaluation après entraînement ({arguments.evaluation} parties)...")
    apres, parties_apres = evaluer(entraineur, arguments.evaluation, arguments.cartes_max, arguments.regle)

    print("\n                         avant    après")
    for cle, libelle in (
        ("victoires_drapeaux", "victoires aux drapeaux"), ("parties_terminees", "parties terminées"),
        ("cartes_moyennes", "cartes par partie"), ("chutes_par_partie", "chutes par partie"),
        ("morts_tir_par_partie", "morts par tir/partie"), ("taux_erreur", "taux d'erreur"),
    ):
        print(f"  {libelle:22s} {avant[cle]:7.2f}  {apres[cle]:7.2f}")

    sortie = Path(arguments.sortie or arguments.modele)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sauvegarder_perceptron(entraineur.perceptron, sortie, {
        "caracteristiques": list(NOMS_CARACTERISTIQUES),
        "parties_plateau": arguments.parties,
        "regle_plateau": arguments.regle,
        "cout_degat": arguments.cout_degat,
        "gain_touche": arguments.gain_touche,
        "evaluation_plateau_avant": avant,
        "evaluation_plateau_apres": apres,
    })
    print(f"\nModèle sauvegardé : {sortie}")

    dossier = Path(arguments.dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    ecrire_csv(dossier / "plateau_parties.csv", lignes_parties)
    ecrire_csv(dossier / "plateau_poids.csv", lignes_poids)
    ecrire_csv(dossier / "plateau_evaluation.csv", [
        {"moment": moment, "partie_evaluation": i, **partie}
        for moment, parties in (("avant", parties_avant), ("apres", parties_apres))
        for i, partie in enumerate(parties, start=1)
    ])
    print(f"Terminé en {time.time() - debut:.0f} s.")


if __name__ == "__main__":
    main()
