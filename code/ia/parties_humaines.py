"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Parties jouées par un humain (qui choisit les cartes de tous les robots) : enregistrement,
          rejeu exact, comparaison avec le perceptron et entraînement sur les coups humains.

Principe : une partie est entièrement déterminée par sa graine et par les choix de l'humain. On enregistre
donc seulement la graine, les 5 cartes tirées pour chaque robot à chaque tour (pour vérification) et les
3 cartes choisies. Pour évaluer le perceptron, on rejoue la partie à l'identique : à chaque décision, le
plateau est exactement celui que l'humain avait sous les yeux, et on demande au perceptron quelle main il
aurait gardée parmi les mêmes 5 cartes. Le perceptron est optimal sur une décision s'il garde les mêmes
3 cartes que l'humain.
"""

import json
import os
import random
from dataclasses import dataclass, field
from datetime import datetime

from entites.carte import CARTES_GARDEES, CARTES_TIREES, combinaisons_de_trois, ordre_de_jeu, tirer_main
from entites.direction import ActionCarte
from ia.caracteristiques import preparer_contexte
from ia.controleur import ControleurRobot, score_main
from ia.entrainement import MAX_CARTES_PARTIE
from ia.perceptron import Perceptron, indice_du_maximum
from regles.generation import creer_partie

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER_PARTIES = os.path.join(RACINE, "parties_humaines")
VERSION_FORMAT = 1
# Les 10 mains possibles (3 cartes parmi 5), dans l'ordre de ControleurRobot.mains_candidates.
COMBINAISONS = combinaisons_de_trois(CARTES_TIREES)

NOMS_ACTIONS = {
    ActionCarte.AVANCER: "Avancer",
    ActionCarte.TOURNER_DROITE: "Droite",
    ActionCarte.TOURNER_GAUCHE: "Gauche",
}


def decrire_carte(carte):
    """
    Role : met une carte sous forme de texte court.
    Entrees : carte (Carte)
    Sorties : str : par exemple "Avancer 42"
    Pré-requis : aucun
    """
    return NOMS_ACTIONS[carte.action] + " " + str(carte.vitesse)


def decrire_main(cartes, indices, separateur):
    """
    Role : met sous forme de texte des cartes choisies parmi les cartes tirées.
    Entrees : cartes (list) : cartes tirées ; indices (list) : positions des cartes à décrire ;
              separateur (str) : texte placé entre deux cartes
    Sorties : str : par exemple "Avancer 80 > Droite 42 > Gauche 7"
    Pré-requis : les indices désignent des cartes de la liste
    """
    textes = []
    for indice in indices:
        textes.append(decrire_carte(cartes[indice]))
    return separateur.join(textes)


def valeurs_des_cartes(cartes, indices):
    """
    Role : décrit une main par la valeur de ses cartes (action et vitesse), sans tenir compte de leur
           position : deux cartes identiques tirées en double sont interchangeables.
    Entrees : cartes (list) : cartes tirées ; indices (list ou tuple) : positions des cartes gardées
    Sorties : list : couples (nom de l'action, vitesse), triés
    Pré-requis : les indices désignent des cartes de la liste
    """
    valeurs = []
    for indice in indices:
        valeurs.append((cartes[indice].action.name, cartes[indice].vitesse))
    valeurs.sort()
    return valeurs


def nombre_cartes_communes(valeurs_1, valeurs_2):
    """
    Role : compte les cartes communes à deux mains, une carte en double comptant deux fois si elle est
           deux fois dans chaque main.
    Entrees : valeurs_1, valeurs_2 (list) : valeurs des cartes des deux mains (voir valeurs_des_cartes)
    Sorties : int : nombre de cartes communes
    Pré-requis : aucun
    """
    restantes = list(valeurs_2)
    communes = 0
    for valeur in valeurs_1:
        if valeur in restantes:
            restantes.remove(valeur)
            communes = communes + 1
    return communes


def sont_distincts(indices):
    """
    Role : vérifie qu'une liste ne contient pas deux fois la même valeur.
    Entrees : indices (list ou tuple)
    Sorties : bool : vrai si toutes les valeurs sont différentes
    Pré-requis : aucun
    """
    for i in range(len(indices)):
        for j in range(i + 1, len(indices)):
            if indices[i] == indices[j]:
                return False
    return True


@dataclass
class PartieHumaine:
    """
    Role : partie sur le plateau de base où un humain choisit les cartes de tous les robots.
    Attributs : graine (int) : graine du hasard ; jeu (Jeu) ; debut (str) : date et heure de début ;
                tours (list) : tours joués, au format du fichier JSON ; cartes_jouees (int) ;
                mains (dict) : 5 cartes tirées de chaque robot actif (clé : position du robot dans jeu.robots)
    """
    graine: int
    jeu: object = field(init=False)
    debut: str = field(init=False)
    tours: list = field(default_factory=list)
    cartes_jouees: int = 0
    mains: dict = field(default_factory=dict)

    def __post_init__(self):
        """
        Role : crée la partie et tire les cartes du premier tour.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        self.graine = int(self.graine)
        self.jeu = creer_partie(self.graine)
        self.debut = datetime.now().isoformat(timespec="seconds")
        self.tirer_mains()

    def robots_actifs(self):
        """
        Role : liste les robots encore en jeu avec leur position dans la partie.
        Entrees : aucune
        Sorties : list : couples (position du robot, Robot)
        Pré-requis : aucun
        """
        actifs = []
        for position in range(len(self.jeu.robots)):
            if not self.jeu.robots[position].est_detruit:
                actifs.append((position, self.jeu.robots[position]))
        return actifs

    def est_terminee(self):
        """
        Role : indique si la partie est finie (victoire, limite de cartes ou plus aucun robot).
        Entrees : aucune
        Sorties : bool : vrai si la partie est finie
        Pré-requis : aucun
        """
        return (
            self.jeu.equipe_gagnante is not None
            or self.cartes_jouees >= MAX_CARTES_PARTIE
            or len(self.robots_actifs()) == 0
        )

    def tirer_mains(self):
        """
        Role : tire 5 cartes pour chaque robot actif, dans l'ordre des robots (comme le perceptron).
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        self.mains = {}
        if self.est_terminee():
            return
        for position, _ in self.robots_actifs():
            self.mains[position] = tirer_main(self.jeu.aleatoire, CARTES_TIREES)

    def jouer_tour(self, choix, avant_chaque_carte=None):
        """
        Role : enregistre les mains choisies, les installe, joue toutes les cartes du tour et tire le tour suivant.
        Entrees : choix (dict) : pour chaque robot (sa position), les 3 positions des cartes gardées parmi ses 5 ;
                  avant_chaque_carte (fonction ou None) : appelée avec (robot, carte) avant chaque carte jouée,
                  par exemple pour l'animer ; elle ne doit pas modifier la partie
        Sorties : aucune
        Pré-requis : la partie n'est pas terminée ; chaque robot actif a 3 cartes différentes choisies
        """
        if self.est_terminee():
            raise ValueError("La partie est terminée.")
        for position in self.mains:
            indices = choix.get(position, [])
            valides = len(indices) == CARTES_GARDEES and sont_distincts(indices)
            for indice in indices:
                if indice < 0 or indice >= len(self.mains[position]):
                    valides = False
            if not valides:
                raise ValueError(self.jeu.robots[position].nom + " : choisir exactement 3 cartes différentes.")

        mains_du_tour = []
        cartes_installees = {}
        for position in self.mains:
            cartes = self.mains[position]
            # Indices triés : à vitesse égale, le moteur garde l'ordre fourni ; un ordre fixe
            # garantit que le rejeu joue les cartes exactement dans le même ordre.
            indices_tries = sorted(choix[position])
            description_cartes = []
            for carte in cartes:
                description_cartes.append({"action": carte.action.name, "vitesse": carte.vitesse})
            mains_du_tour.append({
                "robot": position,
                "nom": self.jeu.robots[position].nom,
                "cartes": description_cartes,
                "choix": indices_tries,
            })
            cartes_gardees = []
            for indice in indices_tries:
                cartes_gardees.append(cartes[indice])
            cartes_installees[id(self.jeu.robots[position])] = cartes_gardees
        self.tours.append({"tour": len(self.tours) + 1, "mains": mains_du_tour})

        self.jeu.installer_cartes(cartes_installees)
        while len(self.jeu.cartes_du_tour) > 0 and self.jeu.equipe_gagnante is None:
            if avant_chaque_carte is not None:
                robot, carte = self.jeu.carte_actuelle()
                avant_chaque_carte(robot, carte)
            self.jeu.jouer_carte_actuelle()
            self.cartes_jouees = self.cartes_jouees + 1
        self.tirer_mains()

    def resultat(self):
        """
        Role : résume l'issue de la partie.
        Entrees : aucune
        Sorties : dict : terminee, gagnant, type de victoire et cartes jouées
        Pré-requis : aucun
        """
        gagnant = self.jeu.equipe_gagnante
        par_drapeaux = gagnant is not None
        for drapeau, _, _ in self.jeu.drapeaux:
            if drapeau.couleur != gagnant:
                par_drapeaux = False
        if par_drapeaux:
            victoire = "drapeaux"
        elif gagnant is not None:
            victoire = "elimination"
        else:
            victoire = "aucune"
        if gagnant is None:
            gagnant = "aucun"
        return {
            "terminee": self.est_terminee(),
            "gagnant": gagnant,
            "victoire": victoire,
            "cartes_jouees": self.cartes_jouees,
        }

    def sauvegarder(self, dossier=DOSSIER_PARTIES):
        """
        Role : écrit (ou réécrit) le fichier JSON de la partie.
        Entrees : dossier (str) : dossier des parties
        Sorties : str : chemin du fichier
        Pré-requis : aucun
        """
        os.makedirs(dossier, exist_ok=True)
        horodatage = self.debut.replace(":", "").replace("-", "")
        chemin = os.path.join(dossier, "partie_" + horodatage + "_graine" + str(self.graine) + ".json")
        enregistrement = {
            "version": VERSION_FORMAT,
            "graine": self.graine,
            "debut": self.debut,
            "tours": self.tours,
            "fin": self.resultat(),
        }
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write(json.dumps(enregistrement, ensure_ascii=False, indent=1))
        return chemin


def charger_parties(dossier=DOSSIER_PARTIES):
    """
    Role : lit toutes les parties enregistrées d'un dossier, dans l'ordre des noms de fichiers.
    Entrees : dossier (str) : dossier des parties
    Sorties : list : couples (nom du fichier, enregistrement)
    Pré-requis : aucun (un dossier absent donne une liste vide)
    """
    if not os.path.isdir(dossier):
        return []
    parties = []
    for nom in sorted(os.listdir(dossier)):
        if nom.startswith("partie_") and nom.endswith(".json"):
            with open(os.path.join(dossier, nom), encoding="utf-8") as fichier:
                parties.append((nom, json.load(fichier)))
    return parties


def decisions_humaines(enregistrement, controleur=None):
    """
    Role : rejoue une partie enregistrée et décrit chaque décision humaine, dans l'état exact où elle a été prise,
           avec le vecteur Phi des 10 mains possibles (calculé comme le perceptron en jeu).
    Entrees : enregistrement (dict) : contenu d'un fichier de partie ; controleur (ControleurRobot ou None) :
              sert seulement à calculer les caractéristiques
    Sorties : list : un dict par décision (tour, robot, equipe, cartes, choix, candidats)
    Pré-requis : la partie a été jouée avec le même moteur (sinon ValueError : cartes différentes)
    """
    if controleur is None:
        controleur = ControleurRobot()
    partie = PartieHumaine(enregistrement["graine"])
    jeu = partie.jeu
    decisions = []
    for tour in enregistrement["tours"]:
        # Même préparation que le perceptron en jeu : contextes de tous les robots actifs, au début du tour.
        controleur.contextes_tour = {}
        for robot in jeu.robots_actifs():
            controleur.contextes_tour[id(robot)] = preparer_contexte(jeu, robot)
        choix = {}
        for main in tour["mains"]:
            cartes = partie.mains.get(main["robot"], [])
            cartes_tirees = []
            for carte in cartes:
                cartes_tirees.append({"action": carte.action.name, "vitesse": carte.vitesse})
            if cartes_tirees != main["cartes"]:
                raise ValueError(
                    "Tour " + str(tour["tour"]) + ", " + main["nom"] + " : les cartes rejouées diffèrent "
                    "de l'enregistrement (moteur modifié depuis la partie ?)."
                )
            choix[main["robot"]] = tuple(main["choix"])
            robot = jeu.robots[main["robot"]]
            candidats = []
            for _, phi in controleur.mains_candidates(jeu, robot, cartes):
                candidats.append(phi)
            decisions.append({
                "tour": tour["tour"],
                "robot": robot.nom,
                "equipe": robot.couleur,
                "cartes": cartes,
                "choix": tuple(sorted(main["choix"])),
                "candidats": candidats,
            })
        partie.jouer_tour(choix)
    return decisions


def comparer_decision(decision, poids, biais):
    """
    Role : compare la main humaine à celle que choisirait un perceptron de poids donnés.
           La main humaine est la référence : le perceptron est optimal s'il garde les mêmes cartes.
    Entrees : decision (dict) : décision produite par decisions_humaines ; poids (list) ; biais (float)
    Sorties : dict : mains en texte, perceptron_optimal (0/1), meme_sequence (0/1), cartes_communes (0 à 3),
              rang_main_humaine (1 à 10), ecart_score
    Pré-requis : poids a une valeur par caractéristique
    """
    cartes = decision["cartes"]
    nombre = len(decision["choix"])
    scores = []
    for phi in decision["candidats"]:
        scores.append(score_main(poids, biais, phi, nombre))
    indice_perceptron = indice_du_maximum(scores)
    indice_humain = COMBINAISONS.index(decision["choix"])
    main_humaine = ordre_de_jeu(cartes, COMBINAISONS[indice_humain])
    main_perceptron = ordre_de_jeu(cartes, COMBINAISONS[indice_perceptron])
    communes = nombre_cartes_communes(
        valeurs_des_cartes(cartes, main_humaine), valeurs_des_cartes(cartes, main_perceptron),
    )
    meme_sequence = True
    for rang in range(nombre):
        if cartes[main_humaine[rang]].action != cartes[main_perceptron[rang]].action:
            meme_sequence = False
    # Rang de la main humaine dans le classement du perceptron (1 = son premier choix).
    rang_humain = 1
    for score in scores:
        if score > scores[indice_humain]:
            rang_humain = rang_humain + 1
    return {
        "cartes_tirees": decrire_main(cartes, list(range(len(cartes))), " | "),
        "main_humaine": decrire_main(cartes, main_humaine, " > "),
        "main_perceptron": decrire_main(cartes, main_perceptron, " > "),
        "perceptron_optimal": int(communes == nombre),
        "meme_sequence": int(meme_sequence),
        "cartes_communes": communes,
        "rang_main_humaine": rang_humain,
        "ecart_score": round(scores[indice_perceptron] - scores[indice_humain], 4),
    }


def comparer_avec_perceptron(enregistrement, controleur, nom_fichier):
    """
    Role : pour chaque décision humaine d'une partie, calcule la main que le perceptron aurait gardée dans
           exactement le même état, et compare.
    Entrees : enregistrement (dict) ; controleur (ControleurRobot) : contient le perceptron évalué ;
              nom_fichier (str) : nom du fichier de la partie
    Sorties : list : un dict par décision (une ligne du CSV)
    Pré-requis : le modèle a autant de poids que de caractéristiques
    """
    poids, biais = controleur.perceptron.poids_decision()
    lignes = []
    for decision in decisions_humaines(enregistrement, controleur):
        ligne = {
            "fichier": nom_fichier, "graine": enregistrement["graine"], "tour": decision["tour"],
            "robot": decision["robot"], "equipe": decision["equipe"],
        }
        comparaison = comparer_decision(decision, poids, biais)
        for cle in comparaison:
            ligne[cle] = comparaison[cle]
        lignes.append(ligne)
    return lignes


def mains_comme_l_humain(decision):
    """
    Role : donne les indices des mains identiques à la main humaine (mêmes cartes en valeur). Ce sont les
           « bonnes » mains quand l'humain remplace l'oracle comme référence.
    Entrees : decision (dict) : décision produite par decisions_humaines
    Sorties : list : indices dans COMBINAISONS, dans l'ordre croissant (au moins la main humaine)
    Pré-requis : aucun
    """
    humaine = valeurs_des_cartes(decision["cartes"], decision["choix"])
    indices = []
    for indice in range(len(COMBINAISONS)):
        if valeurs_des_cartes(decision["cartes"], COMBINAISONS[indice]) == humaine:
            indices.append(indice)
    return indices


def entrainer_sur_coups_humains(depart, decisions, epoques, graine=0):
    """
    Role : entraîne un nouveau perceptron sur des décisions humaines, avec la règle de classement de Collins
           où la main humaine remplace la meilleure main de l'oracle.
    Entrees : depart (Perceptron) : modèle de départ, dont on reprend les poids de décision ;
              decisions (list) : décisions produites par decisions_humaines ; epoques (int) : passages sur les
              décisions ; graine (int) : ordre aléatoire, mais reproductible, des décisions à chaque passage
    Sorties : Perceptron : nouveau modèle (le modèle de départ n'est pas modifié)
    Pré-requis : epoques est positif
    """
    poids, biais = depart.poids_decision()
    perceptron = Perceptron(poids, biais, depart.taux_apprentissage)
    ordre = list(decisions)
    hasard = random.Random(graine)
    for _ in range(epoques):
        hasard.shuffle(ordre)
        for decision in ordre:
            perceptron.mettre_a_jour_classement(decision["candidats"], mains_comme_l_humain(decision))
    return perceptron
