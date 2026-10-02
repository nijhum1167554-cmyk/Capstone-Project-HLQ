import os
from flask import Flask, render_template, send_from_directory
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from sqlalchemy import create_engine, text

from config import DATABASE_URI, JWT_SECRET_KEY, CORS_ORIGINS

from routes.auth import auth_bp
from routes.application import application_bp
from routes.admin import admin_bp

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# PAMUDI: this project was merged into one folder (backend/ + frontend/
# siblings) — was previously a hardcoded path to a separate, stale bundled
# Sprint-2 frontend copy living several directories away.
FRONTEND_DIR = os.path.join(
    os.path.dirname(BASE_DIR),
    "frontend"
)


# Create Flask application
app = Flask(
    __name__,
    template_folder=FRONTEND_DIR,
    static_folder=os.path.join(FRONTEND_DIR, "assets"),
    static_url_path="/assets"
)


# JWT configuration
app.config["JWT_SECRET_KEY"] = JWT_SECRET_KEY


# Initialise JWT
jwt = JWTManager(app)

# PAMUDI: allow a separately-served frontend (e.g. a static file server on
# another port) to call this API. Origins come from config.py / .env.
CORS(app, resources={r"/api/*": {"origins": CORS_ORIGINS}}, supports_credentials=True)


# Connect to SQL Server
engine = create_engine(DATABASE_URI)


# Register Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(application_bp)
app.register_blueprint(admin_bp)


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/pages/<path:filename>")
def frontend_pages(filename):
    return send_from_directory(
        os.path.join(FRONTEND_DIR, "pages"),
        filename
    )


@app.route("/test-db")
def test_db():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT @@VERSION"))
            version = result.fetchone()[0]

        return {
            "status": "success",
            "message": "Connected to SQL Server",
            "sql_server": version
        }, 200

    except Exception as e:
        return {
            "status": "failed",
            "error": str(e)
        }, 500


@app.route("/api/health")
def health():
    return {
        "status": "success",
        "message": "Backend is healthy"
    }, 200


if __name__ == "__main__":
    app.run(debug=True)