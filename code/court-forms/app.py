"""
Court Forms PDF Generator — Render Web Service
Receives webhook from Zapier, fetches Airtable data, generates filled PDFs,
uploads back to Airtable as attachments.
"""

import os
import uuid
import time
import threading
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from flask import Flask, request, jsonify, send_file
from airtable_service import AirtableService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Environment
AIRTABLE_API_KEY = os.environ.get("AIRTABLE_API_KEY", "")
API_SECRET = os.environ.get("API_SECRET", "")
RENDER_EXTERNAL_URL = os.environ.get("RENDER_EXTERNAL_URL", "http://localhost:10000")
BASE_ID = os.environ.get("AIRTABLE_BASE_ID", "app_REDACTED_01")

# Email configuration
EMAIL_FROM = os.environ.get("EMAIL_FROM", "")          # Gmail address
EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD", "")   # Gmail App Password
NOTIFICATION_EMAIL = os.environ.get("NOTIFICATION_EMAIL", "")  # Where to send PDFs

# Template directories
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_A_PDF_DIR = os.path.join(SCRIPT_DIR, "templates", "state_a")
STATE_B_PDF_DIR = os.path.join(SCRIPT_DIR, "templates", "state_b")

# Temporary PDF storage for serving to Airtable
pdf_store = {}  # file_id -> {"path": str, "expires": float}

# Import auto-fill modules
from autofill_state_a_divorce import generate_for_table as state_a_generate_for_table
from autofill_state_b_forms import FORMS as STATE_B_FORMS, get_field_mappings as state_b_get_field_mappings, fill_pdf as state_b_fill_pdf


def cleanup_expired_pdfs():
    """Background thread to clean up expired PDFs"""
    while True:
        time.sleep(60)
        now = time.time()
        expired = [fid for fid, info in pdf_store.items() if now > info["expires"]]
        for fid in expired:
            info = pdf_store.pop(fid, None)
            if info and os.path.exists(info["path"]):
                try:
                    os.remove(info["path"])
                    logger.info(f"Cleaned up expired PDF: {fid}")
                except Exception:
                    pass


# Start cleanup thread
cleanup_thread = threading.Thread(target=cleanup_expired_pdfs, daemon=True)
cleanup_thread.start()


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "state_a_templates": len(os.listdir(STATE_A_PDF_DIR)) if os.path.exists(STATE_A_PDF_DIR) else 0,
        "state_b_templates": len(os.listdir(STATE_B_PDF_DIR)) if os.path.exists(STATE_B_PDF_DIR) else 0,
    })


@app.route("/generate", methods=["POST"])
def generate():
    """
    Main endpoint. Expects JSON:
    {
        "secret": "your-api-secret",
        "table_key": "property|parenting|dissolution|...|state_b_joint_dissolution|...",
        "record_id": "rec_REDACTED_01"
    }
    """
    # BULLETPROOF data extraction — check every possible source
    data = {}

    # 1. Try JSON body
    if request.is_json:
        data = request.get_json() or {}

    # 2. Try form-encoded body
    if not data and request.form:
        data = request.form.to_dict()

    # 3. Try force-parsing raw body as JSON
    if not data:
        try:
            data = request.get_json(force=True) or {}
        except Exception:
            pass

    # 4. Try parsing raw body manually (handles edge cases)
    if not data and request.data:
        try:
            import json
            data = json.loads(request.data.decode("utf-8"))
        except Exception:
            # Try URL-encoded format manually
            try:
                from urllib.parse import parse_qs
                raw = request.data.decode("utf-8")
                parsed = parse_qs(raw)
                data = {k: v[0] for k, v in parsed.items()}
            except Exception:
                pass

    # 5. Check query parameters as fallback
    if not data and request.args:
        data = request.args.to_dict()

    # 6. Merge query params into data for any missing fields
    if request.args:
        for k, v in request.args.items():
            if k not in data:
                data[k] = v

    logger.info(f"Content-Type: {request.content_type}")
    logger.info(f"Received data keys: {list(data.keys())}")
    logger.info(f"Has table_key: {'table_key' in data}, Has record_id: {'record_id' in data}")
    logger.info(f"Raw body preview: {request.data[:200] if request.data else 'empty'}")

    # Auth check — accept "secret" or "api_secret"
    provided_secret = data.get("secret") or data.get("api_secret", "")
    if API_SECRET and provided_secret != API_SECRET:
        return jsonify({"error": "Unauthorized"}), 401

    table_key = data.get("table_key", "").strip()
    record_id = data.get("record_id", "").strip()

    if not table_key or not record_id:
        return jsonify({"error": "Missing table_key or record_id"}), 400

    logger.info(f"Generating forms: table_key={table_key}, record_id={record_id}")

    try:
        airtable = AirtableService(AIRTABLE_API_KEY, BASE_ID)
        is_state_b = table_key.startswith("state_b_")

        # Step 1-4: Fetch all data (record, case, contacts, crossover)
        form_data = airtable.fetch_complete_form_data(table_key, record_id)

        # Step 5: Generate PDFs
        output_dir = f"/tmp/pdfs/{uuid.uuid4()}"
        os.makedirs(output_dir, exist_ok=True)

        if is_state_b:
            results = generate_state_b_forms(table_key, form_data, output_dir)
        else:
            results = generate_state_a_forms(table_key, form_data, output_dir)

        # Step 6: Serve PDFs and collect attachment URLs
        attachment_urls = []
        for result in results:
            if "error" in result:
                continue
            filepath = os.path.join(output_dir, result["file"])
            if not os.path.exists(filepath):
                continue

            file_id = str(uuid.uuid4())
            pdf_store[file_id] = {
                "path": filepath,
                "expires": time.time() + 600,  # 10 minutes
            }
            url = f"{RENDER_EXTERNAL_URL}/files/{file_id}"
            attachment_urls.append({"url": url, "filename": result["file"]})
            logger.info(f"PDF served at: {url}")

        # Step 7: Update Airtable record with attachments + status
        if attachment_urls:
            airtable.update_record_with_pdfs(
                table_key, record_id, attachment_urls
            )
            logger.info(f"Airtable updated with {len(attachment_urls)} PDFs")

        # Step 8: Email PDFs to firm
        pdf_paths = []
        for result in results:
            if "error" not in result:
                filepath = os.path.join(output_dir, result["file"])
                if os.path.exists(filepath):
                    pdf_paths.append(filepath)

        email_sent = send_pdf_email(table_key, form_data, pdf_paths)

        return jsonify({
            "success": True,
            "forms_generated": len([r for r in results if "error" not in r]),
            "results": results,
            "attachments": len(attachment_urls),
            "email_sent": email_sent,
        })

    except Exception as e:
        logger.exception(f"Error generating forms: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/files/<file_id>", methods=["GET"])
def serve_file(file_id):
    """Serve a generated PDF for Airtable to download"""
    info = pdf_store.get(file_id)
    if not info or not os.path.exists(info["path"]):
        return jsonify({"error": "File not found or expired"}), 404
    return send_file(info["path"], mimetype="application/pdf")


# ============================================================
# EMAIL FUNCTION
# ============================================================

def send_pdf_email(table_key, form_data, pdf_paths):
    """Send generated PDFs via email using Gmail SMTP."""
    if not EMAIL_FROM or not EMAIL_PASSWORD or not NOTIFICATION_EMAIL:
        logger.info("Email not configured — skipping email delivery")
        return False

    try:
        # Build a nice subject line
        case_data = form_data.get("case", {})
        case_name = case_data.get("Case Name", "Unknown Case")
        case_number = case_data.get("Court Case Number", "")

        form_labels = {
            "property": "Property Statement",
            "parenting": "Parenting Plan",
            "dissolution": "Dissolution Judgment",
            "income_wh": "Income Withholding",
            "doc_exchange": "Document Exchange Compliance",
            "income_expenses": "Income & Expenses",
            "state_b_joint_dissolution": "State B Joint Simplified Dissolution",
            "state_b_child_support": "State B Child Support Data Sheet",
            "state_b_cert_dissolution": "State B Certificate of Dissolution",
            "state_b_cert_adoption": "State B Certificate of Adoption",
            "state_b_cert_service": "State B Certificate of Service",
            "state_b_invalidity": "State B Petition for Invalidity",
            "state_b_nonparent_visitation": "State B Non-Parent Visitation",
        }
        form_label = form_labels.get(table_key, table_key)

        subject = f"Court Form Ready: {form_label} — {case_name}"
        if case_number:
            subject += f" ({case_number})"

        # Build email
        msg = MIMEMultipart()
        msg["From"] = EMAIL_FROM
        msg["To"] = NOTIFICATION_EMAIL
        msg["Subject"] = subject

        body = f"""A court form has been auto-generated and attached to Airtable.

Form: {form_label}
Case: {case_name}
Case Number: {case_number or 'N/A'}
PDFs Generated: {len(pdf_paths)}

The PDF(s) are attached to this email and have also been uploaded to the Airtable record.
"""
        msg.attach(MIMEText(body, "plain"))

        # Attach PDFs
        for pdf_path in pdf_paths:
            if not os.path.exists(pdf_path):
                continue
            filename = os.path.basename(pdf_path)
            with open(pdf_path, "rb") as f:
                part = MIMEBase("application", "pdf")
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header("Content-Disposition", f"attachment; filename={filename}")
                msg.attach(part)

        # Send via Gmail SMTP
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_FROM, EMAIL_PASSWORD)
            server.sendmail(EMAIL_FROM, NOTIFICATION_EMAIL, msg.as_string())

        logger.info(f"Email sent to {NOTIFICATION_EMAIL} with {len(pdf_paths)} PDFs")
        return True

    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return False


# ============================================================
# FORM GENERATION FUNCTIONS
# ============================================================

def generate_state_a_forms(table_key, form_data, output_dir):
    """Generate State A court form PDFs"""
    record = form_data.get("record", {})
    case_data = form_data.get("case", {})
    contact_data = form_data.get("contact", {})
    resp_data = form_data.get("respondent", {})

    # Normalize case fields for the State A script
    if "Court Case Number" in case_data:
        case_data["Case Number"] = case_data["Court Case Number"]
    if "Department/Courtroom" in case_data:
        case_data["Division"] = case_data["Department/Courtroom"]

    results = state_a_generate_for_table(
        table_key, record, case_data, contact_data, resp_data,
        output_dir=output_dir, pdf_dir=STATE_A_PDF_DIR
    )
    return results


def generate_state_b_forms(table_key, form_data, output_dir):
    """Generate State B court form PDF"""
    state_b_form_key = table_key.replace("state_b_", "")
    form_config = STATE_B_FORMS.get(state_b_form_key)

    if not form_config:
        return [{"form": state_b_form_key, "error": f"Unknown State B form type: {state_b_form_key}"}]

    pdf_path = os.path.join(STATE_B_PDF_DIR, form_config["pdf"])
    if not os.path.exists(pdf_path):
        return [{"form": state_b_form_key, "error": f"PDF template not found: {form_config['pdf']}"}]

    flat_data = form_data.get("flat_data", {})
    case_number = flat_data.get("case_number", "unknown")
    case_number_clean = case_number.replace("/", "-").replace(" ", "_")
    output_filename = f"{case_number_clean}_{form_config['output_suffix']}.pdf"
    output_path = os.path.join(output_dir, output_filename)

    # Get field mappings and fill
    field_values = state_b_get_field_mappings(state_b_form_key, flat_data)
    field_values = {k: v for k, v in field_values.items()
                    if v is not None and v != "" and v is not False}

    filled, total = state_b_fill_pdf(pdf_path, output_path, field_values)

    return [{
        "form": state_b_form_key,
        "file": output_filename,
        "filled": filled,
        "total": total,
    }]


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
