FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Download baksmali & smali otomatis saat build
RUN curl -fsSL -o baksmali.jar "https://github.com/google/smali/releases/download/3.0.7/baksmali-3.0.7.jar" \
    || curl -fsSL -o baksmali.jar "https://github.com/google/smali/releases/download/v3.0.7/baksmali-3.0.7.jar" \
    || curl -fsSL -o baksmali.jar "https://repo1.maven.org/maven2/com/android/tools/smali/smali-baksmali/3.0.7/smali-baksmali-3.0.7.jar"; \
    curl -fsSL -o smali.jar "https://github.com/google/smali/releases/download/3.0.7/smali-3.0.7.jar" \
    || curl -fsSL -o smali.jar "https://github.com/google/smali/releases/download/v3.0.7/smali-3.0.7.jar" \
    || curl -fsSL -o smali.jar "https://repo1.maven.org/maven2/com/android/tools/smali/smali/3.0.7/smali-3.0.7.jar"

COPY app.py patcher.py ./
COPY templates ./templates
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8080
CMD sh -c "gunicorn --bind 0.0.0.0:${PORT:-8080} app:app"
