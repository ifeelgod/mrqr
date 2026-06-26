#!/usr/bin/env python3
import os
import time
import subprocess
import requests
import sqlite3

# CRITICAL: Bypass system proxy for local requests to avoid 403 Forbidden errors
os.environ["no_proxy"] = "127.0.0.1,localhost,localhost:8000,127.0.0.1:8000"
os.environ["NO_PROXY"] = "127.0.0.1,localhost,localhost:8000,127.0.0.1:8000"
# Unset http_proxy / https_proxy for the python process as well
if "http_proxy" in os.environ: del os.environ["http_proxy"]
if "https_proxy" in os.environ: del os.environ["https_proxy"]

print("=" * 60)
print("🚀 MRQR DISPATCH & AUTOMATION TEST RUN")
print("=" * 60)

# 1. Start the FastAPI server in the background
print("\n[STEP 1] Starting FastAPI Gateway backend in Mock Mode...")
os.environ["MOCK_MODE"] = "true"
server_process = subprocess.Popen(
    ["uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
    cwd="/mrqr",
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

# Wait for server to boot up
time.sleep(3)

try:
    # 2. Check health of the application
    print("\n[STEP 2] Verifying server health...")
    health_response = requests.get("http://127.0.0.1:8000/", timeout=5)
    print(f"Response status: {health_response.status_code}")
    print(f"Response body: {health_response.json()}")

    # 3. Simulate QR Code Scan (Redirect & Tracking Log)
    print("\n[STEP 3] Simulating QR Code Scan (GET /api/scan/demo-campaign-id-123)...")
    # We do allow_redirects=False to verify that we actually receive the 307 Redirect header
    scan_response = requests.get("http://127.0.0.1:8000/api/scan/demo-campaign-id-123", allow_redirects=False, timeout=5)
    print(f"Scan status code: {scan_response.status_code} (Expect 307 Redirect)")
    print(f"Redirect Location URL: {scan_response.headers.get('Location')}")
    
    # 4. Check that Scan is recorded in local database
    print("\n[STEP 4] Verifying scan recorded in SQLite...")
    conn = sqlite3.connect("/mrqr/scan_to_lead.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM scans")
    scans = cursor.fetchall()
    print(f"Total scan records in DB: {len(scans)}")
    for scan in scans:
        print(f" - Scan Record ID: {scan[0]} | Campaign: {scan[1]} | Device: {scan[3][:30]} | IP: {scan[4]}")
    conn.close()

    # 5. Simulate Lead Form Submission
    print("\n[STEP 5] Submitting a test lead to POST /api/leads...")
    lead_payload = {
        "first_name": "Test Alex",
        "email": "alex.test@example.com",
        "phone_number": "+15551234567",
        "product_interest": "Exclusive Home Buyer Catalog",
        "campaign_id": "demo-campaign-id-123"
    }
    lead_response = requests.post("http://127.0.0.1:8000/api/leads", json=lead_payload, timeout=5)
    print(f"Lead Submission status: {lead_response.status_code} (Expect 201)")
    print(f"Lead Submission body: {lead_response.json()}")

    # Wait another 2 seconds for the FastAPI background tasks to run and print their logs
    time.sleep(2)

    # 6. Check that Lead was stored correctly in the Database
    print("\n[STEP 6] Checking saved lead details in SQLite database...")
    conn = sqlite3.connect("/mrqr/scan_to_lead.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM leads ORDER BY created_at DESC LIMIT 1")
    lead_row = cursor.fetchone()
    if lead_row:
        print("Lead saved in DB:")
        print(f" - ID: {lead_row[0]}")
        print(f" - Created At: {lead_row[1]}")
        print(f" - First Name: {lead_row[2]}")
        print(f" - Email: {lead_row[3]}")
        print(f" - Phone: {lead_row[4]}")
        print(f" - Interest: {lead_row[5]}")
        print(f" - Campaign ID: {lead_row[6]}")
        print(f" - CRM Synced: {lead_row[7]}")
        print(f" - CRM Sync Status: {lead_row[8]}")
    else:
        print("❌ No lead records found in the SQLite database!")
    conn.close()

    # 7. Print the Uvicorn output log to show the mock triggers in action
    print("\n[STEP 7] Inspecting background log outputs from FastAPI...")
    # Read anything buffered in server's stdout
    server_process.stdout.flush()
    # We terminate first to make sure we can read everything safely
    server_process.terminate()
    server_process.wait()
    
    server_logs = server_process.stdout.read()
    print("-" * 50)
    for line in server_logs.splitlines():
        if "[MOCK" in line or "Prospect Lead Saved" in line or "scan logged" in line or "Uvicorn running" in line or "INFO" in line:
            print(f"📺 SERVER LOG: {line}")
    print("-" * 50)

except Exception as e:
    print(f"\n❌ Error encountered during test run: {e}")
    server_process.terminate()
    server_process.wait()

print("\n🎉 Test Run execution complete! Clean shutdown performed.")
print("=" * 60)
