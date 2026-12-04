# Plateforme de suivi BTL — 3SG Group

Plateforme web qui connecte l'**agent BTL (3SG)** et le **client** pour suivre la progression
des travaux et installations (présentoirs, installations TDS, etc.).

*Web platform connecting the **BTL agent (3SG)** and the **client** to track the progress of
field work and installations.*

## Fonctionnalités / Features

- 🗂 **Projets** avec les champs du suivi travaux : priorité, projet, tâche spécifique,
  date de briefing, date de débriefing, deadline (échéance), statut actuel,
  remarques 3SG et remarques client.
- 📷 **Progression par photos** : l'agent téléverse des photos avec **date** et
  **emplacement / point de vente** ; le client suit la progression en temps réel.
- 🏁 **Clôture de projet** : au clic sur « Clôturer le projet », le rapport devient téléchargeable.
- 📊 **Rapport PPTX automatique** au format « Rapport Installations TDS » :
  diapositive de couverture (logo 3SG + PRÉSENTE), diapositive de titre,
  une diapositive par emplacement avec jusqu'à 3 photos, diapositive de clôture (MERCI).
- 🔐 **Deux rôles** : *Agent 3SG* (gère les projets, téléverse les photos, clôture)
  et *Client* (consulte, ajoute ses remarques, télécharge le rapport).
- 🌍 **Interface bilingue** français / anglais (bascule FR | EN).
- 🎨 **Thème 3SG Group** : noir, blanc et rouge (#D8262F).

## Installation

```bash
pip install -r requirements.txt
python app.py
```

Ouvrir ensuite http://127.0.0.1:5000

## Comptes de démonstration / Demo accounts

| Rôle      | Utilisateur | Mot de passe |
|-----------|-------------|--------------|
| Agent 3SG | `agent`     | `agent123`   |
| Client    | `client`    | `client123`  |

D'autres comptes peuvent être créés via la page « Créer un compte ».

## Structure

```
app.py              # Point d'entrée Flask
btl/
  __init__.py       # Fabrique de l'application
  db.py             # SQLite : schéma + comptes par défaut
  auth.py           # Connexion / rôles (agent, client)
  projects.py       # Projets, photos, clôture, rapport
  report.py         # Génération du rapport PPTX (python-pptx)
  i18n.py           # Traductions FR/EN + statuts
templates/          # Pages HTML (Jinja2)
static/             # CSS (thème 3SG) + logo
uploads/            # Photos téléversées (créé au lancement, non versionné)
suivi_btl.sqlite    # Base de données (créée au lancement, non versionnée)
```

## Notes

- En production, définir la variable d'environnement `SECRET_KEY` et changer
  les mots de passe des comptes par défaut.
- Formats de photos acceptés : JPG, PNG, WEBP, GIF (max 32 Mo par requête).
