from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

# Inicijaliziramo objekte ovdje da izbjegnemo kružni import između app.py i models.py.
db = SQLAlchemy()
migrate = Migrate()
