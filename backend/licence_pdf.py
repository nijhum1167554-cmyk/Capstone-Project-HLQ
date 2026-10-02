"""
The licence PDF. Generated on demand from the database, so nothing needs to be
stored on disk (works the same locally and on a server).
"""

from datetime import datetime
import base64
import io
from fpdf import FPDF

LA_TROBE_RED = (226, 35, 27)


def _latin1(value):
    # The built-in PDF fonts only cover Latin-1; replace anything else.
    return str(value or "-").encode("latin-1", "replace").decode("latin-1")


def _date(value):
    if not value:
        return "-"
    if isinstance(value, str):
        value = datetime.fromisoformat(value.split(".")[0])
    return value.strftime("%d %B %Y")


def build_licence_pdf(application):
    """`application` is the dict produced by notifications.load_application()."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    pdf.set_fill_color(*LA_TROBE_RED)
    pdf.rect(0, 0, 210, 8, style="F")

    pdf.set_y(22)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(*LA_TROBE_RED)
    pdf.cell(0, 6, "LA TROBE UNIVERSITY", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(23, 23, 23)
    pdf.set_font("Helvetica", "B", 22)
    pdf.cell(0, 12, "Health Literacy Questionnaire Licence", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 12)
    pdf.cell(0, 8, _latin1(f"Licence number: {application['LicenceNumber']}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    rows = [
        ("Licensee organisation", application["OrganisationName"]),
        ("Project", application["ProjectName"]),
        ("Authorised officer", application["AuthorisedOfficerName"]),
        ("Questionnaire(s)", application["QuestionnaireList"]),
        ("Language(s)", application["LanguageList"]),
       ("Applicant signer", application["SignerName"]),
        ("Agreement signed", _date(application["SignedAt"])),
        ("Issue date", _date(application["IssueDate"])),
    ]
    for label, value in rows:
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(55, 8, _latin1(label))
        pdf.set_font("Helvetica", "", 11)
        pdf.multi_cell(
            0,
            8,
            _latin1(value),
            new_x="LMARGIN",
            new_y="NEXT"
        )

    # --------------------------------------------------------
    # Applicant's drawn electronic signature
    # --------------------------------------------------------
    signature_data = application.get("SignatureData")

    if signature_data and signature_data.startswith(
        "data:image/png;base64,"
    ):
        try:
            encoded_signature = signature_data.split(",", 1)[1]
            signature_bytes = base64.b64decode(
                encoded_signature
            )

            pdf.ln(5)

            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(
                0,
                8,
                "Applicant signature",
                new_x="LMARGIN",
                new_y="NEXT"
            )

            # Save current position
            signature_y = pdf.get_y()

            pdf.image(
                io.BytesIO(signature_bytes),
                x=20,
                y=signature_y,
                w=70,
                h=25
            )

            pdf.set_y(signature_y + 28)

            pdf.set_font("Helvetica", "", 10)
            pdf.cell(
                0,
                6,
                _latin1(
                    f"Signed by: {application['SignerName']}"
                ),
                new_x="LMARGIN",
                new_y="NEXT"
            )

            pdf.cell(
                0,
                6,
                _latin1(
                    f"Email: {application['SignerEmail']}"
                ),
                new_x="LMARGIN",
                new_y="NEXT"
            )

        except Exception:
            # Do not break licence generation if the image is invalid.
            pass

    pdf.ln(8)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(
        0,
        8,
        "Conditions of use",
        new_x="LMARGIN",
        new_y="NEXT"
    )
    pdf.set_font("Helvetica", "", 10.5)
    for condition in (
        "This licence applies only to the organisation and project named above.",
        "Questionnaire materials, scales, translations and adaptations remain the intellectual property of the licensors.",
        "Use must comply with the licence agreement accepted by the authorised officer.",
        "Translation or adaptation requires separate written permission.",
    ):
        pdf.multi_cell(0, 6, _latin1(f"-  {condition}"), new_x="LMARGIN", new_y="NEXT")

    pdf.set_y(-30)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(98, 103, 109)
    pdf.cell(0, 5, "Issued by the HLQ Licensing System, La Trobe University.", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 5, _latin1(f"Verify this licence by quoting {application['LicenceNumber']} to the licensing team."))

    return bytes(pdf.output())

