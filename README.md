# 🎓 Academic Copilot

Assistant universitaire basé sur l'IA : il répond aux questions des étudiants **à partir de documents de cours**, avec des **références cliquables** (fichier, page, extrait).

**Stack :** Python · FastAPI · LangChain · Google Gemini API (gratuite) · FAISS · React (Vite) · Docker · GitHub Actions

## Fonctionnalités

- 📄 Import de PDF, TXT et Markdown, puis indexation vectorielle (FAISS)
- 🔎 Pipeline RAG : recherche des passages pertinents → prompt → réponse sourcée `[1]`, `[2]`…
- 🧩 Templates de prompts réutilisables : Répondre, Expliquer simplement, Résumer, Générer un quiz
- 🎯 Recherche limitée à certains documents
- 🌐 API REST documentée automatiquement (`/docs`)
- 🧪 Mode démo sans clé Gemini (développement et tests gratuits)
- 🔒 Code administrateur pour l'import/suppression et limite de questions par minute
- 🌗 Interface moderne, thème sombre / clair, adaptée au mobile

## Démarrage rapide

```powershell
# Backend
cd backend
uv venv --python 3.11
uv pip install -r requirements-dev.txt
copy .env.example .env      # collez votre clé gratuite : https://aistudio.google.com/apikey
uv run uvicorn app.main:app --reload --port 8000
```

```powershell
# Frontend (second terminal)
cd frontend
npm install
npm run dev
```

Interface : <http://localhost:5173> · API : <http://localhost:8000/docs>

## Tests

```powershell
cd backend
uv run pytest -v
```

## API

| Méthode | Route | Description |
|---|---|---|
| GET | `/api/health` | État, mode démo, nombre de documents |
| GET | `/api/prompts` | Templates disponibles |
| GET | `/api/documents` | Documents indexés |
| POST | `/api/documents` | Importer un fichier (`multipart/form-data`, champ `file`) · en-tête `X-Admin-Token` si `ADMIN_TOKEN` est défini |
| DELETE | `/api/documents/{id}` | Supprimer un document · en-tête `X-Admin-Token` si `ADMIN_TOKEN` est défini |
| POST | `/api/chat` | `{question, template_id, document_ids?}` → `{answer, sources[]}` |

## Hébergement

Backend sur **Render** (`render.yaml`, Docker), frontend sur **Vercel** (dossier `frontend`, variable `VITE_API_URL`). Pas à pas détaillé dans [GUIDE.md](GUIDE.md#7-mettre-en-ligne-hébergement).

📘 Le guide complet, avec l'explication de chaque outil, est dans [GUIDE.md](GUIDE.md).
