from flask import Blueprint, request
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
    get_jwt
)
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

from config import DATABASE_URI


auth_bp = Blueprint("auth", __name__)


# Connect to SQL Server
engine = create_engine(DATABASE_URI)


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

        # Remove extra spaces
        email = email.strip()

        # Basic email validation
        if "@" not in email or "." not in email:
            return {
                "status": "failed",
                "message": "Invalid email address"
            }, 400

        # Password validation
        if len(password) < 8:
            return {
                "status": "failed",
                "message": "Password must be at least 8 characters long"
            }, 400

        # Hash password
        password_hash = generate_password_hash(password)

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
        if user["Role"] not in ["User", "Admin"]:
            return {
                "status": "failed",
                "message": "Invalid account role"
            }, 403

        # Check password
        if not check_password_hash(
            user["PasswordHash"],
            password
        ):
            return {
                "status": "failed",
                "message": "Invalid email or password"
            }, 401

        # Create JWT token
        access_token = create_access_token(
            identity=str(user["UserID"]),
            additional_claims={
                "role": user["Role"]
            }
        )

        return {
            "status": "success",
            "message": "Login successful",
            "access_token": access_token,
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