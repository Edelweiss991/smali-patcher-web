FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless apktool \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY app.py patcher.py ./
COPY templates ./templates
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8080
CMD sh -c "gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 1 --timeout 300 app:app"
