# Immagine del server MCP (servizio `mcp`) e dell'ingestion (servizio `ingestion`, stessa immagine).
# Contesto di build = radice del repository (servono contratti/, rag/ e strumenti/):
#   docker build -f strumenti/Dockerfile .
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

# torch nella versione CPU (la build predefinita porta CUDA e pesa GB in più: il portatile non ha GPU).
# Va per primo e da solo: il livello si riusa finché non cambia questa riga. L'indice PyTorch ha
# anche le dipendenze di torch (sympy, networkx, jinja2, ...).
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.15.0

# Dal modulo RAG servono solo il pacchetto e i dati versionati (rag/dati): non test, README né rag/indice.
# L'indice pronto (rag/indice) NON è nell'immagine: il compose lo monta, così dopo un'ingestion basta `up`.
# Installazione editable: `rag_fvg` legge rag/dati/ con percorsi relativi al sorgente
# (rag/src/rag_fvg/..., parents[2] / "dati") e l'ingestion calcola la radice (/app) dalla posizione del sorgente.
COPY contratti/ ./contratti/
COPY rag/pyproject.toml ./rag/pyproject.toml
COPY rag/src/ ./rag/src/
COPY rag/dati/ ./rag/dati/
COPY strumenti/ ./strumenti/
RUN pip install --no-cache-dir ./contratti -e ./rag ./strumenti

EXPOSE 8002
CMD ["strumenti-fvg"]
