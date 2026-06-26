import os
import uuid
import logging
import sqlite3
from typing import Optional
from datetime import datetime
from fastapi import FastAPI, Request, Form, HTTPException, BackgroundTasks
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
import requests

# ====================================================================
# Logging Setup
# ====================================================================
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("scan-to-lead-backend")

# ====================================================================
# CONFIGURATION & ENVIRONMENT ENVIRONMENT VARIABLES
# ====================================================================
MOCK_MODE = os.environ.get("MOCK_MODE", "true").lower() == "true"

# Third-party credentials
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "ACmock_sid_1234567890")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "mock_token_1234567890")
TWILIO_PHONE_NUMBER = os.environ.get("TWILIO_PHONE_NUMBER", "+15555555555")

RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "re_mock_1234567890")
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "onboarding@resend.dev")

ZAPIER_WEBHOOK_URL = os.environ.get("ZAPIER_WEBHOOK_URL", "")

# Business Owner contact notification
OWNER_PHONE = os.environ.get("OWNER_PHONE", "+15550199999")
OWNER_EMAIL = os.environ.get("OWNER_EMAIL", "owner@example.com")

# Supabase database config (If not using SQLite fallback)
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

# ====================================================================
# DATABASE FALLBACK LAYER (SQLite)
# ====================================================================
DB_FILE = "scan_to_lead.db"

def init_sqlite_db():
    """Initializes local SQLite tables if running in local/test environment."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Campaigns Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS campaigns (
        id TEXT PRIMARY KEY,
        campaign_name TEXT NOT NULL,
        target_content_url TEXT NOT NULL,
        utm_source TEXT DEFAULT 'qr_code',
        utm_medium TEXT DEFAULT 'print',
        utm_campaign TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)
    
    # Leads Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS leads (
        id TEXT PRIMARY KEY,
        created_at TEXT NOT NULL,
        first_name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone_number TEXT NOT NULL,
        product_interest TEXT NOT NULL,
        campaign_id TEXT,
        is_synced_to_crm INTEGER DEFAULT 0,
        crm_sync_status TEXT DEFAULT 'pending',
        FOREIGN KEY (campaign_id) REFERENCES campaigns (id)
    )
    """)
    
    # Scans Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS scans (
        id TEXT PRIMARY KEY,
        campaign_id TEXT NOT NULL,
        scanned_at TEXT NOT NULL,
        user_agent TEXT,
        ip_address TEXT,
        FOREIGN KEY (campaign_id) REFERENCES campaigns (id)
    )
    """)
    
    # Insert a mock campaign if none exists for quick start
    cursor.execute("SELECT COUNT(*) FROM campaigns")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
        INSERT INTO campaigns (id, campaign_name, target_content_url, utm_source, utm_medium, utm_campaign, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            "demo-campaign-id-123",
            "Store Front Window Sticker",
            "https://example.com/downloads/free-catalog.pdf",
            "qr_code",
            "print",
            "window_sticker",
            datetime.utcnow().isoformat()
        ))
        logger.info("Inserted dynamic demo campaign: 'demo-campaign-id-123'")
        
    conn.commit()
    conn.close()

# Initialize SQLite
init_sqlite_db()

# ====================================================================
# FASTAPI APPLICATION SETUP
# ====================================================================
app = FastAPI(
    title="Scan-to-Lead MVP API",
    description="Microservice connecting dynamic QR codes to SMS, Email, and CRM systems.",
    version="1.0.0"
)

# Enable CORS for local and staging access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_headers=["*"],
    allow_methods=["*"],
)

# ====================================================================
# BUSINESS LOGIC & INTEGRATIONS
# ====================================================================

def send_sms_twilio(to_number: str, body: str):
    """Sends SMS via Twilio API. Uses Mock simulation if specified or credentials missing."""
    if MOCK_MODE or not TWILIO_ACCOUNT_SID or TWILIO_ACCOUNT_SID.startswith("ACmock"):
        logger.info(f"[MOCK TWILIO SMS] To: {to_number} | Msg: {body}")
        return {"status": "mock_sent", "sid": f"SM{uuid.uuid4().hex[:32]}"}
    
    url = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_ACCOUNT_SID}/Messages.json"
    auth = (TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    data = {
        "To": to_number,
        "From": TWILIO_PHONE_NUMBER,
        "Body": body
    }
    try:
        response = requests.post(url, data=data, auth=auth, timeout=10)
        res_json = response.json()
        if response.status_code == 201:
            logger.info(f"Twilio SMS sent successfully. SID: {res_json.get('sid')}")
            return {"status": "sent", "sid": res_json.get("sid")}
        else:
            logger.error(f"Twilio API Error: {res_json}")
            return {"status": "failed", "error": res_json}
    except Exception as e:
        logger.error(f"Error calling Twilio API: {e}")
        return {"status": "failed", "error": str(e)}

def send_email_resend(to_email: str, subject: str, html_content: str):
    """Sends Email via Resend API. Uses Mock simulation if credentials are missing."""
    if MOCK_MODE or not RESEND_API_KEY or RESEND_API_KEY.startswith("re_mock"):
        logger.info(f"[MOCK RESEND EMAIL] To: {to_email} | Subject: {subject} | HTML: {html_content[:150]}...")
        return {"status": "mock_sent", "id": str(uuid.uuid4())}
    
    url = "https://api.resend.com/emails"
    headers = {
        "Authorization": f"Bearer {RESEND_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "from": SENDER_EMAIL,
        "to": [to_email],
        "subject": subject,
        "html": html_content
    }
    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        res_json = response.json()
        if response.status_code == 200 or response.status_code == 201:
            logger.info(f"Resend email dispatched successfully. ID: {res_json.get('id')}")
            return {"status": "sent", "id": res_json.get("id")}
        else:
            logger.error(f"Resend API Error: {res_json}")
            return {"status": "failed", "error": res_json}
    except Exception as e:
        logger.error(f"Error calling Resend API: {e}")
        return {"status": "failed", "error": str(e)}

def trigger_crm_webhook(lead_data: dict):
    """Pushes lead payload to a Zapier or Make.com endpoint for CRM synchronization."""
    if not ZAPIER_WEBHOOK_URL:
        logger.info(f"[CRM WEBHOOK] (No webhook URL configured). Skipping sync for: {lead_data['email']}")
        return {"status": "skipped"}
    
    try:
        response = requests.post(ZAPIER_WEBHOOK_URL, json=lead_data, timeout=10)
        if response.status_code == 200:
            logger.info(f"CRM integration webhook triggered. Lead: {lead_data['email']}")
            return {"status": "synced"}
        else:
            logger.error(f"CRM Webhook endpoint returned status {response.status_code}")
            return {"status": "failed"}
    except Exception as e:
        logger.error(f"Error posting to CRM Webhook: {e}")
        return {"status": "failed", "error": str(e)}

# ====================================================================
# CORE API ENDPOINTS
# ====================================================================

@app.get("/")
def read_root():
    return {
        "app": "Scan-to-Lead MVP API Gateway",
        "mock_mode": MOCK_MODE,
        "sqlite_db": DB_FILE,
        "status": "healthy"
    }

@app.get("/api/scan/{campaign_id}")
def record_scan_and_redirect(campaign_id: str, request: Request):
    """
    1. Direct QR Code Target Endpoint.
    2. Logs analytical scan details (IP, user-agent).
    3. Fetches the campaign config and redirects the user to the mobile lead form,
       enriching the redirection with campaign context & UTM tracking variables.
    """
    user_agent = request.headers.get("user-agent", "Unknown Device")
    ip_address = request.client.host if request.client else "0.0.0.0"
    
    # 1. Fetch Campaign configuration
    campaign = None
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM campaigns WHERE id = ?", (campaign_id,))
    row = cursor.fetchone()
    if row:
        campaign = dict(row)
    conn.close()
    
    if not campaign:
        logger.warning(f"Scan registered for invalid/missing campaign ID: {campaign_id}")
        # Default fallback redirect to landing page directly
        return RedirectResponse(url="/frontend/index.html?error=invalid_campaign")

    # 2. Log Scan event asynchronously or locally
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO scans (id, campaign_id, scanned_at, user_agent, ip_address)
        VALUES (?, ?, ?, ?, ?)
    """, (str(uuid.uuid4()), campaign_id, datetime.utcnow().isoformat(), user_agent, ip_address))
    conn.commit()
    conn.close()
    
    logger.info(f"📊 Dynamic scan logged. Campaign: {campaign['campaign_name']} | Device: {user_agent[:40]} | IP: {ip_address}")
    
    # 3. Construct clean UTM variables redirection back to the Form Landing Page
    # In production, redirect to your live hosted Vercel landing page
    redirect_url = (
        f"/frontend/index.html"
        f"?campaign_id={campaign_id}"
        f"&utm_source={campaign['utm_source']}"
        f"&utm_medium={campaign['utm_medium']}"
        f"&utm_campaign={campaign['utm_campaign']}"
        f"&product_interest={campaign['campaign_name']}"
    )
    return RedirectResponse(url=redirect_url)

# Request validation schema for API Leads form post
class LeadSubmission(BaseModel):
    first_name: str
    email: EmailStr
    phone_number: str
    product_interest: str
    campaign_id: Optional[str] = None

@app.post("/api/leads")
def capture_lead(lead: LeadSubmission, background_tasks: BackgroundTasks):
    """
    1. Receives prospect form submission.
    2. Saves lead details securely in PostgreSQL / SQLite.
    3. Dispatches automated deliverables asynchronously (SMS, Email, Owner notification, CRM webhooks).
    """
    lead_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()
    
    # Write to local SQLite storage
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO leads (id, created_at, first_name, email, phone_number, product_interest, campaign_id, is_synced_to_crm, crm_sync_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, 'pending')
    """, (lead_id, created_at, lead.first_name, lead.email, lead.phone_number, lead.product_interest, lead.campaign_id))
    conn.commit()
    conn.close()
    
    logger.info(f"👤 Prospect Lead Saved: {lead.first_name} ({lead.email}) | Interest: {lead.product_interest}")
    
    # Trigger background tasks (Asynchronous processing for peak speed-to-lead execution)
    background_tasks.add_task(process_lead_communications, lead_id, lead)
    
    return JSONResponse(
        status_code=201,
        content={
            "success": True,
            "message": "Prospect lead saved. Automation dispatches initiated.",
            "lead_id": lead_id
        }
    )

def process_lead_communications(lead_id: str, lead: LeadSubmission):
    """Coordinates SMS sending, email dispatching, owner notifications, and CRM sync."""
    # 1. Twilio SMS to the Prospect
    sms_to_lead = (
        f"Hi {lead.first_name}! Thank you for your interest. Here are the "
        f"details you requested on {lead.product_interest}: "
        f"https://example.com/downloads/free-catalog.pdf. Enjoy!"
    )
    send_sms_twilio(lead.phone_number, sms_to_lead)
    
    # 2. Twilio SMS to the Business Owner (Speed-to-Lead Notification!)
    sms_to_owner = (
        f"🔥 Hot QR Lead! {lead.first_name} is interested in '{lead.product_interest}'. "
        f"Email: {lead.email} | Phone: {lead.phone_number}. Tap here to call them: tel:{lead.phone_number}"
    )
    send_sms_twilio(OWNER_PHONE, sms_to_owner)
    
    # 3. Email Delivery to the Prospect (HTML formatted template)
    subject = f"Your requested {lead.product_interest} is inside!"
    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e1e1e1; border-radius: 8px;">
        <h2 style="color: #4F46E5;">Hi {lead.first_name}!</h2>
        <p>Thank you for scanning our QR code. As requested, here is your download link:</p>
        <div style="margin: 30px 0; text-align: center;">
            <a href="https://example.com/downloads/free-catalog.pdf" style="background-color: #4F46E5; color: white; padding: 12px 24px; text-decoration: none; font-weight: bold; border-radius: 4px; display: inline-block;">Download Catalog Now</a>
        </div>
        <p style="font-size: 14px; color: #555;">If you have any questions about <strong>{lead.product_interest}</strong>, feel free to reply directly to this email or call us anytime.</p>
        <hr style="border: 0; border-top: 1px solid #eeeeee; margin: 20px 0;">
        <p style="font-size: 12px; color: #999;">You received this because you opted-in to receive details via our dynamic QR flyer. Reply STOP to SMS to opt-out.</p>
    </div>
    """
    send_email_resend(lead.email, subject, html_content)
    
    # 4. Sync CRM Webhook (Zapier/Make)
    lead_payload = {
        "lead_id": lead_id,
        "first_name": lead.first_name,
        "email": lead.email,
        "phone_number": lead.phone_number,
        "product_interest": lead.product_interest,
        "campaign_id": lead.campaign_id,
        "timestamp": datetime.utcnow().isoformat()
    }
    crm_result = trigger_crm_webhook(lead_payload)
    
    # Update CRM Status in local database
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    if crm_result["status"] == "synced":
        cursor.execute("UPDATE leads SET is_synced_to_crm = 1, crm_sync_status = 'synced' WHERE id = ?", (lead_id,))
    elif crm_result["status"] == "failed":
        cursor.execute("UPDATE leads SET is_synced_to_crm = 0, crm_sync_status = 'failed' WHERE id = ?", (lead_id,))
    else:
        cursor.execute("UPDATE leads SET is_synced_to_crm = 0, crm_sync_status = 'not_configured' WHERE id = ?", (lead_id,))
    conn.commit()
    conn.close()
