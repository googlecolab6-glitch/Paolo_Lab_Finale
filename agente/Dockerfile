# Contesto di build: la radice del repository (serve anche contratti/).
FROM python:3.12-slim
WORKDIR /app
COPY contratti/ contratti/
COPY agente/ agente/
RUN pip install --no-cache-dir ./contratti ./agente
ENV PYTHONUNBUFFERED=1
EXPOSE 8001
CMD ["agente-fvg"]
