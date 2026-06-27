# Slim base keeps the image small; 3.12 matches the syntax used (list[dict] etc.)
FROM python:3.12-slim

WORKDIR /app

# Install deps first so Docker can cache this layer when only code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the app code and the SQL schema.
COPY app/ ./app/
COPY sql/ ./sql/

# Run from inside app/ so the module imports (generator, db, ...) resolve.
WORKDIR /app/app

CMD ["python", "main.py"]
