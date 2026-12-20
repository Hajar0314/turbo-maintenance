# Image : le code et les bibliothèques. Le modèle, les données, l'index et les secrets arrivent au lancement.
FROM python:3.11-slim

WORKDIR /app

# LightGBM a besoin de libgomp
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Les bibliothèques d'abord (lent, change rarement), le code ensuite (rapide, change souvent)
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY turboai ./turboai
COPY ui ./ui
COPY .streamlit ./.streamlit

ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    TURBOAI_MODELS_DIR=/app/models \
    TURBOAI_INDEX_DIR=/app/index \
    TURBOAI_CORPUS_DIR=/app/corpus \
    TURBOAI_FLEET_PATH=/app/data/flights.parquet \
    TURBOAI_LOGS_DIR=/app/logs

# Pas d'exécution en administrateur dans le conteneur
RUN useradd --create-home app && mkdir -p /app/index /app/logs && chown -R app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=6 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# 0.0.0.0 : dans un conteneur, 127.0.0.1 voudrait dire « ce conteneur seulement »
CMD ["uvicorn", "turboai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
