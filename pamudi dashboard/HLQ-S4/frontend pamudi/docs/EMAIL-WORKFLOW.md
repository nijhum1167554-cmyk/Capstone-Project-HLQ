# HLQ licensing email workflow

<!-- PAMUDI: item 7 — new file -->

Revised email flow for the licence application process: **Applicant → Authorised Officer → Applicant**.

This describes the automated emails that should be sent by the backend (Flask-Mail + Gmail SMTP for development, see `Email Automation Research.pdf`) once an application moves through the system. The four HTML prototypes in `assets/email-templates/` correspond 1:1 to the stages below and are linked from the Admin Dashboard's "Preview emails" panel for demonstration.

## Stage 1 — Application submitted (Applicant)

- **Trigger:** Applicant submits the registration form (`pages/apply.html`).
- **Recipient:** Applicant (the official institutional email captured in section 2, `contactEmail`).
- **Purpose:** Confirms receipt, sets expectations, gives a reference number.
- **Template:** `assets/email-templates/application-submitted.html`
- **Data needed:** applicant name, organisation, project name, submission date, application reference.

## Stage 2 — Review request (Authorised Officer)

- **Trigger:** Immediately after Stage 1, or once the electronic acknowledgement (`pages/licence-agreement.html`) is recorded — whichever the backend is configured to require before review.
- **Recipient:** The reviewing authorised officer on the licensing/admin side (distinct from the applicant's own "authorised officer" signatory — see `applicantAuthorisedOfficer` vs `reviewingAuthorisedOfficer` in `assets/js/data.js`).
- **Purpose:** Notifies the officer that an application is waiting for their approve/reject decision, with a link into the admin dashboard.
- **Template:** `assets/email-templates/officer-review-request.html`
- **Data needed:** applicant/organisation summary, project summary, link to `pages/admin-dashboard.html#applications`.

## Stage 3 — Decision notification (Applicant)

- **Trigger:** The reviewing authorised officer approves or rejects the application (`pages/admin-dashboard.html`, Approve/Reject actions).
- **Recipient:** Applicant.
- **Purpose:** Tells the applicant the outcome. If approved, this can be combined with Stage 4, or sent as a short heads-up ahead of the licence delivery email.
- **Template:** `assets/email-templates/decision-notification.html` (single template with an approved/rejected variant driven by data — the prototype shows both states).
- **Data needed:** decision (approved/rejected), reviewing officer comments (rejection reason), application reference.

## Stage 4 — Licence delivery (Applicant)

- **Trigger:** Approval, once the licence number is issued and the licence PDF is generated (planned: WeasyPrint, see `PDF Generation Research.pdf`).
- **Recipient:** Applicant.
- **Purpose:** Delivers the licence number/document and the questionnaire download link matching the approved languages/scales selected on the application.
- **Template:** `assets/email-templates/licence-delivery.html`
- **Data needed:** licence number, licence PDF attachment (planned), questionnaire download link(s), organisation/project name.

## Current prototype status

- The four templates are static, standalone HTML files — open directly in a browser, no backend required.
- `assets/js/data.js` simulates the approve/reject decision and temporary licence-number generation client-side (localStorage) so the workflow can be demonstrated end-to-end before the backend exists.
- Once the Flask backend is connected, each stage above should become a real Flask-Mail send triggered from the corresponding API endpoint (`/licence-applications`, `/licence-agreements`, `/admin/applications/:id/approve`, `/admin/applications/:id/reject`).
