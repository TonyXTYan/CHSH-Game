import os

_testing = os.environ.get('TESTING', '').lower() not in ('', '0', 'false', 'no')
if not _testing:
    import eventlet
    eventlet.monkey_patch()

import sqlite3
from flask import Flask
from flask_socketio import SocketIO
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.middleware.proxy_fix import ProxyFix
from src.models.quiz_models import db

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'asdf#FGSgvasgf$5$WGT')
# The address players open, if it differs from the one the host opens the dashboard at.
app.config['JOIN_URL'] = os.environ.get('JOIN_URL', '').strip()
# Hosts such as Fly.io end HTTPS at their proxy. Trust its X-Forwarded-Proto, so links start with https.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=0, x_proto=1)  # type: ignore[method-assign]

# Fix for SQLite URL format in render.com
database_url = os.environ.get('DATABASE_URL')
if database_url and database_url.startswith('postgres://'):  # pragma: no cover (env-specific)
    database_url = database_url.replace('postgres://', 'postgresql://', 1)

app.config['SQLALCHEMY_DATABASE_URI'] = database_url or 'sqlite:///' + os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'quiz_app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

@event.listens_for(Engine, 'connect')
def _tune_sqlite(dbapi_connection, _connection_record):
    """Avoid a disk sync on every commit; each answer commits, and the sync blocks all players."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute('PRAGMA journal_mode=WAL')
        cursor.execute('PRAGMA synchronous=NORMAL')
        cursor.close()

db.init_app(app)
# Use threading mode in tests so SocketIOTestClient works without an eventlet hub.
_async_mode = 'threading' if _testing else 'eventlet'
# The long timeout keeps players whose phone briefly suspends the page.
socketio = SocketIO(app, cors_allowed_origins="*", async_mode=_async_mode, ping_timeout=30, ping_interval=15)

# Import routes to register them
from src.routes import static
from src.routes.user import user_bp
app.register_blueprint(user_bp)

# Create database tables
with app.app_context():
    db.create_all()

# Socket handlers are automatically registered when their modules are imported in main.py
# The @socketio.on() decorators in each module register the handlers with the socketio instance