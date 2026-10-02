# HLQ Licensing System — Combined Project

One project combining the Flask/SQL Server backend (originally built separately by Nijhum)
and the frontend prototype, merged here with all Sprint 3/4 updates applied.

```
HLQ-Combined-Project/
├── backend/      Flask API (app.py, config.py, routes/, models/, utils/)
├── frontend/     Static site (index.html, pages/, assets/) — served directly
│                 by the backend, or independently for local dev
├── database/     SQL migration scripts, run in numeric order (01, 02).
│                 The other three files are earlier/unrelated schema drafts,
│                 kept for reference only — do not run them.
└── docs/         ER diagrams + the email-workflow design doc
```

## Running it

```bash
cd backend
pip install -r requirements.txt
copy .env.example .env
```

Run `database/01-SQLQuery2 sprint 3.sql` then `database/02-SQLQuery4 sprint 4 extend.sql`
against SQL Server (adjust `DB_SERVER`/`DB_NAME` in `.env` if yours differs from the
defaults: `localhost` / `HLQ_Database`, Windows Trusted Connection).

```bash
python app.py
```

This single command now serves **everything** at `http://127.0.0.1:5000/` — the frontend
pages, its assets, and the `/api/...` routes, since `app.py`'s `FRONTEND_DIR` points at the
sibling `frontend/` folder in this same project.

If you'd rather develop the frontend with its own live-reloading static server instead
(e.g. on port 8642), that still works too — CORS is already configured on the backend to
allow it (`CORS_ORIGINS` in `.env`).

## Where things came from

- `backend/` — copied from `Capstone-Project-HLQ-backend-Nijhum/backend/`, with the
  Sprint 4 changes already applied (CORS, env-based config, new endpoints, extended schema
  support — see `HLQ-Backend-Integration-Change-Summary.pdf`).
- `frontend/` — copied from `Desktop/Pamudi/hlq-licensing-system/`, the up-to-date
  Sprint 3/4 frontend (not the older bundled Sprint-2 copy the backend used to point at).

The original two folders were left untouched and still exist independently; this folder
is a merged copy, not a move.
