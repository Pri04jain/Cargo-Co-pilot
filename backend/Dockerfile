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
# Install Python deps first for layer caching.
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application code
COPY backend/ .

# Copy prompts and rules referenced at runtime
COPY prompts/ /app/prompts/
COPY rules/ /app/rules/

# Create upload directory
RUN mkdir -p /data/uploads

# Make scripts executable
RUN chmod +x scripts/demo_data.py 2>/dev/null || true
RUN chmod +x start.sh

EXPOSE 8000

CMD ["bash", "start.sh"]
