# Backend image — python:3.12-slim (Django 6.0 supports Python 3.12–3.14).
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1

# Copy requirements first so dependency layer is cached until requirements change.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the project (db.sqlite3 / tokens excluded via backend/.dockerignore).
COPY . .

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000", "--noreload"]
