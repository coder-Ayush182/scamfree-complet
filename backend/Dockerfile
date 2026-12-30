FROM python:3.12-slim-bookworm

# System dependencies for QR decoding and the OCR fallback
RUN apt-get update && apt-get install -y --no-install-recommends \
    libzbar0 libgomp1 \
    tesseract-ocr tesseract-ocr-hin \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create model directory
RUN mkdir -p app/ml/saved_models

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port \"${PORT:-8000}\" --no-access-log"]
