FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends default-jre-headless curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Download jar otomatis dari Maven Central (pakai range versi 3+)
RUN for v in "3.+" "3.0.7" "2.2.4"; do \
      curl -fsSL -o baksmali.jar \
        "https://repo1.maven.org/maven2/com/android/tools/smali/smali-baksmali/$v/smali-baksmali-$v.jar" && \
      curl -fsSL -o smali.jar \
        "https://repo1.maven.org/maven2/com/android/tools/smali/smali/$v/smali-$v.jar" && break; \
    done && \
    ls -l baksmali.jar smali.jar

COPY app.py patcher.py ./
COPY templates ./templates
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8080
CMD sh -c "gunicorn --bind 0.0.0.0:${PORT:-8080} app:app"
