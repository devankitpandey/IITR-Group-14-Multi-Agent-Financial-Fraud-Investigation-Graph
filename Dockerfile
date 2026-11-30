# FraudShield AI — multi-agent fraud investigation dashboard
FROM python:3.12-slim

WORKDIR /app

# install dependencies first for better layer caching
COPY pyproject.toml README.md requirements.txt ./
COPY src ./src
RUN pip install --no-cache-dir -e ".[ui]"

# data, knowledge base and trained artefacts (mount or copy at deploy time)
COPY data ./data
COPY models ./models
COPY reports ./reports

ENV FRAUDSHIELD_DATA_DIR=data \
    FRAUDSHIELD_LOG_LEVEL=INFO \
    PYTHONUNBUFFERED=1

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

CMD ["python", "-m", "streamlit", "run", "src/fraudshield/app.py", \
     "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
