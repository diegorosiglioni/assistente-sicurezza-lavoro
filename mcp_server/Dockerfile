# Servizio mcp_server: server MCP con registro_formazione, calcola_scadenza e cerca_normativa.
# Contesto di build: radice della repo (vedi docker-compose.yml), perché servono anche retrieval/ e data/registro/.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dipendenze. retrieval/requirements.txt può non esistere ancora: il carattere jolly "requirements*.txt"
# insieme a un file sempre presente (questo Dockerfile) evita l'errore di COPY quando manca.
# Se c'è, si installa per ultimo, così le versioni scelte da Diego hanno la precedenza.
COPY mcp_server/requirements.txt /tmp/req/mcp_server.txt
COPY mcp_server/Dockerfile retrieval/requirements*.txt /tmp/req/retrieval/
RUN pip install -r /tmp/req/mcp_server.txt \
 && if [ -f /tmp/req/retrieval/requirements.txt ]; then pip install -r /tmp/req/retrieval/requirements.txt; fi \
 && rm -rf /tmp/req

COPY mcp_server/ mcp_server/
COPY retrieval/ retrieval/
COPY data/registro/genera_registro.py data/registro/genera_registro.py

# Utente senza privilegi. La cartella del registro appartiene a lui: il volume Docker, alla prima
# creazione, ne copia proprietario e permessi.
RUN useradd --create-home --uid 10001 app && mkdir -p /data/registro && chown app /data/registro
USER app

EXPOSE 8001

HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['MCP_PORT'] + '/health', timeout=2)"

# Il registro si genera al primo avvio nel volume (REGISTRO_DB_PATH) e NON si rigenera ai riavvii.
CMD ["sh", "-c", "python data/registro/genera_registro.py --se-assente && exec python -m mcp_server.server"]
