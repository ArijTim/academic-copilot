# 🎓 Academic Copilot — Guide de création complet

> Un assistant conversationnel qui répond aux questions des étudiants **à partir de documents universitaires** (cours, polycopiés, règlements…) en citant ses sources.
>
> Ce guide est écrit pour une personne débutante. Lisez-le dans l'ordre : chaque partie s'appuie sur la précédente.

---

## Sommaire

1. [Ce que l'on construit](#1-ce-que-lon-construit)
2. [Comprendre le RAG (le cœur du projet)](#2-comprendre-le-rag-le-cœur-du-projet)
3. [Les outils, un par un](#3-les-outils-un-par-un)
4. [Architecture du projet](#4-architecture-du-projet)
5. [Étape par étape : du premier fichier à l'application qui tourne](#5-étape-par-étape)
6. [Tester](#6-tester)
7. [Mettre en ligne (hébergement)](#7-mettre-en-ligne-hébergement)
8. [Pour aller plus loin](#8-pour-aller-plus-loin)
9. [Glossaire](#9-glossaire)

---

## 1. Ce que l'on construit

```
┌──────────────┐   question    ┌──────────────────┐   recherche   ┌──────────────┐
│  Interface   │ ────────────▶ │   API FastAPI    │ ────────────▶ │ Base         │
│  React       │               │  (Python)        │               │ vectorielle  │
│  (navigateur)│ ◀──────────── │  + LangChain     │ ◀──────────── │ FAISS        │
└──────────────┘ réponse +     └────────┬─────────┘   passages    └──────────────┘
                 sources                │ prompt + passages
                                        ▼
                                 ┌──────────────┐
                                 │  Gemini API  │  (le modèle de langage, gratuit)
                                 └──────────────┘
```

**Fonctionnalités :**

| Fonction | Description |
|---|---|
| 📄 Import de documents | L'étudiant·e (ou l'admin) dépose des PDF, `.txt` ou `.md`. |
| 💬 Chat | On pose une question en langage naturel. |
| 🔎 Réponses sourcées | Chaque réponse cite `[1]`, `[2]`… avec le nom du fichier et la page. |
| 🧩 Templates de prompts | Modes réutilisables : *Répondre*, *Expliquer simplement*, *Résumer*, *Générer un quiz*. |
| 🌐 API REST | Tout est accessible par HTTP, documenté automatiquement sur `/docs`. |
| 🧪 Mode démo | Sans clé Gemini, l'app fonctionne quand même (réponses simulées) pour développer gratuitement. |

---

## 2. Comprendre le RAG (le cœur du projet)

**RAG = Retrieval-Augmented Generation** (« génération augmentée par la recherche »).

Un modèle comme Gemini ne connaît pas *vos* cours. Plutôt que de le réentraîner (cher et compliqué), on lui **donne les bons extraits au moment de la question**. C'est comme un examen « à livre ouvert » : on cherche d'abord les bonnes pages, puis on rédige la réponse.

Le pipeline se fait en **deux phases** :

### Phase A — Indexation (une fois par document)

1. **Chargement** : on lit le PDF page par page (`pypdf`). On garde le nom du fichier et le numéro de page → ce seront nos *références*.
2. **Découpage (chunking)** : on coupe le texte en morceaux d'environ 1 000 caractères, avec 150 caractères de chevauchement pour ne pas couper une idée en deux.
3. **Embeddings** : chaque morceau est transformé en un **vecteur** (une liste de 768 nombres) qui représente son *sens*. Deux textes au sens proche ont des vecteurs proches.
4. **Stockage** : les vecteurs sont rangés dans une **base vectorielle** (ici FAISS), qui sait retrouver très vite les vecteurs les plus proches.

### Phase B — Question (à chaque message)

1. La question est elle aussi transformée en vecteur.
2. **Retrieval** : FAISS renvoie les 4 morceaux les plus proches.
3. **Prompt** : on construit un message pour le modèle : *« Voici des extraits numérotés [1]…[4]. Réponds à la question en t'appuyant uniquement sur eux et cite tes sources. »*
4. **Génération** : le modèle répond ; on renvoie la réponse **et** la liste des sources à l'interface.

> 💡 Pourquoi c'est bien : les réponses sont **vérifiables** (on voit d'où elles viennent), on limite les *hallucinations*, et ajouter un document ne demande aucun réentraînement.

---

## 3. Les outils, un par un

Pour chaque outil : **ce que c'est**, **pourquoi on l'utilise ici**, et **les commandes à connaître**.

### 🐍 Python 3.11

- **C'est quoi ?** Le langage du backend, très utilisé en IA.
- **Pourquoi 3.11 ?** Votre PC a aussi Python 3.14, mais certaines bibliothèques d'IA (comme FAISS) n'ont pas encore de version prête pour 3.14. La 3.11 est stable et compatible avec tout.
- **Commandes :**
  ```powershell
  py -3.11 --version
  ```

### ⚡ uv (gestionnaire d'environnements Python)

- **C'est quoi ?** Un outil ultra-rapide qui crée un **environnement virtuel** (`.venv`) : un dossier isolé où l'on installe les bibliothèques du projet sans polluer le reste de l'ordinateur.
- **Commandes :**
  ```powershell
  uv venv --python 3.11                     # crée .venv
  uv pip install -r requirements-dev.txt    # installe les bibliothèques (+ outils de test)
  uv run uvicorn app.main:app --reload      # « uv run » utilise .venv sans l'activer
  ```
  > Pourquoi `uv run` ? Sous Windows, PowerShell bloque souvent le script `.venv\Scripts\activate` (« l'exécution de scripts est désactivée »). `uv run` évite ce problème. Si vous préférez activer l'environnement, autorisez une fois les scripts : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 🚀 FastAPI

- **C'est quoi ?** Un framework Python pour créer des **API REST** : des « adresses » (`/api/chat`, `/api/documents`…) que l'interface appelle en HTTP.
- **Pourquoi ?** Moderne, rapide, il valide automatiquement les données (grâce à **Pydantic**) et génère une **documentation interactive** sur `http://localhost:8000/docs`.
- **Exemple minimal :**
  ```python
  from fastapi import FastAPI
  app = FastAPI()

  @app.get("/health")
  def health():
      return {"status": "ok"}
  ```
- **Lancer le serveur :** `uv run uvicorn app.main:app --reload` (`--reload` redémarre à chaque modification).

### 🔗 LangChain

- **C'est quoi ?** Une boîte à outils pour construire des applications avec des modèles de langage. Elle fournit des briques prêtes : chargeurs de documents, découpeurs de texte, connecteurs vers Gemini, bases vectorielles, templates de prompts.
- **Les paquets utilisés :**
  | Paquet | Rôle |
  |---|---|
  | `langchain-core` | Les briques de base : `Document`, `ChatPromptTemplate`… |
  | `langchain-google-genai` | `ChatGoogleGenerativeAI` (le modèle) et `GoogleGenerativeAIEmbeddings` |
  | `langchain-text-splitters` | `RecursiveCharacterTextSplitter` (le découpage) |
  | `langchain-community` | `FAISS` (la base vectorielle) et des chargeurs |
- **Exemple :**
  ```python
  from langchain_core.prompts import ChatPromptTemplate
  prompt = ChatPromptTemplate.from_messages([
      ("system", "Tu es un assistant universitaire."),
      ("human", "{question}"),
  ])
  ```

### 🤖 Google Gemini API (gratuite)

- **C'est quoi ?** Le service de Google qui donne accès aux modèles Gemini. On l'utilise pour **deux** choses : les *embeddings* (`gemini-embedding-001`) et les *réponses* (`gemini-3.5-flash`).
- **Pourquoi Gemini ?** Il propose une **offre gratuite** sans carte bancaire, largement suffisante pour un projet étudiant.
- **La clé API** : un mot de passe secret qui identifie votre compte.
  1. Allez sur <https://aistudio.google.com/apikey> et connectez-vous avec un compte Google.
  2. Aucun moyen de paiement n'est nécessaire pour l'offre gratuite.
  3. Créez une clé dans **API keys** et copiez-la.
  4. Collez-la dans `backend/.env` : `GEMINI_API_KEY=...`
- **Limites de l'offre gratuite** : un nombre de requêtes par minute et par jour (consultables dans AI Studio). Si vous les dépassez, l'interface affiche « Quota gratuit Gemini atteint » : patientez une minute. En contrepartie, Google peut utiliser les données envoyées pour améliorer ses produits : n'importez pas de documents confidentiels.
- **Modèles** : Google renouvelle régulièrement ses modèles. Si l'interface affiche « Modèle Gemini introuvable », choisissez un modèle actuel sur <https://ai.google.dev/gemini-api/docs/models> et changez `CHAT_MODEL` dans `backend/.env`.
- ⚠️ **Ne publiez jamais votre clé** (ni sur GitHub, ni dans une capture d'écran). Le fichier `.env` est exclu de Git grâce au `.gitignore`.
- **Pas encore de clé ?** Laissez la ligne vide : l'application passe en **mode démo** (embeddings et réponses simulés). Parfait pour développer et tester gratuitement.

### 🗂️ FAISS

- **C'est quoi ?** Une bibliothèque de Meta qui stocke des vecteurs et retrouve les plus proches en quelques millisecondes.
- **Pourquoi ?** Elle tourne localement, sans serveur à installer, et LangChain sait la sauvegarder dans un dossier (`backend/storage/`).

### 📄 pypdf

- Lit le texte des PDF page par page. (Les PDF scannés — des images — demanderaient de l'OCR, voir partie 8.)

### ⚛️ React + Vite

- **React** : la bibliothèque JavaScript la plus utilisée pour construire des interfaces. On découpe l'écran en **composants** (`ChatWindow`, `Sidebar`, `Message`…).
- **Vite** : l'outil qui lance le serveur de développement (rechargement instantané) et produit la version finale optimisée.
- **Node.js / npm** (déjà installés chez vous) : Node exécute les outils JavaScript, npm installe les bibliothèques.
- **Commandes :**
  ```powershell
  npm install        # installe les dépendances (une fois)
  npm run dev        # lance l'interface sur http://localhost:5173
  npm run build      # produit la version de production dans dist/
  ```

### 🧪 pytest

- L'outil de tests Python. Nos tests tournent **en mode démo**, donc sans clé et sans frais.
  ```powershell
  uv run pytest -v
  ```

### 🌿 Git & GitHub

- **Git** : enregistre l'historique de votre code (chaque « commit » est une photo du projet). On peut revenir en arrière à tout moment.
- **GitHub** : site qui héberge votre dépôt Git en ligne. Indispensable pour l'hébergement et pour votre portfolio.
- **Commandes essentielles :**
  ```powershell
  git status                     # qu'est-ce qui a changé ?
  git add .                      # préparer les changements
  git commit -m "feat: ..."      # enregistrer une étape
  git push                       # envoyer sur GitHub
  ```
- **Convention de messages** (*Conventional Commits*) : `feat:` nouvelle fonction, `fix:` correction, `docs:` documentation, `test:` tests, `chore:` maintenance.

### 🐳 Docker

- **C'est quoi ?** Il emballe l'application et tout ce dont elle a besoin dans une **image**. « Ça marche chez moi » devient « ça marche partout ». Render peut construire l'image directement depuis GitHub.

### ⚙️ GitHub Actions (CI)

- À chaque `git push`, GitHub lance automatiquement les tests et la compilation du frontend. Si quelque chose casse, vous le voyez tout de suite (✅ ou ❌ sur GitHub).

### ☁️ Render & Vercel (hébergement)

- **Render** héberge le **backend** Python (offre gratuite).
- **Vercel** héberge le **frontend** React (offre gratuite, très simple).

### 🧠 Claude Code (votre copilote de développement)

- C'est l'assistant qui vous guide en ce moment. Bonnes pratiques :
  - Demandez une chose précise à la fois (« ajoute un bouton pour supprimer un document »).
  - Demandez **pourquoi** : « explique-moi ce fichier ligne par ligne ».
  - Relisez toujours le code proposé : c'est vous qui en êtes responsable.
  - Les *skills* installés (`code-review`, `find-bugs`, `commit`, `security-review`…) sont utilisés automatiquement quand ils conviennent.

---

## 4. Architecture du projet

```
academic-copilot/
├── GUIDE.md                  ← ce guide
├── README.md                 ← présentation courte du projet
├── .gitignore
├── .github/workflows/ci.yml  ← tests automatiques
├── render.yaml               ← configuration d'hébergement du backend
│
├── backend/                  ← API Python
│   ├── app/
│   │   ├── main.py           ← création de l'app FastAPI, CORS, routes
│   │   ├── config.py         ← lecture des réglages (.env)
│   │   ├── schemas.py        ← formes des données échangées (Pydantic)
│   │   ├── prompts.py        ← templates de prompts réutilisables
│   │   ├── api/
│   │   │   ├── routes.py     ← toutes les routes /api/...
│   │   │   └── deps.py       ← accès à l'index et au pipeline partagés
│   │   └── rag/
│   │       ├── loader.py     ← lecture des fichiers + découpage
│   │       ├── providers.py  ← Gemini ou mode démo
│   │       ├── vectorstore.py← index FAISS (ajout, recherche, sauvegarde)
│   │       └── pipeline.py   ← la chaîne RAG complète
│   ├── data/sample/          ← documents d'exemple indexés au démarrage
│   ├── tests/                ← tests pytest
│   ├── requirements.txt      ← dépendances de production
│   ├── requirements-dev.txt  ← + outils de test
│   ├── Dockerfile
│   └── .env.example
│
└── frontend/                 ← interface React
    ├── src/
    │   ├── main.jsx          ← point d'entrée
    │   ├── App.jsx           ← état global de l'application
    │   ├── api.js            ← appels HTTP vers le backend
    │   ├── styles.css        ← tout le design (couleurs en variables)
    │   └── components/       ← Sidebar, ModeSelector, ChatWindow, Message, Composer, Icons
    ├── package.json
    ├── vercel.json
    └── .env.example
```

**Pourquoi ce découpage ?** Chaque fichier a **une seule responsabilité**. Pour changer de modèle, on touche `providers.py` ; pour changer les prompts, `prompts.py` ; pour changer l'interface, `frontend/`. C'est ce qu'on appelle la *séparation des responsabilités*.

### Les routes de l'API

| Méthode | Route | Rôle |
|---|---|---|
| `GET` | `/api/health` | L'API est-elle en vie ? Mode démo ou Gemini ? |
| `GET` | `/api/prompts` | Liste des templates disponibles |
| `GET` | `/api/documents` | Liste des documents indexés |
| `POST` | `/api/documents` | Importer un fichier (PDF, TXT, MD) · protégé par `ADMIN_TOKEN` |
| `DELETE` | `/api/documents/{id}` | Supprimer un document · protégé par `ADMIN_TOKEN` |
| `POST` | `/api/chat` | Poser une question → réponse + sources |

---

## 5. Étape par étape

### Étape 0 — Ouvrir le projet

Ouvrez le dossier `academic-copilot` dans VS Code (`Fichier → Ouvrir le dossier`), puis un terminal (`Terminal → Nouveau terminal`).

Extensions VS Code recommandées : **Python**, **Pylance**, **ES7+ React snippets**, **Prettier**.

### Étape 1 — Lancer le backend

```powershell
cd backend
uv venv --python 3.11
uv pip install -r requirements-dev.txt
copy .env.example .env       # puis ouvrez .env et collez votre clé (optionnel)
uv run uvicorn app.main:app --reload --port 8000
```

> Sans clé, l'en-tête de l'interface affiche **Mode démo**. Avec une clé valide, le pied de la bibliothèque affiche **Gemini · gemini-3.5-flash**. Si la clé est refusée ou le quota atteint, le terminal affiche un avertissement `Impossible d'indexer …`.

> ⚠️ **Windows et chemins trop longs** : si l'installation ou le lancement affiche `DLL load failed … Nom de fichier ou extension trop long`, placez le projet dans un dossier court (par ex. `C:\dev\academic-copilot`). Windows limite par défaut les chemins à 260 caractères.

Ouvrez <http://localhost:8000/docs> : vous voyez toutes les routes et pouvez les essayer depuis le navigateur (« Try it out »).

### Étape 2 — Lancer le frontend

Dans un **deuxième** terminal :

```powershell
cd frontend
npm install
npm run dev
```

Ouvrez <http://localhost:5173>. Importez un PDF de cours, choisissez un mode et posez une question.

### Étape 3 — Lire le code dans cet ordre

1. `backend/app/config.py` — les réglages.
2. `backend/app/rag/loader.py` — chargement et découpage.
3. `backend/app/rag/vectorstore.py` — l'index FAISS.
4. `backend/app/prompts.py` — les templates.
5. `backend/app/rag/pipeline.py` — tout est assemblé ici.
6. `backend/app/api/*.py` puis `main.py` — l'exposition en HTTP.
7. `frontend/src/api.js` puis `App.jsx` — l'interface.

Chaque fichier contient des commentaires en français qui expliquent les points importants.

---

## 6. Tester

```powershell
cd backend
uv run pytest -v
```

Les tests vérifient : le découpage des documents, l'indexation et la recherche, la présence des sources dans les réponses, les routes de l'API et le refus des fichiers non supportés.

---

## 7. Mettre en ligne (hébergement)

> Ces étapes créent des comptes et publient votre code : c'est **vous** qui cliquez. Je vous indique exactement quoi faire.

### 7.1 Publier le code sur GitHub

1. Créez un compte sur <https://github.com> si besoin.
2. Cliquez **New repository** → nom `academic-copilot` → **Public** ou **Private** → *ne cochez rien d'autre* → **Create**.
3. Dans le terminal, à la racine du projet :
   ```powershell
   # Une seule fois par ordinateur : votre identité Git
   git config --global user.name "Votre Nom"
   git config --global user.email "votre-email@exemple.com"

   # Premier enregistrement (commit) — à faire si ce n'est pas déjà fait
   git init -b main
   git add .
   git commit -m "feat: première version d'Academic Copilot"

   # Relier au dépôt GitHub et envoyer
   git remote add origin https://github.com/<votre-pseudo>/academic-copilot.git
   git branch -M main
   git push -u origin main
   ```
4. Onglet **Actions** du dépôt : la CI se lance et doit passer au vert ✅.

### 7.2 Backend sur Render

1. Créez un compte sur <https://render.com> (connexion avec GitHub).
2. **New → Blueprint** → choisissez votre dépôt. Render lit `render.yaml` et prépare le service `academic-copilot-api`.
3. Quand il demande les variables d'environnement :
   - `GEMINI_API_KEY` = votre clé Gemini gratuite (laisser vide = mode démo)
   - `ADMIN_TOKEN` est généré automatiquement par Render : copiez-le depuis l'onglet **Environment**. Dans l'interface, il vous sera demandé (champ « Code administrateur ») pour importer ou supprimer des documents. Sans lui, n'importe quel visiteur pourrait vider votre bibliothèque.
   - `CORS_ORIGINS` = l'adresse de votre frontend Vercel (vous la saurez à l'étape 7.3 ; mettez `*` en attendant puis corrigez).
4. Attendez le déploiement puis ouvrez `https://<votre-service>.onrender.com/api/health`.

> ⚠️ **Limite de l'offre gratuite** : le disque de Render est *éphémère* et le service s'endort après 15 min d'inactivité (premier appel lent, ~30 s). Les documents importés **sont perdus au redémarrage**. Les documents placés dans `backend/data/sample/` sont, eux, **réindexés automatiquement à chaque démarrage** : mettez-y vos cours « officiels ». Pour une persistance réelle, voir partie 8.

### 7.3 Frontend sur Vercel

1. Créez un compte sur <https://vercel.com> (connexion avec GitHub).
2. **Add New → Project** → importez `academic-copilot`.
3. **Root Directory** : `frontend`. Le *framework preset* **Vite** est détecté.
4. **Environment Variables** : `VITE_API_URL` = `https://<votre-service>.onrender.com`
5. **Deploy**. Vous obtenez une adresse `https://academic-copilot-xxx.vercel.app`.
6. Retournez sur Render et mettez cette adresse dans `CORS_ORIGINS`.

🎉 Votre application est en ligne.

---

## 8. Pour aller plus loin

| Idée | Comment |
|---|---|
| Persistance réelle | Base vectorielle gérée (Pinecone, Qdrant Cloud) ou PostgreSQL + `pgvector` (Supabase). |
| Historique de conversation | Envoyer les derniers messages dans le prompt. |
| Streaming | Afficher la réponse mot par mot (`StreamingResponse` + `chain.astream`). |
| Comptes utilisateurs | Authentification (Supabase Auth, Clerk). |
| PDF scannés | OCR avec `pytesseract`. |
| Évaluation | Jeu de questions/réponses de référence + mesure de qualité (RAGAS). |
| TypeScript | Typer le frontend pour éviter des bugs. |

---

## 9. Glossaire

| Terme | Définition simple |
|---|---|
| **API** | Une « porte d'entrée » qu'un programme expose pour que d'autres l'utilisent. |
| **REST** | Une façon d'organiser une API avec des URL et des verbes HTTP (`GET`, `POST`, `DELETE`). |
| **Endpoint / route** | Une adresse précise de l'API, ex. `/api/chat`. |
| **LLM** | *Large Language Model*, un modèle de langage comme Gemini. |
| **Prompt** | Le texte d'instructions envoyé au modèle. |
| **Template de prompt** | Un prompt avec des trous (`{question}`, `{context}`) remplis à chaque appel. |
| **Embedding** | Un vecteur de nombres qui représente le sens d'un texte. |
| **Chunk** | Un morceau de document. |
| **Base vectorielle** | Une base qui retrouve les vecteurs les plus proches d'une requête. |
| **Hallucination** | Quand un modèle invente une information. Le RAG la limite. |
| **CORS** | Règle de sécurité du navigateur : le backend doit autoriser l'adresse du frontend. |
| **Variable d'environnement** | Un réglage (comme la clé API) stocké hors du code, dans `.env`. |
| **CI** | *Continuous Integration*, tests lancés automatiquement à chaque envoi de code. |
