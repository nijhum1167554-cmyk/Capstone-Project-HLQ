# Support

This page explains how to get help with the HLQ Licence Application System and how to fix the most common problems.

## Getting help

1. Check the [README](README.md) for setup and deployment instructions.
2. Look through the common problems below.
3. Look in the `project pdf` folder for design, research and sprint documents.
4. If you are still stuck, open an issue in this repository or contact the team (details at the bottom).

## When you ask for help, please include

- What you were trying to do
- What you expected to happen, and what happened instead
- The exact error message (copy the text rather than describing it)
- Whether it happened on the live site or on your own computer
- Your browser, if it is a website problem

Never share passwords, secret keys, or the contents of your `.env` file.

## Common problems

### Running on your computer

**`ModuleNotFoundError: No module named 'pymssql'`**
The packages are not installed. Run `pip install -r requirements.txt` from the project folder. If you are using Windows login for your local database, also make sure `DB_USER` is not set in `backend/.env`.

**Cannot connect to the local database**
Check that SQL Server is running, that `DB_SERVER` and `DB_DATABASE` in `backend/.env` are correct, and that ODBC Driver 17 for SQL Server is installed. Visit `/test-db` to see the exact error.

**Emails do not arrive locally**
Start Mailpit and open its inbox at http://localhost:8025. Local emails are caught there and are not sent to real addresses.

**Login does not work after a fresh setup**
Make sure the database scripts in the `Database` folder have been run, and that `JWT_SECRET_KEY` is set in `backend/.env`.

### Live site (Azure)

**The site shows "Application Error"**
Open the web app in Azure and go to Monitoring, then Log stream, and reload the page. The error appears there. Also confirm the startup command is:
`gunicorn --chdir backend --bind=0.0.0.0 --timeout 600 app:app`

**`/test-db` says "Login failed for user"**
The database username or password in Azure is wrong or missing. Check `DB_USER` and `DB_PASSWORD` under the Web App's Environment variables.

**Login fails with "JWT_SECRET_KEY or flask SECRET_KEY must be set"**
The `JWT_SECRET_KEY` setting is missing in Azure. Add it under Environment variables, apply, and wait a minute for the app to restart.

**The first page load is very slow**
The app and the free database both go to sleep when idle. Wait up to a minute and try again. Later requests are fast.

**Emails are not sent on the live site**
The `MAIL_*` settings have not been added in Azure, or the email password is wrong. Local Mailpit settings do not work on the live site.

**A deployment failed**
Open the Actions tab in the repository, click the failed run, and read the red error lines. Check that `requirements.txt` is in the project root and is saved as UTF-8.

**Chrome shows a "Dangerous" warning**
New websites are sometimes flagged automatically by Google Safe Browsing. Click the warning to see the reason. A review can be requested at https://safebrowsing.google.com/safebrowsing/report_error/

### Database

**Error mentioning `USE` or `CREATE DATABASE` on Azure**
Azure SQL does not allow these commands. Remove those lines from the script before running it.

**"There is already an object named ..."**
You are running a script on a database that already has those tables. The main schema script deletes and recreates tables, so only run it on a new database, never on one that holds real data.

**Applications are missing fields or throw database errors**
The Sprint 4 extension script has not been run. Run it after the main schema script.

## Security issues

If you find a security problem, please do not post it publicly. Contact the team directly using the details below.

## Contact

404 Team Not Found, La Trobe University

- Email: 22221701@students.ltu.edu.au
- Issues: open an issue in this repository