"""
Auteur : Perles Alexis
Date de dernière modification : 25/11/2026
Contenu : Parties jouées par un humain (qui choisit les cartes de tous les robots),
          leur enregistrement, leur rejeu exact et la comparaison avec le perceptron.

Principe : une partie est entièrement déterminée par sa graine et par les choix
de l'humain. On enregistre donc seulement la graine, les 5 cartes tirées pour
chaque robot à chaque tour (pour vérification) et les 3 cartes choisies. Pour
évaluer le perceptron, on rejoue la partie à l'identique : à chaque décision,
le plateau est exactement celui que l'humain avait sous les yeux, et on demande
au perceptron quelle main il aurait choisie parmi les mêmes 5 cartes. Les coups
humains servent de référence d'optimalité : le perceptron est optimal sur une
décision s'il garde les mêmes 3 cartes que l'humain.
"""

import json
from collections import Counter
from datetime import datetime
from itertools import combinations
from pathlib import Path

from entites.carte import tirer_main
from entites.direction import ActionCarte
from ia.caracteristiques import preparer_contexte
from ia.controleur import ControleurRobot
from ia.entrainement import MAX_CARTES_PARTIE

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_PARTIES = RACINE / "parties_humaines"
VERSION_FORMAT = 1
# Les 10 mains possibles (3 cartes parmi 5), dans l'ordre de ControleurRobot.mains_candidates.
COMBINAISONS = list(combinations(range(5), 3))

NOMS_ACTIONS = {
    ActionCarte.AVANCER: "Avancer",
    ActionCarte.TOURNER_DROITE: "Droite",
    ActionCarte.TOURNER_GAUCHE: "Gauche",
}


def decrire_carte(carte):
    """
    Role : texte court d'une carte, par exemple « Avancer 42 ».
    Entrees : carte (Carte)
    Sorties : str
    Pré-requis : aucun
    """
    return f"{NOMS_ACTIONS[carte.action]} {carte.vitesse}"


def ordre_de_jeu(cartes, indices):
    """
    Role : indices des cartes choisies, triés dans l'ordre où le moteur les joue (vitesse décroissante).
    Entrees : cartes (list de Carte) : les 5 cartes tirées ; indices (itérable d'int) : cartes choisies
    Sorties : tuple d'int
    Pré-requis : les indices désignent des cartes de la liste
    """
    return tuple(sorted(indices, key=lambda i: cartes[i].vitesse, reverse=True))


class PartieHumaine:
    """Une partie sur le plateau de base où un humain choisit les cartes de tous les robots."""

    def __init__(self, graine):
        """
        Role : crée la partie et tire les cartes du premier tour.
        Entrees : graine (int) : graine du hasard (cartes, bonus)
        Sorties : aucune
        Pré-requis : aucun
        """
        # Import tardif : main.py importe le paquet ia, on évite ainsi un import circulaire.
        from main import creer_jeu

        self.graine = int(graine)
        self.jeu, self.murs = creer_jeu(self.graine)
        self.debut = datetime.now().isoformat(timespec="seconds")
        self.tours = []
        self.cartes_jouees = 0
        self.mains = {}
        # Le moteur distribue déjà des cartes au hasard à la création ; on les remplace
        # par les choix de l'humain dès le premier tour (installer_cartes les écrase).
        self._tirer()

    # ----- état

    @property
    def actifs(self):
        """
        Role : robots encore en jeu, dans l'ordre du jeu.
        Entrees : aucune
        Sorties : liste de couples (indice du robot, Robot)
        Pré-requis : aucun
        """
        return [(i, robot) for i, robot in enumerate(self.jeu.robots) if not robot.est_detruit]

    @property
    def terminee(self):
        """
        Role : indique si la partie est finie (victoire, limite de cartes ou plus aucun robot).
        Entrees : aucune
        Sorties : bool
        Pré-requis : aucun
        """
        return (
            self.jeu.equipe_gagnante is not None
            or self.cartes_jouees >= MAX_CARTES_PARTIE
            or not self.actifs
        )

    def _tirer(self):
        """
        Role : tire 5 cartes pour chaque robot actif, dans l'ordre des robots (comme le perceptron).
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        self.mains = {} if self.terminee else {
            i: tirer_main(self.jeu.aleatoire, self.jeu.CARTES_A_TIRER) for i, _ in self.actifs
        }

    # ----- jeu

    def jouer_tour(self, choix, avant_chaque_carte=None):
        """
        Role : installe les mains choisies, joue toutes les cartes du tour et tire le tour suivant.
        Entrees : choix (dict : indice du robot -> 3 indices de cartes parmi ses 5 cartes) ;
                  avant_chaque_carte (fonction (robot, carte) ou None) : appelée avant chaque carte,
                  par exemple pour l'animer ; elle ne doit pas modifier la partie
        Sorties : aucune
        Pré-requis : la partie n'est pas terminée ; chaque robot actif a 3 cartes distinctes choisies
        """
        if self.terminee:
            raise ValueError("La partie est terminée.")
        attendu = self.jeu.CARTES_PAR_ROBOT
        for i, cartes in self.mains.items():
            indices = choix.get(i, ())
            if len(set(indices)) != attendu or not all(0 <= k < len(cartes) for k in indices):
                raise ValueError(f"{self.jeu.robots[i].nom} : choisir exactement {attendu} cartes différentes.")
        self.tours.append({
            "tour": len(self.tours) + 1,
            "mains": [
                {
                    "robot": i,
                    "nom": self.jeu.robots[i].nom,
                    "cartes": [{"action": c.action.name, "vitesse": c.vitesse} for c in cartes],
                    "choix": sorted(choix[i]),
                }
                for i, cartes in self.mains.items()
            ],
        })
        # Indices triés : à vitesse égale, le moteur garde l'ordre fourni ; un ordre fixe
        # garantit que le rejeu joue les cartes exactement dans le même ordre.
        self.jeu.installer_cartes({
            id(self.jeu.robots[i]): [cartes[k] for k in sorted(choix[i])] for i, cartes in self.mains.items()
        })
        while self.jeu.cartes_du_tour and self.jeu.equipe_gagnante is None:
            if avant_chaque_carte is not None:
                avant_chaque_carte(*self.jeu.carte_actuelle())
            self.jeu.jouer_carte_actuelle(True)
            self.cartes_jouees += 1
        self._tirer()

    # ----- enregistrement

    def resultat(self):
        """
        Role : résume l'issue de la partie.
        Entrees : aucune
        Sorties : dict : gagnant, type de victoire, cartes jouées, terminée
        Pré-requis : aucun
        """
        gagnant = self.jeu.equipe_gagnante
        par_drapeaux = gagnant is not None and all(d.couleur == gagnant for d, _, _ in self.jeu.drapeaux)
        return {
            "terminee": self.terminee,
            "gagnant": gagnant or "aucun",
            "victoire": "drapeaux" if par_drapeaux else ("elimination" if gagnant else "aucune"),
            "cartes_jouees": self.cartes_jouees,
        }

    def enregistrement(self):
        """
        Role : contenu du fichier JSON de la partie.
        Entrees : aucune
        Sorties : dict
        Pré-requis : aucun
        """
        return {
            "version": VERSION_FORMAT,
            "graine": self.graine,
            "debut": self.debut,
            "tours": self.tours,
            "fin": self.resultat(),
        }

    def sauvegarder(self, dossier=DOSSIER_PARTIES):
        """
        Role : écrit (ou réécrit) le fichier JSON de la partie.
        Entrees : dossier (Path ou str)
        Sorties : Path : chemin du fichier
        Pré-requis : aucun
        """
        dossier = Path(dossier)
        dossier.mkdir(parents=True, exist_ok=True)
        horodatage = self.debut.replace(":", "").replace("-", "")
        chemin = dossier / f"partie_{horodatage}_graine{self.graine}.json"
        chemin.write_text(json.dumps(self.enregistrement(), ensure_ascii=False, indent=1), encoding="utf-8")
        return chemin


def charger_parties(dossier=DOSSIER_PARTIES):
    """
    Role : lit toutes les parties enregistrées d'un dossier.
    Entrees : dossier (Path ou str)
    Sorties : liste de couples (nom du fichier, enregistrement)
    Pré-requis : aucun (dossier absent = liste vide)
    """
    dossier = Path(dossier)
    if not dossier.exists():
        return []
    return [
        (chemin.name, json.loads(chemin.read_text(encoding="utf-8")))
        for chemin in sorted(dossier.glob("partie_*.json"))
    ]


def rejouer(enregistrement):
    """
    Role : rejoue une partie enregistrée et s'arrête à chaque décision, avant qu'elle soit appliquée.
    Entrees : enregistrement (dict) : contenu d'un fichier de partie
    Sorties : générateur de dict : partie (PartieHumaine), tour (int), robot (Robot), cartes (5 Carte),
              choix (tuple de 3 indices), contexte_pret (bool : vrai pour la première décision du tour)
    Pré-requis : la partie a été jouée avec le même moteur (sinon ValueError : cartes différentes)
    """
    partie = PartieHumaine(enregistrement["graine"])
    for tour in enregistrement["tours"]:
        choix = {}
        for rang, main in enumerate(tour["mains"]):
            cartes = partie.mains.get(main["robot"])
            tirees = [{"action": c.action.name, "vitesse": c.vitesse} for c in cartes or []]
            if tirees != main["cartes"]:
                raise ValueError(
                    f"Tour {tour['tour']}, {main['nom']} : les cartes rejouées diffèrent de l'enregistrement "
                    "(moteur modifié depuis la partie ?)."
                )
            choix[main["robot"]] = tuple(main["choix"])
            yield {
                "partie": partie, "tour": tour["tour"], "robot": partie.jeu.robots[main["robot"]],
                "cartes": cartes, "choix": tuple(main["choix"]), "premiere_du_tour": rang == 0,
            }
        partie.jouer_tour(choix)


def decisions_humaines(enregistrement, controleur=None):
    """
    Role : rejoue une partie et décrit chaque décision humaine avec les 10 mains possibles.
    Entrees : enregistrement (dict) ; controleur (ControleurRobot ou None) : sert seulement à
              calculer les caractéristiques, comme le perceptron en jeu
    Sorties : générateur de dict : tour, robot, equipe, cartes (5 Carte), choix (3 indices triés),
              candidats (vecteur Phi de chaque main, dans l'ordre de COMBINAISONS)
    Pré-requis : la partie a été jouée avec le même moteur (sinon ValueError, voir rejouer)
    """
    controleur = controleur or ControleurRobot()
    for decision in rejouer(enregistrement):
        jeu, robot, cartes = decision["partie"].jeu, decision["robot"], decision["cartes"]
        if decision["premiere_du_tour"]:
            # Même préparation que le perceptron en jeu : contextes de tous les robots actifs.
            controleur._contextes_tour = {
                id(r): preparer_contexte(jeu, r) for r in jeu.robots if not r.est_detruit
            }
        yield {
            "tour": decision["tour"],
            "robot": robot.nom,
            "equipe": robot.couleur,
            "cartes": cartes,
            "choix": tuple(sorted(decision["choix"])),
            "candidats": [phi for _, phi in controleur.mains_candidates(jeu, robot, cartes)],
        }


def comparer_decision(decision, poids, biais):
    """
    Role : compare la main humaine à celle que choisirait un perceptron de poids donnés.
           La main humaine est la référence : le perceptron est optimal s'il garde les mêmes cartes.
    Entrees : decision (dict produit par decisions_humaines), poids (list), biais (float)
    Sorties : dict : mains, perceptron_optimal (0/1), meme_sequence (0/1), cartes_communes (0 à 3),
              rang_main_humaine (1 à 10), ecart_score
    Pré-requis : poids a une valeur par caractéristique
    """
    cartes, candidats = decision["cartes"], decision["candidats"]
    nombre = len(decision["choix"])
    scores = [nombre * biais + sum(w * x for w, x in zip(poids, phi)) for phi in candidats]
    i_perceptron = max(range(len(scores)), key=scores.__getitem__)
    i_humain = COMBINAISONS.index(decision["choix"])
    humain, perceptron = COMBINAISONS[i_humain], COMBINAISONS[i_perceptron]
    # Les mains sont comparées par la valeur des cartes (action, vitesse) et non par leur
    # position : deux cartes identiques tirées en double sont interchangeables.
    communes = sum((_valeurs(cartes, humain) & _valeurs(cartes, perceptron)).values())
    sequence_humaine = [cartes[k].action for k in ordre_de_jeu(cartes, humain)]
    sequence_perceptron = [cartes[k].action for k in ordre_de_jeu(cartes, perceptron)]
    return {
        "cartes_tirees": " | ".join(decrire_carte(c) for c in cartes),
        "main_humaine": " > ".join(decrire_carte(cartes[k]) for k in ordre_de_jeu(cartes, humain)),
        "main_perceptron": " > ".join(decrire_carte(cartes[k]) for k in ordre_de_jeu(cartes, perceptron)),
        "perceptron_optimal": int(communes == nombre),
        "meme_sequence": int(sequence_humaine == sequence_perceptron),
        "cartes_communes": communes,
        "rang_main_humaine": 1 + sum(s > scores[i_humain] for s in scores),
        "ecart_score": round(scores[i_perceptron] - scores[i_humain], 4),
    }


def comparer_avec_perceptron(enregistrement, controleur, nom_fichier=""):
    """
    Role : pour chaque décision humaine d'une partie, calcule la main que le perceptron aurait choisie
           dans exactement le même état, et compare.
    Entrees : enregistrement (dict), controleur (ControleurRobot), nom_fichier (str)
    Sorties : liste de dict, une ligne par décision
    Pré-requis : le modèle du contrôleur a autant de poids que de caractéristiques
    """
    poids, biais = controleur.perceptron.poids_decision()
    return [
        {
            "fichier": nom_fichier, "graine": enregistrement["graine"], "tour": decision["tour"],
            "robot": decision["robot"], "equipe": decision["equipe"],
            **comparer_decision(decision, poids, biais),
        }
        for decision in decisions_humaines(enregistrement, controleur)
    ]


def _valeurs(cartes, indices):
    """
    Role : décrit une main par la valeur de ses cartes, sans tenir compte de leur position.
    Entrees : cartes (list de Carte) : les 5 cartes tirées ; indices (itérable d'int) : cartes gardées
    Sorties : Counter : nombre de cartes par couple (action, vitesse)
    Pré-requis : les indices désignent des cartes de la liste
    """
    return Counter((cartes[k].action.name, cartes[k].vitesse) for k in indices)
