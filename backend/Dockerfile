FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libaio1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY docker-entrypoint.sh /docker-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh

RUN mkdir -p /app/data /app/workspace /app/config

ENV PYTHONPATH=/app
ENV AUTO_INIT_DB=true

EXPOSE 8000
ENTRYPOINT ["/docker-entrypoint.sh"]
