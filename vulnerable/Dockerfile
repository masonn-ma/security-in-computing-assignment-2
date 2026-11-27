FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY vulnerable/requirements.txt /app/vulnerable/requirements.txt
RUN pip install --no-cache-dir -r /app/vulnerable/requirements.txt

COPY vulnerable/ /app/vulnerable/
WORKDIR /app/vulnerable

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "2", "--timeout", "30", "--access-logfile", "-", "app:app"]
