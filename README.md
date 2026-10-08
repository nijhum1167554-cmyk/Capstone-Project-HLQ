# Capstone-Project-HLQ
# HLQ Licence Application System

A web application for applying for, reviewing and issuing Health Literacy Questionnaire (HLQ) licences. Built for La Trobe University by 404 Team Not Found as a capstone project.

Live site: https://hlq-licence-capstone-hsbvcdg7cgazd7h6.newzealandnorth-01.azurewebsites.net

## What it does

- Applicants register, fill in a licence application, save drafts and track their status.
- Authorised officers and admins review applications and approve or reject them.
- Approved applicants sign the licence agreement electronically and download their licence as a PDF.
- The system sends an email at each stage of the process.
- Admins can edit any application, view email history and export the licence list to Excel.

## User roles

- **Applicant:** applies for a licence and tracks it.
- **Authorised Officer:** reviews and approves or rejects applications.
- **Admin:** manages all applications, emails and licences.

## Tech stack

- **Frontend:** HTML, CSS and JavaScript
- **Backend:** Python (Flask)
- **Database:** Microsoft SQL Server (Azure SQL in production)
- **Login and security:** JWT cookies, bcrypt password hashing, CSRF protection and rate limiting
- **Email:** Flask-Mail
- **PDF:** fpdf2
- **Hosting:** Azure App Service, deployed automatically with GitHub Actions

## Folder structure

```
backend/                          Flask application (API, email, PDF, tests)
plus client requests frontend/    Website pages, styles and scripts
Database/                         SQL scripts to create the database
project pdf/                      Project documents and research
.github/workflows/                Azure deployment pipeline
requirements.txt                  Python packages
```

Please do not move or rename `backend`, `plus client requests frontend` or `requirements.txt`. The app and the Azure deployment depend on them.

## Run it on your computer

You need Python 3.12, SQL Server and the ODBC Driver 17 for SQL Server.

1. Install the packages:

   ```
   pip install -r requirements.txt
   ```

2. Create a database called `HLQ_Database` in SQL Server, then run the scripts in the `Database` folder (main schema first, then the Sprint 4 extension).

3. Create a file called `backend/.env` with these settings:

   ```
   DB_SERVER=localhost
   DB_DATABASE=HLQ_Database
   JWT_SECRET_KEY=your-long-random-secret
   MAIL_SERVER=127.0.0.1
   MAIL_PORT=1025
   MAIL_USE_TLS=false
   MAIL_USE_SSL=false
   MAIL_DEFAULT_SENDER=noreply@example.com
   ADMIN_NOTIFY_EMAIL=admin@example.com
   APP_BASE_URL=http://127.0.0.1:5000
   ```

   Leave `DB_USER` out to use your Windows login. Never commit this file.

4. Start the app:

   ```
   cd backend
   python app.py
   ```

5. Open http://127.0.0.1:5000. The pages `/api/health` and `/test-db` confirm the app and database are working.

For local emails, run Mailpit and open its inbox at http://localhost:8025.

## Settings

| Setting | What it is |
|---|---|
| `DB_SERVER`, `DB_DATABASE` | Database server and name |
| `DB_USER`, `DB_PASSWORD` | SQL login (needed on Azure, leave out locally) |
| `JWT_SECRET_KEY` | Secret used for login tokens (required) |
| `JWT_COOKIE_SECURE` | `true` on the live site, `false` locally |
| `APP_BASE_URL` | Site address used in email links |
| `SESSION_FILE_DIR` | Folder for session files (`/home/flask_session` on Azure) |
| `MAIL_*` | Email server details |
| `ADMIN_NOTIFY_EMAIL` | Receives new application alerts |

## Deployment

The live site runs on Azure App Service with an Azure SQL database. Every push to the `main` branch is built and deployed automatically by GitHub Actions. This takes about 3 to 6 minutes, and progress shows in the repository's Actions tab.

Startup command used on Azure:

```
gunicorn --chdir backend --bind=0.0.0.0 --timeout 600 app:app
```

The settings listed above are entered in Azure under the Web App's Environment variables.

## Tests

Security and validation tests are in the `backend` folder (SQL injection, XSS, input validation and access control). Run them from inside `backend`:

```
python -m pytest
```

## Known limitations

- Only the HLQ and eHLQ questionnaires are available. The rest of the catalogue is waiting on client confirmation.
- Non-English languages are meant to follow a separate manual process.
- The demo database is in New Zealand North. A real deployment with applicant data should use an Australian region.
- The database scripts create test accounts. Remove them or change their passwords before real use.

## Team

404 Team Not Found, La Trobe University.

- Nijhum: backend, database integration and deployment
- Pamudi: dashboard, frontend integration and automation
- Anjalee: frontend
- Isuri: security
- Supipi: database