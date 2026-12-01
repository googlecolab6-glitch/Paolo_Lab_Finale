FROM python:3.12-slim
WORKDIR /app
# Il contesto di build è la radice del repository: serve per copiare anche contratti/
COPY contratti ./contratti
COPY app ./app
RUN pip install --no-cache-dir ./contratti ./app
EXPOSE 8000
CMD ["uvicorn", "--factory", "app_fvg.principale:crea_app", "--host", "0.0.0.0", "--port", "8000"]
