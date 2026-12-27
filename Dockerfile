FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Deteksi versi jar dari metadata Maven (tidak menebak versi)
RUN set -eux; \
    for g in com/android/tools/smali org/smali; do \
        for a in smali-baksmali baksmali; do \
            v=$(curl -fsSL "https://repo1.maven.org/maven2/$g/$a/maven-metadata.xml" 2>/dev/null | sed -n 's/.*<version>\([^<]*\)<\/version>.*/\1/p' | tail -1); \
            if [ -n "$v" ]; then curl -fsSL -o baksmali.jar "https://repo1.maven.org/maven2/$g/$a/$v/$a-$v.jar" && break 2; fi; \
        done; \
    done; \
    for g in com/android/tools/smali org/smali; do \
        for a in smali; do \
            v=$(curl -fsSL "https://repo1.maven.org/maven2/$g/$a/maven-metadata.xml" 2>/dev/null | sed -n 's/.*<version>\([^<]*\)<\/version>.*/\1/p' | tail -1); \
            if [ -n "$v" ]; then curl -fsSL -o smali.jar "https://repo1.maven.org/maven2/$g/$a/$v/$a-$v.jar" && break 2; fi; \
        done; \
    done; \
    ls -l baksmali.jar smali.jar

COPY app.py patcher.py ./
COPY templates ./templates
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8080
CMD sh -c "gunicorn --bind 0.0.0.0:${PORT:-8080} app:app"
