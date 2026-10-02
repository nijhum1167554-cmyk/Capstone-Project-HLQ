import os
from dotenv import load_dotenv
load_dotenv()
from flask import Flask, render_template, send_from_directory, jsonify
from flask_session import Session
from flask_jwt_extended import JWTManager
from sqlalchemy import create_engine, text
from flask_mail import Mail

from config import DATABASE_URI

from routes.auth import auth_bp, limiter
from routes.application import application_bp
from routes.admin import admin_bp

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

FRONTEND_DIR = os.path.join(
    os.path.dirname(BASE_DIR),
    "plus client requests frontend",
    "HLQ_Client_Aligned_Final"
)


# Create Flask application
app = Flask(
    __name__,
    template_folder=FRONTEND_DIR,
    static_folder=os.path.join(FRONTEND_DIR, "assets"),
    static_url_path="/assets"
)

app.config["SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_PERMANENT"] = True
app.config["PERMANENT_SESSION_LIFETIME"] = 1800
app.config["SESSION_FILE_DIR"] = os.getenv("SESSION_FILE_DIR", "flask_session")


Session(app)


# JWT configuration
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
app.config["JWT_TOKEN_LOCATION"] = ["cookies"]
app.config["JWT_COOKIE_SECURE"] = os.getenv("JWT_COOKIE_SECURE", "false").lower() == "true"
app.config["JWT_COOKIE_HTTPONLY"] = True
app.config["JWT_COOKIE_SAMESITE"] = "Strict"
app.config["JWT_COOKIE_CSRF_PROTECT"] = False


# Email configuration
app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER")
app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", 587))
app.config["MAIL_USE_TLS"] = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
app.config["MAIL_USE_SSL"] = os.getenv("MAIL_USE_SSL", "false").lower() == "true"
app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER")
app.config["ADMIN_NOTIFY_EMAIL"] = os.getenv("ADMIN_NOTIFY_EMAIL")
app.config["APP_BASE_URL"] = os.getenv(
    "APP_BASE_URL",
    "http://127.0.0.1:5000"
)


# Initialise JWT
jwt = JWTManager(app)
limiter.init_app(app)

# Initialise Flask-Mail
mail = Mail(app)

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

# Return JSON instead of HTML when rate limit is exceeded
@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({
        "status": "failed",
        "message": "Too many login attempts. Please try again later."
    }), 429


if __name__ == "__main__":
    app.run(debug=True)


