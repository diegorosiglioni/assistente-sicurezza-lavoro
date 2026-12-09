# Servizio "ingest": legge il D.Lgs. 81/2008, crea i frammenti, calcola gli embedding con LM Studio
# (sull'host) e li scrive in Qdrant. Esecuzione singola: finisce quando la collezione è completa.
# Contesto di build: radice della repo (vedi docker-compose.yml), quindi i percorsi partono da lì.
FROM python:3.12-slim

WORKDIR /srv

# Prima le dipendenze: questo strato resta in cache finché requirements.txt non cambia.
COPY retrieval/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Poi il codice e il testo del decreto. L'XML sta dentro l'immagine: parse.PERCORSO_PREDEFINITO
# (due cartelle sopra parse.py, cioè /srv) lo trova in /srv/data/raw senza variabili in più.
COPY retrieval ./retrieval
COPY data/raw/dlgs81_2008_akn.xml ./data/raw/

# Messaggi di avanzamento subito visibili in "docker compose logs".
ENV PYTHONUNBUFFERED=1

# ENTRYPOINT e non CMD: gli argomenti si aggiungono in coda (docker compose run --rm ingest --ricrea).
ENTRYPOINT ["python", "-m", "retrieval.ingest.index"]
