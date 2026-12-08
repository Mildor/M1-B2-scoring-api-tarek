# Pyrenex Risk API (`M1-B2`)

API FastAPI conteneurisée exposant le modèle de scoring crédit `pyrenex_risk_v2` (produit en M1-B1) pour évaluation par l'équipe IT de Pyrenex Crédit.

---

## Architecture

```mermaid
flowchart LR
    Client["Équipe IT Pyrenex\n(curl / Swagger / Client HTTP)"] -->|"HTTP :8000"| MW["LoggingMiddleware (Loguru)\nX-Request-ID, endpoint, latence"]
    MW --> API["FastAPI Service (v0.1.0)"]
    API -->|"GET /health"| Health["Liveness check\n{status: ok}"]
    API -->|"GET /info"| Meta["Métadonnées modèle\npyrenex_risk_v2.json"]
    API -->|"POST /predict\n(Pydantic LoanApplication)"| Model["Pipeline scikit-learn\npyrenex_risk_v2.joblib"]
    MW -.->|"JSON sans PII"| Logs["logs/api.log\n(rotation 10 MB)"]
```

---

## Démarrage

```bash
docker build -t pyrenex-risk-api:v0.1.0 .
docker run -d --name pyrenex-api -p 8000:8000 pyrenex-risk-api:v0.1.0
curl http://localhost:8000/health
```

Swagger UI : `http://localhost:8000/docs` — vérifier `docker ps` (`(healthy)` en < 60 s).

---

## Exemple `curl /predict`

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "loan_amnt": 7600,
    "installment": 250.22,
    "int_rate": 11.39,
    "annual_inc": 72500,
    "dti": 13.12,
    "delinq_2yrs": 1,
    "fico_range_low": 725,
    "revol_util": 48.0,
    "term": "36 months",
    "grade": "B",
    "emp_length": "3 years",
    "home_ownership": "MORTGAGE",
    "verification_status": "Verified",
    "purpose": "debt_consolidation"
  }'
```

---

## Versionning

- `GET /info` (`curl http://localhost:8000/info`) expose dynamiquement `api_version` (`0.1.0`) et la version du modèle (`model_version`: `v2.0.0`) lue depuis [models/pyrenex_risk_v2.json](./models/pyrenex_risk_v2.json) (`created_at`, `sklearn_version`, `dataset_sha256`, `metrics_holdout`).
- Le modèle `.joblib` et son `.json` sont figés et commités dans `models/` pour garantir la reproductibilité du build Docker.
- Le tag Git `v0.1.0-api` sur `main` identifie cette release prête pour l'intégration M5.

---

## Préparation M5

1. **CI/CD** : automatiser `pytest -v`, le build Docker et le push vers un registry (GitHub Actions) sur chaque tag.
2. **Découplage modèle / image** : sortir le `.joblib` de l'image pour le monter en volume ou le charger depuis un stockage objet.
3. **Sécurité** : remplacer le `HTTPBearer` pré-câblé par une vraie validation JWT/OAuth et restreindre les origines CORS à la prod.
4. **Observabilité** : envoyer les logs JSON Loguru (`request_id`, `endpoint`, `latency_ms`) vers un agrégateur (Loki/ELK) et exposer des métriques Prometheus.
5. **Monitoring ML** : ajouter la détection de data drift et de dégradation des prédictions en production.

---

## Preuves (à la place d'une démo)

Colle ici, sous chaque titre, ce que tu obtiens sans travail supplémentaire.
La doc de ton service (schéma Mermaid, démarrage en 3 commandes, exemple
`curl`, versionning, préparation M5) s'écrit dans ce même README, au-dessus de
cette section.

### 1. Sortie de `pytest -v`

```text
(colle la sortie ici)
```

### 2. Un `curl` sur `/predict` avec sa réponse

```text
(colle la commande et la réponse JSON ici)
```

### 3. Extrait de `logs/api.log` (5 à 10 lignes)

```text
(colle ici le résultat de : tail -n 8 logs/api.log)
```

---

## Bloqué·e ?

1. **Swagger** : ouvre `http://localhost:8000/docs`, souvent le plus rapide pour déboguer.
2. **Logs** : lis `logs/api.log` pour repérer les exceptions.
3. **Tests en local d'abord, Docker ensuite** : si `pytest` est rouge en local, inutile de tester Docker.
4. **`docker logs <container>`** : voir ce que le conteneur raconte au démarrage.
5. Mini-cours dédiés dans [`./ressources/`](./ressources/).
6. Demande de l'aide, **à l'oral ou par écrit** dans le fil Discord du brief : les deux se valent. Par écrit, colle la commande lancée et le message d'erreur complet. N'attends pas 30 min sur le même problème.
