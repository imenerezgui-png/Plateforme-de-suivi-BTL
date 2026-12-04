# Déploiement sur PythonAnywhere (gratuit)

Guide pas à pas pour mettre la plateforme en ligne sur
**https://VOTRE_NOM.pythonanywhere.com** (compte gratuit, stockage persistant :
les photos et la base de données sont conservées).

> Remplacez partout `VOTRE_NOM` par votre nom d'utilisateur PythonAnywhere.

## 1. Créer un compte

1. Aller sur https://www.pythonanywhere.com/registration/register/beginner/
2. Créer un compte **Beginner (gratuit)**. Le nom d'utilisateur choisi devient
   l'adresse du site : `VOTRE_NOM.pythonanywhere.com`.

## 2. Récupérer le code

Dans le tableau de bord PythonAnywhere : **Consoles → Bash**, puis :

```bash
git clone https://github.com/imenerezgui-png/Plateforme-de-suivi-BTL.git
cd Plateforme-de-suivi-BTL
pip install --user -r requirements.txt
```

## 3. Créer l'application web

1. Onglet **Web** → **Add a new web app** → *Next*
2. Choisir **Manual configuration** (⚠ pas « Flask », on configure à la main)
3. Choisir **Python 3.10** (ou plus récent proposé)

## 4. Configurer l'application

Toujours dans l'onglet **Web** :

1. **Source code** : `/home/VOTRE_NOM/Plateforme-de-suivi-BTL`
2. **WSGI configuration file** : cliquer sur le lien du fichier
   (`/var/www/votre_nom_pythonanywhere_com_wsgi.py`), **tout effacer** et
   coller :

   ```python
   import sys

   path = "/home/VOTRE_NOM/Plateforme-de-suivi-BTL"
   if path not in sys.path:
       sys.path.insert(0, path)

   from app import app as application
   ```

3. Section **Static files** : ajouter la ligne

   | URL        | Directory                                          |
   |------------|----------------------------------------------------|
   | `/static/` | `/home/VOTRE_NOM/Plateforme-de-suivi-BTL/static`   |

4. Cliquer sur le gros bouton vert **Reload**.

## 5. C'est en ligne ! 🎉

Ouvrir `https://VOTRE_NOM.pythonanywhere.com`

⚠ **Première chose à faire** : créer vos vrais comptes via « Créer un compte »,
puis changer/supprimer les comptes de démonstration (`agent/agent123`,
`client/client123`). Pour les supprimer, dans une console Bash :

```bash
cd ~/Plateforme-de-suivi-BTL
python -c "
import sqlite3
db = sqlite3.connect('suivi_btl.sqlite')
db.execute(\"DELETE FROM users WHERE username IN ('agent','client')\")
db.commit()
print('Comptes de démo supprimés')
"
```

## Mettre à jour le site après un changement de code

Console **Bash** :

```bash
cd ~/Plateforme-de-suivi-BTL
git pull
```

Puis onglet **Web** → **Reload**.

## Notes compte gratuit

- Le site reste actif 3 mois puis demande un clic sur « Run until 3 months
  from today » (onglet Web) — un simple rappel par e-mail est envoyé.
- Stockage : 512 Mo (largement suffisant pour démarrer ; surveiller le dossier
  `uploads/` si beaucoup de photos).
- La base SQLite et le dossier `uploads/` sont **persistants** : rien n'est
  perdu lors des reloads.
