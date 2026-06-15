FROM python:3.12-slim
WORKDIR /app

# Sistemski paketi nisu nužni za PyMySQL (čisti Python driver)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_APP=app.py
EXPOSE 5005

# Entrypoint čeka bazu, pokrene migracije, pa pokrene server
RUN chmod +x docker-entrypoint.sh
CMD ["./docker-entrypoint.sh"]
