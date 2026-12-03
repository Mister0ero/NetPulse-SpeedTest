# NetPulse — Application Web de test de débit

Application Flask permettant de mesurer le débit descendant, le débit montant, la latence (ping), le fournisseur d'accès et le serveur de test via `speedtest-cli`.

## Fonctionnalités

- Mesure Download / Upload / Ping.
- Affichage de l'ISP, du pays et du serveur de test.
- Interface responsive sans dépendance JavaScript tierce.
- Gestion des erreurs et validation élémentaire des mesures.
- Protection CSRF sur le formulaire.
- Limitation des requêtes : 3 tests par minute et par adresse IP.
- En-têtes HTTP de sécurité et cookies de session configurés avec des options prudentes.
- Tests automatisés avec mocks pour ne pas lancer de vrais tests réseau.

## Prérequis

- Python 3.10 ou plus récent.
- Une connexion Internet pour exécuter un test réel.

## Installation locale

```bash
python -m venv .venv
source .venv/bin/activate       # Linux/macOS
# .venv\Scripts\activate        # Windows

pip install -r requirements.txt
cp .env.example .env
```

Générez un secret aléatoire :

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Copiez la valeur dans `.env` comme valeur de `SECRET_KEY`, puis chargez les variables :

```bash
export $(grep -v '^#' .env | xargs)
python app.py
```

Ouvrez http://127.0.0.1:5000.

## Exécution des tests

```bash
python -m unittest discover -s tests -v
```

Les tests unitaires remplacent la fonction de mesure par des résultats simulés : ils ne consomment pas de bande passante.

## Déploiement

Pour un serveur Linux derrière un reverse proxy HTTPS :

```bash
export SECRET_KEY="une-valeur-aleatoire-longue"
export COOKIE_SECURE=1
gunicorn --workers 2 --bind 127.0.0.1:8000 "app:app"
```

En production multi-worker, configurez un stockage partagé pour le rate limiting, par exemple `RATELIMIT_STORAGE_URI=redis://localhost:6379/0`. Le stockage mémoire par défaut est adapté au développement et à une instance unique, pas à une production multi-instance.

## Notes de sécurité et limites

- Ne déployez pas le serveur de développement Flask sur Internet.
- Utilisez HTTPS en production et configurez correctement le reverse proxy.
- Le rate limiting par IP peut nécessiter une configuration proxy adaptée. Ne faites pas confiance à `X-Forwarded-For` sans proxy de confiance configuré.
- Un test de débit utilise des serveurs tiers et peut consommer une quantité importante de données. N'exposez pas librement cette fonctionnalité à Internet sans quotas et surveillance.
- `speedtest-cli` dépend d'une infrastructure tierce et peut devenir incompatible si le service distant change.
- Cette version ne comporte ni compte utilisateur, ni historique persistant, ni API publique.
- La CSP est restrictive et les ressources front-end sont servies localement ; aucun CDN n'est nécessaire.
