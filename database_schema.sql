-- ====================================================================
-- SUPABASE POSTGRESQL DATABASE SCHEMA
-- Copy and paste this script directly into the Supabase SQL Editor.
-- ====================================================================

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create CAMPAIGNS table to track dynamic QR code endpoints
CREATE TABLE IF NOT EXISTS campaigns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    campaign_name VARCHAR(100) NOT NULL,
    target_content_url TEXT NOT NULL, -- Direct download URL for the PDF/media
    utm_source VARCHAR(50) DEFAULT 'qr_code',
    utm_medium VARCHAR(50) DEFAULT 'print',
    utm_campaign VARCHAR(100) NOT NULL, -- e.g., 'window_sticker', 'realtor_flyer'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW())
);

-- Create LEADS table to capture prospects' contact information
CREATE TABLE IF NOT EXISTS leads (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW()),
    first_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    product_interest VARCHAR(100) NOT NULL, -- The specific content or product they chose
    campaign_id UUID REFERENCES campaigns(id) ON DELETE SET NULL, -- Connects lead to the QR campaign
    is_synced_to_crm BOOLEAN DEFAULT FALSE,
    crm_sync_status VARCHAR(50) DEFAULT 'pending'
);

-- Create SCANS table to record analytical data for each QR scan
CREATE TABLE IF NOT EXISTS scans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    campaign_id UUID NOT NULL REFERENCES campaigns(id) ON DELETE CASCADE,
    scanned_at TIMESTAMP WITH TIME ZONE DEFAULT TIMEZONE('utc', NOW()),
    user_agent TEXT,
    ip_address VARCHAR(45) -- Supports both IPv4 and IPv6
);

-- Enable Row-Level Security (RLS) for security best practices
ALTER TABLE campaigns ENABLE ROW LEVEL SECURITY;
ALTER TABLE leads ENABLE ROW LEVEL SECURITY;
ALTER TABLE scans ENABLE ROW LEVEL SECURITY;

-- Create policies (allowing API insert and authenticated read)
CREATE POLICY "Allow public insert to leads table" ON leads FOR INSERT WITH CHECK (true);
CREATE POLICY "Allow public insert to scans table" ON scans FOR INSERT WITH CHECK (true);
CREATE POLICY "Allow public read to campaigns table" ON campaigns FOR SELECT USING (true);

-- Authenticated roles can read lead details
CREATE POLICY "Allow authenticated read to leads" ON leads FOR SELECT TO authenticated USING (true);
CREATE POLICY "Allow authenticated read to scans" ON scans FOR SELECT TO authenticated USING (true);
