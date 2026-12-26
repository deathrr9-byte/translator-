# language: dockerfile, file: Dockerfile
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates python3 python3-pip \
    && rm -rf /var/lib/apt/lists/*

# تثبيت LaudaLe (يتكيف مع المعمارية تلقائيًا)
RUN curl -fsSL https://raw.githubusercontent.com/Anon4You/LaudaLe/main/install.sh | sh \
    && cp /root/laudale /usr/local/bin/laudale || true \
    && chmod +x /usr/local/bin/laudale \
    && /usr/local/bin/laudale --version || true

# بديل: نزّل الـbinary مباشرة لو الـinstall.sh فشل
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
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "900", "app:app"]
