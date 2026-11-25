"""
Auteur : Perles Alexis
Date de dernière modification : 25/11/2026
Contenu : Apprentissage du perceptron sur les niveaux progressifs (sans affichage) et export des données du dashboard.

Déroulement :
1. évaluation du perceptron vierge (poids nuls) sur tous les niveaux ;
2. phase « niveaux » : entraînement sur chaque niveau à son tour, dans l'ordre de difficulté ;
3. phase « révision » : entraînement sur tous les niveaux à la suite ;
après chaque époque, le perceptron est évalué (sans apprendre) sur TOUS les niveaux.
À la fin : sauvegarde du modèle (utilisé par main.py) et des fichiers CSV.

Lancement depuis la racine du projet :
    python3 scripts/apprentissage.py
    python3 scripts/apprentissage.py --epoques-par-niveau 10 --epoques-revision 12
"""

import argparse
import csv
import math
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from ia.caracteristiques import NOMS_CARACTERISTIQUES  # noqa: E402
from ia.entrainement import (  # noqa: E402
    EntraineurPerceptron, strategie_gloutonne, strategie_optimale,
)
from ia.perceptron import sauvegarder_perceptron  # noqa: E402
from regles.niveaux import NIVEAUX  # noqa: E402

DOSSIER_DONNEES = RACINE / "donnees_dashboard"
CHEMIN_MODELE = RACINE / "modeles" / "modele_perceptron.json"


def nom_depart(depart):
    """
    Role : met un départ sous forme lisible.
    Entrees : depart (tuple) : (x, y, orientation)
    Sorties : str, par exemple "3,5,NORD"
    Pré-requis : aucun
    """
    return f"{depart[0]},{depart[1]},{depart[2].name}"


class Experience:
    """Entraîne le perceptron sur les niveaux et collecte les lignes des fichiers CSV."""

    def __init__(self, epoques_par_niveau, epoques_revision):
        """
        Role : prépare l'expérience.
        Entrees : epoques_par_niveau (int), epoques_revision (int)
        Sorties : aucune
        Pré-requis : les deux nombres sont positifs ou nuls
        """
        self.epoques_par_niveau = epoques_par_niveau
        self.epoques_revision = epoques_revision
        self.entraineur = EntraineurPerceptron()
        self.tables = {nom: [] for nom in (
            "niveaux", "epoques", "evaluations", "poids", "precision_cases", "trajectoires", "comparaison",
        )}
        self.epoque = 0
        self._poids_precedents = None

    # ----- description des niveaux -----

    def decrire_niveaux(self):
        """
        Role : remplit niveaux.csv (une ligne par niveau).
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        for niveau in NIVEAUX:
            minima = [
                self.entraineur.jouer_episode(niveau, d, False, strategie_optimale)["actions_minimum"]
                for d in niveau.departs
            ]
            self.tables["niveaux"].append({
                "niveau": niveau.nom, "ordre": niveau.ordre, "description": niveau.description,
                "taille": niveau.taille, "departs": len(niveau.departs),
                "murs": len(niveau.murs), "trous": len(niveau.trous), "tapis": len(niveau.tapis),
                "actions_minimum_moyennes": round(sum(minima) / len(minima), 2),
            })

    # ----- évaluation après chaque époque -----

    def evaluer_tout(self, phase, niveau_entraine, ordre_entraine):
        """
        Role : évalue le perceptron sur tous les niveaux et enregistre évaluations, précision, trajectoires et poids.
        Entrees : phase (str), niveau_entraine (str), ordre_entraine (int) : ordre du dernier niveau entraîné
        Sorties : dict : résumé (réussite et précision moyennes)
        Pré-requis : aucun
        """
        reussites, precisions = [], []
        for niveau in NIVEAUX:
            journaux = []
            resume = self.entraineur.evaluer_niveau(niveau, journaux=journaux)
            etats = self.entraineur.precision_decisions(niveau)
            precision = sum(e["optimale"] for e in etats) / len(etats)
            reussites.append(resume["taux_reussite"])
            precisions.append(precision)
            self.tables["evaluations"].append({
                "epoque": self.epoque, "phase": phase, "niveau_entraine": niveau_entraine,
                "niveau_evalue": niveau.nom, "ordre_niveau": niveau.ordre,
                "niveau_deja_vu": int(niveau.ordre <= ordre_entraine),
                "taux_reussite": round(resume["taux_reussite"], 4),
                "efficacite": round(resume["efficacite"], 4),
                "actions_moyennes": round(resume["actions_moyennes"], 2),
                "chutes": resume["chutes"], "temps_depasse": resume["temps_depasse"],
                "blocages": resume["blocages"],
                "taux_erreur": round(resume["taux_erreur"], 4),
                "precision_decisions": round(precision, 4),
            })
            for etat in etats:
                self.tables["precision_cases"].append(
                    {"epoque": self.epoque, "niveau": niveau.nom, **etat}
                )
            for index, (depart, journal, episode) in enumerate(
                zip(niveau.departs, journaux, resume["episodes"]), start=1
            ):
                for coup in journal:
                    self.tables["trajectoires"].append({
                        "epoque": self.epoque, "niveau": niveau.nom, "depart_id": index,
                        "depart": nom_depart(depart), "issue": episode["cause"], **coup,
                    })
        poids, biais = self.entraineur.perceptron.poids_decision()
        for nom, valeur in zip((*NOMS_CARACTERISTIQUES, "biais"), (*poids, biais)):
            self.tables["poids"].append({
                "epoque": self.epoque, "phase": phase, "niveau_entraine": niveau_entraine,
                "caracteristique": nom, "poids": round(valeur, 5),
            })
        vecteur = [*poids, biais]
        variation = (
            0.0 if self._poids_precedents is None
            else math.sqrt(sum((a - b) ** 2 for a, b in zip(vecteur, self._poids_precedents)))
        )
        self._poids_precedents = vecteur
        return {
            "reussite_moyenne": sum(reussites) / len(reussites),
            "precision_moyenne": sum(precisions) / len(precisions),
            "norme_poids": math.sqrt(sum(v * v for v in vecteur)),
            "variation_poids": variation,
        }

    # ----- entraînement -----

    def entrainer_epoque(self, niveaux, phase, niveau_entraine, ordre_entraine):
        """
        Role : joue une époque d'entraînement sur des niveaux, puis évalue tout.
        Entrees : niveaux (list), phase (str), niveau_entraine (str), ordre_entraine (int)
        Sorties : aucune
        Pré-requis : aucun
        """
        self.epoque += 1
        coups = erreurs = reussites = episodes = silencieux = 0
        stats = self.entraineur.perceptron.statistiques
        for niveau in niveaux:
            for resultat in self.entraineur.entrainer_epoque(niveau):
                coups += resultat["actions_jouees"]
                erreurs += resultat["erreurs"]
                reussites += resultat["reussite"]
                episodes += 1
                # Échec silencieux : raté sans aucune correction, donc sans rien apprendre.
                silencieux += int(not resultat["reussite"] and resultat["erreurs"] == 0)
        resume = self.evaluer_tout(phase, niveau_entraine, ordre_entraine)
        self.tables["epoques"].append({
            "epoque": self.epoque, "phase": phase, "niveau_entraine": niveau_entraine,
            "coups_joues": coups, "erreurs": erreurs,
            "taux_erreur_entrainement": round(erreurs / coups, 4) if coups else 0.0,
            "reussite_entrainement": round(reussites / episodes, 4),
            "echecs_silencieux": silencieux,
            "reussite_moyenne_evaluation": round(resume["reussite_moyenne"], 4),
            "precision_moyenne": round(resume["precision_moyenne"], 4),
            "norme_poids": round(resume["norme_poids"], 4),
            "variation_poids": round(resume["variation_poids"], 4),
            "erreurs_cumulees": stats["erreurs"], "exemples_cumules": stats["exemples"],
        })
        print(
            f"époque {self.epoque:3d}  {phase:9s} {niveau_entraine:16s} "
            f"erreurs {erreurs:3d}/{coups:3d}  réussite (tous niveaux) "
            f"{resume['reussite_moyenne']:5.0%}  précision {resume['precision_moyenne']:.2f}"
        )

    def comparer(self, strategie_nom, strategie=None):
        """
        Role : évalue une stratégie (ou le perceptron actuel) sur chaque niveau pour comparaison.csv.
        Entrees : strategie_nom (str), strategie (fonction ou None pour le perceptron)
        Sorties : aucune
        Pré-requis : aucun
        """
        for niveau in NIVEAUX:
            resume = self.entraineur.evaluer_niveau(niveau, strategie)
            self.tables["comparaison"].append({
                "niveau": niveau.nom, "ordre_niveau": niveau.ordre, "strategie": strategie_nom,
                "taux_reussite": round(resume["taux_reussite"], 4),
                "efficacite": round(resume["efficacite"], 4),
                "actions_moyennes": round(resume["actions_moyennes"], 2),
                "chutes": resume["chutes"], "temps_depasse": resume["temps_depasse"],
            })

    def lancer(self):
        """
        Role : déroule l'expérience complète.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        self.decrire_niveaux()
        self.comparer("optimale", strategie_optimale)
        self.comparer("gloutonne", strategie_gloutonne)
        self.comparer("perceptron_initial")
        resume = self.evaluer_tout("initial", "aucun", 0)
        self.tables["epoques"].append({
            "epoque": 0, "phase": "initial", "niveau_entraine": "aucun",
            "coups_joues": 0, "erreurs": 0, "taux_erreur_entrainement": 0.0,
            "reussite_entrainement": 0.0, "echecs_silencieux": 0,
            "reussite_moyenne_evaluation": round(resume["reussite_moyenne"], 4),
            "precision_moyenne": round(resume["precision_moyenne"], 4),
            "norme_poids": 0.0, "variation_poids": 0.0,
            "erreurs_cumulees": 0, "exemples_cumules": 0,
        })
        print(f"époque   0  initial   (poids nuls)       réussite (tous niveaux) "
              f"{resume['reussite_moyenne']:5.0%}  précision {resume['precision_moyenne']:.2f}")
        for niveau in NIVEAUX:
            for _ in range(self.epoques_par_niveau):
                self.entrainer_epoque([niveau], "niveaux", niveau.nom, niveau.ordre)
        for _ in range(self.epoques_revision):
            self.entrainer_epoque(list(NIVEAUX), "revision", "tous", len(NIVEAUX))
        self.comparer("perceptron_final")

    def ecrire(self, dossier):
        """
        Role : écrit chaque table dans un fichier CSV (séparateur virgule, UTF-8).
        Entrees : dossier (Path)
        Sorties : aucune
        Pré-requis : aucun
        """
        dossier.mkdir(parents=True, exist_ok=True)
        for nom, lignes in self.tables.items():
            with open(dossier / f"{nom}.csv", "w", newline="", encoding="utf-8-sig") as fichier:
                ecrivain = csv.DictWriter(fichier, fieldnames=list(lignes[0]))
                ecrivain.writeheader()
                ecrivain.writerows(lignes)
            print(f"  {nom}.csv : {len(lignes)} lignes")


def analyser_arguments():
    """
    Role : lit les options de la ligne de commande.
    Entrees : aucune
    Sorties : argparse.Namespace
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="Apprentissage du perceptron sur les niveaux de test")
    analyseur.add_argument("--epoques-par-niveau", type=int, default=8)
    analyseur.add_argument("--epoques-revision", type=int, default=8)
    analyseur.add_argument("--dossier", default=str(DOSSIER_DONNEES), help="dossier des CSV")
    analyseur.add_argument("--modele", default=str(CHEMIN_MODELE), help="fichier du modèle entraîné")
    return analyseur.parse_args()


def main():
    """
    Role : lance l'expérience, sauvegarde le modèle et écrit les CSV.
    Entrees : aucune
    Sorties : aucune
    Pré-requis : aucun
    """
    arguments = analyser_arguments()
    debut = time.time()
    experience = Experience(arguments.epoques_par_niveau, arguments.epoques_revision)
    experience.lancer()

    chemin_modele = Path(arguments.modele)
    chemin_modele.parent.mkdir(parents=True, exist_ok=True)
    finale = experience.tables["epoques"][-1]
    sauvegarder_perceptron(experience.entraineur.perceptron, chemin_modele, {
        "caracteristiques": list(NOMS_CARACTERISTIQUES),
        "epoques": experience.epoque,
        "reussite_moyenne_evaluation": finale["reussite_moyenne_evaluation"],
        "precision_moyenne": finale["precision_moyenne"],
    })
    print(f"\nModèle sauvegardé : {chemin_modele}")
    print(f"Données du dashboard ({arguments.dossier}) :")
    experience.ecrire(Path(arguments.dossier))
    print(f"Terminé en {time.time() - debut:.0f} s.")


if __name__ == "__main__":
    main()
