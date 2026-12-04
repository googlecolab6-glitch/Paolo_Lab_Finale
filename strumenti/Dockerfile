# Contesto di build = radice del repository (serve anche il pacchetto `contratti`):
#   docker build -f strumenti/Dockerfile .
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

# Solo i due pacchetti che servono, non tutto il repository.
COPY contratti/ ./contratti/
COPY strumenti/ ./strumenti/
RUN pip install --no-cache-dir ./contratti ./strumenti

EXPOSE 8002
CMD ["strumenti-fvg"]
