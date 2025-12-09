from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from app.config import Config
import os

# Check if running on Vercel (serverless)
IS_VERCEL = os.environ.get('VERCEL', False)

app = Flask(__name__)
app.config.from_object(Config)
db = SQLAlchemy(app)

# Socket.IO only works in non-serverless environments
socketio = None
if not IS_VERCEL:
    try:
        from flask_socketio import SocketIO
        socketio = SocketIO(app, cors_allowed_origins="*")
    except ImportError:
        pass

from app import routes, models

# Import sockets only if socketio is available
if socketio:
    from app import sockets

with app.app_context():
    db.create_all()
    print("Database initialized successfully!")