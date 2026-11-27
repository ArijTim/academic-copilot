# Image Docker du backend : Python 3.11 léger + dépendances + code.
FROM python:3.11-slim

# Pas de fichiers .pyc, logs affichés immédiatement.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# On installe d'abord les dépendances : Docker met cette étape en cache
# tant que requirements.txt ne change pas → constructions plus rapides.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data

# Sécurité : le serveur ne tourne pas en « root » (administrateur du conteneur).
RUN useradd --create-home --uid 1000 appuser && mkdir -p storage && chown -R appuser /app
USER appuser

# Render fournit le port dans la variable PORT (8000 par défaut en local).
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
