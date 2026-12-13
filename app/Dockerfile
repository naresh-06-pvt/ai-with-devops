FROM python:3.12-slim

WORKDIR /app

# install libraries first (Docker caches this step)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# copy the app code
COPY app.py .
COPY templates templates
COPY static static

# do not run as root
RUN useradd -m appuser && mkdir /data && chown appuser /data
USER appuser

ENV DATA_DIR=/data
EXPOSE 5000

# Docker marks the container "unhealthy" if /health stops answering
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')"

CMD ["gunicorn", "-b", "0.0.0.0:5000", "-w", "2", "app:app"]
