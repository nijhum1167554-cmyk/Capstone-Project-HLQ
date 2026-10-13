# HLQ Licence Application System

A web application for applying for, reviewing and issuing Health Literacy Questionnaire (HLQ) licences. Built for La Trobe University by 404 Team Not Found as a capstone project.

Live site: https://hlq-capstone-isuri-h2cefgfmame7gaf2.australiaeast-01.azurewebsites.net/
Mailpit liveside: http://hlq-mailpit-isuri.d4hgbch4dmanb6et.australiaeast.azurecontainer.io:8025

(These deployment is done with student accounts in azure. The free credit might expire and the links may stop working)

## Quick start

Just want to look around? Open the live site above. Open these links side by side in a single browser. Do not use latrobe university's wifi do run mailpit site. Instead, use your phone's hotspot.

To run it on your own computer, you need Python 3.12 and SQL Server with a database called `HLQ_Database` (create it using the scripts in the `Database` folder).

```
git clone https://github.com/nijhum1167554-cmyk/Capstone-Project-HLQ.git
cd Capstone-Project-HLQ
pip install -r requirements.txt
```

Create the settings file `backend/.env` (see step 3 of [Run it on your computer](#run-it-on-your-computer)), then start the app:

```
cd backend
python app.py
```

Open http://127.0.0.1:5000 in your browser.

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

## Project structure

```
Capstone-Project-HLQ/
├── backend/                          Flask application
│   ├── app.py                        Starts the app
│   ├── config.py                     Database connection
│   ├── routes/                       API: auth, application, admin
│   ├── mailer.py, notifications.py   Sends emails
│   ├── licence_pdf.py                Builds the licence PDF
│   ├── validators.py                 Checks form input
│   └── test_*.py                     Security and validation tests
├── plus client requests frontend/
│   └── HLQ_Client_Aligned_Final/     The website: pages, emails, assets
├── Database/                         SQL scripts to create the database
├── project pdf/                      Project documents and research
├── .github/workflows/                Azure deployment pipeline
├── requirements.txt                  Python packages
├── README.md
└── SUPPORT.md
```

Please do not move or rename `backend`, `plus client requests frontend` or `requirements.txt`. The app and the Azure deployment depend on them.

## Scripts and commands

There are no npm or shell scripts in this project. These are the commands you will use:

| Command | What it does |
|---|---|
| `pip install -r requirements.txt` | Installs the Python packages |
| `cd backend` then `python app.py` | Starts the app at http://127.0.0.1:5000 |
| `cd backend` then `python -m pytest` | Runs the tests |
| `mailpit` | Starts a local email inbox at http://localhost:8025 |
| `gunicorn --chdir backend --bind=0.0.0.0 --timeout 600 app:app` | Starts the app in production (used on Azure) |

SQL scripts in the `Database` folder, run in this order:

1. **Main schema script:** creates all the tables and test data. It deletes and recreates tables, so run it on a new database only.
2. **Sprint 4 extension script:** adds extra application columns, the investigators table and more languages.

On Azure SQL, remove the `USE` and `CREATE DATABASE` lines from the scripts first, because Azure does not allow them.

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

## External resources

**Frontend libraries** (loaded from a CDN):

- jQuery 3.7.1
- DataTables 2.1.8 and DataTables Buttons 3.1.2 (admin tables)
- JSZip 3.10.1
- SheetJS (xlsx) 0.18.5 (Excel export)

**Fonts:** DM Sans and Oswald from Google Fonts.

**Python packages:** Flask, SQLAlchemy, pymssql, pyodbc, Flask-JWT-Extended, Flask-Mail, Flask-Session, Flask-Limiter, bcrypt, fpdf2, python-dotenv and gunicorn.

**Tools and services:** Mailpit (local email testing), Microsoft Azure (App Service and Azure SQL Database) and GitHub Actions.

**Branding:** La Trobe University logos and colours belong to La Trobe University. The Health Literacy Questionnaire (HLQ) and eHLQ belong to their respective owners.

## License

No open-source licence has been added to this project. It was created as a university capstone project, so the code is not offered for reuse unless the project team and La Trobe University agree otherwise. Third-party libraries keep their own licences.

## Team

404 Team Not Found, La Trobe University.

- Nijhum: backend, database integration and deployment
- Pamudi: dashboard, frontend integration and automation
- Anjalee: frontend
- Isuri: security
- Supipi: database

## Credits

This project was built with help from AI tools: **ChatGPT** (OpenAI) and **Claude** (Anthropic). They were used for code, debugging, deployment guidance and documentation.