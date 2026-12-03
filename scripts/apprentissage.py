"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Apprentissage du perceptron sur les niveaux progressifs (sans affichage) et export des données du dashboard.

Déroulement :
1. évaluation des stratégies de référence et du perceptron vierge (poids nuls) sur tous les niveaux ;
2. phase « niveaux » : entraînement sur chaque niveau à son tour, dans l'ordre de difficulté ;
3. phase « révision » : entraînement sur tous les niveaux à la suite ;
après chaque époque, le perceptron est évalué (sans apprendre) sur TOUS les niveaux.
À la fin : sauvegarde du modèle (modeles/modele_niveaux.json) et des fichiers CSV.

Lancement depuis la racine du projet :
    python3 scripts/apprentissage.py
    python3 scripts/apprentissage.py --epoques-par-niveau 10 --epoques-revision 12
"""

import argparse
import math
import os
import sys
import time
from dataclasses import dataclass, field

# Le script est lancé depuis la racine du projet : on rend les dossiers du projet importables.
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RACINE not in sys.path:
    sys.path.insert(0, RACINE)

from ia.caracteristiques import NOMS_CARACTERISTIQUES
from ia.entrainement import EntraineurPerceptron, strategie_gloutonne, strategie_optimale
from ia.perceptron import sauvegarder_perceptron
from regles.niveaux import NIVEAUX
from scripts.outils import ecrire_csv

DOSSIER_DONNEES = os.path.join(RACINE, "donnees_dashboard")
CHEMIN_MODELE = os.path.join(RACINE, "modeles", "modele_niveaux.json")
NOMS_TABLES = ("niveaux", "epoques", "evaluations", "poids", "trajectoires", "comparaison")


def nom_depart(depart):
    """
    Role : met un départ sous forme lisible.
    Entrees : depart (tuple) : (x, y, orientation)
    Sorties : str, par exemple "3,5,NORD"
    Pré-requis : aucun
    """
    return str(depart[0]) + "," + str(depart[1]) + "," + depart[2].name


def moyenne(valeurs):
    """
    Role : calcule la moyenne d'une liste de nombres.
    Entrees : valeurs (list) : nombres
    Sorties : float : moyenne
    Pré-requis : valeurs n'est pas vide
    """
    return sum(valeurs) / len(valeurs)


@dataclass
class Experience:
    """
    Role : entraîne le perceptron sur les niveaux et collecte les lignes des fichiers CSV.
    Attributs : epoques_par_niveau (int) ; epoques_revision (int) ; entraineur (EntraineurPerceptron) ;
                tables (dict) : lignes de chaque fichier CSV ; epoque (int) : numéro de la dernière époque ;
                poids_precedents (list ou None) : poids et biais après l'époque précédente
    """
    epoques_par_niveau: int
    epoques_revision: int
    entraineur: EntraineurPerceptron = field(default_factory=EntraineurPerceptron)
    tables: dict = field(default_factory=dict)
    epoque: int = 0
    poids_precedents: list = None

    def __post_init__(self):
        """
        Role : crée une table vide pour chaque fichier CSV.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        for nom in NOMS_TABLES:
            self.tables[nom] = []

    def decrire_niveaux(self):
        """
        Role : remplit niveaux.csv (une ligne par niveau, avec le nombre moyen d'actions du plus court chemin).
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        for niveau in NIVEAUX:
            minima = []
            for depart in niveau.departs:
                episode = self.entraineur.jouer_episode(niveau, depart, False, strategie_optimale)
                minima.append(episode["actions_minimum"])
            self.tables["niveaux"].append({
                "niveau": niveau.nom, "ordre": niveau.ordre, "description": niveau.description,
                "taille": niveau.taille, "departs": len(niveau.departs),
                "murs": len(niveau.murs), "trous": len(niveau.trous), "tapis": len(niveau.tapis),
                "actions_minimum_moyennes": round(moyenne(minima), 2),
            })

    def evaluer_tout(self, phase, niveau_entraine, ordre_entraine):
        """
        Role : évalue le perceptron sur tous les niveaux et enregistre évaluations, trajectoires et poids.
        Entrees : phase (str) : "initial", "niveaux" ou "revision" ; niveau_entraine (str) : nom du niveau
                  entraîné ; ordre_entraine (int) : ordre du dernier niveau entraîné
        Sorties : dict : réussite et précision moyennes, norme et variation des poids
        Pré-requis : aucun
        """
        reussites = []
        precisions = []
        for niveau in NIVEAUX:
            journaux = []
            resume = self.entraineur.evaluer_niveau(niveau, journaux=journaux)
            precision = self.entraineur.precision_decisions(niveau)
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
            for numero in range(1, len(niveau.departs) + 1):
                depart = niveau.departs[numero - 1]
                issue = resume["episodes"][numero - 1]["cause"]
                for coup in journaux[numero - 1]:
                    ligne = {
                        "epoque": self.epoque, "niveau": niveau.nom, "depart_id": numero,
                        "depart": nom_depart(depart), "issue": issue,
                    }
                    for cle in coup:
                        ligne[cle] = coup[cle]
                    self.tables["trajectoires"].append(ligne)

        poids, biais = self.entraineur.perceptron().poids_decision()
        for numero in range(len(NOMS_CARACTERISTIQUES)):
            self.relever_poids(phase, niveau_entraine, NOMS_CARACTERISTIQUES[numero], poids[numero])
        self.relever_poids(phase, niveau_entraine, "biais", biais)

        vecteur = poids + [biais]
        variation = 0.0
        if self.poids_precedents is not None:
            carres_des_ecarts = []
            for i in range(len(vecteur)):
                carres_des_ecarts.append((vecteur[i] - self.poids_precedents[i]) ** 2)
            variation = math.sqrt(sum(carres_des_ecarts))
        self.poids_precedents = vecteur
        carres = []
        for valeur in vecteur:
            carres.append(valeur * valeur)
        return {
            "reussite_moyenne": moyenne(reussites),
            "precision_moyenne": moyenne(precisions),
            "norme_poids": math.sqrt(sum(carres)),
            "variation_poids": variation,
        }

    def relever_poids(self, phase, niveau_entraine, caracteristique, valeur):
        """
        Role : ajoute une ligne à poids.csv.
        Entrees : phase (str) ; niveau_entraine (str) ; caracteristique (str) : nom du poids ; valeur (float)
        Sorties : aucune
        Pré-requis : aucun
        """
        self.tables["poids"].append({
            "epoque": self.epoque, "phase": phase, "niveau_entraine": niveau_entraine,
            "caracteristique": caracteristique, "poids": round(valeur, 5),
        })

    def entrainer_epoque(self, niveaux, phase, niveau_entraine, ordre_entraine):
        """
        Role : joue une époque d'entraînement sur des niveaux, puis évalue tous les niveaux.
        Entrees : niveaux (list) : niveaux entraînés ; phase (str) ; niveau_entraine (str) ; ordre_entraine (int)
        Sorties : aucune
        Pré-requis : aucun
        """
        self.epoque = self.epoque + 1
        coups = 0
        erreurs = 0
        reussites = 0
        episodes = 0
        silencieux = 0
        for niveau in niveaux:
            for resultat in self.entraineur.entrainer_epoque(niveau):
                coups = coups + resultat["actions_jouees"]
                erreurs = erreurs + resultat["erreurs"]
                reussites = reussites + resultat["reussite"]
                episodes = episodes + 1
                # Échec silencieux : raté sans aucune correction, donc sans rien apprendre.
                if not resultat["reussite"] and resultat["erreurs"] == 0:
                    silencieux = silencieux + 1
        resume = self.evaluer_tout(phase, niveau_entraine, ordre_entraine)
        statistiques = self.entraineur.perceptron().statistiques
        if coups > 0:
            taux_erreur = round(erreurs / coups, 4)
        else:
            taux_erreur = 0.0
        self.tables["epoques"].append({
            "epoque": self.epoque, "phase": phase, "niveau_entraine": niveau_entraine,
            "coups_joues": coups, "erreurs": erreurs,
            "taux_erreur_entrainement": taux_erreur,
            "reussite_entrainement": round(reussites / episodes, 4),
            "echecs_silencieux": silencieux,
            "reussite_moyenne_evaluation": round(resume["reussite_moyenne"], 4),
            "precision_moyenne": round(resume["precision_moyenne"], 4),
            "norme_poids": round(resume["norme_poids"], 4),
            "variation_poids": round(resume["variation_poids"], 4),
            "erreurs_cumulees": statistiques["erreurs"], "exemples_cumules": statistiques["exemples"],
        })
        print(
            f"époque {self.epoque:3d}  {phase:9s} {niveau_entraine:16s} "
            f"erreurs {erreurs:3d}/{coups:3d}  réussite (tous niveaux) "
            f"{resume['reussite_moyenne']:5.0%}  précision {resume['precision_moyenne']:.2f}"
        )

    def comparer(self, nom_strategie, strategie=None):
        """
        Role : évalue une stratégie de référence (ou le perceptron actuel) sur chaque niveau, pour comparaison.csv.
        Entrees : nom_strategie (str) ; strategie (fonction ou None) : None pour le perceptron
        Sorties : aucune
        Pré-requis : aucun
        """
        for niveau in NIVEAUX:
            resume = self.entraineur.evaluer_niveau(niveau, strategie)
            self.tables["comparaison"].append({
                "niveau": niveau.nom, "ordre_niveau": niveau.ordre, "strategie": nom_strategie,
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
        Role : écrit chaque table dans un fichier CSV du dossier.
        Entrees : dossier (str) : dossier des CSV
        Sorties : aucune
        Pré-requis : aucun
        """
        os.makedirs(dossier, exist_ok=True)
        for nom in self.tables:
            ecrire_csv(os.path.join(dossier, nom + ".csv"), self.tables[nom])


def analyser_arguments():
    """
    Role : lit les options de la ligne de commande.
    Entrees : aucune
    Sorties : argparse.Namespace : options lues
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="Apprentissage du perceptron sur les niveaux de test")
    analyseur.add_argument("--epoques-par-niveau", type=int, default=8)
    analyseur.add_argument("--epoques-revision", type=int, default=8)
    analyseur.add_argument("--dossier", default=DOSSIER_DONNEES, help="dossier des CSV")
    analyseur.add_argument("--modele", default=CHEMIN_MODELE, help="fichier du modèle entraîné")
    return analyseur.parse_args()


def lancer_apprentissage():
    """
    Role : lance l'expérience, sauvegarde le modèle et écrit les CSV.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : aucun
    """
    arguments = analyser_arguments()
    debut = time.time()
    experience = Experience(arguments.epoques_par_niveau, arguments.epoques_revision)
    experience.lancer()

    os.makedirs(os.path.dirname(os.path.abspath(arguments.modele)), exist_ok=True)
    finale = experience.tables["epoques"][-1]
    sauvegarder_perceptron(experience.entraineur.perceptron(), arguments.modele, {
        "caracteristiques": list(NOMS_CARACTERISTIQUES),
        "epoques": experience.epoque,
        "reussite_moyenne_evaluation": finale["reussite_moyenne_evaluation"],
        "precision_moyenne": finale["precision_moyenne"],
    })
    print("\nModèle sauvegardé : " + arguments.modele)
    print("Données du dashboard (" + arguments.dossier + ") :")
    experience.ecrire(arguments.dossier)
    print(f"Terminé en {time.time() - debut:.0f} s.")


if __name__ == "__main__":
    lancer_apprentissage()
