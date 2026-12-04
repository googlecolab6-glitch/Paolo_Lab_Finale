FROM python:3.12-slim
WORKDIR /app
# Il contesto di build è la radice del repository
COPY contratti ./contratti
RUN pip install --no-cache-dir "./contratti[finto]"
EXPOSE 8001
CMD ["uvicorn", "contratti_fvg.agente_finto:app", "--host", "0.0.0.0", "--port", "8001"]
