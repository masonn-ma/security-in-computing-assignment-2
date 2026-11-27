FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY secure/requirements.txt /app/secure/requirements.txt
RUN pip install --no-cache-dir -r /app/secure/requirements.txt

COPY secure/ /app/secure/
WORKDIR /app

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "2", "--timeout", "30", "--access-logfile", "-", "--chdir", "/app", "secure.app:app"]
