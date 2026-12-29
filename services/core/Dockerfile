FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first: this layer is cached until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run as a normal user, not root.
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
# docker-compose.yml sets the command for each process (API or consumer).
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
