"""
Auteur : Perles Alexis, Maelys Rameau
Date de dernière modification : 30/11/2026
Contenu : Définit les cartes de déplacement, leur tirage, leur ordre de jeu et les mains possibles.
"""

from dataclasses import dataclass

from entites.direction import ActionCarte

CARTES_TIREES = 5    # cartes reçues par un robot à chaque tour
CARTES_GARDEES = 3   # cartes que le robot garde et joue

ACTIONS = (ActionCarte.AVANCER, ActionCarte.TOURNER_DROITE, ActionCarte.TOURNER_GAUCHE)


@dataclass
class Carte:
    """
    Role : carte de déplacement.
    Attributs : action (ActionCarte) : effet de la carte ; vitesse (int) : priorité, de 1 à 100
                (la carte la plus rapide est jouée en premier)
    """
    action: ActionCarte
    vitesse: int


def tirer_main(aleatoire, nombre):
    """
    Role : tire une main qui contient au moins une carte de chaque action, puis la mélange.
    Entrees : aleatoire (random.Random) : hasard de la partie ; nombre (int) : nombre de cartes
    Sorties : list : cartes tirées
    Pré-requis : nombre est supérieur ou égal à 3
    """
    cartes = []
    for action in ACTIONS:
        cartes.append(Carte(action, aleatoire.randint(1, 100)))
    while len(cartes) < nombre:
        action = aleatoire.choice(ACTIONS)
        cartes.append(Carte(action, aleatoire.randint(1, 100)))
    aleatoire.shuffle(cartes)
    return cartes


def ordre_par_vitesse(vitesses):
    """
    Role : donne l'ordre de jeu de cartes de vitesses données : de la plus rapide à la plus lente ;
           à vitesse égale, la carte placée en premier reste en premier (tri par insertion).
    Entrees : vitesses (list) : vitesse de chaque carte
    Sorties : list : positions des cartes dans l'ordre de jeu, par exemple [2, 0, 1]
    Pré-requis : aucun
    """
    ordre = []
    for position in range(len(vitesses)):
        # On insère la carte après toutes celles qui sont au moins aussi rapides qu'elle.
        rang = 0
        while rang < len(ordre) and vitesses[ordre[rang]] >= vitesses[position]:
            rang = rang + 1
        ordre.insert(rang, position)
    return ordre


def trier_par_vitesse(cartes):
    """
    Role : trie des cartes dans l'ordre où le moteur les joue (vitesse décroissante).
    Entrees : cartes (list ou tuple) : cartes à trier
    Sorties : list : nouvelle liste de cartes triées
    Pré-requis : aucun
    """
    vitesses = []
    for carte in cartes:
        vitesses.append(carte.vitesse)
    triees = []
    for position in ordre_par_vitesse(vitesses):
        triees.append(cartes[position])
    return triees


def ordre_de_jeu(cartes, indices):
    """
    Role : trie les indices de cartes choisies dans l'ordre où le moteur les joue (vitesse décroissante).
    Entrees : cartes (list) : cartes tirées ; indices (list ou tuple) : positions des cartes choisies
    Sorties : list : indices dans l'ordre de jeu
    Pré-requis : les indices désignent des cartes de la liste
    """
    vitesses = []
    for indice in indices:
        vitesses.append(cartes[indice].vitesse)
    tries = []
    for position in ordre_par_vitesse(vitesses):
        tries.append(indices[position])
    return tries


def combinaisons_de_trois(nombre):
    """
    Role : liste toutes les façons de choisir 3 positions parmi nombre, dans l'ordre croissant.
    Entrees : nombre (int) : nombre de cartes tirées
    Sorties : list : triplets (i, j, k) avec i < j < k, par exemple (0, 1, 2), (0, 1, 3), ...
    Pré-requis : nombre est supérieur ou égal à 3
    """
    combinaisons = []
    for i in range(nombre):
        for j in range(i + 1, nombre):
            for k in range(j + 1, nombre):
                combinaisons.append((i, j, k))
    return combinaisons
