# language: dockerfile, file: Dockerfile
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates python3 python3-pip \
    && rm -rf /var/lib/apt/lists/*

# تثبيت LaudaLe عبر السكربت الرسمي
RUN curl -fsSL https://raw.githubusercontent.com/Anon4You/LaudaLe/main/install.sh | sh \
    && (cp /root/laudale /usr/local/bin/laudale 2>/dev/null || true) \
    && (cp ./laudale /usr/local/bin/laudale 2>/dev/null || true) \
    && chmod +x /usr/local/bin/laudale 2>/dev/null || true

# بديل مباشر لو فشل السكربت
RUN test -f /usr/local/bin/laudale || ( \
    ARCH=$(uname -m) \
    && case "$ARCH" in \
         x86_64) LAUDALE_ARCH="amd64" ;; \
         aarch64) LAUDALE_ARCH="arm64" ;; \
         *) LAUDALE_ARCH="amd64" ;; \
       esac \
    && curl -fsSL "https://github.com/Anon4You/LaudaLe/releases/latest/download/laudale-linux-${LAUDALE_ARCH}" \
       -o /usr/local/bin/laudale \
    && chmod +x /usr/local/bin/laudale )

WORKDIR /app
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt
COPY app.py .
COPY templates ./templates

EXPOSE 5000
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-5000} --worker-class gthread --workers 1 --threads 8 --timeout 900 app:app"]
