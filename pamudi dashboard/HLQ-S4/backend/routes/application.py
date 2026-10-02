from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from sqlalchemy import create_engine, text
from datetime import datetime
import uuid

from config import DATABASE_URI


application_bp = Blueprint("application", __name__)

# Connect to SQL Server
engine = create_engine(DATABASE_URI)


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


def parse_yes_no(value):
    """Convert a 'yes'/'no' radio value (or bool) to a BIT-compatible bool/None."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    text_value = str(value).strip().lower()
    if text_value == "yes":
        return True
    if text_value == "no":
        return False
    return None


# PAMUDI: Sprint 4 — additional fields captured by apply.html that didn't
# previously have anywhere to be stored (chief investigator, other
# investigators, student details, consent questions, extra org/officer
# fields). Aliases match apply.html's actual form field `name` attributes
# so the frontend needs no field-renaming to use them.

def build_investigator_list(data):
    """
    Reassemble the repeatable "other investigators" section of apply.html
    into a list of dicts. The frontend sends parallel arrays (one entry
    per investigator card) under these keys once `[]` suffixes are
    stripped client-side.
    """

    names = get_frontend_list(data, "other_investigator_names", "otherInvestigatorName")
    positions = get_frontend_list(data, "other_investigator_positions", "otherInvestigatorPosition")
    emails = get_frontend_list(data, "other_investigator_emails", "otherInvestigatorEmail")
    departments = get_frontend_list(data, "other_investigator_departments", "otherInvestigatorDepartment")
    org_countries = get_frontend_list(
        data, "other_investigator_organisation_countries", "otherInvestigatorOrganisationCountry"
    )

    row_count = max(
        len(names), len(positions), len(emails), len(departments), len(org_countries)
    )

    def value_at(items, index):
        return items[index] if index < len(items) else None

    investigators = []

    for index in range(row_count):
        row = {
            "full_name": value_at(names, index),
            "position": value_at(positions, index),
            "email": value_at(emails, index),
            "department": value_at(departments, index),
            "organisation_country": value_at(org_countries, index),
        }

        if any(str(value).strip() for value in row.values() if value is not None):
            investigators.append(row)

    return investigators


def delete_application_investigators(connection, application_id):
    connection.execute(
        text("DELETE FROM ApplicationInvestigators WHERE ApplicationID = :application_id"),
        {"application_id": application_id}
    )


def save_application_investigators(connection, application_id, investigators):
    for investigator in investigators:
        connection.execute(
            text(
                """
                INSERT INTO ApplicationInvestigators
                (ApplicationID, FullName, Position, Email, Department, OrganisationCountry)
                VALUES
                (:application_id, :full_name, :position, :email, :department, :organisation_country)
                """
            ),
            {
                "application_id": application_id,
                "full_name": investigator.get("full_name"),
                "position": investigator.get("position"),
                "email": investigator.get("email"),
                "department": investigator.get("department"),
                "organisation_country": investigator.get("organisation_country"),
            }
        )


def get_application_investigators(connection, application_id):
    result = connection.execute(
        text(
            """
            SELECT InvestigatorID, FullName, Position, Email, Department, OrganisationCountry
            FROM ApplicationInvestigators
            WHERE ApplicationID = :application_id
            ORDER BY InvestigatorID
            """
        ),
        {"application_id": application_id}
    )
    return result.mappings().all()


def extract_extended_fields(data):
    """
    Resolve every Sprint-4 field (aliases matching apply.html's `name`
    attributes) from a request body. Shared by create + update so both
    endpoints stay in sync.
    """

    return {
        "organisation_department": get_frontend_value(data, "organisation_department", "department"),
        "abn": get_frontend_value(data, "abn"),
        "website": get_frontend_value(data, "website"),
        "study_outline": get_frontend_value(data, "study_outline", "projectOutline"),
        "type_of_study_other": get_frontend_value(data, "type_of_study_other", "typeOfStudyOther"),
        "setting_other": get_frontend_value(data, "setting_other", "settingOther"),
        "health_condition": get_frontend_value(data, "health_condition", "healthCondition"),
        "language_to_translate": get_frontend_value(data, "language_to_translate", "languageToTranslate"),
        "willing_community_contact": parse_yes_no(
            get_frontend_value(data, "willing_community_contact", "question1")
        ),
        "willing_research_contact": parse_yes_no(
            get_frontend_value(data, "willing_research_contact", "question2")
        ),
        "chief_investigator_name": get_frontend_value(data, "chief_investigator_name", "chiefInvestigator"),
        "chief_investigator_position": get_frontend_value(data, "chief_investigator_position", "chiefInvestigatorPosition"),
        "chief_investigator_department": get_frontend_value(data, "chief_investigator_department", "chiefInvestigatorDepartment"),
        "chief_investigator_institution": get_frontend_value(data, "chief_investigator_institution", "chiefInvestigatorInstitution"),
        "chief_investigator_email": get_frontend_value(data, "chief_investigator_email", "chiefInvestigatorEmail"),
        "chief_investigator_country": get_frontend_value(data, "chief_investigator_country", "chiefInvestigatorCountry"),
        "student_project_type": get_frontend_value(data, "student_project_type", "studentProject"),
        "student_name": get_frontend_value(data, "student_name", "studentName"),
        "student_email": get_frontend_value(data, "student_email", "studentEmail"),
        "student_department": get_frontend_value(data, "student_department", "studentDepartment"),
        "student_organisation_country": get_frontend_value(data, "student_organisation_country", "studentOrganisationCountry"),
        "authorised_officer_department": get_frontend_value(data, "authorised_officer_department", "authorisedOfficerDepartment"),
        "authorised_officer_institution": get_frontend_value(data, "authorised_officer_institution", "authorisedOfficerInstitution"),
        "authorised_officer_country": get_frontend_value(data, "authorised_officer_country", "authorisedOfficerCountry"),
        "authorised_officer_phone": get_frontend_value(data, "authorised_officer_phone", "phone"),
    }


def extract_core_fields(data):
    """
    Resolve the original Sprint-3 Applications fields from a request body.
    Used by the admin edit-any-application endpoint (routes/admin.py) so
    it doesn't have to duplicate the alias list a third time.
    """

    return {
        "organisation_name": get_frontend_value(data, "organisation_name", "organisation"),
        "project_name": get_frontend_value(data, "project_name", "projectName"),
        "organisation_address": get_frontend_value(data, "organisation_address", "address"),
        "postcode": get_frontend_value(data, "postcode"),
        "country": get_frontend_value(data, "country", "countryOfOrganisation"),
        "organisation_type": get_frontend_value(data, "organisation_type", "organisationType"),
        "is_non_profit": get_frontend_value(data, "is_non_profit", "isNonProfit"),
        "type_of_study": normalise_frontend_text(get_frontend_value(data, "type_of_study", "typeOfStudy")),
        "setting": normalise_frontend_text(get_frontend_value(data, "setting")),
        "demographic": get_frontend_value(data, "demographic"),
        "geographical_location": get_frontend_value(data, "geographical_location", "geographicalLocation"),
        "country_of_study": get_frontend_value(data, "country_of_study", "countryOfStudy"),
        "lmic_status": get_frontend_value(data, "lmic_status", "lmicStatus"),
        "who_region": get_frontend_value(data, "who_region", "whoRegion"),
        "time_point_1": get_frontend_value(data, "time_point_1", "timePoint1"),
        "time_point_2": get_frontend_value(data, "time_point_2", "timePoint2"),
        "time_point_3": get_frontend_value(data, "time_point_3", "timePoint3"),
        "total_participants": get_frontend_value(data, "total_participants", "totalParticipants", "totalAdministrations"),
        "which_scales": normalise_frontend_text(get_frontend_value(data, "which_scales", "scaleMode")),
        "authorised_officer_name": get_frontend_value(data, "authorised_officer_name", "authorisedOfficerName"),
        "authorised_officer_email": get_frontend_value(data, "authorised_officer_email", "authorisedOfficerEmail", "contactEmail"),
        "authorised_officer_title": get_frontend_value(data, "authorised_officer_title", "authorisedOfficerRole"),
    }


EXTENDED_FIELD_COLUMNS = {
    "organisation_department": "OrganisationDepartment",
    "abn": "ABN",
    "website": "Website",
    "study_outline": "StudyOutline",
    "type_of_study_other": "TypeOfStudyOther",
    "setting_other": "SettingOther",
    "health_condition": "HealthCondition",
    "language_to_translate": "LanguageToTranslate",
    "willing_community_contact": "WillingCommunityContact",
    "willing_research_contact": "WillingResearchContact",
    "chief_investigator_name": "ChiefInvestigatorName",
    "chief_investigator_position": "ChiefInvestigatorPosition",
    "chief_investigator_department": "ChiefInvestigatorDepartment",
    "chief_investigator_institution": "ChiefInvestigatorInstitution",
    "chief_investigator_email": "ChiefInvestigatorEmail",
    "chief_investigator_country": "ChiefInvestigatorCountry",
    "student_project_type": "StudentProjectType",
    "student_name": "StudentName",
    "student_email": "StudentEmail",
    "student_department": "StudentDepartment",
    "student_organisation_country": "StudentOrganisationCountry",
    "authorised_officer_department": "AuthorisedOfficerDepartment",
    "authorised_officer_institution": "AuthorisedOfficerInstitution",
    "authorised_officer_country": "AuthorisedOfficerCountry",
    "authorised_officer_phone": "AuthorisedOfficerPhone",
}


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
                VALUES
                (
                    :application_id,
                    :language_id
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
                VALUES
                (
                    :application_id,
                    :questionnaire_id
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
            data, "authorised_officer_email", "authorisedOfficerEmail", "contactEmail"
        )
        authorised_officer_title = get_frontend_value(
            data, "authorised_officer_title", "authorisedOfficerRole"
        )

        # PAMUDI: Sprint 4 — extra fields + repeatable investigators
        type_of_study = normalise_frontend_text(type_of_study)
        setting = normalise_frontend_text(setting)

        extended = extract_extended_fields(data)

        which_scales = normalise_frontend_text(which_scales)
        individual_scales = normalise_frontend_text(
            get_frontend_list(data, "individual_scales", "individualScales")
        )
        if individual_scales:
            which_scales = (
                f"{which_scales}, {individual_scales}"
                if which_scales else individual_scales
            )

        other_investigators = build_investigator_list(data)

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

            extended_columns_sql = ",\n                        ".join(
                EXTENDED_FIELD_COLUMNS.values()
            )
            extended_placeholders_sql = ",\n                        ".join(
                f":{key}" for key in EXTENDED_FIELD_COLUMNS
            )

            result = connection.execute(
                text(
                    f"""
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
                        IsDraft,
                        {extended_columns_sql}
                    )
                    OUTPUT
                        INSERTED.ApplicationID,
                        INSERTED.UserID,
                        INSERTED.OrganisationName,
                        INSERTED.ProjectName,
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
                        :is_draft,
                        {extended_placeholders_sql}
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
                    "is_draft": is_draft,
                    **extended
                }
            )

            application = (
                result.mappings().fetchone()
            )

            application_id = (
                application["ApplicationID"]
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
            # Save other investigators (PAMUDI: Sprint 4)
            # ------------------------------------------------

            save_application_investigators(
                connection,
                application_id,
                other_investigators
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

        authorised_officer_email = get_frontend_value(data, "authorised_officer_email", "authorisedOfficerEmail", "contactEmail")

        authorised_officer_title = get_frontend_value(data, "authorised_officer_title", "authorisedOfficerRole")

        # PAMUDI: Sprint 4 — extra fields + repeatable investigators
        type_of_study = normalise_frontend_text(type_of_study)
        setting = normalise_frontend_text(setting)

        extended = extract_extended_fields(data)

        which_scales = normalise_frontend_text(which_scales)
        individual_scales = normalise_frontend_text(
            get_frontend_list(data, "individual_scales", "individualScales")
        )
        if individual_scales:
            which_scales = (
                f"{which_scales}, {individual_scales}"
                if which_scales else individual_scales
            )

        other_investigators = build_investigator_list(data)

        # ----------------------------------------------------
        # Determine whether relationship fields were supplied
        # ----------------------------------------------------

        language_ids_supplied = (
            "language_ids" in data or "language" in data
        )

        questionnaire_ids_supplied = (
            "questionnaire_ids" in data or "questionnaires" in data
        )

        investigators_supplied = any(
            key in data for key in (
                "other_investigator_names", "otherInvestigatorName",
                "other_investigator_positions", "otherInvestigatorPosition",
                "other_investigator_emails", "otherInvestigatorEmail",
                "other_investigator_departments", "otherInvestigatorDepartment",
                "other_investigator_organisation_countries", "otherInvestigatorOrganisationCountry",
            )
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

            extended_set_sql = ",\n                        ".join(
                f"{column} = :{key}"
                for key, column in EXTENDED_FIELD_COLUMNS.items()
            )

            connection.execute(
                text(
                    f"""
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
                            :authorised_officer_title,

                        {extended_set_sql}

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
                        user_id,

                    **extended
                }
            )

            # ------------------------------------------------
            # Replace other investigators (PAMUDI: Sprint 4)
            # ------------------------------------------------

            if investigators_supplied:

                delete_application_investigators(
                    connection,
                    application_id
                )

                save_application_investigators(
                    connection,
                    application_id,
                    other_investigators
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

    try:

        data = request.get_json()

        if not data:

            return {
                "status": "failed",
                "message": "No data provided"
            }, 400

        signer_name = data.get(
            "signer_name"
        )

        signer_email = data.get(
            "signer_email"
        )

        signature_data = data.get(
            "signature_data"
        )

        # ----------------------------------------------------
        # Required fields
        # ----------------------------------------------------

        required_fields = {
            "signer_name":
                signer_name,

            "signer_email":
                signer_email,

            "signature_data":
                signature_data
        }

        for field_name, field_value in (
            required_fields.items()
        ):

            if (
                field_value is None
                or str(field_value).strip() == ""
            ):

                return {
                    "status": "failed",
                    "message":
                        f"{field_name} is required"
                }, 400

        signer_name = str(
            signer_name
        ).strip()

        signer_email = str(
            signer_email
        ).strip()

        signature_data = str(
            signature_data
        ).strip()

        # ----------------------------------------------------
        # Email validation
        # ----------------------------------------------------

        if (
            "@" not in signer_email
            or "." not in signer_email
        ):

            return {
                "status": "failed",
                "message": "Invalid signer email"
            }, 400

        with engine.begin() as connection:

            # ------------------------------------------------
            # Check application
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
            # Check existing signature
            # ------------------------------------------------

            existing_signature = connection.execute(
                text(
                    """
                    SELECT SignatureID
                    FROM ElectronicSignatures
                    WHERE ApplicationID =
                        :application_id
                    """
                ),
                {
                    "application_id":
                        application_id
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
            # Store signature
            # ------------------------------------------------

            result = connection.execute(
                text(
                    """
                    INSERT INTO ElectronicSignatures
                    (
                        ApplicationID,
                        SignerName,
                        SignerEmail,
                        SignatureData
                    )
                    OUTPUT
                        INSERTED.SignatureID,
                        INSERTED.ApplicationID,
                        INSERTED.SignerName,
                        INSERTED.SignerEmail,
                        INSERTED.SignatureData,
                        INSERTED.SignedAt
                    VALUES
                    (
                        :application_id,
                        :signer_name,
                        :signer_email,
                        :signature_data
                    )
                    """
                ),
                {
                    "application_id":
                        application_id,

                    "signer_name":
                        signer_name,

                    "signer_email":
                        signer_email,

                    "signature_data":
                        signature_data
                }
            )

            signature = (
                result.mappings().fetchone()
            )

        return {
            "status": "success",
            "message":
                "Electronic signature stored successfully",

            "signature": {

                "SignatureID":
                    signature["SignatureID"],

                "ApplicationID":
                    signature["ApplicationID"],

                "SignerName":
                    signature["SignerName"],

                "SignerEmail":
                    signature["SignerEmail"],

                "SignatureData":
                    signature["SignatureData"],

                "SignedAt":
                    str(signature["SignedAt"])
            }
        }, 201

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


# ============================================================
# PAMUDI: Sprint 4 — LOOKUP: LANGUAGES
# ============================================================
# The apply.html form submits language SELECTIONS as names (checkbox
# values); this lets a frontend map those names to the LanguageID values
# `language_ids` requires, without hardcoding IDs client-side.

@application_bp.route("/api/languages", methods=["GET"])
def list_languages():

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text(
                    """
                    SELECT LanguageID, LanguageCode, LanguageName
                    FROM Languages
                    ORDER BY LanguageName
                    """
                )
            )

            languages = [dict(row) for row in result.mappings()]

        return {
            "status": "success",
            "languages": languages
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500


# ============================================================
# PAMUDI: Sprint 4 — GET ALL OF THE CURRENT USER'S APPLICATIONS
# ============================================================
# Unlike /api/applications/drafts, this returns every application
# belonging to the caller regardless of status (Draft/Pending/Approved/
# Rejected) — what an applicant's "My applications" dashboard needs.

@application_bp.route("/api/applications/mine", methods=["GET"])
@jwt_required()
def get_my_applications():

    try:
        user_id = int(get_jwt_identity())

        with engine.connect() as connection:

            result = connection.execute(
                text(
                    """
                    SELECT
                        a.ApplicationID,
                        a.OrganisationName,
                        a.ProjectName,
                        a.ApplicationStatus,
                        a.IsDraft,
                        a.CreatedAt,
                        l.LicenceNumber,
                        l.IssuedStatus AS LicenceStatus
                    FROM Applications a
                    LEFT JOIN Licences l
                        ON l.ApplicationID = a.ApplicationID
                    WHERE a.UserID = :user_id
                    ORDER BY a.CreatedAt DESC
                    """
                ),
                {"user_id": user_id}
            )

            applications = [dict(row) for row in result.mappings()]

        for application in applications:
            if application.get("CreatedAt"):
                application["CreatedAt"] = str(application["CreatedAt"])

        return {
            "status": "success",
            "applications": applications
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500


# ============================================================
# PAMUDI: Sprint 4 — GET ONE APPLICATION (any status, not draft-only)
# ============================================================
# The existing GET /api/application/<id>/draft only returns the record
# while IsDraft = 1. This is the general-purpose "view one application"
# endpoint used by the admin edit UI and by an applicant checking a
# submitted (non-draft) application of their own.

@application_bp.route(
    "/api/application/<int:application_id>",
    methods=["GET"]
)
@jwt_required()
def get_application(application_id):

    try:
        user_id = int(get_jwt_identity())
        claims = get_jwt()
        is_admin = claims.get("role") == "Admin"

        with engine.connect() as connection:

            application = connection.execute(
                text(
                    """
                    SELECT *
                    FROM Applications
                    WHERE ApplicationID = :application_id
                    """
                ),
                {"application_id": application_id}
            ).mappings().fetchone()

            if not application:
                return {
                    "status": "failed",
                    "message": "Application not found"
                }, 404

            if not is_admin and application["UserID"] != user_id:
                return {
                    "status": "failed",
                    "message": "You do not have access to this application"
                }, 403

            languages = get_application_languages(connection, application_id)
            questionnaires = get_application_questionnaires(connection, application_id)
            investigators = get_application_investigators(connection, application_id)

            licence = connection.execute(
                text(
                    """
                    SELECT LicenceID, LicenceNumber, IssuedStatus, IssueDate
                    FROM Licences
                    WHERE ApplicationID = :application_id
                    """
                ),
                {"application_id": application_id}
            ).mappings().fetchone()

        application_data = dict(application)
        for key in ("StartDate", "EndDate", "ApprovalDate", "CreatedAt", "LastEditedAt"):
            if application_data.get(key) is not None:
                application_data[key] = str(application_data[key])

        application_data["Languages"] = [dict(row) for row in languages]
        application_data["Questionnaires"] = [dict(row) for row in questionnaires]
        application_data["Investigators"] = [dict(row) for row in investigators]
        application_data["Licence"] = dict(licence) if licence else None
        if application_data["Licence"] and application_data["Licence"].get("IssueDate"):
            application_data["Licence"]["IssueDate"] = str(application_data["Licence"]["IssueDate"])

        return {
            "status": "success",
            "application": application_data
        }, 200

    except Exception as e:

        return {
            "status": "failed",
            "error": str(e)
        }, 500