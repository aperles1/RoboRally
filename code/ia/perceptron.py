"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Perceptron à une seule couche (règle de Rosenblatt, variante moyennée), règle de classement
          de Collins et sauvegarde JSON du modèle.

Modèle : pour un vecteur de caractéristiques x,
    activation  a = b + somme_i w_i * x_i
    prédiction  y = +1 si a >= 0, sinon -1   (fonction seuil)

Apprentissage : pour un exemple (x, t) avec t dans {-1, +1},
    si y == t : rien ne change (le perceptron ne corrige que ses erreurs) ;
    si y != t : w_i <- w_i + eta * t * x_i   et   b <- b + eta * t.

Perceptron moyenné (Freund et Schapire, 1999) : la règle ci-dessus modifie les poids « courants ».
Pour décider, on utilise la moyenne de tous les poids courants rencontrés depuis le début :
    w_moyen = (w^(1) + w^(2) + ... + w^(n)) / n
Quand les exemples ne sont pas séparables (c'est le cas ici), les poids courants oscillent
d'une erreur à l'autre ; leur moyenne, elle, se stabilise.

Règle de classement (Collins, 2002) : au lieu de juger une carte seule, on compare des mains.
Chaque main m est décrite par Phi(m), la somme des caractéristiques de ses cartes. Si la main
préférée par le perceptron n'est pas l'une des meilleures, w <- w + eta * (Phi(meilleure) - Phi(préférée)).
"""

import json
from dataclasses import dataclass, field


def calculer_activation(poids, biais, caracteristiques):
    """
    Role : calcule l'activation b + somme_i w_i * x_i.
    Entrees : poids (list) : w_i ; biais (float) : b ; caracteristiques (list) : x_i
    Sorties : float : activation
    Pré-requis : poids et caracteristiques ont la même longueur
    """
    if len(caracteristiques) != len(poids):
        raise ValueError("Le nombre de caractéristiques ne correspond pas aux poids.")
    activation = biais
    for i in range(len(poids)):
        activation = activation + poids[i] * caracteristiques[i]
    return activation


@dataclass
class Perceptron:
    """
    Role : perceptron moyenné : une couche, une fonction seuil, correction seulement en cas d'erreur.
    Attributs : poids (list) : poids courants ; biais (float) ; taux_apprentissage (float) : eta ;
                statistiques (dict) : nombre d'exemples vus et d'erreurs, et informations du modèle ;
                somme_poids, somme_biais, nombre_exemples : sommes servant à calculer la moyenne des poids
    """
    poids: list
    biais: float = 0.0
    taux_apprentissage: float = 0.1
    statistiques: dict = None
    somme_poids: list = field(init=False)
    somme_biais: float = field(init=False)
    nombre_exemples: int = field(init=False)

    def __post_init__(self):
        """
        Role : vérifie les paramètres, convertit les poids en réels et remet les sommes à zéro.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : poids n'est pas vide et taux_apprentissage est positif
        """
        if len(self.poids) == 0:
            raise ValueError("Le perceptron doit avoir au moins un poids.")
        if self.taux_apprentissage <= 0:
            raise ValueError("Le taux d'apprentissage doit être positif.")
        poids_reels = []
        for valeur in self.poids:
            poids_reels.append(float(valeur))
        self.poids = poids_reels
        self.biais = float(self.biais)
        self.taux_apprentissage = float(self.taux_apprentissage)
        statistiques_recues = self.statistiques
        self.statistiques = {"exemples": 0, "erreurs": 0}
        if statistiques_recues:
            for cle in statistiques_recues:
                self.statistiques[cle] = statistiques_recues[cle]
        self.somme_poids = [0.0] * len(self.poids)
        self.somme_biais = 0.0
        self.nombre_exemples = 0

    def poids_decision(self):
        """
        Role : donne les poids utilisés pour décider : la moyenne s'il y a eu apprentissage,
               sinon les poids courants.
        Entrees : aucune
        Sorties : tuple : (liste des poids, biais)
        Pré-requis : aucun
        """
        if self.nombre_exemples == 0:
            return list(self.poids), self.biais
        poids_moyens = []
        for somme in self.somme_poids:
            poids_moyens.append(somme / self.nombre_exemples)
        return poids_moyens, self.somme_biais / self.nombre_exemples

    def calculer(self, caracteristiques):
        """
        Role : calcule l'activation de décision (avec les poids moyens), avant le seuil.
        Entrees : caracteristiques (list) : valeurs d'entrée
        Sorties : float : activation, qui sert à classer les actions entre elles
        Pré-requis : une caractéristique par poids
        """
        poids, biais = self.poids_decision()
        return calculer_activation(poids, biais, caracteristiques)

    def mettre_a_jour(self, caracteristiques, etiquette):
        """
        Role : applique la règle de Rosenblatt sur les poids courants, puis met à jour la moyenne.
        Entrees : caracteristiques (list) : valeurs d'entrée ; etiquette (int) : +1 (bon coup) ou -1 (mauvais coup)
        Sorties : bool : vrai si le perceptron s'était trompé (et a donc corrigé ses poids)
        Pré-requis : etiquette vaut +1 ou -1
        """
        if etiquette != 1 and etiquette != -1:
            raise ValueError("L'étiquette doit valoir +1 ou -1.")
        if calculer_activation(self.poids, self.biais, caracteristiques) >= 0:
            prediction = 1
        else:
            prediction = -1
        erreur = prediction != etiquette
        if erreur:
            for i in range(len(caracteristiques)):
                self.poids[i] = self.poids[i] + self.taux_apprentissage * etiquette * caracteristiques[i]
            self.biais = self.biais + self.taux_apprentissage * etiquette
        self.accumuler(erreur)
        return erreur

    def mettre_a_jour_classement(self, candidats, correctes):
        """
        Role : règle de classement de Collins appliquée à des mains entières. Le perceptron (poids courants)
               choisit la main de plus grand score w . Phi ; si elle n'est pas l'une des bonnes mains, on corrige
               w <- w + eta * (Phi(bonne main) - Phi(main choisie)). Le biais ne change pas : il s'annule
               quand on compare deux mains du même nombre de cartes.
        Entrees : candidats (list) : vecteur Phi de chaque main ; correctes (list) : indices des bonnes mains,
                  dans l'ordre croissant
        Sorties : bool : vrai si le perceptron avait classé une mauvaise main en tête (et a donc corrigé)
        Pré-requis : correctes n'est pas vide
        """
        scores = []
        for phi in candidats:
            scores.append(calculer_activation(self.poids, 0.0, phi))
        choisie = indice_du_maximum(scores)
        erreur = choisie not in correctes
        if erreur:
            # Parmi les bonnes mains, on vise celle que le perceptron préfère déjà (correction minimale).
            bonne = correctes[0]
            for indice in correctes:
                if scores[indice] > scores[bonne]:
                    bonne = indice
            for i in range(len(self.poids)):
                ecart = candidats[bonne][i] - candidats[choisie][i]
                self.poids[i] = self.poids[i] + self.taux_apprentissage * ecart
        self.accumuler(erreur)
        return erreur

    def accumuler(self, erreur):
        """
        Role : ajoute les poids courants aux sommes de la moyenne et compte l'exemple.
        Entrees : erreur (bool) : vrai si l'exemple a provoqué une correction
        Sorties : aucune
        Pré-requis : aucun
        """
        for i in range(len(self.poids)):
            self.somme_poids[i] = self.somme_poids[i] + self.poids[i]
        self.somme_biais = self.somme_biais + self.biais
        self.nombre_exemples = self.nombre_exemples + 1
        self.statistiques["exemples"] = self.statistiques["exemples"] + 1
        if erreur:
            self.statistiques["erreurs"] = self.statistiques["erreurs"] + 1


def indice_du_maximum(valeurs):
    """
    Role : donne la position de la plus grande valeur (la première en cas d'égalité).
    Entrees : valeurs (list) : nombres
    Sorties : int : position du maximum
    Pré-requis : valeurs n'est pas vide
    """
    meilleur = 0
    for i in range(1, len(valeurs)):
        if valeurs[i] > valeurs[meilleur]:
            meilleur = i
    return meilleur


def charger_perceptron(chemin):
    """
    Role : charge un perceptron depuis un fichier JSON.
    Entrees : chemin (str) : fichier du modèle
    Sorties : Perceptron : modèle chargé
    Pré-requis : le fichier contient une clé "poids"
    """
    with open(chemin, encoding="utf-8") as fichier:
        donnees = json.load(fichier)
    if "poids" not in donnees:
        raise ValueError("Le fichier " + str(chemin) + " ne contient pas de perceptron.")
    return Perceptron(
        donnees["poids"],
        donnees.get("biais", 0.0),
        donnees.get("taux_apprentissage", 0.1),
        donnees.get("statistiques"),
    )


def sauvegarder_perceptron(perceptron, chemin, informations=None):
    """
    Role : sauvegarde les poids de décision d'un perceptron dans un fichier JSON.
    Entrees : perceptron (Perceptron) : modèle ; chemin (str) : fichier ; informations (dict ou None) :
              informations ajoutées aux statistiques du perceptron
    Sorties : aucune
    Pré-requis : le dossier de destination existe
    """
    poids, biais = perceptron.poids_decision()
    statistiques = {}
    for cle in perceptron.statistiques:
        statistiques[cle] = perceptron.statistiques[cle]
    if informations:
        for cle in informations:
            statistiques[cle] = informations[cle]
    donnees = {
        "type": "perceptron",
        "poids": poids,
        "biais": biais,
        "taux_apprentissage": perceptron.taux_apprentissage,
        "statistiques": statistiques,
    }
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, indent=2, ensure_ascii=False)
