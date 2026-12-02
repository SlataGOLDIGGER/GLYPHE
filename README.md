# Gambergons

**Gambergons** est un langage perso, et **GLYPHE** est son encodeur / décodeur : une petite application de bureau 100 % locale, façon Matrix, qui transforme n'importe quel texte vers (et depuis) Gambergons.

![Aperçu de GLYPHE](docs/apercu.png)

## En bref

- Aucune connexion réseau, aucune télémétrie, aucun compte : tout tourne en local, sur ta machine.
- Encode et décode en un clic ou au clavier (`Ctrl+Entrée` / `Ctrl+Maj+Entrée`).
- Les règles du langage sont modifiables : change la table de correspondance sans recompiler.
- Habillage "terminal Matrix" : pluie de glyphes en fond, texte qui se déchiffre à l'écran.

## Utilisation rapide

1. Télécharge depuis la [page des Releases](../../releases) de ce dépôt :
   - **Windows** : `GLYPHE.exe`
   - **macOS** : `GLYPHE-macOS.zip` (décompresse puis ouvre `GLYPHE.app` — au premier lancement, clic droit → Ouvrir, car l'app n'est pas signée Apple)
2. Double-clique dessus (aucune installation requise).
3. Tape ton texte dans **ENTREE**, clique **ENCODER** ou **DECODER**.
4. Clique **COPIER** pour récupérer le résultat dans le presse-papiers, ou **INVERSER** pour relancer dans l'autre sens.

## Personnaliser les règles du langage

Clique le bouton **REGLES** dans l'application : ça crée (si besoin) un fichier `langage.json` à côté de l'exe et l'ouvre dans le Bloc-notes.

```json
{
  "nom": "GLYPHE-0",
  "table": {
    "a": "ka",
    "b": "zu",
    "bonjour": "zion"
  }
}
```

- Une clé peut être une lettre, une syllabe ou un mot entier — la plus longue l'emporte sur le texte à encoder.
- Les majuscules sont conservées automatiquement ; tout ce qui n'est pas dans la table (chiffres, ponctuation, espaces) passe tel quel.
- Le fichier est relu à chaque clic sur ENCODER/DECODER : pas besoin de relancer l'appli après une modification.
- Deux règles de validité sont imposées pour que le décodage reste fiable : deux clés ne peuvent pas partager le même code, et aucun code ne peut être le préfixe d'un autre.

## ⚠️ À savoir sur la confidentialité

GLYPHE n'est **pas** un outil de chiffrement sécurisé. C'est un jeu d'encodage pour un langage perso, pas une protection contre un adversaire motivé :

- Si `langage.json` existe à côté de l'exe, n'importe qui peut l'ouvrir et lire la table en clair.
- Sans ce fichier, l'application utilise une table par défaut intégrée au programme — récupérable par decompilation du binaire (PyInstaller n'obscurcit pas le code, il l'embarque).

Pense à GLYPHE comme à un décodeur-ring, pas à un coffre-fort.

## Développement

Le projet est un unique script Python ([`glyphe.py`](glyphe.py)) utilisant `tkinter` (inclus avec Python, aucune dépendance externe).

```powershell
python glyphe.py              # lancer l'application
python glyphe.py --autotest   # vérifier le moteur d'encodage/décodage
```

### Compiler l'exécutable

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name GLYPHE glyphe.py
```

Produit `dist/GLYPHE.exe` sous Windows, `dist/GLYPHE.app` sous macOS (PyInstaller compile pour la plateforme sur laquelle il tourne — pas de compilation croisée).

Le build macOS officiel est produit automatiquement par [`.github/workflows/build-macos.yml`](.github/workflows/build-macos.yml) sur un runner GitHub Actions.

## Licence

[MIT](LICENSE) — fais-en ce que tu veux.
