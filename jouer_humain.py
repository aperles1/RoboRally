"""
Auteur : Perles Alexis
Date de dernière modification : 19/11/2026
Contenu : Interface pygame pour jouer une partie en choisissant les cartes de tous les robots.

Même plateau et même affichage que main.py, mais c'est vous qui jouez : à chaque tour,
chaque robot reçoit 5 cartes et vous cliquez sur les 3 à garder. Chaque tour est
enregistré dans parties_humaines/ (même format que la page « Jouer » du dashboard).
Ensuite, python3 scripts/evaluer_humain.py compare le perceptron à vos choix.

Commandes : clic sur une carte = la garder / la rendre ; Entrée ou bouton = jouer le tour ;
N = nouvelle partie (une fois la partie finie) ; Échap = quitter (tout est déjà enregistré).

Lancement depuis la racine du projet :
    python3 jouer_humain.py
    python3 jouer_humain.py --graine 1234 --plein-ecran
"""

import argparse
import random
import sys

try:
    import pygame
except ImportError:
    pygame = None

from entites.direction import ActionCarte, Direction
from ia.parties_humaines import DOSSIER_PARTIES, PartieHumaine

LARGEUR_CARTE, HAUTEUR_CARTE, ECART_CARTE = 58, 80, 6
NOMS_ACTIONS = {
    ActionCarte.AVANCER: "AVANCER",
    ActionCarte.TOURNER_DROITE: "DROITE",
    ActionCarte.TOURNER_GAUCHE: "GAUCHE",
}


class InterfaceHumaine:
    """Fenêtre pygame : plateau à gauche (dessin de main.py), choix des cartes à droite."""

    def __init__(self, fenetre, graine, dossier=DOSSIER_PARTIES):
        """
        Role : prépare les images, les polices et une première partie.
        Entrees : fenetre (pygame.Surface), graine (int), dossier (Path) : où enregistrer les parties
        Sorties : aucune
        Pré-requis : pygame est initialisé
        """
        from affichage import dessin

        self.dessin = dessin
        self.fenetre = fenetre
        self.dossier = dossier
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
        self.zones_cartes = {}
        self.zone_bouton = None
        self.en_cours = None
        self.message = ""
        self.nouvelle_partie(graine)

    # ----- partie

    def nouvelle_partie(self, graine):
        """
        Role : démarre une nouvelle partie et branche l'animation du moteur.
        Entrees : graine (int)
        Sorties : aucune
        Pré-requis : aucun
        """
        self.partie = PartieHumaine(graine)
        self.selection = {i: [] for i in self.partie.mains}
        self.partie.jeu.animation_callback = self._animer
        self.partie.jeu.tir_callback = self._animer_tir
        self.message = f"Partie {graine} : choisissez 3 cartes par robot."

    def cliquer(self, position):
        """
        Role : sélectionne ou rend une carte, ou joue le tour si on clique sur le bouton.
        Entrees : position (tuple) : position de la souris
        Sorties : aucune
        Pré-requis : dessiner() a été appelé au moins une fois (zones cliquables connues)
        """
        if self.partie.terminee:
            return
        for (i, k), zone in self.zones_cartes.items():
            if zone.collidepoint(position):
                choisies = self.selection[i]
                if k in choisies:
                    choisies.remove(k)
                elif len(choisies) < self.partie.jeu.CARTES_PAR_ROBOT:
                    choisies.append(k)
                return
        if self.zone_bouton is not None and self.zone_bouton.collidepoint(position):
            self.jouer_tour()

    def pret(self):
        """
        Role : indique si chaque robot actif a exactement 3 cartes choisies.
        Entrees : aucune
        Sorties : bool
        Pré-requis : aucun
        """
        return not self.partie.terminee and all(
            len(self.selection.get(i, [])) == self.partie.jeu.CARTES_PAR_ROBOT for i in self.partie.mains
        )

    def jouer_tour(self):
        """
        Role : joue le tour choisi (avec animation), l'enregistre et prépare le suivant.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun (ne fait rien si les choix sont incomplets)
        """
        if not self.pret():
            self.message = "Il faut exactement 3 cartes pour chaque robot."
            return
        self.partie.jouer_tour(dict(self.selection), avant_chaque_carte=self._annoncer_carte)
        self.en_cours = None
        self.partie.sauvegarder(self.dossier)
        self.selection = {i: [] for i in self.partie.mains}
        if self.partie.terminee:
            fin = self.partie.resultat()
            gagnant = "aucun vainqueur" if fin["gagnant"] == "aucun" else f"victoire {fin['gagnant']}"
            self.message = f"Partie terminée ({gagnant}), enregistrée dans parties_humaines/."
        else:
            self.message = f"Tour {len(self.partie.tours)} enregistré."

    # ----- animation (appelée par le moteur pendant le tour)

    def _annoncer_carte(self, robot, carte):
        """
        Role : affiche la carte qui va être jouée, puis marque une courte pause.
        Entrees : robot (Robot), carte (Carte)
        Sorties : aucune
        Pré-requis : aucun
        """
        self.en_cours = (robot, carte)
        self._afficher(pause=350)

    def _animer(self):
        """
        Role : redessine pendant un déplacement (appelée par le moteur).
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        self._afficher(images_par_seconde=12)

    def _animer_tir(self, tireur, cible):
        """
        Role : montre un tir entre deux robots (appelée par le moteur).
        Entrees : tireur (Robot), cible (Robot)
        Sorties : aucune
        Pré-requis : aucun
        """
        self.dessiner()
        d = self.dessin
        decalage_x, decalage_y = d._origine_affichage(self.fenetre)
        origine = (decalage_x + d.MARGE + d.TAILLE_CASE // 2, decalage_y + d.MARGE + d.TAILLE_CASE // 2)
        depart = (origine[0] + tireur.x * d.TAILLE_CASE, origine[1] + tireur.y * d.TAILLE_CASE)
        arrivee = (origine[0] + cible.x * d.TAILLE_CASE, origine[1] + cible.y * d.TAILLE_CASE)
        pygame.draw.line(self.fenetre, (255, 245, 180), depart, arrivee, 10)
        pygame.draw.line(self.fenetre, (255, 255, 255), depart, arrivee, 4)
        pygame.draw.circle(self.fenetre, (255, 80, 50), arrivee, 25, 4)
        pygame.display.flip()
        pygame.event.pump()
        self.horloge.tick(8)

    def _afficher(self, images_par_seconde=None, pause=0):
        """
        Role : dessine, affiche et attend (sans bloquer la fenêtre).
        Entrees : images_par_seconde (int ou None), pause (int) en millisecondes
        Sorties : aucune
        Pré-requis : aucun
        """
        self.dessiner()
        pygame.display.flip()
        pygame.event.pump()
        if images_par_seconde:
            self.horloge.tick(images_par_seconde)
        if pause:
            pygame.time.wait(pause)

    # ----- dessin

    def dessiner(self):
        """
        Role : dessine le plateau (comme main.py) et le panneau de choix des cartes.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        jeu = self.partie.jeu
        self.dessin.dessiner(self.fenetre, jeu, self.partie.murs, self.images, panneau=False, victoire=False)
        self._dessiner_panneau()
        if jeu.equipe_gagnante is not None:
            # Écran de victoire de main.py, par-dessus tout, puis les commandes disponibles.
            self.dessin._dessiner_victoire(self.fenetre, jeu.equipe_gagnante)
            aide = self.polices["section"].render(
                "Partie enregistrée  ·  N : nouvelle partie  ·  Échap : quitter", True, self.dessin.ACCENT)
            centre = (self.fenetre.get_width() // 2, self.fenetre.get_height() // 2 + 110)
            self.fenetre.blit(aide, aide.get_rect(center=centre))

    def _dessiner_panneau(self):
        """
        Role : panneau de droite : robots, cartes cliquables, bouton et aide.
        Entrees : aucune
        Sorties : aucune
        Pré-requis : aucun
        """
        d, f, p = self.dessin, self.fenetre, self.polices
        decalage_x, decalage_y = d._origine_affichage(f)
        x = decalage_x + d.MARGE * 2 + d.TAILLE_PLATEAU * d.TAILLE_CASE
        y0 = decalage_y + d.MARGE
        pygame.draw.rect(f, d.PANNEAU_FOND, (x, y0, d.PANNEAU, d.HAUTEUR - 2 * d.MARGE), border_radius=12)
        f.blit(p["titre"].render("ROBO RALLY", True, d.ACCENT), (x + 20, y0 + 10))
        jeu = self.partie.jeu
        tenus = {e: sum(dr.couleur == e for dr, _, _ in jeu.drapeaux) for e in ("bleu", "rouge")}
        f.blit(p["petite"].render(
            f"MODE HUMAIN · TOUR {len(self.partie.tours) + 1} · DRAPEAUX bleu {tenus['bleu']} rouge {tenus['rouge']}",
            True, d.SECOND), (x + 22, y0 + 50))

        self.zones_cartes = {}
        y = y0 + 80
        for i, robot in enumerate(jeu.robots):
            couleur = d.BLEU if robot.couleur == "bleu" else d.ROUGE
            pygame.draw.circle(f, couleur, (x + 28, y + 10), 7)
            if robot.est_detruit:
                f.blit(p["texte"].render(f"{robot.nom}   DÉTRUIT", True, d.SECOND), (x + 42, y))
                y += 34
                continue
            choisies = self.selection.get(i, [])
            etat = f"PV {robot.pv}" + (f" · BOUCLIER {robot.bouclier}" if robot.bouclier else "")
            if not self.partie.terminee:
                etat += f"   {len(choisies)}/3"
            f.blit(p["texte"].render(f"{robot.nom}   {etat}", True, d.TEXTE), (x + 42, y))
            cartes = self.partie.mains.get(i, [])
            # Rang de jeu des cartes choisies : la plus rapide est jouée en premier.
            ordre = sorted(choisies, key=lambda k: cartes[k].vitesse, reverse=True)
            for k, carte in enumerate(cartes):
                zone = pygame.Rect(x + 20 + k * (LARGEUR_CARTE + ECART_CARTE), y + 26, LARGEUR_CARTE, HAUTEUR_CARTE)
                self.zones_cartes[(i, k)] = zone
                en_jeu = self.en_cours is not None and self.en_cours[1] is carte
                self._dessiner_carte(zone, carte, ordre.index(k) + 1 if k in ordre else None, en_jeu)
            y += 26 + HAUTEUR_CARTE + 10

        y = max(y, y0 + 544)
        self.zone_bouton = pygame.Rect(x + 20, y, d.PANNEAU - 40, 44)
        actif = self.pret() and self.en_cours is None
        pygame.draw.rect(f, d.ACCENT if actif else (78, 88, 101), self.zone_bouton, border_radius=10)
        libelle = "PARTIE TERMINÉE" if self.partie.terminee else "JOUER LE TOUR  (Entrée)"
        texte = p["section"].render(libelle, True, (25, 28, 33) if actif else d.SECOND)
        f.blit(texte, texte.get_rect(center=self.zone_bouton.center))

        y += 54
        largeur = d.PANNEAU - 44
        if self.en_cours is not None:
            robot, carte = self.en_cours
            texte = f"En cours : {robot.nom} joue {NOMS_ACTIONS[carte.action]} {carte.vitesse}"
        else:
            texte = self.message
        if self.partie.terminee:
            texte += "  ·  N : nouvelle partie, Échap : quitter"
        for ligne in self._decouper(texte, p["texte"], largeur):
            f.blit(p["texte"].render(ligne, True, d.TEXTE), (x + 22, y))
            y += 21
        y += 6
        aide = ("Le nombre est la vitesse : la plus rapide est jouée en premier (1, 2, 3). "
                "Victoire : tenir les 4 drapeaux ou détruire les robots adverses.")
        for ligne in self._decouper(aide, p["petite"], largeur):
            f.blit(p["petite"].render(ligne, True, d.SECOND), (x + 22, y))
            y += 17

    def _dessiner_carte(self, zone, carte, rang, en_jeu):
        """
        Role : dessine une carte : icône de l'action, son nom, sa vitesse, et son rang si elle est choisie.
        Entrees : zone (pygame.Rect), carte (Carte), rang (int ou None), en_jeu (bool) : carte en train d'être jouée
        Sorties : aucune
        Pré-requis : aucun
        """
        d, f, p = self.dessin, self.fenetre, self.polices
        choisie = rang is not None
        pygame.draw.rect(f, (236, 226, 200) if choisie else (210, 216, 224), zone, border_radius=8)
        bord = (255, 255, 255) if en_jeu else d.ACCENT if choisie else (120, 130, 142)
        pygame.draw.rect(f, bord, zone, 4 if (choisie or en_jeu) else 1, border_radius=8)
        encre = (30, 34, 40)
        cx, cy = zone.centerx, zone.top + 24
        if carte.action == ActionCarte.AVANCER:
            d._fleche(f, (cx, cy + 4), Direction.NORD, 14, encre)
        else:
            droite = carte.action == ActionCarte.TOURNER_DROITE
            pygame.draw.arc(f, encre, (cx - 11, cy - 9, 22, 22), 0, 3.1416, 3)
            bout = cx + 11 if droite else cx - 11
            pygame.draw.polygon(f, encre, ((bout - 5, cy + 1), (bout + 5, cy + 1), (bout, cy + 8)))
        nom = p["carte"].render(NOMS_ACTIONS[carte.action], True, encre)
        f.blit(nom, nom.get_rect(center=(cx, zone.top + 47)))
        vitesse = p["vitesse"].render(str(carte.vitesse), True, encre)
        f.blit(vitesse, vitesse.get_rect(center=(cx, zone.top + 66)))
        if choisie:
            pygame.draw.circle(f, d.ACCENT, (zone.right - 6, zone.top + 6), 10)
            badge = p["carte"].render(str(rang), True, encre)
            f.blit(badge, badge.get_rect(center=(zone.right - 6, zone.top + 6)))

    @staticmethod
    def _decouper(texte, police, largeur):
        """
        Role : coupe un texte en lignes qui tiennent dans `largeur` pixels.
        Entrees : texte (str), police (pygame.font.Font), largeur (int) en pixels
        Sorties : liste de str
        Pré-requis : aucun
        """
        lignes, ligne = [], ""
        for mot in texte.split():
            if ligne and police.size(f"{ligne} {mot}")[0] > largeur:
                lignes.append(ligne)
                ligne = mot
            else:
                ligne = f"{ligne} {mot}".strip()
        return lignes + ([ligne] if ligne else [])

    # ----- boucle

    def boucle(self):
        """
        Role : boucle d'événements jusqu'à la fermeture de la fenêtre.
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
                    if evenement.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.jouer_tour()
                    if evenement.key == pygame.K_n and self.partie.terminee:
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
    Sorties : argparse.Namespace
    Pré-requis : aucun
    """
    analyseur = argparse.ArgumentParser(description="RoboRally joué par un humain, avec enregistrement des choix")
    analyseur.add_argument("--graine", type=int, default=None, help="graine de la partie (au hasard par défaut)")
    analyseur.add_argument("--plein-ecran", action="store_true", help="plein écran, comme main.py")
    return analyseur.parse_args()


def main():
    """
    Role : ouvre la fenêtre et lance l'interface.
    Entrees : aucune (arguments de la ligne de commande)
    Sorties : aucune
    Pré-requis : pygame est installé
    """
    if pygame is None:
        sys.exit("pygame n'est pas installé : pip install pygame")
    from affichage.dessin import HAUTEUR, LARGEUR

    arguments = analyser_arguments()
    pygame.init()
    if arguments.plein_ecran:
        fenetre = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
        fenetre = pygame.display.set_mode((LARGEUR, HAUTEUR))
    pygame.display.set_caption("RoboRally - mode humain")
    graine = arguments.graine if arguments.graine is not None else random.randint(1, 999_999)
    InterfaceHumaine(fenetre, graine).boucle()
    pygame.quit()


if __name__ == "__main__":
    main()
