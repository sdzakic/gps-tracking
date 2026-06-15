#!/bin/sh
set -e

echo "Čekam da MySQL postane dostupan..."
# Pokušavamo se spojiti dok baza ne bude spremna (max ~60s)
i=0
until python -c "
import os, sqlalchemy
e = sqlalchemy.create_engine(os.environ['DATABASE_URL'])
e.connect().close()
" 2>/dev/null; do
  i=$((i+1))
  if [ "$i" -ge 30 ]; then
    echo "Baza nije dostupna nakon 60s, odustajem."
    exit 1
  fi
  echo "  ...baza još nije spremna ($i)"
  sleep 2
done

echo "Baza je spremna. Pokrećem migracije (flask db upgrade)..."
flask db upgrade

echo "Pokrećem aplikaciju na 0.0.0.0:5005"
exec python app.py
