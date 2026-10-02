# validators.py
import re
import html
from datetime import datetime
PERSONAL_EMAIL_DOMAINS = {
    'gmail.com',
    'yahoo.com',
    'hotmail.com',
    'outlook.com',
    'icloud.com',
    'live.com'
}
# Regex Patterns
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')
LICENCE_NUM_REGEX = re.compile(r'^[A-Z0-9_-]{3,20}$')
SAFE_TEXT_REGEX = re.compile(r'^[\w\s.,!?@#&()\'"\-\/]+$')

# Strict Allowlists mapped from project requirements
ALLOWED_TOOLS = {'HLQ', 'eHLQ', 'READHY', 'HeLMS', 'Other'}
ALLOWED_ORG_TYPES = {
    'Research organisation (University or Institute)',
    'Healthcare provider',
    'Government department',
    'Non-government organisation (NGO)',
    'Commercial / For-Profit',
    'Other'
}
ALLOWED_STUDY_TYPES = {
    'Cross-sectional survey',
    'Longitudinal survey (administration two or more times)',
    'Randomised controlled trial',
    'Quality improvement project',
    'Other'
}

def sanitize_string(val: str, max_length: int = 255) -> str:
    """Strip whitespace, truncate to max length, and escape HTML entities."""
    if not isinstance(val, str):
        return ""
    val = val.strip()[:max_length]
    return html.escape(val, quote=True)

def validate_password(password: str) -> tuple[bool, str]:
    """Validate password complexity against OWASP guidelines."""
    if not password or len(password) < 10:
        return False, "Password must be at least 10 characters long."
    if len(password) > 128:
        return False, "Password must not exceed 128 characters."
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r'\d', password):
        return False, "Password must contain at least one number."
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character."
    return True, ""

def validate_registration_payload(data: dict) -> tuple[bool, dict, str]:
    """Validate user registration inputs."""
    if not isinstance(data, dict):
        return False, {}, "Invalid JSON request body."

    name = sanitize_string(data.get('name', ''), max_length=100)
    email = str(data.get('email', '')).strip().lower()
    password = data.get('password', '')
    organization = sanitize_string(data.get('organization', ''), max_length=150)

    if not name or len(name) < 2:
        return False, {}, "A valid full name (minimum 2 characters) is required."

    valid_email, email_error = validate_email(email)

    if not valid_email:
        return False, {}, email_error

    is_valid_pass, pass_err = validate_password(password)
    if not is_valid_pass:
        return False, {}, pass_err

    cleaned = {
        "name": name,
        "email": email,
        "password": password,
        "organization": organization
    }
    return True, cleaned, ""

def validate_licence_application(data: dict) -> tuple[bool, dict, str]:
    """Validate license application inputs mapped to the project schema."""
    if not isinstance(data, dict):
        return False, {}, "Invalid JSON request body."

    tool = data.get('tool', 'HLQ')
    if tool not in ALLOWED_TOOLS:
        return False, {}, f"Invalid tool selected. Allowed: {', '.join(ALLOWED_TOOLS)}"

    org = sanitize_string(data.get('organisation', ''), max_length=200)
    if not org:
        return False, {}, "Organisation is required."

    contact_email = str(data.get('contact_email', '')).strip().lower()
    if not contact_email or not EMAIL_REGEX.match(contact_email):
        return False, {}, "A valid contact email is required."

    project_name = sanitize_string(data.get('project_name', ''), max_length=250)
    if not project_name:
        return False, {}, "Project Name is required."

    start_date_raw = data.get('start_date')
    end_date_raw = data.get('end_date')
    
    # Date formatting check (YYYY-MM-DD)
    try:
        if start_date_raw:
            datetime.strptime(start_date_raw, '%Y-%m-%d')
        if end_date_raw:
            datetime.strptime(end_date_raw, '%Y-%m-%d')
    except ValueError:
        return False, {}, "Dates must follow the YYYY-MM-DD format."

    cleaned = {
        "tool": tool,
        "organisation": org,
        "contact_email": contact_email,
        "chief_investigator": sanitize_string(data.get('chief_investigator', ''), max_length=150),
        "project_name": project_name,
        "type_of_study": sanitize_string(data.get('type_of_study', ''), max_length=150),
        "language": sanitize_string(data.get('language', 'English'), max_length=50),
        "start_date": start_date_raw,
        "end_date": end_date_raw
    }
    return True, cleaned, ""

def validate_email(email: str) -> tuple[bool, str]:
    if not isinstance(email, str):
        return False, "Invalid email address."

    email = email.strip().lower()

    if not email:
        return False, "Email is required."

    if len(email) > 254:
        return False, "Email address is too long."

    if not EMAIL_REGEX.match(email):
        return False, "Invalid email address."

    domain = email.rsplit('@', 1)[1]

    if domain in PERSONAL_EMAIL_DOMAINS:
        return False, "Please use an official institutional email address."

    return True, ""