"""
Auteur : Perles Alexis
Date de dernière modification : 30/11/2026
Contenu : Interface pygame pour jouer une partie en choisissant les cartes de tous les robots.

Même plateau et même affichage que main.py, mais c'est le joueur qui choisit : à chaque tour, chaque
robot reçoit 5 cartes et le joueur clique sur les 3 à garder. Chaque tour est enregistré dans
parties_humaines/. Ensuite, python3 scripts/evaluer_humain.py compare le perceptron à ces choix.

Commandes : clic sur une carte = la garder / la rendre ; Entrée ou bouton = jouer le tour ;
N = nouvelle partie (une fois la partie finie) ; Échap = quitter (tout est déjà enregistré).

Lancement depuis la racine du projet :
    python3 jouer_humain.py
    python3 jouer_humain.py --graine 1234 --plein-ecran
"""

import argparse
import random
import sys
from dataclasses import dataclass, field

try:
    import pygame
    from affichage import dessin
except ImportError:
    pygame = None

from entites.carte import CARTES_GARDEES, ordre_de_jeu
from entites.direction import ActionCarte, Direction
from ia.parties_humaines import DOSSIER_PARTIES, PartieHumaine

LARGEUR_CARTE = 58
HAUTEUR_CARTE = 80
ECART_CARTE = 6
ENCRE = (30, 34, 40)
NOMS_ACTIONS = {
    ActionCarte.AVANCER: "AVANCER",
    ActionCarte.TOURNER_DROITE: "DROITE",
    ActionCarte.TOURNER_GAUCHE: "GAUCHE",
}


@dataclass
class InterfaceHumaine:
    """
    Role : fenêtre pygame du mode humain : plateau à gauche (comme main.py), choix des cartes à droite.
    Attributs : fenetre (pygame.Surface) ; graine (int) : graine de la première partie ; dossier (str) : où
                enregistrer les parties ; images (dict) ; horloge (pygame.time.Clock) ; polices (dict) ;
                zones_cartes (dict) : rectangle cliquable de chaque carte, clé (position du robot, numéro de la carte) ;
                zone_bouton (pygame.Rect ou None) ; en_cours (tuple ou None) : (robot, carte) en train d'être
                jouée ; message (str) ; partie (PartieHumaine) ; selection (dict) : cartes choisies par robot
    """
    fenetre: object
    graine: int
    dossier: str = DOSSIER_PARTIES
    images: dict = field(default_factory=dict)
    horloge: object = None
    polices: dict = field(default_factory=dict)
    zones_cartes: dict = field(default_factory=dict)
    zone_bouton: object = None
    en_cours: tuple = None
    message: str = ""
    partie: object = None
    selection: dict = field(default_factory=dict)

    def __post_init__(self):
        """
        Role : charge les images et les polices, puis démarre une première partie.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : pygame est initialisé
        """
        self.images = dessin.creer_images()
        self.horloge = pygame.time.Clock()
        self.polices = {
            "titre": pygame.font.SysFont(dessin.POLICE, 34, bold=True),
            "section": pygame.font.SysFont(dessin.POLICE, 19, bold=True),
            "texte": pygame.font.SysFont(dessin.POLICE, 17),
            "petite": pygame.font.SysFont(dessin.POLICE, 14),
            "carte": pygame.font.SysFont(dessin.POLICE, 11, bold=True),
            "vitesse": pygame.font.SysFont(dessin.POLICE, 19, bold=True),
        }
        self.nouvelle_partie(self.graine)

    def vider_selection(self):
        """
        Role : prépare une sélection vide pour chaque robot qui a des cartes.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        self.selection = {}
        for position in self.partie.mains:
            self.selection[position] = []

    def nouvelle_partie(self, graine):
        """
        Role : démarre une nouvelle partie et branche les animations du moteur.
        Entrees : graine (int) : graine de la partie
        Sorties : aucune
        Pré-requis : aucun
        """
        self.partie = PartieHumaine(graine)
        self.vider_selection()
        self.partie.jeu.fonction_animation = self.animer
        self.partie.jeu.fonction_tir = self.animer_tir
        self.message = "Partie " + str(graine) + " : choisissez 3 cartes par robot."

    def cliquer(self, position_souris):
        """
        Role : garde ou rend la carte cliquée, ou joue le tour si le clic est sur le bouton.
        Entrees : position_souris (tuple) : position du clic en pixels
        Sorties : aucune
        Pré-requis : dessiner a été appelée au moins une fois (zones cliquables connues)
        """
        if self.partie.est_terminee():
            return
        for position_robot, numero_carte in self.zones_cartes:
            if self.zones_cartes[(position_robot, numero_carte)].collidepoint(position_souris):
                choisies = self.selection[position_robot]
                if numero_carte in choisies:
                    choisies.remove(numero_carte)
                elif len(choisies) < CARTES_GARDEES:
                    choisies.append(numero_carte)
                return
        if self.zone_bouton is not None and self.zone_bouton.collidepoint(position_souris):
            self.jouer_tour()

    def est_pret(self):
        """
        Role : indique si chaque robot actif a exactement 3 cartes choisies.
        Entrees : aucune
        Sorties : bool : vrai si le tour peut être joué
        Pré-requis : aucun
        """
        if self.partie.est_terminee():
            return False
        for position in self.partie.mains:
            if len(self.selection.get(position, [])) != CARTES_GARDEES:
                return False
        return True

    def jouer_tour(self):
        """
        Role : joue le tour choisi (avec animation), l'enregistre et prépare le suivant.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun (ne fait rien d'autre qu'un message si les choix sont incomplets)
        """
        if not self.est_pret():
            self.message = "Il faut exactement 3 cartes pour chaque robot."
            return
        self.partie.jouer_tour(dict(self.selection), avant_chaque_carte=self.annoncer_carte)
        self.en_cours = None
        self.partie.sauvegarder(self.dossier)
        self.vider_selection()
        if self.partie.est_terminee():
            fin = self.partie.resultat()
            if fin["gagnant"] == "aucun":
                issue = "aucun vainqueur"
            else:
                issue = "victoire " + fin["gagnant"]
            self.message = "Partie terminée (" + issue + "), enregistrée dans parties_humaines/."
        else:
            self.message = "Tour " + str(len(self.partie.tours)) + " enregistré."

    # ----- animation (appelée par le moteur pendant le tour)

    def annoncer_carte(self, robot, carte):
        """
        Role : affiche la carte qui va être jouée, puis marque une courte pause.
        Entrees : robot (Robot) ; carte (Carte)
        Sorties : aucune
        Pré-requis : aucun
        """
        self.en_cours = (robot, carte)
        self.afficher(pause=350)

    def animer(self):
        """
        Role : redessine l'écran pendant un déplacement (appelée par le moteur).
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        self.afficher(images_par_seconde=12)

    def animer_tir(self, tireur, cible):
        """
        Role : montre un tir entre deux robots (appelée par le moteur).
        Entrees : tireur, cible (Robot)
        Sorties : aucune
        Pré-requis : aucun
        """
        self.dessiner()
        dessin.dessiner_tir(self.fenetre, tireur, cible)
        pygame.display.flip()
        pygame.event.pump()
        self.horloge.tick(8)

    def afficher(self, images_par_seconde=None, pause=0):
        """
        Role : dessine, affiche puis attend, sans bloquer la fenêtre.
        Entrees : images_par_seconde (int ou None) : cadence voulue ; pause (int) : attente en millisecondes
        Sorties : aucune
        Pré-requis : aucun
        """
        self.dessiner()
        pygame.display.flip()
        # pump laisse le système traiter les événements de la fenêtre pendant l'animation.
        pygame.event.pump()
        if images_par_seconde:
            self.horloge.tick(images_par_seconde)
        if pause:
            pygame.time.wait(pause)

    # ----- dessin

    def dessiner(self):
        """
        Role : dessine le plateau (comme main.py), le panneau de choix des cartes et, à la fin, la victoire.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        jeu = self.partie.jeu
        dessin.dessiner(self.fenetre, jeu, self.images, panneau=False, victoire=False)
        self.dessiner_panneau()
        if jeu.equipe_gagnante is not None:
            dessin.dessiner_victoire(self.fenetre, jeu.equipe_gagnante)
            aide = self.polices["section"].render(
                "Partie enregistrée  ·  N : nouvelle partie  ·  Échap : quitter", True, dessin.ACCENT)
            centre = (self.fenetre.get_width() // 2, self.fenetre.get_height() // 2 + 110)
            self.fenetre.blit(aide, aide.get_rect(center=centre))

    def compter_drapeaux(self, equipe):
        """
        Role : compte les drapeaux actuellement tenus par une équipe.
        Entrees : equipe (str)
        Sorties : int : nombre de drapeaux
        Pré-requis : aucun
        """
        nombre = 0
        for drapeau, _, _ in self.partie.jeu.drapeaux:
            if drapeau.couleur == equipe:
                nombre = nombre + 1
        return nombre

    def dessiner_panneau(self):
        """
        Role : dessine le panneau de droite : robots, cartes cliquables, bouton et aide.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        fenetre = self.fenetre
        polices = self.polices
        decalage_x, decalage_y = dessin.origine_affichage(fenetre)
        x = decalage_x + dessin.MARGE * 2 + dessin.TAILLE_PLATEAU * dessin.TAILLE_CASE
        haut = decalage_y + dessin.MARGE
        pygame.draw.rect(fenetre, dessin.PANNEAU_FOND,
                         (x, haut, dessin.PANNEAU, dessin.HAUTEUR - 2 * dessin.MARGE), border_radius=12)
        fenetre.blit(polices["titre"].render("ROBO RALLY", True, dessin.ACCENT), (x + 20, haut + 10))
        jeu = self.partie.jeu
        entete = ("MODE HUMAIN · TOUR " + str(len(self.partie.tours) + 1) + " · DRAPEAUX bleu "
                  + str(self.compter_drapeaux("bleu")) + " rouge " + str(self.compter_drapeaux("rouge")))
        fenetre.blit(polices["petite"].render(entete, True, dessin.SECOND), (x + 22, haut + 50))

        self.zones_cartes = {}
        y = haut + 80
        for position in range(len(jeu.robots)):
            robot = jeu.robots[position]
            pygame.draw.circle(fenetre, dessin.couleur_equipe(robot.couleur), (x + 28, y + 10), 7)
            if robot.est_detruit:
                fenetre.blit(polices["texte"].render(robot.nom + "   DÉTRUIT", True, dessin.SECOND), (x + 42, y))
                y = y + 34
                continue
            choisies = self.selection.get(position, [])
            etat = "PV " + str(robot.pv)
            if robot.bouclier:
                etat = etat + " · BOUCLIER " + str(robot.bouclier)
            if not self.partie.est_terminee():
                etat = etat + "   " + str(len(choisies)) + "/3"
            fenetre.blit(polices["texte"].render(robot.nom + "   " + etat, True, dessin.TEXTE), (x + 42, y))
            cartes = self.partie.mains.get(position, [])
            # Rang de jeu des cartes choisies : la plus rapide est jouée en premier.
            ordre = ordre_de_jeu(cartes, choisies)
            for numero in range(len(cartes)):
                carte = cartes[numero]
                zone = pygame.Rect(x + 20 + numero * (LARGEUR_CARTE + ECART_CARTE), y + 26,
                                   LARGEUR_CARTE, HAUTEUR_CARTE)
                self.zones_cartes[(position, numero)] = zone
                en_jeu = self.en_cours is not None and self.en_cours[1] is carte
                rang = None
                if numero in ordre:
                    rang = ordre.index(numero) + 1
                self.dessiner_carte(zone, carte, rang, en_jeu)
            y = y + 26 + HAUTEUR_CARTE + 10

        y = max(y, haut + 544)
        self.zone_bouton = pygame.Rect(x + 20, y, dessin.PANNEAU - 40, 44)
        actif = self.est_pret() and self.en_cours is None
        if actif:
            pygame.draw.rect(fenetre, dessin.ACCENT, self.zone_bouton, border_radius=10)
            couleur_libelle = (25, 28, 33)
        else:
            pygame.draw.rect(fenetre, (78, 88, 101), self.zone_bouton, border_radius=10)
            couleur_libelle = dessin.SECOND
        if self.partie.est_terminee():
            libelle = "PARTIE TERMINÉE"
        else:
            libelle = "JOUER LE TOUR  (Entrée)"
        texte = polices["section"].render(libelle, True, couleur_libelle)
        fenetre.blit(texte, texte.get_rect(center=self.zone_bouton.center))

        y = y + 54
        largeur = dessin.PANNEAU - 44
        if self.en_cours is not None:
            robot, carte = self.en_cours
            texte = "En cours : " + robot.nom + " joue " + NOMS_ACTIONS[carte.action] + " " + str(carte.vitesse)
        else:
            texte = self.message
        if self.partie.est_terminee():
            texte = texte + "  ·  N : nouvelle partie, Échap : quitter"
        for ligne in dessin.decouper_texte(texte, polices["texte"], largeur):
            fenetre.blit(polices["texte"].render(ligne, True, dessin.TEXTE), (x + 22, y))
            y = y + 21
        y = y + 6
        aide = ("Le nombre est la vitesse : la plus rapide est jouée en premier (1, 2, 3). "
                "Victoire : tenir les 4 drapeaux ou détruire les robots adverses.")
        for ligne in dessin.decouper_texte(aide, polices["petite"], largeur):
            fenetre.blit(polices["petite"].render(ligne, True, dessin.SECOND), (x + 22, y))
            y = y + 17

    def dessiner_carte(self, zone, carte, rang, en_jeu):
        """
        Role : dessine une carte : icône de l'action, son nom, sa vitesse et son rang de jeu si elle est choisie.
        Entrees : zone (pygame.Rect) : place de la carte ; carte (Carte) ; rang (int ou None) : rang de jeu,
                  None si la carte n'est pas choisie ; en_jeu (bool) : vrai si la carte est en train d'être jouée
        Sorties : aucune
        Pré-requis : aucun
        """
        fenetre = self.fenetre
        choisie = rang is not None
        if choisie:
            pygame.draw.rect(fenetre, (236, 226, 200), zone, border_radius=8)
        else:
            pygame.draw.rect(fenetre, (210, 216, 224), zone, border_radius=8)
        if en_jeu:
            bord = (255, 255, 255)
        elif choisie:
            bord = dessin.ACCENT
        else:
            bord = (120, 130, 142)
        if choisie or en_jeu:
            epaisseur = 4
        else:
            epaisseur = 1
        pygame.draw.rect(fenetre, bord, zone, epaisseur, border_radius=8)
        centre_x = zone.centerx
        centre_y = zone.top + 24
        if carte.action == ActionCarte.AVANCER:
            dessin.dessiner_fleche(fenetre, (centre_x, centre_y + 4), Direction.NORD, 14, ENCRE)
        else:
            # Demi-cercle puis pointe à droite ou à gauche selon le sens de la rotation.
            pygame.draw.arc(fenetre, ENCRE, (centre_x - 11, centre_y - 9, 22, 22), 0, 3.1416, 3)
            if carte.action == ActionCarte.TOURNER_DROITE:
                bout = centre_x + 11
            else:
                bout = centre_x - 11
            pygame.draw.polygon(fenetre, ENCRE, ((bout - 5, centre_y + 1), (bout + 5, centre_y + 1), (bout, centre_y + 8)))
        nom = self.polices["carte"].render(NOMS_ACTIONS[carte.action], True, ENCRE)
        fenetre.blit(nom, nom.get_rect(center=(centre_x, zone.top + 47)))
        vitesse = self.polices["vitesse"].render(str(carte.vitesse), True, ENCRE)
        fenetre.blit(vitesse, vitesse.get_rect(center=(centre_x, zone.top + 66)))
        if choisie:
            pygame.draw.circle(fenetre, dessin.ACCENT, (zone.right - 6, zone.top + 6), 10)
            badge = self.polices["carte"].render(str(rang), True, ENCRE)
            fenetre.blit(badge, badge.get_rect(center=(zone.right - 6, zone.top + 6)))

    # ----- boucle

    def boucle(self):
        """
        Role : traite les événements (clavier, souris) et redessine, jusqu'à la fermeture de la fenêtre.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        while True:
            for evenement in pygame.event.get():
                if evenement.type == pygame.QUIT:
                    return
                if evenement.type == pygame.KEYDOWN:
                    if evenement.key == pygame.K_ESCAPE:
                        return
                    if evenement.key == pygame.K_RETURN or evenement.key == pygame.K_KP_ENTER:
                        self.jouer_tour()
                    if evenement.key == pygame.K_n and self.partie.est_terminee():
                        self.nouvelle_partie(random.randint(1, 999_999))
                if evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 1:
                    self.cliquer(evenement.pos)
            self.dessiner()
            pygame.display.flip()
            self.horloge.tick(30)


def analyser_arguments():
    """
    Role : lit la graine et le mode d'affichage.
    Entrees : aucune
    Sorties : argparse.Namespace : options lues
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="RoboRally joué par un humain, avec enregistrement des choix")
    analyseur.add_argument("--graine", type=int, default=None, help="graine de la partie (au hasard par défaut)")
    analyseur.add_argument("--plein-ecran", action="store_true", help="plein écran, comme main.py")
    return analyseur.parse_args()


def lancer_partie_humaine():
    """
    Role : ouvre la fenêtre et lance l'interface du mode humain.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : pygame est installé
    """
    if pygame is None:
        sys.exit("pygame n'est pas installé : pip install pygame")
    arguments = analyser_arguments()
    pygame.init()
    if arguments.plein_ecran:
        fenetre = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        fenetre = pygame.display.set_mode((dessin.LARGEUR, dessin.HAUTEUR))
    pygame.display.set_caption("RoboRally - mode humain")
    graine = arguments.graine
    if graine is None:
        graine = random.randint(1, 999_999)
    InterfaceHumaine(fenetre, graine).boucle()
    pygame.quit()


if __name__ == "__main__":
    lancer_partie_humaine()
