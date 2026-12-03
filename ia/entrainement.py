"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Entraînement du perceptron par ses propres coups, sur les niveaux de test et sur le plateau de base.

Niveaux de test (règle de Rosenblatt, aucune exploration aléatoire) :
1. le perceptron choisit l'action de plus grande activation parmi les trois ;
2. le coup est joué avec les vraies règles du jeu ;
3. on l'étiquette d'après sa conséquence : +1 si le robot atteint l'objectif ou s'en rapproche
   (distance en actions qui diminue), -1 s'il tombe, reste bloqué ou s'éloigne ;
4. le perceptron compare sa prédiction (signe de l'activation) à l'étiquette et ne corrige ses poids
   que s'il s'est trompé.

Plateau de base (règle de classement de Collins) : à chaque tour, l'oracle simule les 10 mains possibles
et les classe ; si la main choisie par le perceptron n'est pas l'une des meilleures, il est corrigé.
"""

from dataclasses import dataclass, field

from entites.carte import ACTIONS
from entites.direction import ActionCarte
from entites.type_case import TypeCase
from ia.caracteristiques import compter_tireurs, extraire_caracteristiques, preparer_contexte, vise_un_ennemi
from ia.controleur import VITESSE_NEUTRE, ControleurRobot
from ia.simulation import ISSUE_BLOQUE, ISSUE_CHUTE, ISSUE_OK, distance_actions, simuler_action
from regles.deplacements import avancer, faire_avancer_les_tapis

MAX_ETAPES = 30          # au-delà, l'épisode est un échec (le robot tourne en rond)
MAX_CARTES_PARTIE = 600  # limite d'une partie complète sur le plateau de base
BON = 1
MAUVAIS = -1
COUT_DEGAT = 2           # un dégât reçu vaut un détour de 2 actions (qualité d'une main)
GAIN_TOUCHE = 1          # un tir réussi sur un ennemi vaut 1 action gagnée


def jouer_action_seul(jeu, robot, action):
    """
    Role : joue une action pour un robot seul sur un niveau de test, comme le moteur :
           l'action, puis la poussée des tapis en fin de manche.
    Entrees : jeu (Jeu) ; robot (Robot) ; action (ActionCarte)
    Sorties : aucune
    Pré-requis : le robot est actif
    """
    robot.actions_recentes.append(action)
    del robot.actions_recentes[:-4]
    if action == ActionCarte.AVANCER:
        avancer(jeu, robot, robot.orientation)
    else:
        robot.tourner(action)
    if not robot.est_detruit:
        faire_avancer_les_tapis(jeu)


def drapeaux_captures_par(jeu, couleur):
    """
    Role : compte les drapeaux capturés par une équipe.
    Entrees : jeu (Jeu) ; couleur (str) : équipe
    Sorties : int : nombre de drapeaux
    Pré-requis : aucun
    """
    nombre = 0
    for drapeau, _, _ in jeu.drapeaux:
        if drapeau.equipe_capture == couleur:
            nombre = nombre + 1
    return nombre


def etat_du_robot(robot):
    """
    Role : regroupe la position et l'orientation d'un robot.
    Entrees : robot (Robot)
    Sorties : tuple : (x, y, orientation)
    Pré-requis : aucun
    """
    return robot.x, robot.y, robot.orientation


def etiqueter_coup(atteint, detruit, distance_avant, distance_apres):
    """
    Role : juge un coup d'après sa conséquence.
    Entrees : atteint (bool) : objectif atteint ; detruit (bool) : robot détruit ;
              distance_avant, distance_apres (int ou float) : distances en actions jusqu'à l'objectif
    Sorties : int : BON (+1) ou MAUVAIS (-1)
    Pré-requis : aucun
    """
    if atteint:
        return BON
    if detruit:
        return MAUVAIS
    if distance_apres < distance_avant:
        return BON
    return MAUVAIS


def qualite_main(jeu, robot, main, objectif):
    """
    Role : juge une main entière par son résultat simulé (oracle). Les autres robots sont supposés immobiles ;
           après chaque carte, chaque ennemi qui a le robot en ligne de mire lui inflige 1 dégât, et le robot
           touche l'ennemi qu'il vise. Plus la valeur est petite, meilleure est la main :
               (0, k + 2 * dégâts reçus)            objectif atteint à la k-ième carte ;
               (1, d + 2 * dégâts reçus - touches)  objectif non atteint, d = distance en actions restante ;
               (2, 0)                               le robot tombe ou serait détruit par les tirs.
    Entrees : jeu (Jeu) ; robot (Robot) ; main (list) : cartes dans l'ordre de jeu ; objectif (tuple) : case visée
    Sorties : tuple : qualité, comparable avec < (un tuple se compare élément par élément)
    Pré-requis : le robot est actif
    """
    ennemis = []
    for autre in jeu.robots:
        if autre.couleur != robot.couleur and not autre.est_detruit:
            ennemis.append(autre)
    resistance = robot.pv + robot.bouclier
    x, y, orientation = etat_du_robot(robot)
    degats = 0
    touches = 0
    for rang in range(1, len(main) + 1):
        x, y, orientation, issue = simuler_action(jeu, x, y, orientation, main[rang - 1].action)
        if issue == ISSUE_CHUTE:
            return (2, 0)
        degats = degats + compter_tireurs(jeu, robot, (x, y), ennemis)
        if degats >= resistance:
            return (2, 0)
        if vise_un_ennemi(jeu, robot, (x, y), orientation):
            touches = touches + 1
        if x == objectif[0] and y == objectif[1]:
            return (0, rang + COUT_DEGAT * degats)
    distance = distance_actions(jeu, (x, y, orientation), objectif)
    return (1, distance + COUT_DEGAT * degats - GAIN_TOUCHE * touches)


def strategie_optimale(jeu, robot, objectif):
    """
    Role : stratégie de référence haute : joue une action d'un plus court chemin vers l'objectif.
    Entrees : jeu (Jeu) ; robot (Robot) ; objectif (tuple) : case visée
    Sorties : ActionCarte : action choisie (Avancer si aucune action ne rapproche)
    Pré-requis : aucun
    """
    distance = distance_actions(jeu, etat_du_robot(robot), objectif)
    for action in ACTIONS:
        x, y, orientation, issue = simuler_action(jeu, robot.x, robot.y, robot.orientation, action)
        if issue == ISSUE_OK and distance_actions(jeu, (x, y, orientation), objectif) == distance - 1:
            return action
    return ActionCarte.AVANCER


def strategie_gloutonne(jeu, robot, objectif):
    """
    Role : stratégie de référence naïve : réduit la distance à vol d'oiseau, sans voir murs, trous ni tapis.
    Entrees : jeu (Jeu) : inutilisé, présent pour avoir la même forme que strategie_optimale ;
              robot (Robot) ; objectif (tuple) : case visée
    Sorties : ActionCarte : action choisie
    Pré-requis : aucun
    """
    ecart_x = objectif[0] - robot.x
    ecart_y = objectif[1] - robot.y
    direction_x, direction_y = robot.orientation.value
    if direction_x * ecart_x + direction_y * ecart_y > 0:
        return ActionCarte.AVANCER
    # Le signe du produit vectoriel indique de quel côté se trouve l'objectif.
    if direction_x * ecart_y - direction_y * ecart_x > 0:
        return ActionCarte.TOURNER_DROITE
    return ActionCarte.TOURNER_GAUCHE


def etats_atteignables(jeu, departs):
    """
    Role : liste les états (x, y, orientation) que le robot peut atteindre sans risque depuis les départs.
    Entrees : jeu (Jeu) ; departs (tuple) : états de départ
    Sorties : list : états atteignables, départs compris
    Pré-requis : aucun
    """
    vus = list(departs)
    # Parcours en largeur : « debut » indique le prochain état de la liste à développer.
    debut = 0
    while debut < len(vus):
        x, y, orientation = vus[debut]
        debut = debut + 1
        for action in ACTIONS:
            x_apres, y_apres, orientation_apres, issue = simuler_action(jeu, x, y, orientation, action)
            suivant = (x_apres, y_apres, orientation_apres)
            if issue == ISSUE_OK and suivant not in vus:
                vus.append(suivant)
    return vus


@dataclass
class EntraineurPerceptron:
    """
    Role : fait jouer le perceptron, avec ou sans apprentissage, sur les niveaux de test et sur le plateau.
    Attributs : controleur (ControleurRobot ou None) : contrôleur du perceptron, poids nuls s'il vaut None ;
                apprendre_en_partie (bool) et statistiques_partie (dict) : réglage et compteurs de la partie
                en cours sur le plateau, utilisés par juger_main
    """
    controleur: ControleurRobot = None
    apprendre_en_partie: bool = False
    statistiques_partie: dict = field(default_factory=dict)

    def __post_init__(self):
        """
        Role : crée un contrôleur à poids nuls si aucun n'est fourni.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        if self.controleur is None:
            self.controleur = ControleurRobot()

    def perceptron(self):
        """
        Role : donne le perceptron entraîné.
        Entrees : aucune
        Sorties : Perceptron
        Pré-requis : aucun
        """
        return self.controleur.perceptron

    # ----- niveaux de test

    def jouer_episode(self, niveau, depart, apprendre, strategie=None, journal=None):
        """
        Role : joue un épisode depuis un départ, jusqu'à l'objectif, une chute ou MAX_ETAPES coups.
        Entrees : niveau (Niveau) ; depart (tuple) : (x, y, orientation) ; apprendre (bool) : corrige le
                  perceptron après chaque coup ; strategie (fonction ou None) : stratégie de référence jouée
                  à la place du perceptron ; journal (list ou None) : reçoit un dictionnaire par coup joué
        Sorties : dict : résultat de l'épisode
        Pré-requis : depart fait partie de niveau.departs
        """
        jeu, robot = niveau.creer_jeu(depart)
        objectif = niveau.objectif
        minimum = distance_actions(jeu, etat_du_robot(robot), objectif)
        coups_bons = 0
        coups_mauvais = 0
        erreurs = 0
        blocages = 0
        cause = "temps_depasse"
        etape = 0
        while etape < MAX_ETAPES:
            # Seule la dernière action jouée compte pour « annule la rotation précédente ».
            precedentes = robot.actions_recentes[-1:]
            if strategie is None:
                action, activation, caracteristiques = self.controleur.choisir_action(jeu, robot, precedentes)
            else:
                action = strategie(jeu, robot, objectif)
                caracteristiques = extraire_caracteristiques(jeu, robot, action, VITESSE_NEUTRE, precedentes)
                activation = self.perceptron().calculer(caracteristiques)
            if activation >= 0:
                prediction = BON
            else:
                prediction = MAUVAIS
            avant = etat_du_robot(robot)
            distance_avant = distance_actions(jeu, avant, objectif)
            issue = simuler_action(jeu, avant[0], avant[1], avant[2], action)[3]

            jouer_action_seul(jeu, robot, action)
            etape = etape + 1
            atteint = drapeaux_captures_par(jeu, robot.couleur) > 0
            if robot.est_detruit:
                distance_apres = float("inf")
            else:
                distance_apres = distance_actions(jeu, etat_du_robot(robot), objectif)
            etiquette = etiqueter_coup(atteint, robot.est_detruit, distance_avant, distance_apres)
            if apprendre and strategie is None:
                erreur = self.perceptron().mettre_a_jour(caracteristiques, etiquette)
            else:
                erreur = prediction != etiquette
            if erreur:
                erreurs = erreurs + 1
            if etiquette == BON:
                coups_bons = coups_bons + 1
            else:
                coups_mauvais = coups_mauvais + 1
            if issue == ISSUE_BLOQUE:
                blocages = blocages + 1
            if journal is not None:
                journal.append({
                    "etape": etape,
                    "x": avant[0], "y": avant[1], "orientation": avant[2].name,
                    "action": action.name,
                    "activation": round(activation, 4),
                    "prediction": prediction,
                    "etiquette": etiquette,
                    "erreur": int(erreur),
                    "x_apres": robot.x, "y_apres": robot.y,
                })
            if atteint:
                cause = "objectif"
                break
            if robot.est_detruit:
                cause = "chute"
                break

        reussite = cause == "objectif"
        if reussite:
            efficacite = round(minimum / etape, 4)
        else:
            efficacite = 0.0
        return {
            "reussite": int(reussite),
            "cause": cause,
            "actions_jouees": etape,
            "actions_minimum": minimum,
            "efficacite": efficacite,
            "coups_bons": coups_bons,
            "coups_mauvais": coups_mauvais,
            "erreurs": erreurs,
            "blocages": blocages,
        }

    def entrainer_epoque(self, niveau):
        """
        Role : joue une fois chaque départ du niveau en apprenant (une époque).
        Entrees : niveau (Niveau)
        Sorties : list : résultats des épisodes, dans l'ordre des départs
        Pré-requis : aucun
        """
        resultats = []
        for depart in niveau.departs:
            resultats.append(self.jouer_episode(niveau, depart, True))
        return resultats

    def evaluer_niveau(self, niveau, strategie=None, journaux=None):
        """
        Role : joue chaque départ du niveau sans apprendre et résume les résultats.
        Entrees : niveau (Niveau) ; strategie (fonction ou None) : stratégie de référence, None pour le perceptron ;
                  journaux (list ou None) : reçoit le journal des coups de chaque départ
        Sorties : dict : taux de réussite, efficacité, actions moyennes, chutes, temps dépassés, blocages,
                  erreurs, taux d'erreur, et résultats des épisodes
        Pré-requis : aucun
        """
        resultats = []
        for depart in niveau.departs:
            journal = None
            if journaux is not None:
                journal = []
                journaux.append(journal)
            resultats.append(self.jouer_episode(niveau, depart, False, strategie, journal))
        nombre = len(resultats)
        reussites = 0
        efficacites = []
        coups = 0
        chutes = 0
        temps_depasses = 0
        blocages = 0
        erreurs = 0
        for resultat in resultats:
            reussites = reussites + resultat["reussite"]
            efficacites.append(resultat["efficacite"])
            coups = coups + resultat["actions_jouees"]
            chutes = chutes + int(resultat["cause"] == "chute")
            temps_depasses = temps_depasses + int(resultat["cause"] == "temps_depasse")
            blocages = blocages + resultat["blocages"]
            erreurs = erreurs + resultat["erreurs"]
        if coups > 0:
            taux_erreur = erreurs / coups
        else:
            taux_erreur = 0.0
        return {
            "taux_reussite": reussites / nombre,
            "efficacite": sum(efficacites) / nombre,
            "actions_moyennes": coups / nombre,
            "chutes": chutes,
            "temps_depasse": temps_depasses,
            "blocages": blocages,
            "erreurs": erreurs,
            "taux_erreur": taux_erreur,
            "episodes": resultats,
        }

    def precision_decisions(self, niveau):
        """
        Role : sur tous les états atteignables du niveau, mesure la part où l'action choisie par le
               perceptron fait partie d'un plus court chemin vers l'objectif.
        Entrees : niveau (Niveau)
        Sorties : float : part des états, entre 0 et 1
        Pré-requis : aucun
        """
        jeu, robot = niveau.creer_jeu(niveau.departs[0])
        objectif = niveau.objectif
        contexte = preparer_contexte(jeu, robot)
        # Le robot est jugé sans historique : seules comptent sa position et son orientation.
        robot.positions_recentes.clear()
        robot.actions_recentes.clear()
        etats_juges = 0
        etats_optimaux = 0
        for etat in etats_atteignables(jeu, niveau.departs):
            if etat[0] == objectif[0] and etat[1] == objectif[1]:
                continue
            distance = distance_actions(jeu, etat, objectif)
            meilleure_action = None
            meilleur_score = None
            actions_optimales = []
            for action in ACTIONS:
                caracteristiques = extraire_caracteristiques(jeu, robot, action, VITESSE_NEUTRE, [], contexte, etat)
                score = self.perceptron().calculer(caracteristiques)
                if meilleur_score is None or score > meilleur_score:
                    meilleure_action = action
                    meilleur_score = score
                x, y, orientation, issue = simuler_action(jeu, etat[0], etat[1], etat[2], action)
                if issue == ISSUE_OK and distance_actions(jeu, (x, y, orientation), objectif) == distance - 1:
                    actions_optimales.append(action)
            etats_juges = etats_juges + 1
            if meilleure_action in actions_optimales:
                etats_optimaux = etats_optimaux + 1
        return etats_optimaux / etats_juges

    # ----- plateau de base

    def jouer_partie(self, jeu, apprendre, max_cartes=MAX_CARTES_PARTIE):
        """
        Role : joue une partie complète où le perceptron joue toutes les équipes. À chaque tour, la main
               choisie est comparée par l'oracle aux autres mains possibles (voir juger_main).
        Entrees : jeu (Jeu) : partie neuve ; apprendre (bool) : corrige le perceptron ;
                  max_cartes (int) : nombre maximal de cartes jouées
        Sorties : dict : statistiques de la partie
        Pré-requis : jeu.drapeaux est rempli
        """
        self.apprendre_en_partie = apprendre
        self.statistiques_partie = {
            "cartes_jouees": 0, "coups_bons": 0, "coups_mauvais": 0,
            "decisions": 0, "erreurs": 0, "rang_cumule": 0, "mains_dangereuses": 0,
        }
        # Le contrôleur appellera juger_main après chacun de ses choix de main.
        self.controleur.observateur = self.juger_main
        self.derouler_partie(jeu, max_cartes)
        self.controleur.observateur = None

        statistiques = self.statistiques_partie
        gagnant = jeu.equipe_gagnante
        par_drapeaux = gagnant is not None
        for drapeau, _, _ in jeu.drapeaux:
            if drapeau.couleur != gagnant:
                par_drapeaux = False
        if par_drapeaux:
            victoire = "drapeaux"
        elif gagnant is not None:
            victoire = "elimination"
        else:
            victoire = "aucune"
        drapeaux_captures = 0
        for drapeau, _, _ in jeu.drapeaux:
            if drapeau.equipe_capture is not None:
                drapeaux_captures = drapeaux_captures + 1
        detruits = 0
        chutes = 0
        for robot in jeu.robots:
            if robot.est_detruit:
                detruits = detruits + 1
                # Un robot détruit resté sur un trou y est tombé ; sinon il a été détruit par un tir.
                if jeu.cases[robot.y][robot.x].type_case == TypeCase.TROU:
                    chutes = chutes + 1
        if gagnant is None:
            gagnant = "aucun"
        resultat = {
            "gagnant": gagnant,
            "victoire": victoire,
            "drapeaux_captures": drapeaux_captures,
            "morts_chute": chutes,
            "morts_tir": detruits - chutes,
        }
        for cle in statistiques:
            resultat[cle] = statistiques[cle]
        if statistiques["decisions"] > 0:
            resultat["taux_erreur"] = round(statistiques["erreurs"] / statistiques["decisions"], 4)
            resultat["rang_moyen_main"] = round(statistiques["rang_cumule"] / statistiques["decisions"], 4)
        else:
            resultat["taux_erreur"] = 0.0
            resultat["rang_moyen_main"] = 0.0
        return resultat

    def juger_main(self, jeu, robot, candidats, choisie):
        """
        Role : (appelée par le contrôleur) l'oracle classe les mains possibles ; si la main choisie n'est pas
               l'une des meilleures, le perceptron est corrigé (si l'apprentissage est activé).
        Entrees : jeu (Jeu) ; robot (Robot) ; candidats (list) : couples (main, Phi) ; choisie (int) : indice joué
        Sorties : aucune
        Pré-requis : jouer_partie a préparé statistiques_partie
        """
        statistiques = self.statistiques_partie
        objectif = preparer_contexte(jeu, robot)["objectif"]
        qualites = []
        vecteurs_phi = []
        for main, phi in candidats:
            qualites.append(qualite_main(jeu, robot, main, objectif))
            vecteurs_phi.append(phi)
        meilleure = min(qualites)
        correctes = []
        for indice in range(len(qualites)):
            if qualites[indice] == meilleure:
                correctes.append(indice)
        if self.apprendre_en_partie:
            self.perceptron().mettre_a_jour_classement(vecteurs_phi, correctes)
        statistiques["decisions"] = statistiques["decisions"] + 1
        if choisie not in correctes:
            statistiques["erreurs"] = statistiques["erreurs"] + 1
        # Rang de la main jouée parmi les mains possibles (1 = l'une des meilleures).
        rang = 1
        for qualite in qualites:
            if qualite < qualites[choisie]:
                rang = rang + 1
        statistiques["rang_cumule"] = statistiques["rang_cumule"] + rang
        # Main qui fait tomber ou détruire le robot alors qu'une main sûre existait.
        if qualites[choisie][0] == 2 and meilleure[0] < 2:
            statistiques["mains_dangereuses"] = statistiques["mains_dangereuses"] + 1

    def derouler_partie(self, jeu, max_cartes):
        """
        Role : joue les cartes jusqu'à la fin de la partie et étiquette chaque carte jouée (coups bons ou mauvais).
        Entrees : jeu (Jeu) ; max_cartes (int) : nombre maximal de cartes jouées
        Sorties : aucune
        Pré-requis : jouer_partie a préparé statistiques_partie
        """
        statistiques = self.statistiques_partie
        while jeu.equipe_gagnante is None and statistiques["cartes_jouees"] < max_cartes:
            if len(jeu.cartes_du_tour) == 0:
                if len(jeu.robots_actifs()) == 0:
                    break
                self.controleur.preparer_tour(jeu)
                if len(jeu.cartes_du_tour) == 0:
                    break
            robot, _ = jeu.carte_actuelle()
            if robot.est_detruit:
                jeu.jouer_carte_actuelle()
                continue
            objectif = preparer_contexte(jeu, robot)["objectif"]
            distance_avant = distance_actions(jeu, etat_du_robot(robot), objectif)
            captures_avant = drapeaux_captures_par(jeu, robot.couleur)

            jeu.jouer_carte_actuelle()
            statistiques["cartes_jouees"] = statistiques["cartes_jouees"] + 1
            atteint = drapeaux_captures_par(jeu, robot.couleur) > captures_avant
            if robot.est_detruit:
                distance_apres = float("inf")
            else:
                distance_apres = distance_actions(jeu, etat_du_robot(robot), objectif)
            if etiqueter_coup(atteint, robot.est_detruit, distance_avant, distance_apres) == BON:
                statistiques["coups_bons"] = statistiques["coups_bons"] + 1
            else:
                statistiques["coups_mauvais"] = statistiques["coups_mauvais"] + 1
