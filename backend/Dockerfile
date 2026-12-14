FROM python:3.11-slim

# System deps: Tesseract for OCR, poppler for PDF rendering, gcc for compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    poppler-utils \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Railway builds from the repo root, so all COPY paths are relative to repo root.
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application code
COPY backend/ .

# Copy prompts and rules referenced at runtime
COPY prompts/ /app/prompts/
COPY rules/ /app/rules/

# Create upload directory
RUN mkdir -p /data/uploads

EXPOSE 8000

CMD ["sh", "-c", "echo 'DB prefix:' ${DATABASE_URL:0:35} && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
