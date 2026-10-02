import secrets

from flask import Blueprint, request, jsonify, session
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
    set_access_cookies,
    unset_jwt_cookies
)
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
import bcrypt
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from config import DATABASE_URI
from validators import validate_email, validate_password

auth_bp = Blueprint("auth", __name__)


# Connect to SQL Server
engine = create_engine(DATABASE_URI)

limiter = Limiter(
    key_func=get_remote_address,
default_limits=[]
)
def validate_csrf():
    token = request.headers.get("X-CSRF-Token")

    if not token or token != session.get("csrf_token"):
        return False

    return True

@auth_bp.route("/api/auth/csrf", methods=["GET"])
def get_csrf_token():
    token = session.get("csrf_token")

    if not token:
        token = secrets.token_hex(32)
        session["csrf_token"] = token

    return {
        "status": "success",
        "csrf_token": token
    }, 200
@auth_bp.route("/api/register", methods=["POST"])
def register():

    try:
        data = request.get_json()

        # Check if JSON data was sent
        if not data:
            return {
                "status": "failed",
                "message": "No data provided"
            }, 400

        email = data.get("email")
        password = data.get("password")

        # Validate required fields
        if not email:
            return {
                "status": "failed",
                "message": "Email is required"
            }, 400

        if not password:
            return {
                "status": "failed",
                "message": "Password is required"
            }, 400

        email = email.strip().lower()

        valid, error = validate_email(email)

        if not valid:
            return {
                "status": "failed",
                "message": error
            }, 400

        valid, error = validate_password(password)

        if not valid:
            return {
                "status": "failed",
                "message": error
            }, 400

        # Hash password
        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt(rounds=12)
        ).decode("utf-8")

        # Insert user
        with engine.begin() as connection:

            connection.execute(
                text("""
                    INSERT INTO Users
                    (
                        Email,
                        PasswordHash,
                        Role
                    )
                    VALUES
                    (
                        :email,
                        :password_hash,
                        'User'
                    )
                """),
                {
                    "email": email,
                    "password_hash": password_hash
                }
            )

        return {
            "status": "success",
            "message": "User registered successfully"
        }, 201

    except IntegrityError:

        return {
            "status": "failed",
            "message": "Email already exists"
        }, 409

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500

@auth_bp.route("/api/login", methods=["POST"])
@limiter.limit("5 per minute")
def login():

    try:
        data = request.get_json()

        # Check if JSON data was sent
        if not data:
            return {
                "status": "failed",
                "message": "No data provided"
            }, 400

        email = data.get("email")
        password = data.get("password")

        # Validate fields
        if not email:
            return {
                "status": "failed",
                "message": "Email is required"
            }, 400

        if not password:
            return {
                "status": "failed",
                "message": "Password is required"
            }, 400

        email = email.strip()

        # Find user
        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT
                        UserID,
                        Email,
                        PasswordHash,
                        Role
                    FROM Users
                    WHERE Email = :email
                """),
                {
                    "email": email
                }
            )

            user = result.mappings().fetchone()

        # Check user exists
        if not user:
            return {
                "status": "failed",
                "message": "Invalid email or password"
            }, 401

        # Check account role
        if user["Role"] not in ["User", "Admin", "AuthorisedOfficer"]:
            return {
                "status": "failed",
                "message": "Invalid account role"
            }, 403

        # Check password
        if not bcrypt.checkpw(
                password.encode("utf-8"),
                user["PasswordHash"].encode("utf-8")
        ):
            return {
                "status": "failed",
                "message": "Invalid email or password"
            }, 401

        session.clear()
        session.permanent = True
        session["csrf_token"] = secrets.token_hex(32)

        access_token = create_access_token(
            identity=str(user["UserID"]),
            additional_claims={
                "role": user["Role"]
            }
        )

        response = jsonify({
            "status": "success",
            "message": "Login successful",
            "user": {
                "UserID": user["UserID"],
                "Email": user["Email"],
                "Role": user["Role"]
            }
        })

        set_access_cookies(response, access_token)

        return response, 200

    except Exception as e:

        print("LOGIN ERROR:", type(e).__name__, str(e))

        return {
            "status": "failed",
            "error": str(e)
        }, 500


@auth_bp.route("/api/logout", methods=["POST"])
def logout():
    session.clear()

    response = jsonify({
        "status": "success",
        "message": "Logged out successfully"
    })

    unset_jwt_cookies(response)

    return response, 200
@auth_bp.route("/api/profile", methods=["GET"])
@jwt_required()
def profile():

    try:
        # Get the ID of the currently logged-in user
        current_user_id = get_jwt_identity()

        # Find that user in the database
        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT
                        UserID,
                        Email,
                        Role
                    FROM Users
                    WHERE UserID = :user_id
                """),
                {
                    "user_id": current_user_id
                }
            )

            user = result.mappings().fetchone()

        # User does not exist
        if not user:
            return {
                "status": "failed",
                "message": "User not found"
            }, 404

        # Return authenticated user's details
        return {
            "status": "success",
            "user": {
                "UserID": user["UserID"],
                "Email": user["Email"],
                "Role": user["Role"]
            }
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500