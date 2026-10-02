from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy import create_engine, text

from config import DATABASE_URI
from mailer import send_email

admin_bp = Blueprint("admin", __name__)

engine = create_engine(DATABASE_URI)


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
    claims = get_jwt()
    current_user_role = claims.get("role")

    if current_user_role != "Admin":
        return jsonify({
            "status": "failed",
            "message": "Admin access required"
        }), 403

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT
    a.ApplicationID,
    a.UserID,
    u.Email AS ApplicantEmail,

    a.OrganisationName,
    a.OrganisationAddress,
    a.Postcode,
    a.Country,
    a.OrganisationType,
    a.IsNonProfit,

    a.ProjectName,
    a.TypeOfStudy,
    a.Setting,
    a.Demographic,
    a.GeographicalLocation,
    a.CountryOfStudy,
    a.LMICStatus,
    a.WHORegion,

    a.StartDate,
    a.EndDate,
    a.TimePoint1,
    a.TimePoint2,
    a.TimePoint3,

    a.TotalParticipants,
    a.WhichScales,

    a.AuthorisedOfficerName,
    a.AuthorisedOfficerEmail,
    a.AuthorisedOfficerTitle,

    a.ApplicationStatus,
    a.IsDraft,
    a.ApprovalDate,
    a.RejectionReason,
    a.CreatedAt,

    l.LicenceNumber,
    l.IssuedStatus AS LicenceStatus,
    l.IssueDate AS LicenceIssueDate,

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
    a.ApplicationID,
    a.UserID,
    u.Email,

    a.OrganisationName,
    a.OrganisationAddress,
    a.Postcode,
    a.Country,
    a.OrganisationType,
    a.IsNonProfit,

    a.ProjectName,
    a.TypeOfStudy,
    a.Setting,
    a.Demographic,
    a.GeographicalLocation,
    a.CountryOfStudy,
    a.LMICStatus,
    a.WHORegion,

    a.StartDate,
    a.EndDate,
    a.TimePoint1,
    a.TimePoint2,
    a.TimePoint3,

    a.TotalParticipants,
    a.WhichScales,

    a.AuthorisedOfficerName,
    a.AuthorisedOfficerEmail,
    a.AuthorisedOfficerTitle,

    a.ApplicationStatus,
    a.IsDraft,
    a.ApprovalDate,
    a.RejectionReason,
    a.CreatedAt,

    l.LicenceNumber,
    l.IssuedStatus,
    l.IssueDate

ORDER BY a.CreatedAt DESC
                """)
            )

            applications = [
                dict(row)
                for row in result.mappings()
            ]

        for application in applications:

            for key in (
                    "StartDate",
                    "EndDate",
                    "CreatedAt",
                    "ApprovalDate",
                    "LicenceIssueDate"
            ):
                if application.get(key):
                    application[key] = str(application[key])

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
        # EMAIL TESTING
        # ============================================================


@admin_bp.route(
    "/api/admin/email/status",
    methods=["GET"]
)
@jwt_required()
def admin_email_status():
    claims = get_jwt()

    if claims.get("role") != "Admin":
        return jsonify({
            "status": "failed",
            "message": "Admin access required"
        }), 403

    mail_server = current_app.config.get("MAIL_SERVER")

    return jsonify({
        "status": "success",
        "configured": bool(mail_server),
        "mail_server": mail_server,
        "mail_port": current_app.config.get("MAIL_PORT"),
        "suggested_to": current_app.config.get(
            "ADMIN_NOTIFY_EMAIL"
        )
    }), 200


@admin_bp.route(
    "/api/admin/email/test",
    methods=["POST"]
)
@jwt_required()
def admin_test_email():
    claims = get_jwt()

    if claims.get("role") != "Admin":
        return jsonify({
            "status": "failed",
            "message": "Admin access required"
        }), 403

    data = request.get_json() or {}

    to = data.get("to")
    email_type = data.get("type", "basic")

    if not to:
        return jsonify({
            "status": "failed",
            "message": "Recipient email is required"
        }), 400

    allowed_types = {
        "basic",
        "submitted",
        "approved",
        "rejected",
        "licence",
        "all"
    }

    if email_type not in allowed_types:
        return jsonify({
            "status": "failed",
            "message": "Invalid email test type"
        }), 400

    try:

        current_user_id = int(
            get_jwt_identity()
        )

        # ----------------------------------------------------
        # Sample application data used for testing templates
        # ----------------------------------------------------

        test_app = {
            "ApplicationID": 999999,
            "ApplicantName": "HLQ Test Applicant",
            "ApplicantEmail": to,
            "OrganisationName": "HLQ Test Organisation",
            "Reference": "HLQ-TEST",
            "ProjectName": "HLQ Email Testing",
            "QuestionnaireList": "TEST HLQ Questionnaire",
            "RejectionReason": "This is a test rejection reason.",
            "LicenceNumber": "LIC-TEST-2026",
            "SignerName": "HLQ Test Applicant",
            "SignerEmail": to,
            "SignedAt": "29 September 2026",
            "IssueDate": "29 September 2026",
            "LanguageList": "English",
            "AuthorisedOfficerName": "Test Authorised Officer",
            "AuthorisedOfficerEmail": "test.officer@example.com"
        }

        results = []

        # ----------------------------------------------------
        # BASIC TEST
        # ----------------------------------------------------

        if email_type in ("basic", "all"):
            record = send_email(
                to=to,
                subject="HLQ Email Service Test",
                template="test_email",
                email_type="EmailTest",
                sent_by=current_user_id,
                app=test_app
            )

            results.append({
                "type": "Basic test",
                "status": record["Status"],
                "error": record["Error"]
            })

        # ----------------------------------------------------
        # APPLICATION SUBMITTED
        # ----------------------------------------------------

        if email_type in ("submitted", "all"):
            record = send_email(
                to=to,
                subject="HLQ Application Received",
                template="application_received",
                email_type="ApplicationReceivedTest",
                application_id=None,
                sent_by=current_user_id,
                app=test_app
            )

            results.append({
                "type": "Application submitted",
                "status": record["Status"],
                "error": record["Error"]
            })

        # ----------------------------------------------------
        # APPLICATION APPROVED
        # ----------------------------------------------------

        if email_type in ("approved", "all"):
            record = send_email(
                to=to,
                subject="Action needed: sign your HLQ licence agreement",
                template="agreement_request",
                email_type="AgreementRequestTest",
                application_id=None,
                sent_by=current_user_id,
                app=test_app
            )

            results.append({
                "type": "Application approved",
                "status": record["Status"],
                "error": record["Error"]
            })

        # ----------------------------------------------------
        # APPLICATION REJECTED
        # ----------------------------------------------------

        if email_type in ("rejected", "all"):
            record = send_email(
                to=to,
                subject="HLQ Application Rejected",
                template="application_rejected",
                email_type="ApplicationRejectedTest",
                application_id=None,
                sent_by=current_user_id,
                app=test_app
            )

            results.append({
                "type": "Application rejected",
                "status": record["Status"],
                "error": record["Error"]
            })

        # ----------------------------------------------------
        # LICENCE ISSUED
        # ----------------------------------------------------

        if email_type in ("licence", "all"):
            record = send_email(
                to=to,
                subject=(
                    "Your HLQ licence "
                    "LIC-TEST-2026 has been issued"
                ),
                template="licence_issued",
                email_type="LicenceIssuedTest",
                application_id=None,
                sent_by=current_user_id,
                app=test_app
            )

            results.append({
                "type": "Licence issued",
                "status": record["Status"],
                "error": record["Error"]
            })

        failed = [
            item
            for item in results
            if item["status"] == "Failed"
        ]

        if failed:
            return jsonify({
                "status": "failed",
                "message": "One or more test emails failed",
                "results": results
            }), 502

        return jsonify({
            "status": "success",
            "message": "Test email sent successfully",
            "results": results
        }), 200

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500


@admin_bp.route(
    "/api/admin/application/<int:application_id>",
    methods=["GET"]
)
@jwt_required()
def get_admin_application(application_id):
    claims = get_jwt()

    if claims.get("role") != "Admin":
        return jsonify({
            "status": "failed",
            "message": "Admin access required"
        }), 403

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT
                        a.ApplicationID,
                        a.UserID,
                        u.Email AS ApplicantEmail,

                        a.OrganisationName,
                        a.ProjectName,
                        a.TypeOfStudy,
                        a.CountryOfStudy,

                        a.AuthorisedOfficerName,
                        a.AuthorisedOfficerEmail,
                        a.AuthorisedOfficerTitle,

                        a.ApplicationStatus,
                        a.IsDraft,
                        a.ApprovalDate,
                        a.RejectionReason,
                        a.CreatedAt,

                        l.LicenceNumber,
                        l.IssuedStatus,
                        l.IssueDate

                    FROM Applications a

                    INNER JOIN Users u
                        ON a.UserID = u.UserID

                    LEFT JOIN Licences l
                        ON l.ApplicationID = a.ApplicationID

                    WHERE a.ApplicationID = :application_id
                """),
                {
                    "application_id": application_id
                }
            )

            application = result.mappings().first()

        if not application:
            return jsonify({
                "status": "failed",
                "message": "Application not found"
            }), 404

        licence = None

        if application["LicenceNumber"]:
            licence = {
                "LicenceNumber":
                    application["LicenceNumber"],

                "IssuedStatus":
                    application["IssuedStatus"],

                "IssueDate":
                    str(application["IssueDate"])
                    if application["IssueDate"]
                    else None
            }

        return jsonify({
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

                "StudyOutline":
                    None,

                "ChiefInvestigatorName":
                    None,

                "TypeOfStudy":
                    application["TypeOfStudy"],

                "CountryOfStudy":
                    application["CountryOfStudy"],

                "AuthorisedOfficerName":
                    application["AuthorisedOfficerName"],

                "AuthorisedOfficerEmail":
                    application["AuthorisedOfficerEmail"],

                "AuthorisedOfficerTitle":
                    application["AuthorisedOfficerTitle"],

                "ApplicationStatus":
                    application["ApplicationStatus"],

                "IsDraft":
                    application["IsDraft"],

                "ApprovalDate":
                    str(application["ApprovalDate"])
                    if application["ApprovalDate"]
                    else None,

                "RejectionReason":
                    application["RejectionReason"],

                "CreatedAt":
                    str(application["CreatedAt"])
                    if application["CreatedAt"]
                    else None,

                "Questionnaires": [],

                "Languages": [],

                "Licence": licence
            }
        }), 200

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500


@admin_bp.route(
    "/api/admin/application/<int:application_id>/email",
    methods=["POST"]
)
@jwt_required()
def admin_send_email(application_id):
    claims = get_jwt()

    if claims.get("role") != "Admin":
        return jsonify({
            "status": "failed",
            "message": "Admin access required"
        }), 403

    data = request.get_json() or {}

    to = data.get("to")
    subject = data.get("subject")
    message = data.get("message")

    if not to or not subject or not message:
        return jsonify({
            "status": "failed",
            "message": "Recipient, subject and message are required"
        }), 400

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT
                        a.ApplicationID,
                        a.OrganisationName,
                        a.ProjectName,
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
            )

            application = result.mappings().first()

        if not application:
            return jsonify({
                "status": "failed",
                "message": "Application not found"
            }), 404

        app_data = {
            "ApplicantName": application["ApplicantEmail"],
            "OrganisationName": application["OrganisationName"],
            "Reference": f"HLQ-{application_id}",
            "ProjectName": application["ProjectName"],
            "QuestionnaireList": "See application"
        }

        record = send_email(
            to=to,
            subject=subject,
            template="custom_message",
            email_type="AdminMessage",
            application_id=application_id,
            sent_by=int(get_jwt_identity()),
            app=app_data,
            message=message
        )

        if record["Status"] == "Failed":
            return jsonify({
                "status": "failed",
                "message": record["Error"]
            }), 502

        return jsonify({
            "status": "success",
            "message": "Email sent successfully",
            "email": {
                "Recipient": record["Recipient"],
                "Subject": record["Subject"],
                "Status": record["Status"]
            }
        }), 201

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500


@admin_bp.route(
    "/api/admin/application/<int:application_id>/emails",
    methods=["GET"]
)
@jwt_required()
def admin_email_history(application_id):
    claims = get_jwt()

    if claims.get("role") != "Admin":
        return jsonify({
            "status": "failed",
            "message": "Admin access required"
        }), 403

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT
                        EmailID,
                        Recipient,
                        Subject,
                        Body,
                        EmailType,
                        Status,
                        Error,
                        SentAt
                    FROM EmailLog
                    WHERE ApplicationID = :application_id
                    ORDER BY EmailID DESC
                """),
                {
                    "application_id": application_id
                }
            )

            emails = result.mappings().all()

        return jsonify({
            "status": "success",
            "emails": [
                {
                    **dict(email),
                    "SentAt": str(email["SentAt"])
                }
                for email in emails
            ]
        }), 200

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500


# ============================================================
# AUTHORISED OFFICER
# ============================================================

@admin_bp.route("/api/officer/applications", methods=["GET"])
@jwt_required()
def officer_applications():
    claims = get_jwt()

    if claims.get("role") != "AuthorisedOfficer":
        return jsonify({
            "status": "failed",
            "message": "Authorised Officer access required"
        }), 403

    current_user_id = int(get_jwt_identity())

    try:
        with engine.connect() as connection:

            officer_result = connection.execute(
                text("""
                    SELECT Email
                    FROM Users
                    WHERE UserID = :user_id
                """),
                {"user_id": current_user_id}
            )

            officer = officer_result.mappings().first()

            if not officer:
                return jsonify({
                    "status": "failed",
                    "message": "Officer account not found"
                }), 404

            result = connection.execute(
                text("""
                    SELECT
    a.ApplicationID,
    a.UserID,
    u.Email AS ApplicantEmail,
    a.OrganisationName,
    a.OrganisationAddress,
    a.Postcode,
    a.Country,
    a.OrganisationType,
    a.IsNonProfit,
    a.ProjectName,
    a.TypeOfStudy,
    a.Setting,
    a.Demographic,
    a.GeographicalLocation,
    a.CountryOfStudy,
    a.LMICStatus,
    a.WHORegion,
    a.StartDate,
    a.EndDate,
    a.TimePoint1,
    a.TimePoint2,
    a.TimePoint3,
    a.TotalParticipants,
    a.WhichScales,
    a.AuthorisedOfficerName,
    a.AuthorisedOfficerEmail,
    a.AuthorisedOfficerTitle,
    a.ApplicationStatus,
    a.IsDraft,
    a.ApprovalDate,
    a.RejectionReason,
    a.CreatedAt,
    l.LicenceNumber,
    l.IssuedStatus AS LicenceStatus,
    l.IssueDate AS LicenceIssueDate,

    STRING_AGG(lang.LanguageName, ', ')
        AS Languages

FROM Applications a

INNER JOIN Users u
    ON a.UserID = u.UserID

LEFT JOIN Licences l
    ON l.ApplicationID = a.ApplicationID

LEFT JOIN ApplicationLanguages al
    ON al.ApplicationID = a.ApplicationID

LEFT JOIN Languages lang
    ON lang.LanguageID = al.LanguageID

WHERE
    LOWER(LTRIM(RTRIM(a.AuthorisedOfficerEmail)))
        = LOWER(LTRIM(RTRIM(:officer_email)))
    AND ISNULL(a.IsDraft, 0) = 0

GROUP BY
    a.ApplicationID,
    a.UserID,
    u.Email,
    a.OrganisationName,
    a.OrganisationAddress,
    a.Postcode,
    a.Country,
    a.OrganisationType,
    a.IsNonProfit,
    a.ProjectName,
    a.TypeOfStudy,
    a.Setting,
    a.Demographic,
    a.GeographicalLocation,
    a.CountryOfStudy,
    a.LMICStatus,
    a.WHORegion,
    a.StartDate,
    a.EndDate,
    a.TimePoint1,
    a.TimePoint2,
    a.TimePoint3,
    a.TotalParticipants,
    a.WhichScales,
    a.AuthorisedOfficerName,
    a.AuthorisedOfficerEmail,
    a.AuthorisedOfficerTitle,
    a.ApplicationStatus,
    a.IsDraft,
    a.ApprovalDate,
    a.RejectionReason,
    a.CreatedAt,
    l.LicenceNumber,
    l.IssuedStatus,
    l.IssueDate

ORDER BY a.CreatedAt DESC
                """),
                {
                    "officer_email": officer["Email"]
                }
            )

            applications = [
                dict(row)
                for row in result.mappings()
            ]

        for application in applications:

            for key in (
                    "StartDate",
                    "EndDate",
                    "CreatedAt",
                    "ApprovalDate",
                    "LicenceIssueDate"
            ):
                if application.get(key):
                    application[key] = str(
                        application[key]
                    )

        return jsonify({
            "status": "success",
            "applications": applications
        }), 200

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500


@admin_bp.route(
    "/api/officer/application/<int:application_id>",
    methods=["GET"]
)
@jwt_required()
def get_officer_application(application_id):
    claims = get_jwt()

    if claims.get("role") != "AuthorisedOfficer":
        return jsonify({
            "status": "failed",
            "message": "Authorised Officer access required"
        }), 403

    try:

        officer_user_id = int(
            get_jwt_identity()
        )

        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT
                        a.ApplicationID,
                        a.UserID,
                        u.Email AS ApplicantEmail,
                        a.OrganisationName,
                        a.OrganisationAddress,
                        a.Postcode,
                        a.Country,
                        a.OrganisationType,
                        a.IsNonProfit,
                        a.ProjectName,
                        a.TypeOfStudy,
                        a.Setting,
                        a.Demographic,
                        a.GeographicalLocation,
                        a.CountryOfStudy,
                        a.LMICStatus,
                        a.WHORegion,
                        a.StartDate,
                        a.EndDate,
                        a.TimePoint1,
                        a.TimePoint2,
                        a.TimePoint3,
                        a.TotalParticipants,
                        a.WhichScales,
                        a.AuthorisedOfficerName,
                        a.AuthorisedOfficerEmail,
                        a.AuthorisedOfficerTitle,
                        a.ApplicationStatus,
                        a.IsDraft,
                        a.ApprovalDate,
                        a.RejectionReason,
                        a.CreatedAt
                    FROM Applications a
                    INNER JOIN Users u
                        ON a.UserID = u.UserID
                    INNER JOIN Users officer
                        ON officer.UserID = :officer_user_id
                    WHERE
                        a.ApplicationID = :application_id
                        AND officer.Role = 'AuthorisedOfficer'
                        AND LOWER(
                            LTRIM(
                                RTRIM(
                                    a.AuthorisedOfficerEmail
                                )
                            )
                        )
                        =
                        LOWER(
                            LTRIM(
                                RTRIM(
                                    officer.Email
                                )
                            )
                        )
                """),
                {
                    "application_id": application_id,
                    "officer_user_id": officer_user_id
                }
            )

            application = result.mappings().first()

        if not application:
            return jsonify({
                "status": "failed",
                "message":
                    "Application not found or not assigned to you"
            }), 404

        application = dict(application)

        for key in (
                "StartDate",
                "EndDate",
                "ApprovalDate",
                "CreatedAt"
        ):
            if application.get(key):
                application[key] = str(
                    application[key]
                )

        return jsonify({
            "status": "success",
            "application": application
        }), 200

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500


@admin_bp.route(
    "/api/officer/application/<int:application_id>/status",
    methods=["PUT"]
)
@jwt_required()
def officer_update_application_status(application_id):
    claims = get_jwt()

    if claims.get("role") != "AuthorisedOfficer":
        return jsonify({
            "status": "failed",
            "message": "Authorised Officer access required"
        }), 403

    current_user_id = int(get_jwt_identity())

    data = request.get_json() or {}

    new_status = data.get("status")
    rejection_reason = data.get("rejection_reason")

    if new_status not in ("Approved", "Rejected"):
        return jsonify({
            "status": "failed",
            "message": "Status must be Approved or Rejected"
        }), 400

    if new_status == "Rejected" and not rejection_reason:
        return jsonify({
            "status": "failed",
            "message": "A rejection reason is required"
        }), 400

    try:

        with engine.begin() as connection:

            officer_result = connection.execute(
                text("""
                    SELECT Email
                    FROM Users
                    WHERE UserID = :user_id
                """),
                {
                    "user_id": current_user_id
                }
            )

            officer = officer_result.mappings().first()

            if not officer:
                return jsonify({
                    "status": "failed",
                    "message": "Officer account not found"
                }), 404

            application_result = connection.execute(
                text("""
                    SELECT
                        ApplicationID,
                        AuthorisedOfficerEmail
                    FROM Applications
                    WHERE ApplicationID = :application_id
                """),
                {
                    "application_id": application_id
                }
            )

            application = application_result.mappings().first()

            if not application:
                return jsonify({
                    "status": "failed",
                    "message": "Application not found"
                }), 404

            if (
                    not application["AuthorisedOfficerEmail"]
                    or application["AuthorisedOfficerEmail"].lower()
                    != officer["Email"].lower()
            ):
                return jsonify({
                    "status": "failed",
                    "message": "This application is not assigned to you"
                }), 403

            if new_status == "Approved":

                connection.execute(
                    text("""
                        UPDATE Applications
                        SET
                            ApplicationStatus = 'Approved',
                            ApprovalDate = GETDATE(),
                            RejectionReason = NULL
                        WHERE ApplicationID = :application_id
                    """),
                    {
                        "application_id": application_id
                    }
                )

            else:

                connection.execute(
                    text("""
                        UPDATE Applications
                        SET
                            ApplicationStatus = 'Rejected',
                            ApprovalDate = NULL,
                            RejectionReason = :rejection_reason
                        WHERE ApplicationID = :application_id
                    """),
                    {
                        "application_id": application_id,
                        "rejection_reason": rejection_reason
                    }
                )

        # ----------------------------------------------------
        # Send applicant email
        # ----------------------------------------------------

        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT
                        a.ApplicationID,
                        a.OrganisationName,
                        a.ProjectName,
                        a.ApplicationStatus,
                        a.RejectionReason,
                        u.Email AS ApplicantEmail
                    FROM Applications a
                    INNER JOIN Users u
                        ON a.UserID = u.UserID
                    WHERE a.ApplicationID = :application_id
                """),
                {
                    "application_id": application_id
                }
            )

            email_application = result.mappings().first()

        if email_application:

            email_app = {
                "ApplicationID":
                    application_id,

                "ApplicantName":
                    email_application["ApplicantEmail"],

                "OrganisationName":
                    email_application["OrganisationName"],

                "Reference":
                    f"HLQ-{application_id}",

                "ProjectName":
                    email_application["ProjectName"],

                "QuestionnaireList":
                    "See application",

                "RejectionReason":
                    email_application["RejectionReason"]
            }
            if new_status == "Approved":

                send_email(
                    to=email_application["ApplicantEmail"],
                    subject="Action needed: sign your HLQ licence agreement",
                    template="agreement_request",
                    email_type="AgreementRequest",
                    application_id=application_id,
                    sent_by=current_user_id,
                    app=email_app
                )

            else:

                send_email(
                    to=email_application["ApplicantEmail"],
                    subject=f"Update on your HLQ licence application (HLQ-{application_id})",
                    template="application_rejected",
                    email_type="ApplicationRejected",
                    application_id=application_id,
                    sent_by=current_user_id,
                    app=email_app
                )

        return jsonify({
            "status": "success",
            "message":
                "Application approved"
                if new_status == "Approved"
                else "Application rejected",
            "application_status": new_status
        }), 200

    except Exception as e:

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500
