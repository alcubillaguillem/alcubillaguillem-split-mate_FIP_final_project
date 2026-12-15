# One stage is enough: there is no build step, only Python packages to install.
FROM python:3.12-slim

# Logs go straight to stdout, so Render shows them at once.
ENV PYTHONUNBUFFERED=1
WORKDIR /app

# Copied first so this layer is cached while only the source changes.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Render sets PORT; 3000 is the local default. Migrations run when the app starts.
EXPOSE 3000
CMD ["sh", "-c", "uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-3000}"]
