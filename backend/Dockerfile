FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
# --proxy-headers: confía en X-Forwarded-For/X-Forwarded-Proto que nginx ya
# envía (deploy/nginx/nginx.conf), así request.client.host es la IP real del
# cliente para el rate-limit por IP y la ip_origen de la bitácora — sin esto
# ambas registran la IP interna del contenedor nginx. '*' es seguro aquí:
# los apps no publican puertos, solo el upstream nginx puede llegarles.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--forwarded-allow-ips", "*"]
