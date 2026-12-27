FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Ambil fat jar (executable) dari release smali/smali + retry + fallback versi
RUN set -eux; \
    ver=$(curl -fsSL --retry 3 "https://api.github.com/repos/smali/smali/releases/latest" \
          | grep -o '"tag_name": *"[^"]*"' | head -1 | cut -d'"' -f4 || true); \
    echo "Tag terdeteksi: $ver"; \
    ok=0; \
    for v in "$ver" "v$ver" "3.0.9" "3.0.7" "2.5.2"; do \
        [ -n "$v" ] || continue; \
        if curl -fsSL --retry 2 -o baksmali.jar "https://github.com/smali/smali/releases/download/$v/baksmali-$v.jar" \
           && curl -fsSL --retry 2 -o smali.jar    "https://github.com/smali/smali/releases/download/$v/smali-$v.jar"; then \
            echo "OK pakai versi $v"; ok=1; break; \
        fi; \
    done; \
    [ "$ok" = 1 ] || { echo "Gagal download jar"; exit 1; }; \
    ls -l baksmali.jar smali.jar

COPY app.py patcher.py ./
COPY templates ./templates
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8080
CMD sh -c "gunicorn --bind 0.0.0.0:${PORT:-8080} app:app"
