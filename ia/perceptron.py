"""
Auteur : Perles Alexis
Date de dernière modification : 18/11/2026
Contenu : Perceptron classique à une seule couche (règle de Rosenblatt) et sauvegarde JSON du modèle.

Modèle : pour un vecteur de caractéristiques x,
    activation  a = b + somme_i w_i * x_i
    prédiction  y = +1 si a >= 0, sinon -1   (fonction seuil)

Apprentissage : pour un exemple (x, t) avec t dans {-1, +1},
    si y == t : rien ne change (le perceptron ne corrige que ses erreurs) ;
    si y != t : w_i <- w_i + eta * t * x_i   et   b <- b + eta * t.

Perceptron moyenné : la règle ci-dessus modifie les poids « courants ». Pour
décider, on utilise la moyenne de tous les poids courants rencontrés depuis le
début de l'apprentissage :
    w_moyen = (w^(1) + w^(2) + ... + w^(n)) / n
Quand les exemples ne sont pas parfaitement séparables par une droite (c'est le
cas ici), les poids courants oscillent d'une erreur à l'autre ; leur moyenne,
elle, se stabilise. C'est la variante classique de Freund et Schapire (1999).

Apprentissage par main (perceptron de classement, Collins 2002) : au lieu de
juger une carte seule, on compare les mains possibles. Chaque main m est décrite
par Phi(m), la somme des caractéristiques de ses cartes dans l'ordre où elles
seront jouées. Si la main préférée par le perceptron n'est pas l'une des
meilleures, w <- w + eta * (Phi(meilleure) - Phi(préférée)).
"""

import json


def charger_perceptron(chemin):
    """
    Role : charge un perceptron depuis un fichier JSON.
    Entrees : chemin (str) : chemin du modele
    Sorties : Perceptron : modele charge
    Pré-requis : le fichier contient des poids valides
    """
    with open(chemin, encoding="utf-8") as fichier:
        donnees = json.load(fichier)
    if "poids" not in donnees:
        raise ValueError(f"Le fichier {chemin} ne contient pas de perceptron.")
    return Perceptron(
        donnees["poids"],
        donnees.get("biais", 0.0),
        donnees.get("taux_apprentissage", 0.1),
        donnees.get("statistiques"),
    )


def sauvegarder_perceptron(perceptron, chemin, statistiques=None):
    """
    Role : sauvegarde un perceptron dans un fichier JSON.
    Entrees : perceptron (Perceptron) : modele ; chemin (str) : fichier ; statistiques (dict ou None) : statistiques ajoutées à celles du perceptron
    Sorties : aucune
    Pré-requis : le dossier de destination existe
    """
    poids, biais = perceptron.poids_decision()
    donnees = {
        "type": "perceptron",
        "poids": poids,
        "biais": biais,
        "taux_apprentissage": perceptron.taux_apprentissage,
        "statistiques": {**perceptron.statistiques, **(statistiques or {})},
    }
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, indent=2, ensure_ascii=False)


def _activation(poids, biais, caracteristiques):
    """
    Role : calcule b + somme_i w_i * x_i.
    Entrees : poids (list), biais (float), caracteristiques (list)
    Sorties : float
    Pré-requis : poids et caracteristiques ont la même longueur
    """
    if len(caracteristiques) != len(poids):
        raise ValueError("Le nombre de caractéristiques ne correspond pas aux poids.")
    activation = biais
    for poids_i, caracteristique in zip(poids, caracteristiques):
        activation += poids_i * caracteristique
    return activation


class Perceptron:
    """Perceptron de Rosenblatt moyenné : une couche, une fonction seuil, correction sur erreur."""

    def __init__(self, poids, biais=0.0, taux_apprentissage=0.1, statistiques=None):
        """
        Role : initialise les poids et les parametres du perceptron.
        Entrees : poids (list) : poids initiaux ; biais (float) : biais ; taux_apprentissage (float) : pas de correction ; statistiques (dict) : statistiques
        Sorties : aucune
        Pré-requis : poids n'est pas vide et taux_apprentissage est positif
        """
        if not poids:
            raise ValueError("Le perceptron doit avoir au moins un poids.")
        if taux_apprentissage <= 0:
            raise ValueError("Le taux d'apprentissage doit être positif.")
        self.poids = [float(poids_) for poids_ in poids]      # poids courants (règle de Rosenblatt)
        self.biais = float(biais)
        self.taux_apprentissage = float(taux_apprentissage)
        self.statistiques = {"exemples": 0, "erreurs": 0}
        if statistiques:
            self.statistiques.update(statistiques)
        # Sommes des poids courants depuis le début de l'apprentissage, pour la moyenne.
        self._somme_poids = [0.0] * len(self.poids)
        self._somme_biais = 0.0
        self._nombre = 0

    def poids_decision(self):
        """
        Role : retourne les poids utilisés pour décider : la moyenne s'il y a eu apprentissage, sinon les poids courants.
        Entrees : aucune
        Sorties : tuple : (liste des poids, biais)
        Pré-requis : aucun
        """
        if self._nombre == 0:
            return list(self.poids), self.biais
        return (
            [somme / self._nombre for somme in self._somme_poids],
            self._somme_biais / self._nombre,
        )

    def calculer(self, caracteristiques):
        """
        Role : calcule l'activation de décision (poids moyens), avant le seuil.
        Entrees : caracteristiques (list) : valeurs d'entree
        Sorties : float : activation, utilisée pour classer les actions entre elles
        Pré-requis : le nombre de caracteristiques egale le nombre de poids
        """
        poids, biais = self.poids_decision()
        return _activation(poids, biais, caracteristiques)

    def predire(self, caracteristiques):
        """
        Role : applique la fonction seuil à l'activation de décision.
        Entrees : caracteristiques (list) : valeurs d'entree
        Sorties : int : +1 (bon coup prédit) ou -1 (mauvais coup prédit)
        Pré-requis : le nombre de caracteristiques egale le nombre de poids
        """
        return 1 if self.calculer(caracteristiques) >= 0 else -1

    def mettre_a_jour(self, caracteristiques, etiquette):
        """
        Role : applique la règle du perceptron (sur les poids courants) puis met à jour la moyenne.
        Entrees : caracteristiques (list) : valeurs d'entree ; etiquette (int) : +1 ou -1
        Sorties : bool : vrai si le perceptron s'était trompé (et a donc corrigé ses poids)
        Pré-requis : etiquette vaut +1 ou -1
        """
        if etiquette not in (1, -1):
            raise ValueError("L'étiquette doit valoir +1 ou -1.")
        prediction = 1 if _activation(self.poids, self.biais, caracteristiques) >= 0 else -1
        erreur = prediction != etiquette
        if erreur:
            for i, caracteristique in enumerate(caracteristiques):
                self.poids[i] += self.taux_apprentissage * etiquette * caracteristique
            self.biais += self.taux_apprentissage * etiquette
        self._accumuler(erreur)
        return erreur

    def mettre_a_jour_classement(self, candidats, correctes):
        """
        Role : règle du perceptron de classement (Collins, 2002) appliquée à des mains entières.
               Le perceptron (poids courants) choisit le candidat de plus grand score w . Phi ;
               si ce candidat n'est pas l'un des meilleurs, on corrige :
                   w <- w + eta * (Phi(meilleure main) - Phi(main choisie))
               Le biais s'annule dans la comparaison (même nombre de cartes par main) : il ne change pas.
        Entrees : candidats (list[list[float]]) : vecteur Phi de chaque main (somme des caractéristiques de ses cartes) ;
                  correctes (ensemble d'indices) : mains qui donnent le meilleur résultat simulé
        Sorties : bool : vrai si le perceptron avait classé une mauvaise main en tête (et a donc corrigé)
        Pré-requis : correctes n'est pas vide et ses indices désignent des candidats
        """
        scores = [_activation(self.poids, 0.0, phi) for phi in candidats]
        choisie = max(range(len(candidats)), key=scores.__getitem__)
        erreur = choisie not in correctes
        if erreur:
            # Parmi les bonnes mains, on vise celle que le perceptron préfère déjà (correction minimale).
            bonne = max(correctes, key=scores.__getitem__)
            for i, (x_bonne, x_choisie) in enumerate(zip(candidats[bonne], candidats[choisie])):
                self.poids[i] += self.taux_apprentissage * (x_bonne - x_choisie)
        self._accumuler(erreur)
        return erreur

    def _accumuler(self, erreur):
        """
        Role : ajoute les poids courants aux sommes de la moyenne et compte l'exemple.
        Entrees : erreur (bool)
        Sorties : aucune
        Pré-requis : aucun
        """
        for i, poids in enumerate(self.poids):
            self._somme_poids[i] += poids
        self._somme_biais += self.biais
        self._nombre += 1
        self.statistiques["exemples"] += 1
        self.statistiques["erreurs"] += erreur
