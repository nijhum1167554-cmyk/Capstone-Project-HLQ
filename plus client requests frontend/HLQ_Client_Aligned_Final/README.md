# HLQ Licensing System — Client-Aligned Frontend Prototype

**Created by: 404 Team Not Found**

This package is the refined frontend prototype for the Health Literacy Questionnaire Licensing System. It has been reorganised around the latest client feedback and the La Trobe visual direction supplied to the team.

## What this version demonstrates

- La Trobe-aligned red / black / white visual system with restrained typography and spacing.
- Clean Home, About, Questionnaires, Apply for Licence, Account, Applicant Dashboard and Admin Dashboard experiences.
- `Apply for licence` now acts as the secure entry point:
  1. the user is told why an account is required;
  2. they log in or create an account;
  3. only an authenticated applicant proceeds to the licence application.
- Applicant and Admin roles use the same prototype login entry point and are routed to different workspaces.
- Logged-in applicant details, including the account email, are pre-filled into matching application fields.
- The old Organisation / Project / Delivery / HLQ Setup / Consent tab journey has been removed.
- The licence application is a single continuous form with clearer hierarchy.
- Questionnaire selection appears early in the application.
- HLQ and eHLQ are represented because these have been discussed; the remaining expected catalogue is deliberately left as `pending client confirmation` rather than inventing questionnaire names.
- The Questionnaires page gives descriptive information and routes applicants into the licensing journey.
- The Authorised Officer section appears later in the application.
- Applicants must confirm: **“I confirm that the information I have entered is accurate and correct.”**
- A dedicated Review Application page is provided before final submission.
- Submission updates the prototype status to **Sent to authorised officer** and tells the applicant no further action is needed while waiting.
- The Authorised Officer Review page demonstrates approval / rejection and a working live electronic-signature preview.
- Applicant status is shown in the user dashboard.
- Admin dashboard focuses on Active Applications, Incomplete Applications, Licences Issued and HLQ Sent, with an Applicants-first view.
- A non-English language selection is flagged as a separate/manual pathway because the client advised that it may not be eligible for the normal automatic licence-issue process.

## How to open

1. Extract the ZIP.
2. Open this folder.
3. Double-click `index.html`.
4. Use Chrome, Edge or another modern browser.

No installation is required for the frontend demonstration.

## Prototype login behaviour

Because the live authentication backend is not yet connected:
- Applicant login accepts a valid email plus a password of at least 6 characters.
- Admin login demonstrates role routing using the same form.
- This is **not production authentication**.
- Account/application data is stored in browser `localStorage` for the demonstration only.

## Suggested demo journey

### Applicant
`Home → Apply for licence → Create account / Login → Application → Review → Submit → My applications`

### Authorised officer
Open `pages/licence-agreement.html` to demonstrate the officer review, typed electronic acknowledgement, and Approve / Reject behaviour.

### Admin
`Apply for licence → Login → select Administrator → Admin Dashboard`

## Items that still require client confirmation or backend integration

- Final questionnaire catalogue (approximately 6–7 expected).
- Official questionnaire descriptions and external questionnaire/form links.
- Final licence-number convention.
- Final licence template.
- Final licence agreement / terms and conditions.
- Confirmation of the exact electronic-signature / acknowledgement requirement.
- Approval rules and any exceptions.
- Email templates and exact recipients.
- Questionnaire files or links delivered after approval.
- Final database headings/sample records.
- Separate non-English licensing workflow.
- Live authentication, backend APIs and database persistence.
- Automated authorised-officer email.
- Approval/rejection notification emails.
- PDF licence generation and questionnaire delivery.
- Production hosting and La Trobe IT integration.

## Questionnaire content notice

Questionnaire information in this prototype is included only to demonstrate the licensing interface. The prototype does not reproduce or redistribute protected questionnaire content. Final questionnaire materials and links must use client-approved resources.

## Design note

The interface uses the La Trobe primary red (`#e2231b`) with black and white as the dominant palette, restrained supporting colours, DM Sans for body/UI copy, and an Oswald fallback for display typography. Official licensed font assets are not bundled with this student prototype.

