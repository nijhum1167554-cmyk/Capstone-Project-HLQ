"""
The emails in the licence workflow (see docs/EMAIL-WORKFLOW.md):

  submit   -> applicant: "we received your application"   + admin: "new application"
  approve  -> applicant: "please review and sign the licence agreement"
  reject   -> applicant: "unsuccessful / requires further action" (with reason)
  sign     -> applicant: licence number + PDF licence attached
  any time -> admin writes a custom message to the applicant or authorised officer
"""

from flask import current_app
from sqlalchemy import text

from backend.database import get_engine
from backend.licence_pdf import build_licence_pdf
from backend.mailer import send_email


def load_application(application_id):
    """Everything an email or the licence PDF needs about one application."""
    with get_engine().connect() as connection:
        row = connection.execute(text("""
            SELECT
                a.ApplicationID, a.OrganisationName, a.ProjectName, a.ChiefInvestigatorName,
                a.CountryOfStudy, a.AuthorisedOfficerName, a.AuthorisedOfficerEmail,
                a.ApplicationStatus, a.RejectionReason, a.CreatedAt,
                u.Email AS ApplicantEmail, u.FirstName, u.LastName,
                l.LicenceNumber, l.IssueDate,
                s.SignerName, s.SignedAt
            FROM Applications a
            INNER JOIN Users u ON u.UserID = a.UserID
            LEFT JOIN Licences l ON l.ApplicationID = a.ApplicationID
            LEFT JOIN ElectronicSignatures s ON s.ApplicationID = a.ApplicationID
            WHERE a.ApplicationID = :application_id
        """), {"application_id": application_id}).mappings().fetchone()
        if not row:
            return None

        questionnaires = connection.execute(text("""
            SELECT q.Title FROM ApplicationQuestionnaires aq
            INNER JOIN Questionnaires q ON q.QuestionnaireID = aq.QuestionnaireID
            WHERE aq.ApplicationID = :application_id
        """), {"application_id": application_id}).scalars().all()
        languages = connection.execute(text("""
            SELECT l.LanguageName FROM ApplicationLanguages al
            INNER JOIN Languages l ON l.LanguageID = al.LanguageID
            WHERE al.ApplicationID = :application_id
        """), {"application_id": application_id}).scalars().all()

    application = dict(row)
    application["Reference"] = f"APP-{application_id}"
    application["ApplicantName"] = " ".join(
        part for part in (row["FirstName"], row["LastName"]) if part
    ) or row["ApplicantEmail"]
    application["QuestionnaireList"] = ", ".join(questionnaires) or "-"
    application["LanguageList"] = ", ".join(languages) or "-"
    return application


def admin_recipients():
    configured = current_app.config.get("ADMIN_NOTIFY_EMAIL")
    if configured:
        return [email.strip() for email in configured.split(",") if email.strip()]
    with get_engine().connect() as connection:
        return connection.execute(text("SELECT Email FROM Users WHERE Role = 'Admin'")).scalars().all()


def _send(application, *, to, subject, template, email_type, test_to=None, sent_by=None, **extra):
    """
    Send one workflow email. With `test_to`, the same email goes to that
    address instead, marked [TEST] and kept out of the application's history.
    """
    if test_to:
        to, subject, email_type = test_to, f"[TEST] {subject}", f"Test:{email_type}"
    return send_email(
        to=to,
        subject=subject,
        template=template,
        email_type=email_type,
        application_id=None if test_to else application["ApplicationID"],
        sent_by=sent_by,
        app=application,
        **extra,
    )


def application_submitted(application_id, test_to=None, sent_by=None):
    application = load_application(application_id)
    records = [_send(application, to=application["ApplicantEmail"], test_to=test_to, sent_by=sent_by,
                     subject=f"We received your HLQ licence application ({application['Reference']})",
                     template="application_received", email_type="ApplicationReceived")]
    for admin_email in [test_to] if test_to else admin_recipients():
        records.append(_send(application, to=admin_email, test_to=test_to, sent_by=sent_by,
                             subject=f"New HLQ licence application: {application['ProjectName']}",
                             template="new_application_admin", email_type="NewApplicationAdmin"))
    return records


def application_approved(application_id, test_to=None, sent_by=None):
    application = load_application(application_id)
    return [_send(application, to=application["ApplicantEmail"], test_to=test_to, sent_by=sent_by,
                  subject="Action needed: sign your HLQ licence agreement",
                  template="agreement_request", email_type="AgreementRequest")]


def application_rejected(application_id, test_to=None, sent_by=None):
    application = load_application(application_id)
    if test_to and not application["RejectionReason"]:
        application["RejectionReason"] = "(example reason) The study outline does not explain how the HLQ will be used."
    return [_send(application, to=application["ApplicantEmail"], test_to=test_to, sent_by=sent_by,
                  subject=f"Update on your HLQ licence application ({application['Reference']})",
                  template="application_rejected", email_type="ApplicationRejected")]


def licence_issued(application_id, test_to=None, sent_by=None):
    application = load_application(application_id)
    if test_to and not application["LicenceNumber"]:
        application["LicenceNumber"] = "LIC-TEST-PREVIEW"
    pdf = build_licence_pdf(application)
    return [_send(
        application, to=application["ApplicantEmail"], test_to=test_to, sent_by=sent_by,
        subject=f"Your HLQ licence {application['LicenceNumber']} has been issued",
        template="licence_issued",
        email_type="LicenceIssued",
        attachments=[(f"HLQ-Licence-{application['LicenceNumber']}.pdf", "application/pdf", pdf)],
    )]


# Emails the admin can send as a test from the dashboard (key -> sender function).
WORKFLOW_EMAILS = {
    "submitted": application_submitted,
    "approved": application_approved,
    "rejected": application_rejected,
    "licence": licence_issued,
}


def application_resubmitted(application_id, sent_by=None):
    """The applicant saved the changes the admin asked for; it is back to Pending."""
    application = load_application(application_id)
    records = [_send(application, to=application["ApplicantEmail"], sent_by=sent_by,
                     subject=f"We received your updated HLQ licence application ({application['Reference']})",
                     template="application_received", email_type="ApplicationResubmitted")]
    for admin_email in admin_recipients():
        records.append(_send(application, to=admin_email, sent_by=sent_by,
                             subject=f"Updated HLQ licence application: {application['ProjectName']}",
                             template="application_resubmitted_admin", email_type="ApplicationResubmittedAdmin"))
    return records


def custom_message(application_id, *, to, subject, message, sent_by, edit_link=False):
    application = load_application(application_id)
    return send_email(
        to=to,
        subject=subject,
        template="custom_message",
        email_type="AdminMessage",
        application_id=application_id,
        sent_by=sent_by,
        app=application,
        message=message,
        edit_link=edit_link,
    )
