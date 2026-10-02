from datetime import datetime

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy import create_engine, text

from config import DATABASE_URI
from routes.application import (
    extract_core_fields,
    extract_extended_fields,
    EXTENDED_FIELD_COLUMNS,
    get_frontend_value,
    get_frontend_list,
    validate_id_list,
    validate_languages,
    validate_questionnaires,
    save_application_languages,
    save_application_questionnaires,
    delete_application_investigators,
    save_application_investigators,
    build_investigator_list,
)


admin_bp = Blueprint("admin", __name__)

engine = create_engine(DATABASE_URI)


def require_admin():
    """Return (user_id, None) if the caller is an Admin, else (None, error_response)."""
    claims = get_jwt()
    if claims.get("role") != "Admin":
        return None, ({
            "status": "failed",
            "message": "Admin access required"
        }, 403)
    return get_jwt_identity(), None


@admin_bp.route("/api/admin", methods=["GET"])
@jwt_required()
def admin():

    current_user_id = get_jwt_identity()
    claims = get_jwt()
    current_user_role = claims.get("role")

    if current_user_role != "Admin":
        return jsonify({
            "status": "failed",
            "message": "Admin access required"
        }), 403

    return jsonify({
        "status": "success",
        "message": "Admin API working",
        "user_id": current_user_id,
        "role": current_user_role
    }), 200


@admin_bp.route("/api/admin/applications", methods=["GET"])
@jwt_required()
def get_applications():

    current_user_id = get_jwt_identity()
    claims = get_jwt()
    current_user_role = claims.get("role")

    if current_user_role != "Admin":
        return jsonify({
            "status": "failed",
            "message": "Admin access required"
        }), 403

    try:
        with engine.connect() as connection:

            # PAMUDI: Sprint 4 — widened from the original 8-column select so
            # the admin dashboard table has enough to show without a second
            # request per row (chief investigator, licence number/status,
            # and the languages selected, aggregated per application).
            result = connection.execute(
                text("""
                    SELECT
                        a.ApplicationID,
                        a.UserID,
                        u.Email,
                        a.OrganisationName,
                        a.ProjectName,
                        a.ChiefInvestigatorName,
                        a.TypeOfStudy,
                        a.CountryOfStudy,
                        a.AuthorisedOfficerName,
                        a.ApplicationStatus,
                        a.IsDraft,
                        a.CreatedAt,
                        l.LicenceNumber,
                        l.IssuedStatus AS LicenceStatus,
                        STRING_AGG(lang.LanguageName, ', ') AS Languages
                    FROM Applications a
                    INNER JOIN Users u
                        ON a.UserID = u.UserID
                    LEFT JOIN Licences l
                        ON l.ApplicationID = a.ApplicationID
                    LEFT JOIN ApplicationLanguages al
                        ON al.ApplicationID = a.ApplicationID
                    LEFT JOIN Languages lang
                        ON lang.LanguageID = al.LanguageID
                    GROUP BY
                        a.ApplicationID, a.UserID, u.Email, a.OrganisationName,
                        a.ProjectName, a.ChiefInvestigatorName, a.TypeOfStudy,
                        a.CountryOfStudy, a.AuthorisedOfficerName,
                        a.ApplicationStatus, a.IsDraft, a.CreatedAt,
                        l.LicenceNumber, l.IssuedStatus
                    ORDER BY a.CreatedAt DESC
                """)
            )

            applications = [
                dict(row)
                for row in result.mappings()
            ]

        for application in applications:
            if application.get("CreatedAt"):
                application["CreatedAt"] = str(application["CreatedAt"])

        return jsonify({
            "status": "success",
            "applications": applications
        }), 200

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500


# ============================================================
# PAMUDI: Sprint 4 — ADMIN EDIT ANY APPLICATION / LICENCE
# ============================================================
# Unlike PUT /api/application/<id>/draft (draft-only, owner-only), this
# lets an Admin correct a record's fields regardless of its status
# (Pending/Approved/Rejected), and optionally the licence number/status
# if a licence has already been issued. It does NOT change
# ApplicationStatus/ApprovalDate/RejectionReason — use
# PUT /api/application/<id>/status for approve/reject decisions.

@admin_bp.route(
    "/api/admin/application/<int:application_id>",
    methods=["PUT"]
)
@jwt_required()
def admin_update_application(application_id):

    admin_user_id, error = require_admin()
    if error:
        return jsonify(error[0]), error[1]

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "status": "failed",
                "message": "No data provided"
            }), 400

        with engine.begin() as connection:

            existing = connection.execute(
                text(
                    "SELECT ApplicationID FROM Applications WHERE ApplicationID = :application_id"
                ),
                {"application_id": application_id}
            ).mappings().fetchone()

            if not existing:
                return jsonify({
                    "status": "failed",
                    "message": "Application not found"
                }), 404

            core = extract_core_fields(data)
            extended = extract_extended_fields(data)

            # Dates are optional on an edit — only touched if supplied and valid.
            start_date = get_frontend_value(data, "start_date", "startDate")
            end_date = get_frontend_value(data, "end_date", "endDate")

            date_updates_sql = ""
            date_params = {}

            if start_date:
                try:
                    date_params["start_date"] = datetime.strptime(str(start_date), "%Y-%m-%d")
                    date_updates_sql += ", StartDate = :start_date"
                except ValueError:
                    return jsonify({
                        "status": "failed",
                        "message": "start_date must use YYYY-MM-DD format"
                    }), 400

            if end_date:
                try:
                    date_params["end_date"] = datetime.strptime(str(end_date), "%Y-%m-%d")
                    date_updates_sql += ", EndDate = :end_date"
                except ValueError:
                    return jsonify({
                        "status": "failed",
                        "message": "end_date must use YYYY-MM-DD format"
                    }), 400

            if core.get("total_participants") is not None:
                try:
                    core["total_participants"] = int(core["total_participants"])
                except (ValueError, TypeError):
                    return jsonify({
                        "status": "failed",
                        "message": "total_participants must be a number"
                    }), 400

            core_set_sql = ",\n                        ".join(
                f"{column} = :core_{key}"
                for key, column in {
                    "organisation_name": "OrganisationName",
                    "project_name": "ProjectName",
                    "organisation_address": "OrganisationAddress",
                    "postcode": "Postcode",
                    "country": "Country",
                    "organisation_type": "OrganisationType",
                    "is_non_profit": "IsNonProfit",
                    "type_of_study": "TypeOfStudy",
                    "setting": "Setting",
                    "demographic": "Demographic",
                    "geographical_location": "GeographicalLocation",
                    "country_of_study": "CountryOfStudy",
                    "lmic_status": "LMICStatus",
                    "who_region": "WHORegion",
                    "time_point_1": "TimePoint1",
                    "time_point_2": "TimePoint2",
                    "time_point_3": "TimePoint3",
                    "total_participants": "TotalParticipants",
                    "which_scales": "WhichScales",
                    "authorised_officer_name": "AuthorisedOfficerName",
                    "authorised_officer_email": "AuthorisedOfficerEmail",
                    "authorised_officer_title": "AuthorisedOfficerTitle",
                }.items()
            )
            core_params = {f"core_{key}": value for key, value in core.items()}

            extended_set_sql = ",\n                        ".join(
                f"{column} = :ext_{key}"
                for key, column in EXTENDED_FIELD_COLUMNS.items()
            )
            extended_params = {f"ext_{key}": value for key, value in extended.items()}

            connection.execute(
                text(
                    f"""
                    UPDATE Applications
                    SET
                        {core_set_sql},
                        {extended_set_sql},
                        LastEditedByUserID = :admin_user_id,
                        LastEditedAt = GETDATE()
                        {date_updates_sql}
                    WHERE ApplicationID = :application_id
                    """
                ),
                {
                    **core_params,
                    **extended_params,
                    **date_params,
                    "admin_user_id": admin_user_id,
                    "application_id": application_id,
                }
            )

            # ------------------------------------------------
            # Optionally replace languages / questionnaires / investigators
            # ------------------------------------------------

            if "language_ids" in data or "language" in data:
                language_ids = validate_id_list(
                    get_frontend_list(data, "language_ids", "language"), "language_ids"
                )
                validate_languages(connection, language_ids)
                connection.execute(
                    text("DELETE FROM ApplicationLanguages WHERE ApplicationID = :application_id"),
                    {"application_id": application_id}
                )
                save_application_languages(connection, application_id, language_ids)

            if "questionnaire_ids" in data or "questionnaires" in data:
                questionnaire_ids = validate_id_list(
                    get_frontend_list(data, "questionnaire_ids", "questionnaires"), "questionnaire_ids"
                )
                validate_questionnaires(connection, questionnaire_ids)
                connection.execute(
                    text("DELETE FROM ApplicationQuestionnaires WHERE ApplicationID = :application_id"),
                    {"application_id": application_id}
                )
                save_application_questionnaires(connection, application_id, questionnaire_ids)

            investigator_keys = (
                "other_investigator_names", "otherInvestigatorName",
                "other_investigator_positions", "otherInvestigatorPosition",
                "other_investigator_emails", "otherInvestigatorEmail",
                "other_investigator_departments", "otherInvestigatorDepartment",
                "other_investigator_organisation_countries", "otherInvestigatorOrganisationCountry",
            )
            if any(key in data for key in investigator_keys):
                delete_application_investigators(connection, application_id)
                save_application_investigators(
                    connection, application_id, build_investigator_list(data)
                )

            # ------------------------------------------------
            # Optionally edit the licence, if one already exists
            # ------------------------------------------------

            licence_number = get_frontend_value(data, "licence_number", "licenceNumber")
            licence_status = get_frontend_value(data, "licence_status", "licenceStatus")

            if licence_number is not None or licence_status is not None:

                licence = connection.execute(
                    text("SELECT LicenceID FROM Licences WHERE ApplicationID = :application_id"),
                    {"application_id": application_id}
                ).mappings().fetchone()

                if licence:
                    licence_set_sql = []
                    licence_params = {"application_id": application_id}

                    if licence_number is not None:
                        licence_set_sql.append("LicenceNumber = :licence_number")
                        licence_params["licence_number"] = licence_number

                    if licence_status is not None:
                        licence_set_sql.append("IssuedStatus = :licence_status")
                        licence_params["licence_status"] = licence_status

                    connection.execute(
                        text(
                            f"""
                            UPDATE Licences
                            SET {', '.join(licence_set_sql)}
                            WHERE ApplicationID = :application_id
                            """
                        ),
                        licence_params
                    )

        return jsonify({
            "status": "success",
            "message": "Application updated successfully",
            "application_id": application_id
        }), 200

    except ValueError as e:

        return jsonify({
            "status": "failed",
            "message": str(e)
        }), 400

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500

