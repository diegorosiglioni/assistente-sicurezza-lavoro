# Servizio agent: grafo LangGraph + API POST /chat e GET /health.
# Contesto di build: radice della repo (vedi docker-compose.yml).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY agent/requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt && rm /tmp/requirements.txt

COPY agent/ agent/

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8002

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['AGENT_PORT'] + '/health', timeout=2)"

CMD ["python", "-m", "agent.main"]
