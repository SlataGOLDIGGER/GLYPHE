# -*- coding: utf-8 -*-
"""GLYPHE - encodeur / decodeur de texte, 100 % local, facon Matrix.

Les regles du langage vivent dans `langage.json`, a cote de l'executable.
Sans ce fichier, le langage par defaut ci-dessous est utilise.
"""
import ctypes
import json
import os
import random
import subprocess
import sys
import tkinter as tk
import tkinter.font as tkfont

SUR_WINDOWS = sys.platform == "win32"
SUR_MAC = sys.platform == "darwin"

APP = "GLYPHE"

# --------------------------------------------------------------------------
# Moteur
# --------------------------------------------------------------------------

# Chaque lettre devient une syllabe consonne+voyelle : ca se prononce,
# et comme tous les codes font 2 lettres le decodage est sans ambiguite.
TABLE_DEFAUT = {
    "a": "ka", "b": "zu", "c": "mi", "d": "ro", "e": "te", "f": "vy",
    "g": "na", "h": "so", "i": "lu", "j": "dy", "k": "xa", "l": "je",
    "m": "pi", "n": "go", "o": "by", "p": "fu", "q": "ha", "r": "ki",
    "s": "ze", "t": "mo", "u": "ra", "v": "ty", "w": "vo", "x": "ni",
    "y": "su", "z": "la",
    "à": "do", "â": "xe", "ä": "ji", "é": "pa", "è": "ge", "ê": "bo",
    "ë": "fi", "î": "hu", "ï": "ky", "ô": "zo", "ö": "ma", "ù": "re",
    "û": "ti", "ü": "vu", "ç": "ny", "œ": "sa", "æ": "li",
}

AIDE = [
    "Fichier de regles de GLYPHE. Modifie 'table' puis relance un encodage :",
    "le fichier est relu a chaque clic, pas besoin de redemarrer.",
    "Chaque entree est  \"texte normal\": \"code\".",
    "La cle peut etre une lettre, une syllabe ou un mot entier ; la plus longue gagne.",
    "Pour que le decodage soit fiable : deux cles ne doivent pas avoir le meme code,",
    "et aucun code ne doit etre le debut d'un autre code.",
    "Tout ce qui n'est pas dans la table (chiffres, ponctuation, espaces) passe tel quel.",
    "Les majuscules sont conservees si le code commence par une lettre.",
]


class ErreurLangage(Exception):
    pass


class Langage:
    def __init__(self, table, nom="GLYPHE-0"):
        if not isinstance(table, dict) or not table:
            raise ErreurLangage("la table est vide")
        self.nom = str(nom)
        self.enc, self.dec = {}, {}
        for cle, code in table.items():
            if not isinstance(cle, str) or not isinstance(code, str) or not cle or not code:
                raise ErreurLangage("entree invalide : %r -> %r" % (cle, code))
            c, k = code.lower(), cle.lower()
            if c in self.dec and self.dec[c] != k:
                raise ErreurLangage(
                    "le code '%s' sert a la fois pour '%s' et '%s'" % (code, self.dec[c], k))
            self.enc[k] = code
            self.dec[c] = k
        codes = sorted(self.dec)
        for a, b in zip(codes, codes[1:]):
            if b.startswith(a):
                raise ErreurLangage("le code '%s' est le debut du code '%s'" % (a, b))
        self._kmax = max(map(len, self.enc))
        self._cmax = max(map(len, self.dec))

    @staticmethod
    def _convertir(texte, table, lmax):
        sortie, i, n = [], 0, len(texte)
        while i < n:
            for l in range(min(lmax, n - i), 0, -1):
                bloc = texte[i:i + l]
                rempl = table.get(bloc.lower())
                if rempl is not None:
                    if bloc[0] != bloc[0].lower():
                        rempl = rempl[0].upper() + rempl[1:]
                    sortie.append(rempl)
                    i += l
                    break
            else:
                sortie.append(texte[i])
                i += 1
        return "".join(sortie)

    def encoder(self, texte):
        return self._convertir(texte, self.enc, self._kmax)

    def decoder(self, texte):
        return self._convertir(texte, self.dec, self._cmax)


def dossier_app():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def chemin_regles():
    return os.path.join(dossier_app(), "langage.json")


def ecrire_regles_defaut(chemin):
    data = {"_aide": AIDE, "nom": "GLYPHE-0", "table": TABLE_DEFAUT}
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def charger_langage():
    """Retourne (langage, avertissement). Retombe sur le defaut si le fichier est casse."""
    chemin = chemin_regles()
    if not os.path.exists(chemin):
        return Langage(TABLE_DEFAUT), None
    try:
        with open(chemin, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        return Langage(data.get("table"), data.get("nom", "PERSO")), None
    except (OSError, ValueError, AttributeError, ErreurLangage) as e:
        return Langage(TABLE_DEFAUT), "langage.json ignore (%s)" % e


# --------------------------------------------------------------------------
# Interface
# --------------------------------------------------------------------------

NOIR = "#000000"
FOND = "#020a04"
VERT = "#00ff41"
VERT_MOYEN = "#00c833"
VERT_SOMBRE = "#00802b"
VERT_NUIT = "#004d1a"
BLANC_VERT = "#d8ffe0"
ROUGE = "#ff4d4d"

GLYPHES = "ｦｱｳｴｵｶｷｹｺｻｼｽｾｿﾀﾂﾃﾅﾆﾇﾈﾊﾋﾎﾏﾐﾑﾒﾓﾔﾕﾗﾘﾜ0123456789"
BROUILLAGE = "01#$%&@<>/\\=+*?!"


class Colonne:
    """Une coulee de pluie : tete claire, corps vert, queue sombre."""

    def __init__(self, canvas, x, hauteur, police, interligne):
        self.c, self.x, self.h, self.il = canvas, x, hauteur, interligne
        self.tete = canvas.create_text(x, 0, anchor="s", font=police, fill=BLANC_VERT)
        self.corps = canvas.create_text(x, 0, anchor="s", font=police, fill=VERT_MOYEN,
                                        justify="center")
        self.queue = canvas.create_text(x, 0, anchor="s", font=police, fill=VERT_NUIT,
                                        justify="center")
        self.depart(premier=True)

    def depart(self, premier=False):
        self.n_corps = random.randint(4, 10)
        self.n_queue = random.randint(3, 8)
        self.car = [random.choice(GLYPHES) for _ in range(self.n_corps + self.n_queue)]
        self.vitesse = random.uniform(0.35, 1.0) * self.il
        self.y = random.uniform(-self.h, self.h if premier else 0)
        self._textes()

    def _textes(self):
        self.c.itemconfigure(self.queue, text="\n".join(self.car[:self.n_queue]))
        self.c.itemconfigure(self.corps, text="\n".join(self.car[self.n_queue:]))

    def avancer(self):
        self.y += self.vitesse
        self.c.itemconfigure(self.tete, text=random.choice(GLYPHES))
        if random.random() < 0.3:
            self.car[random.randrange(len(self.car))] = random.choice(GLYPHES)
            self._textes()
        y = self.y
        self.c.coords(self.tete, self.x, y)
        self.c.coords(self.corps, self.x, y - self.il)
        self.c.coords(self.queue, self.x, y - self.il * (1 + self.n_corps))
        if y - self.il * (1 + self.n_corps + self.n_queue) > self.h:
            self.depart()


class App:
    L, H = 1000, 680          # taille logique de la zone de contenu
    BARRE_H = 34              # hauteur de la barre de titre maison (logique)

    def __init__(self):
        if SUR_WINDOWS:
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass
        self.root = r = tk.Tk()
        self.k = r.winfo_fpixels("1i") / 96.0
        r.title(APP)
        r.configure(bg=NOIR)
        r.resizable(False, False)
        # Barre de titre dessinee par l'appli elle-meme (pas celle de l'OS) :
        # c'est ce qui garantit un rendu rigoureusement identique sur
        # Windows, macOS et Linux, plutot que de dependre de l'habillage
        # natif de chaque systeme.
        r.overrideredirect(True)
        w = self.px(self.L)
        h = self.px(self.H + self.BARRE_H)
        x = (r.winfo_screenwidth() - w) // 2
        y = max(0, (r.winfo_screenheight() - h) // 2 - self.px(20))
        r.geometry("%dx%d+%d+%d" % (w, h, x, y))

        mono = self._police_mono()
        self.f_txt = tkfont.Font(family=mono, size=13)
        self.f_ui = tkfont.Font(family=mono, size=11, weight="bold")
        self.f_titre = tkfont.Font(family=mono, size=20, weight="bold")
        self.f_pluie = tkfont.Font(family=mono, size=12)

        self.cv = cv = tk.Canvas(r, bg=NOIR, highlightthickness=0, width=w, height=h)
        cv.pack(fill="both", expand=True)

        il = self.f_pluie.metrics("linespace")
        pas = self.px(18)
        self.colonnes = [Colonne(cv, cx, h, self.f_pluie, il)
                         for cx in range(pas // 2, w, pas)]

        self._barre_titre(w)
        oy = self.BARRE_H       # tout le contenu est decale sous la barre maison

        gx, lw = 160, 680     # panneau central ; la pluie reste visible autour
        self._bloc(gx - 14, oy + 22, lw + 28, 632)
        cv.create_text(self.px(gx), self.px(oy + 40), anchor="w", font=self.f_titre,
                       fill=VERT, text="▌" + APP)
        cv.create_text(self.px(gx + lw), self.px(oy + 42), anchor="e", font=self.f_ui,
                       fill=VERT_SOMBRE, text="100 % LOCAL // AUCUN RESEAU")
        self.cv_langue = cv.create_text(self.px(gx), self.px(oy + 68), anchor="w",
                                        font=self.f_ui, fill=VERT_MOYEN, text="")

        self._etiquette(gx, oy + 100, "> ENTREE")
        self.entree = self._zone(gx, oy + 114, lw, 190)
        self._boutons(gx, oy + 320, lw)
        self._etiquette(gx, oy + 372, "> SORTIE")
        self.sortie = self._zone(gx, oy + 386, lw, 190)
        self.sortie.configure(state="disabled")

        self.cv_statut = cv.create_text(self.px(gx), self.px(oy + 612), anchor="w",
                                        font=self.f_ui, fill=VERT, text="")
        cv.create_text(self.px(gx), self.px(oy + 636), anchor="w", font=self.f_ui,
                       fill=VERT_SOMBRE,
                       text="Ctrl+Entree : encoder    Ctrl+Maj+Entree : decoder")

        self.entree.bind("<Control-Return>", lambda e: self._action("enc"))
        self.entree.bind("<Control-Shift-Return>", lambda e: self._action("dec"))
        self.entree.bind("<Control-a>", self._tout_selectionner)
        self.sortie.bind("<Control-a>", self._tout_selectionner)

        self._anim = None
        self._frappe = None
        self._curseur = True
        self._statut_txt = ""
        self.langage, avert = charger_langage()
        self._maj_langue()
        self.statut(avert or "systeme pret. tape ton texte.", erreur=bool(avert))
        self.entree.focus_set()

        r.bind("<Control-w>", lambda e: r.destroy())
        r.bind("<Command-w>", lambda e: r.destroy())

        self._pluie()
        self._clignoter()

        fin = os.environ.get("GLYPHE_AUTOCLOSE")
        if fin:
            self.entree.insert("1.0", "Bonjour, ça marche ?")
            r.after(300, lambda: self._action("enc"))
            r.after(int(fin), r.destroy)

    # -- petits outils ------------------------------------------------------
    @staticmethod
    def _police_mono():
        """Choisit une police a chasse fixe dispo sur la machine (meme rendu visuel
        sur Windows, macOS et Linux, meme si aucune de ces plateformes n'a les memes
        polices installees par defaut)."""
        dispo = set(tkfont.families())
        for nom in ("Consolas", "Menlo", "Monaco", "DejaVu Sans Mono",
                    "Liberation Mono", "Courier New", "Courier"):
            if nom in dispo:
                return nom
        return "TkFixedFont"

    def px(self, v):
        return int(round(v * self.k))

    def _bloc(self, x, y, w, h):
        self.cv.create_rectangle(self.px(x), self.px(y), self.px(x + w), self.px(y + h),
                                 fill=NOIR, outline=VERT_NUIT)

    def _etiquette(self, x, y, texte):
        tk.Label(self.cv, text=" " + texte + " ", font=self.f_ui, fg=VERT, bg=NOIR
                 ).place(x=self.px(x), y=self.px(y), anchor="sw")

    def _zone(self, x, y, w, h):
        t = tk.Text(self.cv, font=self.f_txt, bg=FOND, fg=VERT, insertbackground=VERT,
                    insertwidth=self.px(8), selectbackground=VERT, selectforeground=NOIR,
                    relief="flat", bd=0, padx=self.px(10), pady=self.px(8), wrap="word",
                    undo=True, highlightthickness=1, highlightbackground=VERT_SOMBRE,
                    highlightcolor=VERT)
        t.place(x=self.px(x), y=self.px(y), width=self.px(w), height=self.px(h))
        return t

    def _boutons(self, x, y, largeur):
        defs = [("ENCODER", lambda: self._action("enc")),
                ("DECODER", lambda: self._action("dec")),
                ("INVERSER", self._inverser),
                ("COPIER", self._copier),
                ("EFFACER", self._effacer),
                ("REGLES", self._ouvrir_regles)]
        ecart = 8
        bw = (largeur - ecart * (len(defs) - 1)) / len(defs)
        for i, (nom, cmd) in enumerate(defs):
            b = tk.Label(self.cv, text="[ %s ]" % nom, font=self.f_ui, fg=VERT, bg=NOIR,
                         cursor="hand2", highlightthickness=1,
                         highlightbackground=VERT_SOMBRE)
            b.place(x=self.px(x + i * (bw + ecart)), y=self.px(y),
                    width=self.px(bw), height=self.px(34))
            b.bind("<Enter>", lambda e, b=b: b.configure(bg=VERT, fg=NOIR))
            b.bind("<Leave>", lambda e, b=b: b.configure(bg=NOIR, fg=VERT))
            b.bind("<Button-1>", lambda e, c=cmd: c())

    def _barre_titre(self, w):
        """Barre de titre maison : meme rendu sur Windows, macOS et Linux,
        puisque c'est l'appli qui la dessine au lieu de l'OS. Fournit aussi
        le glisser pour deplacer la fenetre et un bouton fermer, qui
        remplacent ce que l'OS ne dessine plus (overrideredirect)."""
        cv, px, bh = self.cv, self.px, self.px(self.BARRE_H)
        cv.create_rectangle(0, 0, w, bh, fill=NOIR, outline="")
        cv.create_line(0, bh, w, bh, fill=VERT_NUIT)
        titre = tk.Label(cv, text=" ▌ %s" % APP, font=self.f_ui, fg=VERT, bg=NOIR,
                         anchor="w")
        titre.place(x=0, y=0, width=w - px(44), height=bh)
        fermer = tk.Label(cv, text=" ✕ ", font=self.f_ui, fg=VERT_SOMBRE, bg=NOIR,
                          cursor="hand2")
        fermer.place(x=w - px(40), y=0, width=px(40), height=bh)
        fermer.bind("<Enter>", lambda e: fermer.configure(bg=ROUGE, fg=NOIR))
        fermer.bind("<Leave>", lambda e: fermer.configure(bg=NOIR, fg=VERT_SOMBRE))
        fermer.bind("<Button-1>", lambda e: self.root.destroy())

        def saisir(e):
            self._glisse = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

        def glisser(e):
            dx, dy = self._glisse
            self.root.geometry("+%d+%d" % (e.x_root - dx, e.y_root - dy))

        for zone in (titre,):
            zone.bind("<ButtonPress-1>", saisir)
            zone.bind("<B1-Motion>", glisser)

    @staticmethod
    def _tout_selectionner(e):
        e.widget.tag_add("sel", "1.0", "end-1c")
        return "break"

    # -- animations ---------------------------------------------------------
    def _pluie(self):
        for col in self.colonnes:
            col.avancer()
        self.root.after(55, self._pluie)

    def _clignoter(self):
        self._curseur = not self._curseur
        self._dessiner_statut()
        self.root.after(500, self._clignoter)

    def _dessiner_statut(self):
        self.cv.itemconfigure(self.cv_statut,
                              text="> " + self._statut_txt + ("_" if self._curseur else " "))

    def statut(self, message, erreur=False):
        """Ecrit le message lettre par lettre, comme un terminal."""
        if self._frappe:
            self.root.after_cancel(self._frappe)
        self.cv.itemconfigure(self.cv_statut, fill=ROUGE if erreur else VERT)
        message = message[:88]

        def pas(i=0):
            self._statut_txt = message[:i]
            self._dessiner_statut()
            if i < len(message):
                self._frappe = self.root.after(12, pas, i + 2)
            else:
                self._frappe = None
        pas()

    def _ecrire_sortie(self, texte):
        self.sortie.configure(state="normal")
        self.sortie.delete("1.0", "end")
        self.sortie.insert("1.0", texte)
        self.sortie.configure(state="disabled")

    def _reveler(self, cible):
        """Le resultat apparait brouille puis se fige de gauche a droite."""
        if self._anim:
            self.root.after_cancel(self._anim)
            self._anim = None
        if len(cible) > 3000:
            self._ecrire_sortie(cible)
            return
        etapes = 22

        def pas(i=0):
            n = len(cible) * i // etapes
            reste = "".join(c if c.isspace() else random.choice(BROUILLAGE)
                            for c in cible[n:])
            self._ecrire_sortie(cible[:n] + reste)
            self._anim = self.root.after(28, pas, i + 1) if i < etapes else None
        pas()

    # -- actions ------------------------------------------------------------
    def _maj_langue(self):
        self.cv.itemconfigure(
            self.cv_langue,
            text="langage : %s  (%d regles)" % (self.langage.nom, len(self.langage.enc)))

    def _action(self, sens):
        texte = self.entree.get("1.0", "end-1c")
        self.langage, avert = charger_langage()
        self._maj_langue()
        if not texte.strip():
            self.statut("rien a traiter : l'entree est vide.", erreur=True)
            return "break"
        if sens == "enc":
            resultat, verbe = self.langage.encoder(texte), "encodes"
        else:
            resultat, verbe = self.langage.decoder(texte), "decodes"
        self._resultat = resultat
        self._reveler(resultat)
        if avert:
            self.statut(avert, erreur=True)
        else:
            self.statut("%d caracteres %s -> %d." % (len(texte), verbe, len(resultat)))
        return "break"

    def _sortie_courante(self):
        return getattr(self, "_resultat", "")

    def _inverser(self):
        res = self._sortie_courante()
        if not res:
            self.statut("la sortie est vide.", erreur=True)
            return
        self.entree.delete("1.0", "end")
        self.entree.insert("1.0", res)
        self._resultat = ""
        self._reveler("")
        self.statut("sortie renvoyee dans l'entree.")

    def _copier(self):
        res = self._sortie_courante()
        if not res:
            self.statut("rien a copier.", erreur=True)
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(res)
        self.statut("sortie copiee dans le presse-papiers.")

    def _effacer(self):
        self.entree.delete("1.0", "end")
        self._resultat = ""
        self._reveler("")
        self.statut("memoire videe.")
        self.entree.focus_set()

    def _ouvrir_regles(self):
        chemin = chemin_regles()
        try:
            if not os.path.exists(chemin):
                ecrire_regles_defaut(chemin)
            if SUR_WINDOWS:
                os.startfile(chemin)
            elif SUR_MAC:
                subprocess.run(["open", "-e", chemin], check=True)
            else:
                subprocess.run(["xdg-open", chemin], check=True)
            self.statut("langage.json ouvert. modifie, enregistre, puis encode.")
        except (OSError, subprocess.SubprocessError) as e:
            self.statut("impossible d'ouvrir langage.json (%s)" % e, erreur=True)


def autotest():
    lang = Langage(TABLE_DEFAUT)
    phrases = [
        "Bonjour le monde !",
        "Ça, c'est l'ÉTÉ : 42 œufs à Noël — déjà vu ?",
        "LIGNE 1\nligne 2\tfin",
        "",
    ]
    for p in phrases:
        e = lang.encoder(p)
        assert lang.decoder(e) == p, (p, e, lang.decoder(e))
        print(repr(p), "->", repr(e))
    for mauvaise in ({"a": "x", "b": "x"}, {"a": "ka", "b": "kab"}, {}):
        try:
            Langage(mauvaise)
        except ErreurLangage as err:
            print("rejet attendu :", err)
        else:
            raise AssertionError(mauvaise)
    mots = Langage({"bonjour": "zion", "a": "ka", "b": "zu"})
    assert mots.encoder("Bonjour ab") == "Zion kazu"
    assert mots.decoder("Zion kazu") == "Bonjour ab"
    print("OK")


if __name__ == "__main__":
    if "--autotest" in sys.argv:
        autotest()
    else:
        App().root.mainloop()
