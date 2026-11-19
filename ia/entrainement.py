"""
Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Entraînement du perceptron par ses propres coups, sur les niveaux de test et sur le plateau de base.

Principe (aucune exploration aléatoire) :
1. le perceptron choisit l'action de plus grande activation parmi les trois ;
2. le coup est joué avec les vraies règles du jeu ;
3. on l'étiquette d'après sa conséquence :
       +1 si le robot atteint l'objectif ou s'en rapproche (distance en actions qui diminue),
       -1 s'il tombe, reste bloqué, ou s'éloigne ;
4. le perceptron compare sa prédiction (signe de l'activation) à l'étiquette et
   corrige ses poids seulement s'il s'est trompé (règle de Rosenblatt).
"""

from collections import deque

from entites.direction import ActionCarte
from ia.caracteristiques import (
    extraire_caracteristiques, preparer_contexte, tireurs_sur, vise_un_ennemi,
)
from ia.controleur import ACTIONS, VITESSE_NEUTRE, ControleurRobot
from ia.simulation import (
    ISSUE_BLOQUE, ISSUE_CHUTE, ISSUE_OK, distance_actions, simuler_action,
)
from entites.type_case import TypeCase
from regles.deplacements import avancer, faire_avancer_les_tapis

MAX_ETAPES = 30          # au-delà, l'épisode est un échec (le robot tourne en rond)
MAX_CARTES_PARTIE = 600  # limite d'une partie complète sur le plateau de base
BON, MAUVAIS = 1, -1
REGLE_MAIN = "main"      # on juge la main de 3 cartes entière (perceptron de classement)
REGLE_CARTE = "carte"    # on juge chaque carte seule (règle de Rosenblatt sur des étiquettes ±1)
REGLES = (REGLE_MAIN, REGLE_CARTE)
COUT_DEGAT = 2           # un dégât reçu vaut un détour de 2 actions (qualité d'une main)
GAIN_TOUCHE = 1          # un tir réussi sur un ennemi vaut 1 action gagnée


def executer_action(jeu, robot, action):
    """
    Role : joue une carte pour un robot seul, comme Jeu.jouer_carte_actuelle (action puis tapis en fin de manche).
    Entrees : jeu (Jeu), robot (Robot), action (ActionCarte)
    Sorties : aucune
    Pré-requis : le robot est actif
    """
    robot.actions_recentes.append(action)
    del robot.actions_recentes[:-4]
    if action == ActionCarte.AVANCER:
        avancer(jeu, robot, robot.orientation, set())
    else:
        robot.executer_action(action)
    if not robot.est_detruit:
        faire_avancer_les_tapis(jeu)


def objectif_atteint(jeu, robot):
    """
    Role : indique si le robot a capturé le drapeau objectif.
    Entrees : jeu (Jeu), robot (Robot)
    Sorties : bool
    Pré-requis : le niveau contient un drapeau
    """
    return any(drapeau.equipe_capture == robot.couleur for drapeau, _, _ in jeu.drapeaux)


def etiqueter_coup(atteint, detruit, distance_avant, distance_apres):
    """
    Role : juge un coup d'après sa conséquence.
    Entrees : atteint (bool), detruit (bool), distance_avant (int), distance_apres (int ou inf)
    Sorties : int : BON (+1) ou MAUVAIS (-1)
    Pré-requis : les distances sont mesurées en nombre d'actions
    """
    if atteint:
        return BON
    if detruit:
        return MAUVAIS
    return BON if distance_apres < distance_avant else MAUVAIS


def qualite_main(jeu, robot, main, objectif):
    """
    Role : juge une main entière par son résultat simulé. Les autres robots sont supposés
           immobiles pendant la main ; après chaque carte, chaque ennemi qui a le robot en
           ligne de mire lui inflige 1 dégât, et le robot touche l'ennemi qu'il vise.
           Plus la valeur est petite, meilleure est la main :
               (0, k + 2 * dégâts reçus)           objectif atteint à la k-ième carte ;
               (1, d + 2 * dégâts reçus - touches) objectif non atteint, d = distance en actions
                                                   restante à la fin de la main ;
               (2, 0)                              le robot tombe ou serait détruit par les tirs.
           Un dégât reçu coûte comme un détour de 2 actions, un tir réussi rapporte 1 action.
           Une carte jugée mauvaise seule (tourner, reculer) peut ainsi faire partie de la meilleure main.
    Entrees : jeu (Jeu), robot (Robot), main (list de Carte, dans l'ordre de jeu), objectif (tuple)
    Sorties : tuple comparable
    Pré-requis : le robot est actif
    """
    ennemis = [
        autre for autre in jeu.robots
        if autre.couleur != robot.couleur and not autre.est_detruit
    ]
    resistance = robot.pv + robot.bouclier
    x, y, orientation = robot.x, robot.y, robot.orientation
    degats = touches = 0
    for rang, carte in enumerate(main, start=1):
        x, y, orientation, issue = simuler_action(jeu, x, y, orientation, carte.action)
        if issue == ISSUE_CHUTE:
            return (2, 0)
        degats += tireurs_sur(jeu, robot, (x, y), ennemis)
        if degats >= resistance:
            return (2, 0)
        touches += vise_un_ennemi(jeu, robot, (x, y), orientation)
        if (x, y) == objectif:
            return (0, rang + COUT_DEGAT * degats)
    distance = distance_actions(jeu, robot, objectif, (x, y), orientation)
    return (1, distance + COUT_DEGAT * degats - GAIN_TOUCHE * touches)


def strategie_optimale(jeu, robot, objectif):
    """
    Role : référence haute : joue une action qui rapproche au mieux de l'objectif (plus court chemin).
    Entrees : jeu (Jeu), robot (Robot), objectif (tuple)
    Sorties : ActionCarte
    Pré-requis : l'objectif est atteignable
    """
    distance = distance_actions(jeu, robot, objectif)
    for action in ACTIONS:
        x, y, orientation, issue = simuler_action(jeu, robot.x, robot.y, robot.orientation, action)
        if issue == ISSUE_OK and distance_actions(jeu, robot, objectif, (x, y), orientation) == distance - 1:
            return action
    return ActionCarte.AVANCER


def strategie_gloutonne(jeu, robot, objectif):
    """
    Role : référence naïve : réduit la distance à vol d'oiseau, sans voir murs, trous ni tapis.
    Entrees : jeu (Jeu), robot (Robot), objectif (tuple)
    Sorties : ActionCarte
    Pré-requis : aucun
    """
    dx, dy = objectif[0] - robot.x, objectif[1] - robot.y
    ox, oy = robot.orientation.value
    if ox * dx + oy * dy > 0:
        return ActionCarte.AVANCER
    # Tourner vers l'axe qui reste à parcourir : produit vectoriel pour le sens.
    return ActionCarte.TOURNER_DROITE if ox * dy - oy * dx > 0 else ActionCarte.TOURNER_GAUCHE


class EntraineurPerceptron:
    """Fait jouer le perceptron sur les niveaux de test, avec ou sans apprentissage."""

    def __init__(self, controleur=None, max_etapes=MAX_ETAPES):
        """
        Role : initialise l'entraîneur.
        Entrees : controleur (ControleurRobot) ou aucun (poids nuls), max_etapes (int)
        Sorties : aucune
        Pré-requis : max_etapes est positif
        """
        self.controleur = controleur or ControleurRobot()
        self.max_etapes = max_etapes

    @property
    def perceptron(self):
        """Perceptron entraîné."""
        return self.controleur.perceptron

    def jouer_episode(self, niveau, depart, apprendre=True, strategie=None, journal=None):
        """
        Role : joue un épisode depuis un départ, jusqu'à l'objectif, une chute ou MAX_ETAPES.
        Entrees : niveau (Niveau) ; depart (tuple) ; apprendre (bool) : corrige le perceptron après chaque coup ;
                  strategie (fonction ou None) : stratégie de référence à la place du perceptron ;
                  journal (list ou None) : reçoit un dictionnaire par coup joué
        Sorties : dict : résultat de l'épisode
        Pré-requis : depart fait partie de niveau.departs
        """
        jeu, robot, _ = niveau.creer_jeu(depart)
        objectif = niveau.objectif
        minimum = distance_actions(jeu, robot, objectif)
        stats = {"coups_bons": 0, "coups_mauvais": 0, "erreurs": 0, "blocages": 0}
        cause = "temps_depasse"
        etape = 0
        while etape < self.max_etapes:
            precedentes = robot.actions_recentes[-1:]
            if strategie is None:
                action, activation, caracteristiques = self.controleur.choisir_action(
                    jeu, robot, precedentes
                )
            else:
                action = strategie(jeu, robot, objectif)
                caracteristiques = extraire_caracteristiques(
                    jeu, robot, action, VITESSE_NEUTRE, precedentes
                )
                activation = self.perceptron.calculer(caracteristiques)
            prediction = BON if activation >= 0 else MAUVAIS
            avant = (robot.x, robot.y, robot.orientation)
            distance_avant = distance_actions(jeu, robot, objectif)
            issue = simuler_action(jeu, *avant, action)[3]

            executer_action(jeu, robot, action)
            etape += 1
            atteint = objectif_atteint(jeu, robot)
            distance_apres = (
                float("inf") if robot.est_detruit else distance_actions(jeu, robot, objectif)
            )
            etiquette = etiqueter_coup(atteint, robot.est_detruit, distance_avant, distance_apres)
            if apprendre and strategie is None:
                erreur = self.perceptron.mettre_a_jour(caracteristiques, etiquette)
            else:
                erreur = prediction != etiquette
            stats["erreurs"] += erreur
            stats["coups_bons" if etiquette == BON else "coups_mauvais"] += 1
            stats["blocages"] += issue == ISSUE_BLOQUE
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
        return {
            "reussite": int(reussite),
            "cause": cause,
            "actions_jouees": etape,
            "actions_minimum": minimum,
            "efficacite": round(minimum / etape, 4) if reussite and etape else 0.0,
            "distance_finale": (
                -1 if robot.est_detruit else distance_actions(jeu, robot, objectif)
            ),
            **stats,
        }

    def entrainer_epoque(self, niveau):
        """
        Role : joue une fois chaque départ du niveau en apprenant (une époque).
        Entrees : niveau (Niveau)
        Sorties : list : résultats des épisodes, dans l'ordre des départs
        Pré-requis : aucun
        """
        return [self.jouer_episode(niveau, depart, apprendre=True) for depart in niveau.departs]

    def evaluer_niveau(self, niveau, strategie=None, journaux=None):
        """
        Role : joue chaque départ sans apprendre et résume les résultats.
        Entrees : niveau (Niveau), strategie (fonction ou None), journaux (list ou None) : reçoit un journal par départ
        Sorties : dict : taux_reussite, efficacite, chutes, temps_depasse, erreurs, taux_erreur
        Pré-requis : aucun
        """
        resultats = []
        for depart in niveau.departs:
            journal = [] if journaux is not None else None
            resultats.append(self.jouer_episode(niveau, depart, False, strategie, journal))
            if journaux is not None:
                journaux.append(journal)
        nombre = len(resultats)
        coups = sum(r["actions_jouees"] for r in resultats)
        return {
            "taux_reussite": sum(r["reussite"] for r in resultats) / nombre,
            "efficacite": sum(r["efficacite"] for r in resultats) / nombre,
            "actions_moyennes": coups / nombre,
            "chutes": sum(r["cause"] == "chute" for r in resultats),
            "temps_depasse": sum(r["cause"] == "temps_depasse" for r in resultats),
            "blocages": sum(r["blocages"] for r in resultats),
            "erreurs": sum(r["erreurs"] for r in resultats),
            "taux_erreur": sum(r["erreurs"] for r in resultats) / coups if coups else 0.0,
            "episodes": resultats,
        }

    def precision_decisions(self, niveau):
        """
        Role : sur tous les états atteignables du niveau, vérifie si l'action choisie par le perceptron est optimale.
        Entrees : niveau (Niveau)
        Sorties : list : un dictionnaire par état (x, y, orientation, action choisie, optimale 0/1)
        Pré-requis : aucun
        """
        jeu, robot, _ = niveau.creer_jeu(niveau.departs[0])
        objectif = niveau.objectif
        contexte = preparer_contexte(jeu, robot)
        robot.positions_recentes.clear()
        robot.actions_recentes.clear()
        etats = _etats_atteignables(jeu, niveau.departs)
        resultat = []
        for etat in sorted(etats, key=lambda e: (e[1], e[0], e[2].name)):
            if (etat[0], etat[1]) == objectif:
                continue
            distance = distance_actions(jeu, robot, objectif, etat[:2], etat[2])
            meilleure, meilleur_score, optimales = None, None, set()
            for action in ACTIONS:
                caracteristiques = extraire_caracteristiques(
                    jeu, robot, action, VITESSE_NEUTRE, (), contexte, etat
                )
                score = self.perceptron.calculer(caracteristiques)
                if meilleur_score is None or score > meilleur_score:
                    meilleure, meilleur_score = action, score
                x, y, orientation, issue = simuler_action(jeu, *etat, action)
                if issue == ISSUE_OK and distance_actions(
                    jeu, robot, objectif, (x, y), orientation
                ) == distance - 1:
                    optimales.add(action)
            resultat.append({
                "x": etat[0], "y": etat[1], "orientation": etat[2].name,
                "action_choisie": meilleure.name,
                "optimale": int(meilleure in optimales),
            })
        return resultat

    def jouer_partie(self, jeu, apprendre=True, max_cartes=MAX_CARTES_PARTIE, regle=REGLE_MAIN):
        """
        Role : joue une partie complète (cartes tirées, toutes les équipes jouées par le perceptron).
               regle "main" : à chaque tour, la main choisie est comparée aux autres mains possibles
                              (résultat simulé des 3 cartes) ; erreur = main choisie non optimale ;
               regle "carte" : chaque carte jouée est étiquetée seule d'après sa conséquence.
        Entrees : jeu (Jeu) : partie neuve ; apprendre (bool) : corrige le perceptron ;
                  max_cartes (int) : nombre maximal de cartes jouées ; regle (str) : "main" ou "carte"
        Sorties : dict : statistiques de la partie
        Pré-requis : jeu.drapeaux est rempli
        """
        if regle not in REGLES:
            raise ValueError(f"Règle inconnue : {regle} (attendu : {', '.join(REGLES)})")
        stats = {
            "cartes_jouees": 0, "coups_bons": 0, "coups_mauvais": 0,
            "decisions": 0, "erreurs": 0, "rang_cumule": 0, "mains_dangereuses": 0,
        }
        if regle == REGLE_MAIN:
            self.controleur.observateur = (
                lambda jeu_, robot, candidats, choisie:
                self._juger_main(jeu_, robot, candidats, choisie, apprendre, stats)
            )
        try:
            self._derouler_partie(jeu, apprendre, max_cartes, regle, stats)
        finally:
            self.controleur.observateur = None

        gagnant = jeu.equipe_gagnante
        par_drapeaux = gagnant is not None and all(
            drapeau.couleur == gagnant for drapeau, _, _ in jeu.drapeaux
        )
        detruits = [robot for robot in jeu.robots if robot.est_detruit]
        chutes = sum(jeu.cases[r.y][r.x].type_case == TypeCase.TROU for r in detruits)
        return {
            "regle": regle,
            "gagnant": gagnant or "aucun",
            "victoire": "drapeaux" if par_drapeaux else ("elimination" if gagnant else "aucune"),
            "drapeaux_captures": sum(d.equipe_capture is not None for d, _, _ in jeu.drapeaux),
            "morts_chute": chutes,
            "morts_tir": len(detruits) - chutes,
            **stats,
            "taux_erreur": round(stats["erreurs"] / stats["decisions"], 4)
            if stats["decisions"] else 0.0,
            "rang_moyen_main": round(stats["rang_cumule"] / stats["decisions"], 4)
            if regle == REGLE_MAIN and stats["decisions"] else 0.0,
        }

    def _juger_main(self, jeu, robot, candidats, choisie, apprendre, stats):
        """
        Role : compare la main choisie aux autres mains possibles et corrige le perceptron si elle n'était pas la meilleure.
        Entrees : jeu (Jeu), robot (Robot), candidats (list de couples (main, Phi)), choisie (int) : indice joué,
                  apprendre (bool), stats (dict) : statistiques de la partie, mises à jour
        Sorties : aucune
        Pré-requis : candidats n'est pas vide
        """
        objectif = preparer_contexte(jeu, robot)["objectif"]
        qualites = [qualite_main(jeu, robot, main, objectif) for main, _ in candidats]
        meilleure = min(qualites)
        correctes = {i for i, qualite in enumerate(qualites) if qualite == meilleure}
        if apprendre:
            self.perceptron.mettre_a_jour_classement([phi for _, phi in candidats], correctes)
        stats["decisions"] += 1
        stats["erreurs"] += choisie not in correctes
        # Rang de la main jouée parmi les mains possibles (1 = l'une des meilleures).
        stats["rang_cumule"] += 1 + sum(qualite < qualites[choisie] for qualite in qualites)
        # Main qui fait tomber ou détruire le robot alors qu'une main sûre existait.
        stats["mains_dangereuses"] += qualites[choisie][0] == 2 and meilleure[0] < 2

    def _derouler_partie(self, jeu, apprendre, max_cartes, regle, stats):
        """
        Role : joue les cartes jusqu'à la fin de la partie ; avec la règle "carte", étiquette et apprend carte par carte.
        Entrees : jeu (Jeu), apprendre (bool), max_cartes (int), regle (str), stats (dict) : mis à jour
        Sorties : aucune
        Pré-requis : jeu.drapeaux est rempli
        """
        precedentes = {}
        while jeu.equipe_gagnante is None and stats["cartes_jouees"] < max_cartes:
            if not jeu.cartes_du_tour:
                if all(robot.est_detruit for robot in jeu.robots):
                    break
                self.controleur.preparer_tour(jeu)
                precedentes = {}
                if not jeu.cartes_du_tour:
                    break
            robot, carte = jeu.carte_actuelle()
            if robot.est_detruit:
                jeu.jouer_carte_actuelle(True)
                continue
            contexte = preparer_contexte(jeu, robot)
            objectif = contexte["objectif"]
            if regle == REGLE_CARTE:
                caracteristiques = extraire_caracteristiques(
                    jeu, robot, carte.action, carte.vitesse,
                    precedentes.get(id(robot), []), contexte,
                )
            distance_avant = distance_actions(jeu, robot, objectif)
            captures_avant = _drapeaux_de(jeu, robot.couleur)

            jeu.jouer_carte_actuelle(True)
            stats["cartes_jouees"] += 1
            atteint = _drapeaux_de(jeu, robot.couleur) > captures_avant
            distance_apres = (
                float("inf") if robot.est_detruit else distance_actions(jeu, robot, objectif)
            )
            # L'étiquette par carte reste mesurée dans les deux règles (indicateur « coups bons »),
            # mais elle ne sert à apprendre qu'avec la règle « carte ».
            etiquette = etiqueter_coup(atteint, robot.est_detruit, distance_avant, distance_apres)
            stats["coups_bons" if etiquette == BON else "coups_mauvais"] += 1
            if regle == REGLE_CARTE:
                if apprendre:
                    erreur = self.perceptron.mettre_a_jour(caracteristiques, etiquette)
                else:
                    erreur = self.perceptron.predire(caracteristiques) != etiquette
                stats["decisions"] += 1
                stats["erreurs"] += erreur
            precedentes.setdefault(id(robot), []).append(carte.action)


def _drapeaux_de(jeu, couleur):
    """
    Role : compte les drapeaux capturés par une équipe.
    Entrees : jeu (Jeu), couleur (str)
    Sorties : int
    Pré-requis : aucun
    """
    return sum(drapeau.equipe_capture == couleur for drapeau, _, _ in jeu.drapeaux)


def _etats_atteignables(jeu, departs):
    """
    Role : liste les états (x, y, orientation) atteignables sans risque depuis les départs.
    Entrees : jeu (Jeu), departs (iterable de tuples)
    Sorties : set
    Pré-requis : aucun
    """
    vus = set(departs)
    file = deque(departs)
    while file:
        etat = file.popleft()
        for action in ACTIONS:
            x, y, orientation, issue = simuler_action(jeu, *etat, action)
            suivant = (x, y, orientation)
            if issue == ISSUE_OK and suivant not in vus:
                vus.add(suivant)
                file.append(suivant)
    return vus
