from flask import Blueprint, request, current_app, send_file, session
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy import create_engine, text
from datetime import datetime
import uuid
import io

from config import DATABASE_URI
from mailer import send_email
from licence_pdf import build_licence_pdf

application_bp = Blueprint("application", __name__)

# Connect to SQL Server
engine = create_engine(DATABASE_URI)
def validate_csrf():
    token = request.headers.get("X-CSRF-Token")

    if not token or token != session.get("csrf_token"):
        return False

    return True


# ============================================================
# LHL4NF-138 — REVISED APPLICATION FIELD COMPATIBILITY
# ============================================================
# These helpers accept both the existing API field names and
# the revised frontend field names. Existing completed
# application/draft/status/admin functionality is preserved.

def get_frontend_value(data, *keys, default=None):
    """Return the first supplied key that exists in the request."""
    for key in keys:
        if key in data:
            return data.get(key)
    return default


def get_frontend_list(data, *keys):
    """Return a list value while preserving existing API behaviour."""
    value = get_frontend_value(data, *keys, default=[])
    return value if value is not None else []


def normalise_frontend_text(value):
    """Convert simple frontend values to backend-compatible text."""
    if isinstance(value, list):
        return ", ".join(str(item).strip() for item in value if str(item).strip())
    return value


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def validate_id_list(value, field_name):
    """
    Validate that a request field is a list of positive integer IDs.
    Remove duplicate IDs while preserving order.
    """

    if value is None:
        return []

    if not isinstance(value, list):
        raise ValueError(f"{field_name} must be a list")

    validated_ids = []

    for item in value:

        try:
            item = int(item)
        except (ValueError, TypeError):
            raise ValueError(
                f"All values in {field_name} must be numbers"
            )

        if item <= 0:
            raise ValueError(
                f"All values in {field_name} must be positive"
            )

        validated_ids.append(item)

    return list(dict.fromkeys(validated_ids))


def validate_languages(connection, language_ids):
    """
    Confirm that all supplied language IDs exist.
    """

    if not language_ids:
        return

    placeholders = ", ".join(
        f":language_id_{index}"
        for index in range(len(language_ids))
    )

    parameters = {
        f"language_id_{index}": language_id
        for index, language_id in enumerate(language_ids)
    }

    result = connection.execute(
        text(
            f"""
            SELECT LanguageID
            FROM Languages
            WHERE LanguageID IN ({placeholders})
            """
        ),
        parameters
    )

    existing_ids = {
        row["LanguageID"]
        for row in result.mappings().all()
    }

    missing_ids = [
        language_id
        for language_id in language_ids
        if language_id not in existing_ids
    ]

    if missing_ids:
        raise ValueError(
            f"Invalid language ID(s): {missing_ids}"
        )


def validate_questionnaires(connection, questionnaire_ids):
    """
    Confirm that all supplied questionnaire IDs exist.
    """

    if not questionnaire_ids:
        return

    placeholders = ", ".join(
        f":questionnaire_id_{index}"
        for index in range(len(questionnaire_ids))
    )

    parameters = {
        f"questionnaire_id_{index}": questionnaire_id
        for index, questionnaire_id in enumerate(questionnaire_ids)
    }

    result = connection.execute(
        text(
            f"""
            SELECT QuestionnaireID
            FROM Questionnaires
            WHERE QuestionnaireID IN ({placeholders})
            """
        ),
        parameters
    )

    existing_ids = {
        row["QuestionnaireID"]
        for row in result.mappings().all()
    }

    missing_ids = [
        questionnaire_id
        for questionnaire_id in questionnaire_ids
        if questionnaire_id not in existing_ids
    ]

    if missing_ids:
        raise ValueError(
            f"Invalid questionnaire ID(s): {missing_ids}"
        )


def save_application_languages(
    connection,
    application_id,
    language_ids
):
    """
    Save multiple language selections for an application.
    Avoid duplicate ApplicationID + LanguageID entries.
    """

    for language_id in language_ids:

        connection.execute(
            text(
                """
                INSERT INTO ApplicationLanguages
                (
                    ApplicationID,
                    LanguageID
                )
                SELECT
                    :application_id,
                    :language_id
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM ApplicationLanguages
                    WHERE ApplicationID = :application_id
                      AND LanguageID = :language_id
                )
                """
            ),
            {
                "application_id": application_id,
                "language_id": language_id
            }
        )


def save_application_questionnaires(
    connection,
    application_id,
    questionnaire_ids
):
    """
    Save multiple questionnaire selections for an application.
    Avoid duplicate ApplicationID + QuestionnaireID entries.
    """

    for questionnaire_id in questionnaire_ids:

        connection.execute(
            text(
                """
                INSERT INTO ApplicationQuestionnaires
                (
                    ApplicationID,
                    QuestionnaireID
                )
                SELECT
                    :application_id,
                    :questionnaire_id
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM ApplicationQuestionnaires
                    WHERE ApplicationID = :application_id
                      AND QuestionnaireID = :questionnaire_id
                )
                """
            ),
            {
                "application_id": application_id,
                "questionnaire_id": questionnaire_id
            }
        )

def get_application_languages(
    connection,
    application_id
):
    """
    Retrieve languages associated with an application.
    """

    result = connection.execute(
        text(
            """
            SELECT
                al.LanguageID,
                l.LanguageCode,
                l.LanguageName
            FROM ApplicationLanguages al
            INNER JOIN Languages l
                ON al.LanguageID = l.LanguageID
            WHERE al.ApplicationID = :application_id
            ORDER BY al.LanguageID
            """
        ),
        {
            "application_id": application_id
        }
    )

    return result.mappings().all()


def get_application_questionnaires(
    connection,
    application_id
):
    """
    Retrieve questionnaires associated with an application.
    """

    result = connection.execute(
        text(
            """
            SELECT
                aq.QuestionnaireID,
                aq.IsTranslationRequired,
                aq.TargetLanguage,
                q.LanguageID,
                q.Title,
                q.Scale,
                q.Version
            FROM ApplicationQuestionnaires aq
            INNER JOIN Questionnaires q
                ON aq.QuestionnaireID = q.QuestionnaireID
            WHERE aq.ApplicationID = :application_id
            ORDER BY aq.QuestionnaireID
            """
        ),
        {
            "application_id": application_id
        }
    )

    return result.mappings().all()


# ============================================================
# CREATE APPLICATION
# ============================================================

@application_bp.route(
    "/api/application",
    methods=["POST"]
)
@jwt_required()
def create_application():
    if not validate_csrf():
        return {
            "status": "failed",
            "message": "CSRF validation failed"
        }, 403


    try:

        data = request.get_json()

        if not data:
            return {
                "status": "failed",
                "message": "No data provided"
            }, 400

        # ----------------------------------------------------
        # Draft status
        # ----------------------------------------------------

        is_draft = data.get("is_draft", False)

        if isinstance(is_draft, str):

            if is_draft.lower() == "true":
                is_draft = True

            elif is_draft.lower() == "false":
                is_draft = False

            else:
                return {
                    "status": "failed",
                    "message": "is_draft must be true or false"
                }, 400

        if not isinstance(is_draft, bool):
            return {
                "status": "failed",
                "message": "is_draft must be true or false"
            }, 400

        # ----------------------------------------------------
        # Logged-in user
        # ----------------------------------------------------

        try:

            user_id = int(get_jwt_identity())

        except (ValueError, TypeError):

            return {
                "status": "failed",
                "message": "Invalid user identity"
            }, 401

        # ----------------------------------------------------
        # Application fields
        # ----------------------------------------------------

        # Existing API names remain supported; revised frontend names are
        # accepted as aliases for the same existing database fields.
        organisation_name = get_frontend_value(
            data, "organisation_name", "organisation"
        )
        project_name = get_frontend_value(
            data, "project_name", "projectName"
        )
        organisation_address = get_frontend_value(
            data, "organisation_address", "address"
        )
        postcode = get_frontend_value(data, "postcode")
        country = get_frontend_value(
            data, "country", "countryOfOrganisation"
        )
        organisation_type = get_frontend_value(
            data, "organisation_type", "organisationType"
        )
        is_non_profit = get_frontend_value(
            data, "is_non_profit", "isNonProfit"
        )
        type_of_study = get_frontend_value(
            data, "type_of_study", "typeOfStudy"
        )
        setting = get_frontend_value(data, "setting")
        demographic = get_frontend_value(data, "demographic")
        geographical_location = get_frontend_value(
            data, "geographical_location", "geographicalLocation"
        )
        country_of_study = get_frontend_value(
            data, "country_of_study", "countryOfStudy"
        )
        lmic_status = get_frontend_value(
            data, "lmic_status", "lmicStatus"
        )
        who_region = get_frontend_value(
            data, "who_region", "whoRegion"
        )
        start_date = get_frontend_value(
            data, "start_date", "startDate"
        )
        end_date = get_frontend_value(
            data, "end_date", "endDate"
        )
        time_point_1 = get_frontend_value(
            data, "time_point_1", "timePoint1"
        )
        time_point_2 = get_frontend_value(
            data, "time_point_2", "timePoint2"
        )
        time_point_3 = get_frontend_value(
            data, "time_point_3", "timePoint3"
        )
        total_participants = get_frontend_value(
            data, "total_participants", "totalParticipants",
            "totalAdministrations"
        )
        which_scales = get_frontend_value(
            data, "which_scales", "scaleMode"
        )
        authorised_officer_name = get_frontend_value(
            data, "authorised_officer_name", "authorisedOfficerName"
        )
        authorised_officer_email = get_frontend_value(
            data, "authorised_officer_email", "authorisedOfficerEmail"
        )
        authorised_officer_title = get_frontend_value(
            data, "authorised_officer_title", "authorisedOfficerRole"
        )

        # ----------------------------------------------------
        # Multiple languages
        # ----------------------------------------------------

        try:

            language_ids = validate_id_list(
                get_frontend_list(data, "language_ids", "language"),
                "language_ids"
            )

            questionnaire_ids = validate_id_list(
                get_frontend_list(data, "questionnaire_ids", "questionnaires"),
                "questionnaire_ids"
            )

        except ValueError as e:

            return {
                "status": "failed",
                "message": str(e)
            }, 400

        # ----------------------------------------------------
        # Required fields
        # ----------------------------------------------------

        if is_draft:

            if not organisation_name:
                organisation_name = "Draft Application"
            else:
                organisation_name = str(
                    organisation_name
                ).strip()

                if not organisation_name:
                    organisation_name = "Draft Application"

            if not project_name:
                project_name = "Draft Project"
            else:
                project_name = str(
                    project_name
                ).strip()

                if not project_name:
                    project_name = "Draft Project"

        else:

            if not organisation_name:
                return {
                    "status": "failed",
                    "message": "Organisation name is required"
                }, 400

            if not project_name:
                return {
                    "status": "failed",
                    "message": "Project name is required"
                }, 400

            organisation_name = str(
                organisation_name
            ).strip()

            project_name = str(
                project_name
            ).strip()

            if not organisation_name:
                return {
                    "status": "failed",
                    "message": (
                        "Organisation name cannot be empty"
                    )
                }, 400

            if not project_name:
                return {
                    "status": "failed",
                    "message": (
                        "Project name cannot be empty"
                    )
                }, 400

        # ----------------------------------------------------
        # Email validation
        # ----------------------------------------------------

        if authorised_officer_email:

            authorised_officer_email = str(
                authorised_officer_email
            ).strip()

            if (
                "@" not in authorised_officer_email
                or "." not in authorised_officer_email
            ):

                return {
                    "status": "failed",
                    "message": (
                        "Invalid authorised officer email"
                    )
                }, 400

        # ----------------------------------------------------
        # Date validation
        # ----------------------------------------------------

        start_date_object = None
        end_date_object = None

        if start_date:

            try:

                start_date_object = datetime.strptime(
                    str(start_date),
                    "%Y-%m-%d"
                )

            except ValueError:

                return {
                    "status": "failed",
                    "message": (
                        "start_date must use "
                        "YYYY-MM-DD format"
                    )
                }, 400

        if end_date:

            try:

                end_date_object = datetime.strptime(
                    str(end_date),
                    "%Y-%m-%d"
                )

            except ValueError:

                return {
                    "status": "failed",
                    "message": (
                        "end_date must use "
                        "YYYY-MM-DD format"
                    )
                }, 400

        if (
            start_date_object
            and end_date_object
            and start_date_object >= end_date_object
        ):

            return {
                "status": "failed",
                "message": (
                    "start_date must be before end_date"
                )
            }, 400

        # ----------------------------------------------------
        # Participant validation
        # ----------------------------------------------------

        if total_participants is not None:

            try:

                total_participants = int(
                    total_participants
                )

            except (ValueError, TypeError):

                return {
                    "status": "failed",
                    "message": (
                        "total_participants "
                        "must be a number"
                    )
                }, 400

            if total_participants < 0:

                return {
                    "status": "failed",
                    "message": (
                        "total_participants "
                        "cannot be negative"
                    )
                }, 400

        # ----------------------------------------------------
        # Status
        # ----------------------------------------------------

        application_status = (
            "Draft"
            if is_draft
            else "Pending"
        )

        # ----------------------------------------------------
        # Save application
        # ----------------------------------------------------

        with engine.begin() as connection:

            # Validate languages
            validate_languages(
                connection,
                language_ids
            )

            # Validate questionnaires
            validate_questionnaires(
                connection,
                questionnaire_ids
            )

            # ------------------------------------------------
            # Insert application
            # ------------------------------------------------

            result = connection.execute(
                text(
                    """
                    INSERT INTO Applications
                    (
                        UserID,
                        OrganisationName,
                        OrganisationAddress,
                        Postcode,
                        Country,
                        OrganisationType,
                        IsNonProfit,
                        ProjectName,
                        TypeOfStudy,
                        Setting,
                        Demographic,
                        GeographicalLocation,
                        CountryOfStudy,
                        LMICStatus,
                        WHORegion,
                        StartDate,
                        EndDate,
                        TimePoint1,
                        TimePoint2,
                        TimePoint3,
                        TotalParticipants,
                        WhichScales,
                        AuthorisedOfficerName,
                        AuthorisedOfficerEmail,
                        AuthorisedOfficerTitle,
                        ApplicationStatus,
                        IsDraft
                    )
                    OUTPUT
    INSERTED.ApplicationID,
    INSERTED.UserID,
    INSERTED.OrganisationName,
    INSERTED.ProjectName,
    INSERTED.AuthorisedOfficerEmail,
    INSERTED.ApplicationStatus,
    INSERTED.IsDraft,
    INSERTED.CreatedAt
                    VALUES
                    (
                        :user_id,
                        :organisation_name,
                        :organisation_address,
                        :postcode,
                        :country,
                        :organisation_type,
                        :is_non_profit,
                        :project_name,
                        :type_of_study,
                        :setting,
                        :demographic,
                        :geographical_location,
                        :country_of_study,
                        :lmic_status,
                        :who_region,
                        :start_date,
                        :end_date,
                        :time_point_1,
                        :time_point_2,
                        :time_point_3,
                        :total_participants,
                        :which_scales,
                        :authorised_officer_name,
                        :authorised_officer_email,
                        :authorised_officer_title,
                        :application_status,
                        :is_draft
                    )
                    """
                ),
                {
                    "user_id": user_id,
                    "organisation_name": organisation_name,
                    "organisation_address": organisation_address,
                    "postcode": postcode,
                    "country": country,
                    "organisation_type": organisation_type,
                    "is_non_profit": is_non_profit,
                    "project_name": project_name,
                    "type_of_study": type_of_study,
                    "setting": setting,
                    "demographic": demographic,
                    "geographical_location":
                        geographical_location,
                    "country_of_study":
                        country_of_study,
                    "lmic_status": lmic_status,
                    "who_region": who_region,
                    "start_date": start_date_object,
                    "end_date": end_date_object,
                    "time_point_1": time_point_1,
                    "time_point_2": time_point_2,
                    "time_point_3": time_point_3,
                    "total_participants":
                        total_participants,
                    "which_scales": which_scales,
                    "authorised_officer_name":
                        authorised_officer_name,
                    "authorised_officer_email":
                        authorised_officer_email,
                    "authorised_officer_title":
                        authorised_officer_title,
                    "application_status":
                        application_status,
                    "is_draft": is_draft
                }
            )

            application = (
                result.mappings().fetchone()
            )

            application_id = (
                application["ApplicationID"]
            )
            # Get applicant email
            user_result = connection.execute(
                text("""
                    SELECT Email
                    FROM Users
                    WHERE UserID = :user_id
                """),
                {
                    "user_id": user_id
                }
            ).mappings().fetchone()

            applicant_email = (
                user_result["Email"]
                if user_result
                else None
            )

            # ------------------------------------------------
            # Save languages
            # ------------------------------------------------

            save_application_languages(
                connection,
                application_id,
                language_ids
            )

            # ------------------------------------------------
            # Save questionnaires
            # ------------------------------------------------

            save_application_questionnaires(
                connection,
                application_id,
                questionnaire_ids
            )
        # ------------------------------------------------
        # Send application received email
        # ------------------------------------------------

        if not is_draft and applicant_email:

            with engine.connect() as email_connection:

                questionnaire_result = email_connection.execute(
                    text("""
                        SELECT q.Title
                        FROM ApplicationQuestionnaires aq
                        INNER JOIN Questionnaires q
                            ON aq.QuestionnaireID = q.QuestionnaireID
                        WHERE aq.ApplicationID = :application_id
                        ORDER BY q.QuestionnaireID
                    """),
                    {
                        "application_id": application_id
                    }
                )

                questionnaire_names = [
                    row["Title"]
                    for row in questionnaire_result.mappings().all()
                ]

            email_app = {
                "ApplicantName": applicant_email,
                "OrganisationName":
                    application["OrganisationName"],
                "Reference":
                    f"HLQ-{application_id}",
                "ProjectName":
                    application["ProjectName"],
                "QuestionnaireList":
                    ", ".join(questionnaire_names)
                    if questionnaire_names
                    else "None selected"
            }

            # ------------------------------------------------
            # Send confirmation email to applicant
            # ------------------------------------------------

            send_email(
                to=applicant_email,
                subject="HLQ Application Received",
                template="application_received",
                email_type="ApplicationReceived",
                application_id=application_id,
                app=email_app
            )

            # ------------------------------------------------
            # Send new application notification to authorised officer
            # ------------------------------------------------

            authorised_officer_email = application[
                "AuthorisedOfficerEmail"
            ]

            if authorised_officer_email:
                send_email(
                    to=authorised_officer_email,
                    subject=(
                        f"New HLQ licence application: "
                        f"{application['ProjectName']}"
                    ),
                    template="new_application_admin",
                    email_type="NewApplicationOfficer",
                    application_id=application_id,
                    app=email_app
                )
        return {

            "status": "success",
            "message": (
                "Draft application saved successfully"
                if is_draft
                else "Application submitted successfully"
            ),
            "application": {
                "ApplicationID":
                    application["ApplicationID"],

                "UserID":
                    application["UserID"],

                "OrganisationName":
                    application["OrganisationName"],

                "ProjectName":
                    application["ProjectName"],

                "ApplicationStatus":
                    application["ApplicationStatus"],

                "IsDraft":
                    application["IsDraft"],

                "CreatedAt":
                    str(application["CreatedAt"]),

                "LanguageIDs":
                    language_ids,

                "QuestionnaireIDs":
                    questionnaire_ids
            }
        }, 201

    except ValueError as e:

        return {
            "status": "failed",
            "message": str(e)
        }, 400

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500


# ============================================================
# GET USER'S SUBMITTED APPLICATIONS
# ============================================================

@application_bp.route(
    "/api/applications",
    methods=["GET"]
)
@jwt_required()
def get_user_applications():

    try:

        user_id = int(
            get_jwt_identity()
        )

        with engine.connect() as connection:

            result = connection.execute(
                text(
                    """
                    SELECT
    a.ApplicationID,
    a.UserID,
    a.OrganisationName,
    a.ProjectName,
    a.ApplicationStatus,
    a.IsDraft,
    a.ApprovalDate,
    a.RejectionReason,
    a.CreatedAt,

    l.LicenceNumber,
    l.IssueDate,
    l.IssuedStatus
    

FROM Applications a

LEFT JOIN Licences l
    ON l.ApplicationID = a.ApplicationID

WHERE a.UserID = :user_id
  AND a.IsDraft = 0

ORDER BY a.CreatedAt DESC
                    """
                ),
                {
                    "user_id": user_id
                }
            )

            applications = result.mappings().all()

        return {
            "status": "success",
            "applications": [
                {
                    "ApplicationID": application["ApplicationID"],
                    "UserID": application["UserID"],
                    "OrganisationName": application["OrganisationName"],
                    "ProjectName": application["ProjectName"],
                    "ApplicationStatus": application["ApplicationStatus"],
                    "IsDraft": application["IsDraft"],
                    "ApprovalDate": (
                        str(application["ApprovalDate"])
                        if application["ApprovalDate"]
                        else None
                    ),
                    "RejectionReason": application["RejectionReason"],
                    "CreatedAt": (
                        str(application["CreatedAt"])
                        if application["CreatedAt"]
                        else None
                    ),
                    "LicenceNumber": application["LicenceNumber"],
                    "IssuedStatus": application["IssuedStatus"],
                    "LicenceIssueDate": (
                        str(application["IssueDate"])
                        if application["IssueDate"]
                        else None
                    )

                }
                for application in applications
            ]
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500



# ============================================================
# GET USER'S DRAFT APPLICATIONS
# ============================================================

@application_bp.route(
    "/api/applications/drafts",
    methods=["GET"]
)
@jwt_required()
def get_draft_applications():

    try:

        user_id = int(
            get_jwt_identity()
        )

        with engine.connect() as connection:

            result = connection.execute(
                text(
                    """
                    SELECT
                        ApplicationID,
                        UserID,
                        OrganisationName,
                        ProjectName,
                        ApplicationStatus,
                        IsDraft,
                        CreatedAt
                    FROM Applications
                    WHERE UserID = :user_id
                      AND IsDraft = 1
                    ORDER BY CreatedAt DESC
                    """
                ),
                {
                    "user_id": user_id
                }
            )

            drafts = result.mappings().all()

        return {
            "status": "success",
            "drafts": [
                {
                    "ApplicationID":
                        draft["ApplicationID"],

                    "UserID":
                        draft["UserID"],

                    "OrganisationName":
                        draft["OrganisationName"],

                    "ProjectName":
                        draft["ProjectName"],

                    "ApplicationStatus":
                        draft["ApplicationStatus"],

                    "IsDraft":
                        draft["IsDraft"],

                    "CreatedAt": (
                        str(draft["CreatedAt"])
                        if draft["CreatedAt"]
                        else None
                    )
                }
                for draft in drafts
            ]
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500


# ============================================================
# GET SINGLE APPLICATION
# ============================================================

@application_bp.route(
    "/api/application/<int:application_id>",
    methods=["GET"]
)
@jwt_required()
def get_application(application_id):

    current_user_id = int(get_jwt_identity())

    try:

        with engine.connect() as connection:

            application = connection.execute(
                text("""
                    SELECT
                        a.ApplicationID,
                        a.UserID,
                        a.OrganisationName,
                        a.ProjectName,
                        a.TypeOfStudy,
                        a.CountryOfStudy,
                        a.AuthorisedOfficerName,
                        a.AuthorisedOfficerEmail,
                        a.ApplicationStatus,
                        a.IsDraft,
                        a.ApprovalDate,
                        a.RejectionReason,
                        a.CreatedAt,
                        u.Email AS ApplicantEmail,

                        l.LicenceNumber,
l.IssueDate,
l.IssuedStatus

FROM Applications a

                    INNER JOIN Users u
                        ON a.UserID = u.UserID

                    LEFT JOIN Licences l
                        ON l.ApplicationID = a.ApplicationID

                    WHERE a.ApplicationID = :application_id
                      
                """),
                {
                    "application_id": application_id,

                }
            ).mappings().fetchone()

            if not application:
                return {
                    "status": "failed",
                    "message": "Application not found"
                }, 404

            questionnaire_result = connection.execute(
                text("""
                    SELECT q.Title
                    FROM ApplicationQuestionnaires aq
                    INNER JOIN Questionnaires q
                        ON aq.QuestionnaireID = q.QuestionnaireID
                    WHERE aq.ApplicationID = :application_id
                    ORDER BY q.QuestionnaireID
                """),
                {
                    "application_id": application_id
                }
            )

            questionnaires = [
                {
                    "Title": row["Title"]
                }
                for row in questionnaire_result.mappings().all()
            ]

            language_result = connection.execute(
                text("""
                    SELECT l.LanguageName
                    FROM ApplicationLanguages al
                    INNER JOIN Languages l
                        ON al.LanguageID = l.LanguageID
                    WHERE al.ApplicationID = :application_id
                    ORDER BY l.LanguageID
                """),
                {
                    "application_id": application_id
                }
            )

            languages = [
                {
                    "LanguageName": row["LanguageName"]
                }
                for row in language_result.mappings().all()
            ]

        licence = None

        if application["LicenceNumber"]:
            licence = {
                "LicenceNumber": application["LicenceNumber"],
                "IssuedStatus": application["IssuedStatus"],
                "IssueDate": (
                    str(application["IssueDate"])
                    if application["IssueDate"]
                    else None
                )
            }

        return {
            "status": "success",
            "application": {
                "ApplicationID":
                    application["ApplicationID"],

                "UserID":
                    application["UserID"],

                "ApplicantEmail":
                    application["ApplicantEmail"],

                "OrganisationName":
                    application["OrganisationName"],

                "ProjectName":
                    application["ProjectName"],

                "TypeOfStudy":
                    application["TypeOfStudy"],

                "CountryOfStudy":
                    application["CountryOfStudy"],

                "AuthorisedOfficerName":
                    application["AuthorisedOfficerName"],

                "AuthorisedOfficerEmail":
                    application["AuthorisedOfficerEmail"],

                "ApplicationStatus":
                    application["ApplicationStatus"],

                "IsDraft":
                    application["IsDraft"],

                "ApprovalDate": (
                    str(application["ApprovalDate"])
                    if application["ApprovalDate"]
                    else None
                ),

                "RejectionReason":
                    application["RejectionReason"],

                "CreatedAt": (
                    str(application["CreatedAt"])
                    if application["CreatedAt"]
                    else None
                ),

                "Questionnaires":
                    questionnaires,

                "Languages":
                    languages,

                "Licence":
                    licence
            }
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500
# ============================================================
# GET SINGLE DRAFT APPLICATION
# ============================================================

@application_bp.route(
    "/api/application/<int:application_id>/draft",
    methods=["GET"]
)
@jwt_required()
def get_draft_application(application_id):



    try:

        user_id = int(
            get_jwt_identity()
        )

        with engine.connect() as connection:

            result = connection.execute(
                text(
                    """
                    SELECT
                        ApplicationID,
                        UserID,
                        OrganisationName,
                        OrganisationAddress,
                        Postcode,
                        Country,
                        OrganisationType,
                        IsNonProfit,
                        ProjectName,
                        TypeOfStudy,
                        Setting,
                        Demographic,
                        GeographicalLocation,
                        CountryOfStudy,
                        LMICStatus,
                        WHORegion,
                        StartDate,
                        EndDate,
                        TimePoint1,
                        TimePoint2,
                        TimePoint3,
                        TotalParticipants,
                        WhichScales,
                        AuthorisedOfficerName,
                        AuthorisedOfficerEmail,
                        AuthorisedOfficerTitle,
                        ApplicationStatus,
                        IsDraft,
                        ApprovalDate,
                        RejectionReason,
                        CreatedAt
                    FROM Applications
                    WHERE ApplicationID = :application_id
                      AND UserID = :user_id
                      AND IsDraft = 1
                    """
                ),
                {
                    "application_id": application_id,
                    "user_id": user_id
                }
            )

            draft = (
                result.mappings().fetchone()
            )

            if not draft:

                return {
                    "status": "failed",
                    "message": "Draft application not found"
                }, 404

            languages = get_application_languages(
                connection,
                application_id
            )

            questionnaires = (
                get_application_questionnaires(
                    connection,
                    application_id
                )
            )

        return {
            "status": "success",
            "application": {

                "ApplicationID":
                    draft["ApplicationID"],

                "UserID":
                    draft["UserID"],

                "OrganisationName":
                    draft["OrganisationName"],

                "OrganisationAddress":
                    draft["OrganisationAddress"],

                "Postcode":
                    draft["Postcode"],

                "Country":
                    draft["Country"],

                "OrganisationType":
                    draft["OrganisationType"],

                "IsNonProfit":
                    draft["IsNonProfit"],

                "ProjectName":
                    draft["ProjectName"],

                "TypeOfStudy":
                    draft["TypeOfStudy"],

                "Setting":
                    draft["Setting"],

                "Demographic":
                    draft["Demographic"],

                "GeographicalLocation":
                    draft["GeographicalLocation"],

                "CountryOfStudy":
                    draft["CountryOfStudy"],

                "LMICStatus":
                    draft["LMICStatus"],

                "WHORegion":
                    draft["WHORegion"],

                "StartDate": (
                    str(draft["StartDate"])
                    if draft["StartDate"]
                    else None
                ),

                "EndDate": (
                    str(draft["EndDate"])
                    if draft["EndDate"]
                    else None
                ),

                "TimePoint1":
                    draft["TimePoint1"],

                "TimePoint2":
                    draft["TimePoint2"],

                "TimePoint3":
                    draft["TimePoint3"],

                "TotalParticipants":
                    draft["TotalParticipants"],

                "WhichScales":
                    draft["WhichScales"],

                "AuthorisedOfficerName":
                    draft["AuthorisedOfficerName"],

                "AuthorisedOfficerEmail":
                    draft["AuthorisedOfficerEmail"],

                "AuthorisedOfficerTitle":
                    draft["AuthorisedOfficerTitle"],

                "ApplicationStatus":
                    draft["ApplicationStatus"],

                "IsDraft":
                    draft["IsDraft"],

                "ApprovalDate": (
                    str(draft["ApprovalDate"])
                    if draft["ApprovalDate"]
                    else None
                ),

                "RejectionReason":
                    draft["RejectionReason"],

                "CreatedAt": (
                    str(draft["CreatedAt"])
                    if draft["CreatedAt"]
                    else None
                ),

                "Languages": [
                    {
                        "LanguageID":
                            language["LanguageID"],

                        "LanguageCode":
                            language["LanguageCode"],

                        "LanguageName":
                            language["LanguageName"]
                    }
                    for language in languages
                ],

                "Questionnaires": [
                    {
                        "QuestionnaireID":
                            questionnaire["QuestionnaireID"],

                        "LanguageID":
                            questionnaire["LanguageID"],

                        "Title":
                            questionnaire["Title"],

                        "Scale":
                            questionnaire["Scale"],

                        "Version":
                            questionnaire["Version"],

                        "IsTranslationRequired":
                            questionnaire[
                                "IsTranslationRequired"
                            ],

                        "TargetLanguage":
                            questionnaire[
                                "TargetLanguage"
                            ]
                    }
                    for questionnaire in questionnaires
                ]
            }
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500


# ============================================================
# UPDATE EXISTING DRAFT APPLICATION
# ============================================================

@application_bp.route(
    "/api/application/<int:application_id>/draft",
    methods=["PUT"]
)
@jwt_required()
def update_draft_application(application_id):
    if not validate_csrf():
        return {
            "status": "failed",
            "message": "CSRF validation failed"
        }, 403

    try:

        data = request.get_json()

        if not data:

            return {
                "status": "failed",
                "message": "No data provided"
            }, 400

        user_id = int(
            get_jwt_identity()
        )

        # ----------------------------------------------------
        # Application fields
        # ----------------------------------------------------

        organisation_name = get_frontend_value(data, "organisation_name", "organisation")

        project_name = get_frontend_value(data, "project_name", "projectName")

        organisation_address = get_frontend_value(data, "organisation_address", "address")

        postcode = data.get("postcode")
        country = get_frontend_value(data, "country", "countryOfOrganisation")
        organisation_type = get_frontend_value(data, "organisation_type", "organisationType")

        is_non_profit = get_frontend_value(data, "is_non_profit", "isNonProfit")

        type_of_study = get_frontend_value(data, "type_of_study", "typeOfStudy")

        setting = data.get("setting")

        demographic = data.get(
            "demographic"
        )

        geographical_location = get_frontend_value(data, "geographical_location", "geographicalLocation")

        country_of_study = get_frontend_value(data, "country_of_study", "countryOfStudy")

        lmic_status = get_frontend_value(data, "lmic_status", "lmicStatus")

        who_region = get_frontend_value(data, "who_region", "whoRegion")

        start_date = get_frontend_value(data, "start_date", "startDate")

        end_date = get_frontend_value(data, "end_date", "endDate")

        time_point_1 = get_frontend_value(data, "time_point_1", "timePoint1")

        time_point_2 = get_frontend_value(data, "time_point_2", "timePoint2")

        time_point_3 = get_frontend_value(data, "time_point_3", "timePoint3")

        total_participants = get_frontend_value(data, "total_participants", "totalParticipants", "totalAdministrations")

        which_scales = get_frontend_value(data, "which_scales", "scaleMode")

        authorised_officer_name = get_frontend_value(data, "authorised_officer_name", "authorisedOfficerName")

        authorised_officer_email = get_frontend_value(data, "authorised_officer_email", "authorisedOfficerEmail")

        authorised_officer_title = get_frontend_value(data, "authorised_officer_title", "authorisedOfficerRole")

        # ----------------------------------------------------
        # Determine whether relationship fields were supplied
        # ----------------------------------------------------

        language_ids_supplied = (
            "language_ids" in data or "language" in data
        )

        questionnaire_ids_supplied = (
            "questionnaire_ids" in data or "questionnaires" in data
        )

        # ----------------------------------------------------
        # Validate IDs
        # ----------------------------------------------------

        try:

            language_ids = validate_id_list(
                get_frontend_list(data, "language_ids", "language"),
                "language_ids"
            )

            questionnaire_ids = validate_id_list(
                get_frontend_list(data, "questionnaire_ids", "questionnaires"),
                "questionnaire_ids"
            )

        except ValueError as e:

            return {
                "status": "failed",
                "message": str(e)
            }, 400

        # ----------------------------------------------------
        # NOT NULL fields
        # ----------------------------------------------------

        if not organisation_name:

            organisation_name = "Draft Application"

        else:

            organisation_name = str(
                organisation_name
            ).strip()

            if not organisation_name:

                organisation_name = "Draft Application"

        if not project_name:

            project_name = "Draft Project"

        else:

            project_name = str(
                project_name
            ).strip()

            if not project_name:

                project_name = "Draft Project"

        # ----------------------------------------------------
        # Email validation
        # ----------------------------------------------------

        if authorised_officer_email:

            authorised_officer_email = str(
                authorised_officer_email
            ).strip()

            if (
                "@" not in authorised_officer_email
                or "." not in authorised_officer_email
            ):

                return {
                    "status": "failed",
                    "message": (
                        "Invalid authorised officer email"
                    )
                }, 400

        # ----------------------------------------------------
        # Date validation
        # ----------------------------------------------------

        start_date_object = None
        end_date_object = None

        if start_date:

            try:

                start_date_object = datetime.strptime(
                    str(start_date),
                    "%Y-%m-%d"
                )

            except ValueError:

                return {
                    "status": "failed",
                    "message": (
                        "start_date must use "
                        "YYYY-MM-DD format"
                    )
                }, 400

        if end_date:

            try:

                end_date_object = datetime.strptime(
                    str(end_date),
                    "%Y-%m-%d"
                )

            except ValueError:

                return {
                    "status": "failed",
                    "message": (
                        "end_date must use "
                        "YYYY-MM-DD format"
                    )
                }, 400

        if (
            start_date_object
            and end_date_object
            and start_date_object >= end_date_object
        ):

            return {
                "status": "failed",
                "message": (
                    "start_date must be before end_date"
                )
            }, 400

        # ----------------------------------------------------
        # Participant validation
        # ----------------------------------------------------

        if total_participants is not None:

            try:

                total_participants = int(
                    total_participants
                )

            except (ValueError, TypeError):

                return {
                    "status": "failed",
                    "message": (
                        "total_participants "
                        "must be a number"
                    )
                }, 400

            if total_participants < 0:

                return {
                    "status": "failed",
                    "message": (
                        "total_participants "
                        "cannot be negative"
                    )
                }, 400

        # ----------------------------------------------------
        # Update draft
        # ----------------------------------------------------

        with engine.begin() as connection:

            # ------------------------------------------------
            # Confirm ownership and draft status
            # ------------------------------------------------

            draft = connection.execute(
                text(
                    """
                    SELECT ApplicationID
                    FROM Applications
                    WHERE ApplicationID = :application_id
                      AND UserID = :user_id
                      AND IsDraft = 1
                    """
                ),
                {
                    "application_id": application_id,
                    "user_id": user_id
                }
            ).mappings().fetchone()

            if not draft:

                return {
                    "status": "failed",
                    "message": "Draft application not found"
                }, 404

            # ------------------------------------------------
            # Validate languages
            # ------------------------------------------------

            if language_ids_supplied:

                validate_languages(
                    connection,
                    language_ids
                )

            # ------------------------------------------------
            # Validate questionnaires
            # ------------------------------------------------

            if questionnaire_ids_supplied:

                validate_questionnaires(
                    connection,
                    questionnaire_ids
                )

            # ------------------------------------------------
            # Update main application
            # ------------------------------------------------

            connection.execute(
                text(
                    """
                    UPDATE Applications
                    SET
                        OrganisationName =
                            :organisation_name,

                        OrganisationAddress =
                            :organisation_address,

                        Postcode =
                            :postcode,

                        Country =
                            :country,

                        OrganisationType =
                            :organisation_type,

                        IsNonProfit =
                            :is_non_profit,

                        ProjectName =
                            :project_name,

                        TypeOfStudy =
                            :type_of_study,

                        Setting =
                            :setting,

                        Demographic =
                            :demographic,

                        GeographicalLocation =
                            :geographical_location,

                        CountryOfStudy =
                            :country_of_study,

                        LMICStatus =
                            :lmic_status,

                        WHORegion =
                            :who_region,

                        StartDate =
                            :start_date,

                        EndDate =
                            :end_date,

                        TimePoint1 =
                            :time_point_1,

                        TimePoint2 =
                            :time_point_2,

                        TimePoint3 =
                            :time_point_3,

                        TotalParticipants =
                            :total_participants,

                        WhichScales =
                            :which_scales,

                        AuthorisedOfficerName =
                            :authorised_officer_name,

                        AuthorisedOfficerEmail =
                            :authorised_officer_email,

                        AuthorisedOfficerTitle =
                            :authorised_officer_title

                    WHERE ApplicationID =
                        :application_id

                      AND UserID =
                        :user_id

                      AND IsDraft = 1
                    """
                ),
                {
                    "organisation_name":
                        organisation_name,

                    "organisation_address":
                        organisation_address,

                    "postcode":
                        postcode,

                    "country":
                        country,

                    "organisation_type":
                        organisation_type,

                    "is_non_profit":
                        is_non_profit,

                    "project_name":
                        project_name,

                    "type_of_study":
                        type_of_study,

                    "setting":
                        setting,

                    "demographic":
                        demographic,

                    "geographical_location":
                        geographical_location,

                    "country_of_study":
                        country_of_study,

                    "lmic_status":
                        lmic_status,

                    "who_region":
                        who_region,

                    "start_date":
                        start_date_object,

                    "end_date":
                        end_date_object,

                    "time_point_1":
                        time_point_1,

                    "time_point_2":
                        time_point_2,

                    "time_point_3":
                        time_point_3,

                    "total_participants":
                        total_participants,

                    "which_scales":
                        which_scales,

                    "authorised_officer_name":
                        authorised_officer_name,

                    "authorised_officer_email":
                        authorised_officer_email,

                    "authorised_officer_title":
                        authorised_officer_title,

                    "application_id":
                        application_id,

                    "user_id":
                        user_id
                }
            )

            # ------------------------------------------------
            # Replace languages
            # ------------------------------------------------

            if language_ids_supplied:

                connection.execute(
                    text(
                        """
                        DELETE FROM ApplicationLanguages
                        WHERE ApplicationID =
                            :application_id
                        """
                    ),
                    {
                        "application_id":
                            application_id
                    }
                )

                save_application_languages(
                    connection,
                    application_id,
                    language_ids
                )

            # ------------------------------------------------
            # Replace questionnaires
            # ------------------------------------------------

            if questionnaire_ids_supplied:

                connection.execute(
                    text(
                        """
                        DELETE FROM ApplicationQuestionnaires
                        WHERE ApplicationID =
                            :application_id
                        """
                    ),
                    {
                        "application_id":
                            application_id
                    }
                )

                save_application_questionnaires(
                    connection,
                    application_id,
                    questionnaire_ids
                )

        return {
            "status": "success",
            "message": (
                "Draft application saved successfully"
            ),
            "application_id":
                application_id,

            "is_draft":
                True,

            "LanguageIDs": (
                language_ids
                if language_ids_supplied
                else None
            ),

            "QuestionnaireIDs": (
                questionnaire_ids
                if questionnaire_ids_supplied
                else None
            )
        }, 200

    except ValueError as e:

        return {
            "status": "failed",
            "message": str(e)
        }, 400

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500


# ============================================================
# GENERATE UNIQUE LICENCE NUMBER
# ============================================================

@application_bp.route(
    "/api/licence/<int:application_id>",
    methods=["POST"]
)
@jwt_required()
def generate_licence(application_id):

    try:

        licence_number = (
            f"LIC-{datetime.now().year}-"
            f"{uuid.uuid4().hex[:8].upper()}"
        )

        with engine.begin() as connection:

            # ------------------------------------------------
            # Check application exists
            # ------------------------------------------------

            application = connection.execute(
                text(
                    """
                    SELECT ApplicationID
                    FROM Applications
                    WHERE ApplicationID =
                        :application_id
                    """
                ),
                {
                    "application_id":
                        application_id
                }
            ).mappings().fetchone()

            if not application:

                return {
                    "status": "failed",
                    "message": "Application not found"
                }, 404

            # ------------------------------------------------
            # Check existing licence
            # ------------------------------------------------

            existing_licence = connection.execute(
                text(
                    """
                    SELECT
                        LicenceID,
                        LicenceNumber,
                        IssuedStatus
                    FROM Licences
                    WHERE ApplicationID =
                        :application_id
                    """
                ),
                {
                    "application_id":
                        application_id
                }
            ).mappings().fetchone()

            if existing_licence:

                return {
                    "status": "success",
                    "message":
                        "Licence already exists",

                    "licence": {

                        "LicenceID":
                            existing_licence[
                                "LicenceID"
                            ],

                        "LicenceNumber":
                            existing_licence[
                                "LicenceNumber"
                            ],

                        "IssuedStatus":
                            existing_licence[
                                "IssuedStatus"
                            ]
                    }
                }, 200

            # ------------------------------------------------
            # Create licence
            # ------------------------------------------------

            result = connection.execute(
                text(
                    """
                    INSERT INTO Licences
                    (
                        ApplicationID,
                        LicenceNumber,
                        IssuedStatus,
                        IssueDate
                    )
                    OUTPUT
                        INSERTED.LicenceID,
                        INSERTED.ApplicationID,
                        INSERTED.LicenceNumber,
                        INSERTED.IssuedStatus,
                        INSERTED.IssueDate
                    VALUES
                    (
                        :application_id,
                        :licence_number,
                        'Issued',
                        :issued_date
                    )
                    """
                ),
                {
                    "application_id":
                        application_id,

                    "licence_number":
                        licence_number,

                    "issued_date":
                        datetime.now()
                }
            )

            licence = (
                result.mappings().fetchone()
            )

        return {
            "status": "success",
            "message":
                "Licence generated successfully",

            "licence": {

                "LicenceID":
                    licence["LicenceID"],

                "ApplicationID":
                    licence["ApplicationID"],

                "LicenceNumber":
                    licence["LicenceNumber"],

                "IssuedStatus":
                    licence["IssuedStatus"],

                "IssueDate":
                    str(licence["IssueDate"])
            }
        }, 201

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500


# ============================================================
# STORE ELECTRONIC SIGNATURE
# ============================================================

@application_bp.route(
    "/api/application/<int:application_id>/signature",
    methods=["POST"]
)
@jwt_required()
def store_signature(application_id):
    if not validate_csrf():
        return {
            "status": "failed",
            "message": "CSRF validation failed"
        }, 403

    current_user_id = int(get_jwt_identity())

    try:

        data = request.get_json() or {}

        signer_name = str(
            data.get("signer_name", "")
        ).strip()

        signer_email = str(
            data.get("signer_email", "")
        ).strip()

        signature_data = str(
            data.get("signature_data", "")
        ).strip()

        # ----------------------------------------------------
        # Required fields
        # ----------------------------------------------------

        if (
                not signer_name
                or len(signer_name) < 2
                or len(signer_name) > 150
        ):
            return {
                "status": "failed",
                "message": "Enter your full legal name"
            }, 400

        if not signer_email:
            return {
                "status": "failed",
                "message": "Signer email is required"
            }, 400

        if not signature_data:
            return {
                "status": "failed",
                "message": "Signature is required"
            }, 400

        if not signature_data.startswith("data:image/png;base64,"):
            return {
                "status": "failed",
                "message": "Invalid signature format"
            }, 400

        if "@" not in signer_email or "." not in signer_email:
            return {
                "status": "failed",
                "message": "Invalid signer email"
            }, 400

        # S5: Applicant must accept the licence agreement declaration
        if data.get("agree") is not True:
            return {
                "status": "failed",
                "message": "You must accept the licence agreement declaration"
            }, 400

        with engine.begin() as connection:

            # ------------------------------------------------
            # Get application
            # ------------------------------------------------

            application = connection.execute(
                text("""
                    SELECT
                        a.ApplicationID,
                        a.UserID,
                        a.OrganisationName,
                        a.ProjectName,
                        a.TypeOfStudy,
                        a.CountryOfStudy,
                        a.AuthorisedOfficerName,
                        a.AuthorisedOfficerEmail,
                        a.ApplicationStatus,
                        u.Email AS ApplicantEmail
                    FROM Applications a
                    INNER JOIN Users u
                        ON a.UserID = u.UserID
                    WHERE a.ApplicationID = :application_id
                """),
                {
                    "application_id": application_id
                }
            ).mappings().fetchone()

            if not application:
                return {
                    "status": "failed",
                    "message": "Application not found"
                }, 404

            # S5: Only the applicant can be the signer
            if signer_email.lower() != application["ApplicantEmail"].lower():
                return {
                    "status": "failed",
                    "message": "The signer email must match the applicant email"
                }, 403

            # S5: Only the applicant can be the signer
            if signer_email.lower() != application["ApplicantEmail"].lower():
                return {
                    "status": "failed",
                    "message": "The signer email must match the applicant email"
                }, 403

            # ------------------------------------------------
            # Only the applicant who owns the application
            # can complete the signing workflow.
            # ------------------------------------------------

            if int(application["UserID"]) != current_user_id:
                return {
                    "status": "failed",
                    "message": "You are not allowed to sign this application"
                }, 403

            # ------------------------------------------------
            # Application must be approved
            # ------------------------------------------------

            if application["ApplicationStatus"] != "Approved":
                return {
                    "status": "failed",
                    "message": (
                        "The application must be approved "
                        "before the agreement can be signed"
                    )
                }, 409

            # ------------------------------------------------
            # Check existing signature
            # ------------------------------------------------

            existing_signature = connection.execute(
                text("""
                    SELECT SignatureID
                    FROM ElectronicSignatures
                    WHERE ApplicationID = :application_id
                """),
                {
                    "application_id": application_id
                }
            ).mappings().fetchone()

            if existing_signature:
                return {
                    "status": "failed",
                    "message": (
                        "A signature already exists "
                        "for this application"
                    )
                }, 409

            # ------------------------------------------------
            # Store electronic signature
            # ------------------------------------------------

            signature_result = connection.execute(
                text("""
                    INSERT INTO ElectronicSignatures
                    (
                        ApplicationID,
                        SignerName,
                        SignerEmail,
                        SignatureData
                    )
                    OUTPUT
                        INSERTED.SignatureID,
                        INSERTED.SignedAt
                    VALUES
                    (
                        :application_id,
                        :signer_name,
                        :signer_email,
                        :signature_data
                    )
                """),
                {
                    "application_id": application_id,
                    "signer_name": signer_name,
                    "signer_email": signer_email,
                    "signature_data": signature_data
                }
            )

            signature = (
                signature_result
                .mappings()
                .fetchone()
            )

            # ------------------------------------------------
            # Generate licence number
            # ------------------------------------------------

            licence_number = (
                f"LIC-{datetime.now().year}-"
                f"{uuid.uuid4().hex[:8].upper()}"
            )

            # ------------------------------------------------
            # Check if licence already exists
            # ------------------------------------------------

            existing_licence = connection.execute(
                text("""
                    SELECT
                        LicenceID,
                        LicenceNumber,
                        IssuedStatus,
                        IssueDate
                    FROM Licences
                    WHERE ApplicationID = :application_id
                """),
                {
                    "application_id": application_id
                }
            ).mappings().fetchone()

            if existing_licence:

                licence = existing_licence

            else:

                licence_result = connection.execute(
                    text("""
                        INSERT INTO Licences
                        (
                            ApplicationID,
                            LicenceNumber,
                            IssuedStatus,
                            IssueDate
                        )
                        OUTPUT
                            INSERTED.LicenceID,
                            INSERTED.ApplicationID,
                            INSERTED.LicenceNumber,
                            INSERTED.IssuedStatus,
                            INSERTED.IssueDate
                        VALUES
                        (
                            :application_id,
                            :licence_number,
                            'Issued',
                            GETDATE()
                        )
                    """),
                    {
                        "application_id": application_id,
                        "licence_number": licence_number
                    }
                )

                licence = (
                    licence_result
                    .mappings()
                    .fetchone()
                )

            # ------------------------------------------------
            # Get questionnaire names
            # ------------------------------------------------

            questionnaire_result = connection.execute(
                text("""
                    SELECT q.Title
                    FROM ApplicationQuestionnaires aq
                    INNER JOIN Questionnaires q
                        ON aq.QuestionnaireID = q.QuestionnaireID
                    WHERE aq.ApplicationID = :application_id
                    ORDER BY q.QuestionnaireID
                """),
                {
                    "application_id": application_id
                }
            )

            questionnaire_names = [
                row["Title"]
                for row in questionnaire_result.mappings().all()
            ]

            # ------------------------------------------------
            # Get language names
            # ------------------------------------------------

            language_result = connection.execute(
                text("""
                    SELECT l.LanguageName
                    FROM ApplicationLanguages al
                    INNER JOIN Languages l
                        ON al.LanguageID = l.LanguageID
                    WHERE al.ApplicationID = :application_id
                    ORDER BY l.LanguageID
                """),
                {
                    "application_id": application_id
                }
            )

            language_names = [
                row["LanguageName"]
                for row in language_result.mappings().all()
            ]

        # ====================================================
        # Build application data for PDF/email
        # ====================================================

        licence_application = {
            "ApplicationID": application["ApplicationID"],
            "OrganisationName":
                application["OrganisationName"],
            "ProjectName":
                application["ProjectName"],
            "TypeOfStudy":
                application["TypeOfStudy"],
            "CountryOfStudy":
                application["CountryOfStudy"],
            "AuthorisedOfficerName":
                application["AuthorisedOfficerName"],
            "AuthorisedOfficerEmail":
                application["AuthorisedOfficerEmail"],
            "ApplicantEmail":
                application["ApplicantEmail"],
            "QuestionnaireList":
                ", ".join(questionnaire_names)
                if questionnaire_names
                else "None selected",
            "LanguageList":
                ", ".join(language_names)
                if language_names
                else "None selected",
            "SignerName": signer_name,
            "SignerEmail": signer_email,
            "SignatureData": signature_data,
            "SignedAt": signature["SignedAt"],
            "LicenceNumber":
                licence["LicenceNumber"],
            "IssueDate":
                licence["IssueDate"]
        }

        # ====================================================
        # Generate PDF
        # ====================================================

        pdf_bytes = build_licence_pdf(
            licence_application
        )

        # ====================================================
        # Send licence email
        # ====================================================

        send_email(
            to=application["ApplicantEmail"],
            subject=(
                f"Your HLQ licence "
                f"{licence['LicenceNumber']} has been issued"
            ),
            template="licence_issued",
            email_type="LicenceIssued",
            application_id=application_id,
            sent_by=current_user_id,
            attachments=[
                (
                    f"HLQ-Licence-{licence['LicenceNumber']}.pdf",
                    "application/pdf",
                    pdf_bytes
                )
            ],
            app=licence_application
        )

        return {
            "status": "success",
            "message": (
                "Agreement signed and licence issued successfully"
            ),
            "licence": {
                "LicenceID":
                    licence["LicenceID"],
                "ApplicationID":
                    licence["ApplicationID"],
                "LicenceNumber":
                    licence["LicenceNumber"],
                "IssuedStatus":
                    licence["IssuedStatus"],
                "IssueDate":
                    str(licence["IssueDate"])
            }
        }, 201

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500




# ============================================================
# DOWNLOAD LICENCE PDF
# ============================================================

@application_bp.route(
    "/api/application/<int:application_id>/licence.pdf",
    methods=["GET"]
)
@jwt_required()
def download_licence_pdf(application_id):

    current_user_id = int(get_jwt_identity())

    try:

        with engine.connect() as connection:

            application = connection.execute(
                text("""
                    SELECT
                        a.ApplicationID,
                        a.UserID,
                        a.OrganisationName,
                        a.ProjectName,
                        a.TypeOfStudy,
                        a.CountryOfStudy,
                        a.AuthorisedOfficerName,
                        a.AuthorisedOfficerEmail,
                        u.Email AS ApplicantEmail,

                        l.LicenceNumber,
                        l.IssueDate,

                        es.SignerName,
                        es.SignerEmail,
                        es.SignatureData,
                        es.SignedAt

                    FROM Applications a

                    INNER JOIN Users u
                        ON a.UserID = u.UserID

                    INNER JOIN Licences l
                        ON l.ApplicationID = a.ApplicationID

                    INNER JOIN ElectronicSignatures es
    ON es.ApplicationID = a.ApplicationID

                    WHERE a.ApplicationID =
                        :application_id
                """),
                {
                    "application_id": application_id
                }
            ).mappings().fetchone()

            if not application:
                return {
                    "status": "failed",
                    "message": "Licence not found"
                }, 404



            questionnaire_result = connection.execute(
                text("""
                    SELECT q.Title
                    FROM ApplicationQuestionnaires aq
                    INNER JOIN Questionnaires q
                        ON aq.QuestionnaireID = q.QuestionnaireID
                    WHERE aq.ApplicationID = :application_id
                    ORDER BY q.QuestionnaireID
                """),
                {
                    "application_id": application_id
                }
            )

            questionnaire_names = [
                row["Title"]
                for row in questionnaire_result.mappings().all()
            ]

            language_result = connection.execute(
                text("""
                    SELECT l.LanguageName
                    FROM ApplicationLanguages al
                    INNER JOIN Languages l
                        ON al.LanguageID = l.LanguageID
                    WHERE al.ApplicationID = :application_id
                    ORDER BY l.LanguageID
                """),
                {
                    "application_id": application_id
                }
            )

            language_names = [
                row["LanguageName"]
                for row in language_result.mappings().all()
            ]

        licence_application = {
            "ApplicationID":
                application["ApplicationID"],
            "OrganisationName":
                application["OrganisationName"],
            "ProjectName":
                application["ProjectName"],
            "TypeOfStudy":
                application["TypeOfStudy"],
            "CountryOfStudy":
                application["CountryOfStudy"],
            "AuthorisedOfficerName":
                application["AuthorisedOfficerName"],
            "AuthorisedOfficerEmail":
                application["AuthorisedOfficerEmail"],
            "ApplicantEmail":
                application["ApplicantEmail"],
            "QuestionnaireList":
                ", ".join(questionnaire_names)
                if questionnaire_names
                else "None selected",
            "LanguageList":
                ", ".join(language_names)
                if language_names
                else "None selected",
            "SignerName":
                application["SignerName"],
            "SignerEmail":
                application["SignerEmail"],
            "SignatureData":
                application["SignatureData"],
            "SignedAt":
                application["SignedAt"],
            "LicenceNumber":
                application["LicenceNumber"],
            "IssueDate":
                application["IssueDate"]
        }

        pdf_bytes = build_licence_pdf(
            licence_application
        )

        return send_file(
            io.BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=(
                f"HLQ-Licence-"
                f"{application['LicenceNumber']}.pdf"
            )
        )

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500

# ============================================================
# RESEND LICENCE EMAIL
# ============================================================

@application_bp.route(
    "/api/application/<int:application_id>/resend-licence",
    methods=["POST"]
)
@jwt_required()
def resend_licence(application_id):

    current_user_id = int(get_jwt_identity())
    claims = get_jwt()
    current_user_role = claims.get("role")

    if current_user_role != "Admin":
        return {
            "status": "failed",
            "message": "Admin access required"
        }, 403

    try:

        with engine.connect() as connection:

            application = connection.execute(
                text("""
                    SELECT
                        a.ApplicationID,
                        a.OrganisationName,
                        a.ProjectName,
                        a.TypeOfStudy,
                        a.CountryOfStudy,
                        a.AuthorisedOfficerName,
                        a.AuthorisedOfficerEmail,

                        u.Email AS ApplicantEmail,

                        l.LicenceNumber,
                        l.IssueDate,
                        l.IssuedStatus,
                
                         
                        es.SignerName,
                        es.SignerEmail,
                        es.SignatureData,
                        es.SignedAt

                    FROM Applications a

                    INNER JOIN Users u
                        ON a.UserID = u.UserID

                    INNER JOIN Licences l
                        ON l.ApplicationID = a.ApplicationID

                    LEFT JOIN ElectronicSignatures es
    ON es.ApplicationID = a.ApplicationID

                    WHERE a.ApplicationID = :application_id
                """),
                {
                    "application_id": application_id
                }
            ).mappings().fetchone()

            if not application:
                return {
                    "status": "failed",
                    "message": "Licence not found"
                }, 404

            if application["IssuedStatus"] != "Issued":
                return {
                    "status": "failed",
                    "message": "Licence has not been issued"
                }, 403

            if not application["SignatureData"]:
                return {
                    "status": "failed",
                    "message": "Licence has not been signed"
                }, 403

            # ------------------------------------------------
            # Get questionnaires
            # ------------------------------------------------

            questionnaire_result = connection.execute(
                text("""
                    SELECT q.Title
                    FROM ApplicationQuestionnaires aq
                    INNER JOIN Questionnaires q
                        ON aq.QuestionnaireID = q.QuestionnaireID
                    WHERE aq.ApplicationID = :application_id
                    ORDER BY q.QuestionnaireID
                """),
                {
                    "application_id": application_id
                }
            )

            questionnaire_names = [
                row["Title"]
                for row in questionnaire_result.mappings().all()
            ]

            # ------------------------------------------------
            # Get languages
            # ------------------------------------------------

            language_result = connection.execute(
                text("""
                    SELECT l.LanguageName
                    FROM ApplicationLanguages al
                    INNER JOIN Languages l
                        ON al.LanguageID = l.LanguageID
                    WHERE al.ApplicationID = :application_id
                    ORDER BY l.LanguageID
                """),
                {
                    "application_id": application_id
                }
            )

            language_names = [
                row["LanguageName"]
                for row in language_result.mappings().all()
            ]

        # ----------------------------------------------------
        # Build licence PDF data
        # ----------------------------------------------------

        licence_application = {
            "ApplicationID":
                application["ApplicationID"],

            "OrganisationName":
                application["OrganisationName"],

            "ProjectName":
                application["ProjectName"],

            "TypeOfStudy":
                application["TypeOfStudy"],

            "CountryOfStudy":
                application["CountryOfStudy"],

            "AuthorisedOfficerName":
                application["AuthorisedOfficerName"],

            "AuthorisedOfficerEmail":
                application["AuthorisedOfficerEmail"],

            "ApplicantEmail":
                application["ApplicantEmail"],

            "QuestionnaireList":
                ", ".join(questionnaire_names)
                if questionnaire_names
                else "None selected",

            "LanguageList":
                ", ".join(language_names)
                if language_names
                else "None selected",

            "SignerName":
                application["SignerName"],

            "SignerEmail":
                application["SignerEmail"],

            "SignatureData":
                application["SignatureData"],

            "SignedAt":
                application["SignedAt"],

            "LicenceNumber":
                application["LicenceNumber"],

            "IssueDate":
                application["IssueDate"]
        }

        # ----------------------------------------------------
        # Generate PDF
        # ----------------------------------------------------

        pdf_bytes = build_licence_pdf(
            licence_application
        )

        # ----------------------------------------------------
        # Send licence email to applicant
        # ----------------------------------------------------

        email_result = send_email(
            to=application["ApplicantEmail"],
            subject=(
                f"Your HLQ licence "
                f"{application['LicenceNumber']} has been issued"
            ),
            template="licence_issued",
            email_type="LicenceIssued",
            application_id=application_id,
            sent_by=current_user_id,
            app=licence_application,
            attachments=[
                (
                    f"HLQ-Licence-"
                    f"{application['LicenceNumber']}.pdf",
                    "application/pdf",
                    pdf_bytes
                )
            ]
        )

        if email_result["Status"] != "Sent":
            return {
                "status": "failed",
                "message": email_result.get(
                    "Error",
                    "Email could not be sent"
                )
            }, 502

        return {
            "status": "success",
            "message": "Licence email sent successfully"
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500
# ============================================================
# UPDATE APPLICATION STATUS
# ============================================================

@application_bp.route(
    "/api/application/<int:application_id>/status",
    methods=["PUT"]
)
@jwt_required()
def update_application_status(application_id):

    current_user_id = get_jwt_identity()
    claims = get_jwt()
    current_user_role = claims.get("role")

    if current_user_role != "Admin":
        return {
            "status": "failed",
            "message": "Admin access required"
        }, 403

    try:
        data = request.get_json() or {}

        status = str(data.get("status", "")).strip()
        rejection_reason = str(
            data.get("rejection_reason", "")
        ).strip()

        if status not in ["Approved", "Rejected"]:
            return {
                "status": "failed",
                "message": "Status must be Approved or Rejected"
            }, 400

        if status == "Rejected" and not rejection_reason:
            return {
                "status": "failed",
                "message": "Rejection reason is required"
            }, 400

        with engine.begin() as connection:

            application = connection.execute(
                text("""
                    SELECT
                        ApplicationID,
                        ApplicationStatus
                    FROM Applications
                    WHERE ApplicationID = :application_id
                """),
                {
                    "application_id": application_id
                }
            ).mappings().first()

            if not application:
                return {
                    "status": "failed",
                    "message": "Application not found"
                }, 404

            connection.execute(
                text("""
                    UPDATE Applications
                    SET
                        ApplicationStatus = :application_status,
                        ApprovalDate = CASE
                            WHEN :application_status = 'Approved'
                            THEN GETDATE()
                            ELSE NULL
                        END,
                        RejectionReason = CASE
                            WHEN :application_status = 'Rejected'
                            THEN :rejection_reason
                            ELSE NULL
                        END
                    WHERE ApplicationID = :application_id
                """),
                {
                    "application_status": status,
                    "rejection_reason": rejection_reason,
                    "application_id": application_id
                }
            )

        # ------------------------------------------------
        # Send application decision email
        # ------------------------------------------------

        with engine.connect() as email_connection:

            application_result = email_connection.execute(
                text("""
                    SELECT
    a.OrganisationName,
    a.ProjectName,
    a.AuthorisedOfficerName,
    a.AuthorisedOfficerEmail,
    u.Email AS ApplicantEmail
FROM Applications a
INNER JOIN Users u
    ON a.UserID = u.UserID
WHERE a.ApplicationID = :application_id
AND a.UserID = :current_user_id
                """),
                {
                    "application_id": application_id
                }
            ).mappings().fetchone()

            questionnaire_result = email_connection.execute(
                text("""
                    SELECT q.Title
                    FROM ApplicationQuestionnaires aq
                    INNER JOIN Questionnaires q
                        ON aq.QuestionnaireID = q.QuestionnaireID
                    WHERE aq.ApplicationID = :application_id
                    ORDER BY q.QuestionnaireID
                """),
                {
                    "application_id": application_id
                }
            )

            questionnaire_names = [
                row["Title"]
                for row in questionnaire_result.mappings().all()
            ]

        if application_result:

            applicant_email = application_result["ApplicantEmail"]

            email_app = {
                "ApplicationID": application_id,
                "ApplicantName": application_result["ApplicantEmail"],
                "ApplicantEmail": application_result["ApplicantEmail"],
                "OrganisationName": application_result["OrganisationName"],
                "Reference": f"HLQ-{application_id}",
                "ProjectName": application_result["ProjectName"],
                "QuestionnaireList": "See application",
                "RejectionReason": rejection_reason
            }

            if status == "Approved":

                send_email(
                    to=applicant_email,
                    subject="Action needed: sign your HLQ licence agreement",
                    template="agreement_request",
                    email_type="AgreementRequest",
                    application_id=application_id,
                    sent_by=int(current_user_id),
                    app=email_app
                )

            elif status == "Rejected":

                send_email(
                    to=applicant_email,
                    subject="HLQ Application Rejected",
                    template="application_rejected",
                    email_type="ApplicationRejected",
                    application_id=application_id,
                    sent_by=int(current_user_id),
                    app=email_app
                )

        return {
            "status": "success",
            "message": f"Application {status.lower()} successfully",
            "application_id": application_id,
            "application_status": status
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500