# Build CONTEXT must be the workspace root (so the sibling package
# ef-shared-kafka is reachable). See docker-compose.yml (context: ..) or:
#   docker build -t ef-ws-notifier -f ef-ws-notifier/Dockerfile .
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY ef-shared-kafka/ ./ef-shared-kafka/
COPY ef-ws-notifier/ ./ef-ws-notifier/
RUN pip install --no-cache-dir ./ef-shared-kafka \
    && pip install --no-cache-dir ./ef-ws-notifier

RUN useradd --create-home app && chown -R app:app /app
USER app

EXPOSE 8200
CMD ["python", "-m", "ef_ws_notifier"]
