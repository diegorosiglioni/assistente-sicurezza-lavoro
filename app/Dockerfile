# Servizio "app": API delle conversazioni + pagine dell'interfaccia, sulla porta 8000.
# Contesto di build: radice della repo (vedi docker-compose.yml), quindi i percorsi partono da app/.
FROM python:3.12-slim

WORKDIR /srv

# Prima le dipendenze: questo strato resta in cache finché requirements.txt non cambia.
COPY app/backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Poi il codice e le pagine statiche (i test non entrano nell'immagine).
COPY app/backend/app ./app
COPY app/frontend/static ./static
ENV FRONTEND_DIR=/srv/static

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
