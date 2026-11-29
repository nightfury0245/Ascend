FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng && rm -rf /var/lib/apt/lists/*
WORKDIR /voice
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py .
ENV HF_HOME=/models OMP_NUM_THREADS=2
RUN useradd --uid 10001 --create-home ascendaudio && mkdir -p /models && chown ascendaudio /models
USER ascendaudio
EXPOSE 8090
HEALTHCHECK --interval=15s --timeout=3s --start-period=180s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8090/health')"
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8090", "--no-access-log"]
