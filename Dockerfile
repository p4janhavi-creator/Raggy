FROM python:3.12-slim
WORKDIR /code
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data
COPY scripts ./scripts

# uid 1000: required by Hugging Face Spaces, harmless everywhere else
RUN useradd -m -u 1000 appuser && chown -R appuser /code
USER appuser

# Hosts inject $PORT (Render: 10000). Hugging Face Spaces: set app_port to match, see DEPLOY.md.
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
  CMD python -m scripts.healthcheck

# prestart (schema + seed + embeddings), then uvicorn
CMD ["sh", "scripts/start.sh"]
