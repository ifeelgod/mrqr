# 🚀 Scan-to-Lead MVP Architecture (Production Blueprint)

Welcome to the **Scan-to-Lead** MVP development workspace. This project contains a fully-functional, highly optimized, dynamic QR-code-to-automation microservice. Out of the box, it supports dual database configurations (Supabase PostgreSQL / local SQLite) and a smart **API Simulation Toggle** so you can develop and test without paid API accounts.

---

## 📂 File Architecture

This MVP is split into clean, modular, and enterprise-grade code components:

1.  **Database Layer (`/scan-to-lead-mvp/`):**
    *   [database_schema.sql](file:///scan-to-lead-mvp/database_schema.sql): Copy-and-paste PostgreSQL script designed for your Supabase SQL editor (includes custom tracking tables & Row Level Security).
2.  **API Backend Server (`/scan-to-lead-mvp/backend/`):**
    *   [main.py](file:///scan-to-lead-mvp/backend/main.py): A production-grade FastAPI web server coordinating lead database commits, redirect UTM construction, Twilio SMS routing, Resend transactional emails, and CRM outbound webhook payloads.
    *   [requirements.txt](file:///scan-to-lead-mvp/backend/requirements.txt): Declares Python library requirements (FastAPI, Uvicorn, Pillow, qrcode, and requests).
3.  **Frontend Micro-Landing Page (`/scan-to-lead-mvp/frontend/`):**
    *   [index.html](file:///scan-to-lead-mvp/frontend/index.html): An ultra-modern, high-converting mobile lead capture form styled with Tailwind CSS, supporting automatic parameter extraction from dynamic URLs, visual validation, and double-consent checkboxes.
4.  **Utilities (`/scan-to-lead-mvp/utils/`):**
    *   [generate_qr.py](file:///scan-to-lead-mvp/utils/generate_qr.py): Python utility script to programmatically generate customized, branded QR codes linked to target dynamic redirect routes.

---

## 🛠️ Step-by-Step Setup & Quickstart

To run, test, and preview this complete system in your local environment, follow this simple sequence:

### 1. Install Dependencies
Run the following in your terminal to install the necessary modules:
```bash
pip install -r backend/requirements.txt --break-system-packages
```

### 2. Generate Your Dynamic Campaign QR Code
Generate a custom branded QR code pointing to your local campaign API redirect endpoint:
```bash
python3 utils/generate_qr.py --url "http://localhost:8000/api/scan/demo-campaign-id-123" --output frontend/assets/window_sticker_qr.png
```

### 3. Run the Backend API Server
Launch the FastAPI development gateway with:
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Test the Live Scan & Submission Journey
1.  Open your browser and navigate to `http://localhost:8000/api/scan/demo-campaign-id-123`.
2.  This endpoint instantly logs the campaign scan analytics, extracts the campaign's UTM properties, and redirects you directly to the mobile landing page at `http://localhost:8000/frontend/index.html?campaign_id=...`.
3.  Fill out the form and hit **"Get Instant Access"**.
4.  Because **`MOCK_MODE=true`** is enabled by default, monitor your terminal console logs to watch the instant dispatches execute:
    *   *Prospect SMS confirmation simulated.*
    *   *Hot lead SMS alert to the business owner simulated.*
    *   *HTML Resend email with download links rendered and dispatched.*
    *   *Outbound webhook payloads generated.*

---

## 🛡️ Transitioning from Prototype to Production

When you are ready to scale, connect your live SaaS providers by replacing the mock environment variables on your hosting server (Vercel, Render, or Railway):

```bash
# Toggle off simulation mode
export MOCK_MODE="false"

# Database Connections
export SUPABASE_URL="https://your-project.supabase.co"
export SUPABASE_KEY="eyJhbGciOi..."

# Outbound Deliveries
export TWILIO_ACCOUNT_SID="ACxxxx..."
export TWILIO_AUTH_TOKEN="your_auth_token"
export TWILIO_PHONE_NUMBER="+15551234567"
export RESEND_API_KEY="re_xxxx..."
export SENDER_EMAIL="downloads@yourcompany.com"

# Webhooks & Owner Notification
export ZAPIER_WEBHOOK_URL="https://hooks.zapier.com/hooks/catch/..."
export OWNER_PHONE="+15559876543"
```

---

## 🔮 Strategic Roadmap: Vertical-Specific Customizations

Now that our core MVP infrastructure is locked and fully modular, we can confidently prepare our **Marketing Playbook** and **Sales Funnel Pages** for high-volume customer acquisition.

Here is the vertical-specific deployment blueprint we will research and roll out next:

### 🏠 Vertical A: The Real Estate Playbook
*   **Physical Touchpoint:** Direct Mail Flyers, Yard Signs, Open House Welcome Stands.
*   **Product of Interest:** *"Home Value Assessment Report"* or *"Virtual Walkthrough Video Access"*.
*   **CRM Action:** Creates a contact in HubSpot, tags them with `Lead-Type: Buyer` or `Lead-Type: Seller`, maps to the listing's MLS ID, and alerts the real estate agent with a text linking them directly to the buyer's target price sheet.

### 🛠️ Vertical B: The Residential Home Services (HVAC, Plumbing, Landscaping) Playbook
*   **Physical Touchpoint:** Magnetic Truck Decals, Leave-Behind Door Hangers, Invoice/Receipt Sheet Footers.
*   **Product of Interest:** *"Instant Quote Estimator Sheet"* or *"Annual Preventive Maintenance Checklist"*.
*   **CRM Action:** Sends the lead payload to ServiceTitan or Jobber, triggers an automated SMS request to book an diagnostic appointment, and notifies the technician with the customer's structural info.

### 🍔 Vertical C: The Retail & Restaurant Loyalty Playbook
*   **Physical Touchpoint:** Table Tent cards, Carryout Bag Stickers, Store Window Decals.
*   **Product of Interest:** *"15% Off Your Next Meal Coupon"* or *"Join Our VIP Club Daily Free Appetizer"*.
*   **CRM Action:** Registers contact inside Mailchimp/Klaviyo, fires double-opt-in confirmation, emails a customized dynamic QR coupon, and texts a validation code.

---

## 🖥️ Future Marketing Feature: The Unattended Interactive Demo

To sign up hundreds of monthly SaaS clients for this tool, our own landing page will feature an **Interactive "Scan-to-Demo" sandbox**:
1.  **The Interactive Section:** Visitors on our sales page see a large mock QR code alongside a live, simulated iPhone preview frame on their screen.
2.  **The Scan Experience:** They scan the QR code with their physical phone.
3.  **The Live Action:** Within 2 seconds, they receive an automated demo SMS text on their physical phone saying: *"Hey there! This is how your prospective customers will receive their materials..."*
4.  **The Dashboard View:** Simultaneously, the simulated screen on our website transitions in real-time, showing a live dashboard view of an *owner's dashboard* popping up with the notification: *"🔥 Hot Lead just checked your catalog!"*

This is a **high-friction-killing sales tool** because customers see and experience the raw speed and power of the system before they pay a single cent.
