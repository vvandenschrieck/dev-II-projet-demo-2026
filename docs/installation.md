# Guide d'installation

L'application de surveillance de sites web existe sous trois formes, à
télécharger sur la
[page des versions](https://github.com/vvandenschrieck/dev-II-projet-demo-2026/releases).
**Choisissez-en une seule.**

| Forme | Fichier | À installer d'abord |
|---|---|---|
| Exécutable (le plus simple) | `moniteur-linux`, `moniteur-windows.exe` ou `moniteur-macos-arm64` | Rien |
| Paquet Python | `moniteur-…-py3-none-any.whl` | Python 3.12 et `pipx` |
| Archive du code | `moniteur-v….zip` | Python 3.12 |

Les commandes se tapent dans un terminal, depuis le dossier où se trouve le
fichier téléchargé.

## Exécutable

### Linux

```
chmod +x moniteur-linux
./moniteur-linux
```

L'exécutable peut ne pas démarrer sur une distribution ancienne : utilisez
alors le paquet Python.

### macOS (processeur Apple : M1 et suivants)

```
chmod +x moniteur-macos-arm64
./moniteur-macos-arm64
```

Le programme n'est pas signé : macOS le bloque au premier lancement. Après
avoir vérifié qu'il vient de la page ci-dessus, autorisez-le dans
« Réglages Système > Confidentialité et sécurité », ou avec :

```
xattr -d com.apple.quarantine moniteur-macos-arm64
```

Il n'y a pas d'exécutable pour les Mac à processeur Intel : utilisez le paquet
Python.

### Windows

```
.\moniteur-windows.exe
```

Le programme n'est pas signé : Windows peut afficher un avertissement. Après
avoir vérifié qu'il vient de la page ci-dessus, choisissez « Informations
complémentaires », puis « Exécuter quand même ».

## Paquet Python

Installez [pipx](https://pipx.pypa.io), puis :

```
pipx install moniteur-1.1-py3-none-any.whl
moniteur
```

Remplacez `1.1` par la version téléchargée. Si `pipx` utilise une version de
Python antérieure à 3.12, ajoutez `--python python3.12`.

- Mise à jour : `pipx install --force` suivi du nouveau fichier.
- Désinstallation : `pipx uninstall moniteur`.

## Archive du code

Décompressez l'archive, puis placez-vous dans le dossier obtenu.

Linux et macOS :

```
python3.12 -m venv venv
venv/bin/python -m pip install -r requirements.txt
venv/bin/python main.py
```

Windows :

```
py -3.12 -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python main.py
```

## Journal de l'application

L'application note ce qu'elle fait dans un dossier `logs` : à côté de
l'exécutable, ou de `main.py` pour l'archive du code. Avec le paquet Python, ce
dossier se trouve dans l'environnement créé par `pipx`, et disparaît à la
désinstallation : choisissez plutôt un dossier avec `--dossier-logs`.

| Fichier | Contenu |
|---|---|
| `info.log` | Actions et résultats des tests |
| `erreur.log` | Erreurs imprévues, avec leur trace |
| `debug.log` | Tous les détails, seulement avec `--niveau-log debug` |

Un nouveau fichier est commencé chaque jour et les sept précédents sont
conservés. Pour signaler un problème, joignez ces fichiers après les avoir
relus : ils contiennent les adresses des sites surveillés.

## Tous les sites en « erreur TLS »

L'application ne trouve alors pas les certificats qui permettent de vérifier
les sites en HTTPS.

- Exécutable macOS ou Linux : indiquez le fichier de certificats du système,
  par exemple `SSL_CERT_FILE=/etc/ssl/cert.pem ./moniteur-macos-arm64`.
- Python installé depuis python.org sur macOS : lancez
  « Install Certificates.command », dans le dossier de Python 3.12 des
  applications.

## Options de lancement

Elles se placent après la commande de lancement, par exemple
`moniteur --interface textual`.

| Option | Effet |
|---|---|
| `--interface simple` | Menus dans le terminal (par défaut) |
| `--interface textual` | Interface plein écran ; `q` pour quitter |
| `--dashboard` | Ouvre en plus une fenêtre, avec l'interface simple |
| `--demo` | Ajoute des sites d'essai ; les tester contacte de vrais sites |
| `--niveau-log debug` | Détail du journal : `debug`, `info` (par défaut), `warning` ou `error` |
| `--dossier-logs DOSSIER` | Écrit le journal dans ce dossier |

- Les tests de couche 3 utilisent la commande `ping` du système.
- `--dashboard` demande Tkinter. Avec le paquet Python ou l'archive, il doit
  être installé pour Python 3.12 (macOS avec Homebrew :
  `brew install python-tk@3.12`).
- Les sites et les résultats ne sont pas conservés après la fermeture.
