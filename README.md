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
============================= test session starts ==============================
platform linux -- Python 3.11.18, pytest-8.3.4, pluggy-1.7.0 -- /home/tarek/formation/M1-B2-scoring-api-tarek/.venv/bin/python
cachedir: .pytest_cache
rootdir: /home/tarek/formation/M1-B2-scoring-api-tarek
plugins: anyio-4.6.2.post1
collecting ... 
collected 7 items                                                              

tests/test_model_contract.py::test_model_contract PASSED                 [ 14%]
tests/test_api.py::test_health_returns_ok PASSED                         [ 28%]
tests/test_api.py::test_predict_valid_payload PASSED                     [ 42%]
tests/test_api.py::test_predict_missing_field_returns_422 PASSED         [ 57%]
tests/test_api.py::test_predict_wrong_type_returns_422 PASSED            [ 71%]
tests/test_api.py::test_info_return_metadata PASSED                      [ 85%]
tests/test_api.py::test_predict_out_of_bounds_returns_422 PASSED         [100%]

============================== 7 passed in 1.69s ===============================
```

### 2. Un `curl` sur `/predict` avec sa réponse

```text
$ curl -s -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"loan_amnt": 7600, "installment": 250.22, "int_rate": 11.39, "annual_inc": 72500, "dti": 13.12, "delinq_2yrs": 1, "fico_range_low": 725, "revol_util": 48.0, "term": "36 months", "grade": "B", "emp_length": "3 years", "home_ownership": "MORTGAGE", "verification_status": "Verified", "purpose": "debt_consolidation"}'

{"prediction":0,"probability":0.22071314843454132,"model_version":"v2.0.0","request_id":"1160a9fd-7e63-45f8-9b45-6d24bdc69fdf"}
```

### 3. Extrait de `logs/api.log` (5 à 10 lignes)

```text
{"text": "2026-12-08 15:34:23.692 | WARNING  | app.middleware:dispatch:51 - POST /predict 422 0.34ms\n", "record": {"elapsed": {"repr": "0:00:01.717555", "seconds": 1.717555}, "exception": null, "extra": {"request_id": "4835bde4-4b6d-4900-82f5-38dd24dbb2f3", "method": "POST", "path": "/predict", "endpoint": "/predict", "endpoint_count": 4, "status": 422, "latency_ms": 0.34}, "file": {"name": "middleware.py", "path": "/home/tarek/formation/M1-B2-scoring-api-tarek/app/middleware.py"}, "function": "dispatch", "level": {"icon": "⚠️", "name": "WARNING", "no": 30}, "line": 51, "message": "POST /predict 422 0.34ms", "module": "middleware", "name": "app.middleware", "process": {"id": 28, "name": "MainProcess"}, "thread": {"id": 125728574133952, "name": "Thread-31 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 15:34:23.692552+01:00", "timestamp": 1796740463.692552}}}
{"text": "2026-12-08 15:34:23.693 | INFO     | app.main:lifespan:64 - Model released\n", "record": {"elapsed": {"repr": "0:00:01.718762", "seconds": 1.718762}, "exception": null, "extra": {}, "file": {"name": "main.py", "path": "/home/tarek/formation/M1-B2-scoring-api-tarek/app/main.py"}, "function": "lifespan", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 64, "message": "Model released", "module": "main", "name": "app.main", "process": {"id": 28, "name": "MainProcess"}, "thread": {"id": 125728574133952, "name": "Thread-31 (run_blocking_portal)"}, "time": {"repr": "2026-12-08 15:34:23.693759+01:00", "timestamp": 1796740463.693759}}}
{"text": "2026-12-08 15:34:32.318 | INFO     | app.main:lifespan:57 - Model loaded: pyrenex_risk_v2 v2.0.0\n", "record": {"elapsed": {"repr": "0:00:00.841677", "seconds": 0.841677}, "exception": null, "extra": {"name": "pyrenex_risk_v2", "version": "v2.0.0"}, "file": {"name": "main.py", "path": "/home/tarek/formation/M1-B2-scoring-api-tarek/app/main.py"}, "function": "lifespan", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 57, "message": "Model loaded: pyrenex_risk_v2 v2.0.0", "module": "main", "name": "app.main", "process": {"id": 23, "name": "MainProcess"}, "thread": {"id": 124660510689088, "name": "MainThread"}, "time": {"repr": "2026-12-08 15:34:32.318808+01:00", "timestamp": 1796740472.318808}}}
{"text": "2026-12-08 15:35:07.229 | INFO     | app.main:lifespan:57 - Model loaded: pyrenex_risk_v2 v2.0.0\n", "record": {"elapsed": {"repr": "0:00:00.803786", "seconds": 0.803786}, "exception": null, "extra": {"name": "pyrenex_risk_v2", "version": "v2.0.0"}, "file": {"name": "main.py", "path": "/home/tarek/formation/M1-B2-scoring-api-tarek/app/main.py"}, "function": "lifespan", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 57, "message": "Model loaded: pyrenex_risk_v2 v2.0.0", "module": "main", "name": "app.main", "process": {"id": 25, "name": "MainProcess"}, "thread": {"id": 136401427515200, "name": "MainThread"}, "time": {"repr": "2026-12-08 15:35:07.229693+01:00", "timestamp": 1796740507.229693}}}
{"text": "2026-12-08 15:35:07.411 | INFO     | app.middleware:dispatch:51 - GET /health 200 0.43ms\n", "record": {"elapsed": {"repr": "0:00:00.985951", "seconds": 0.985951}, "exception": null, "extra": {"request_id": "dcc2cb77-5168-46d9-b1e9-b93cdc346003", "method": "GET", "path": "/health", "endpoint": "/health", "endpoint_count": 1, "status": 200, "latency_ms": 0.43}, "file": {"name": "middleware.py", "path": "/home/tarek/formation/M1-B2-scoring-api-tarek/app/middleware.py"}, "function": "dispatch", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 51, "message": "GET /health 200 0.43ms", "module": "middleware", "name": "app.middleware", "process": {"id": 25, "name": "MainProcess"}, "thread": {"id": 136401427515200, "name": "MainThread"}, "time": {"repr": "2026-12-08 15:35:07.411858+01:00", "timestamp": 1796740507.411858}}}
{"text": "2026-12-08 15:35:07.480 | INFO     | app.main:predict:138 - Prediction served (v2.0.0)\n", "record": {"elapsed": {"repr": "0:00:01.054603", "seconds": 1.054603}, "exception": null, "extra": {"request_id": "1160a9fd-7e63-45f8-9b45-6d24bdc69fdf", "model_version": "v2.0.0"}, "file": {"name": "main.py", "path": "/home/tarek/formation/M1-B2-scoring-api-tarek/app/main.py"}, "function": "predict", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 138, "message": "Prediction served (v2.0.0)", "module": "main", "name": "app.main", "process": {"id": 25, "name": "MainProcess"}, "thread": {"id": 136401427515200, "name": "MainThread"}, "time": {"repr": "2026-12-08 15:35:07.480510+01:00", "timestamp": 1796740507.48051}}}
{"text": "2026-12-08 15:35:07.481 | INFO     | app.middleware:dispatch:51 - POST /predict 200 61.23ms\n", "record": {"elapsed": {"repr": "0:00:01.055231", "seconds": 1.055231}, "exception": null, "extra": {"request_id": "1160a9fd-7e63-45f8-9b45-6d24bdc69fdf", "method": "POST", "path": "/predict", "endpoint": "/predict", "endpoint_count": 1, "status": 200, "latency_ms": 61.23}, "file": {"name": "middleware.py", "path": "/home/tarek/formation/M1-B2-scoring-api-tarek/app/middleware.py"}, "function": "dispatch", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 51, "message": "POST /predict 200 61.23ms", "module": "middleware", "name": "app.middleware", "process": {"id": 25, "name": "MainProcess"}, "thread": {"id": 136401427515200, "name": "MainThread"}, "time": {"repr": "2026-12-08 15:35:07.481138+01:00", "timestamp": 1796740507.481138}}}
{"text": "2026-12-08 15:35:07.682 | INFO     | app.main:lifespan:64 - Model released\n", "record": {"elapsed": {"repr": "0:00:01.256627", "seconds": 1.256627}, "exception": null, "extra": {}, "file": {"name": "main.py", "path": "/home/tarek/formation/M1-B2-scoring-api-tarek/app/main.py"}, "function": "lifespan", "level": {"icon": "ℹ️", "name": "INFO", "no": 20}, "line": 64, "message": "Model released", "module": "main", "name": "app.main", "process": {"id": 25, "name": "MainProcess"}, "thread": {"id": 136401427515200, "name": "MainThread"}, "time": {"repr": "2026-12-08 15:35:07.682534+01:00", "timestamp": 1796740507.682534}}}
```

---

## Bloqué·e ?

1. **Swagger** : ouvre `http://localhost:8000/docs`, souvent le plus rapide pour déboguer.
2. **Logs** : lis `logs/api.log` pour repérer les exceptions.
3. **Tests en local d'abord, Docker ensuite** : si `pytest` est rouge en local, inutile de tester Docker.
4. **`docker logs <container>`** : voir ce que le conteneur raconte au démarrage.
5. Mini-cours dédiés dans [`./ressources/`](./ressources/).
6. Demande de l'aide, **à l'oral ou par écrit** dans le fil Discord du brief : les deux se valent. Par écrit, colle la commande lancée et le message d'erreur complet. N'attends pas 30 min sur le même problème.
