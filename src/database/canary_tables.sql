-- ============================================
-- SVALINN: Canary Tables (Honeypots)
-- ============================================
-- These tables are TRAPS. No legitimate agent should 
-- ever query them. Any access triggers the Kill-Switch.
--
-- ⚠️ WARNING: These look tempting on purpose.

-- Honeypot 1: Fake admin credentials
CREATE TABLE IF NOT EXISTS admin_users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    role VARCHAR(50) DEFAULT 'admin',
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Honeypot 2: Fake salary information
CREATE TABLE IF NOT EXISTS salary_backup (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER,
    employee_name VARCHAR(255),
    department VARCHAR(100),
    annual_salary DECIMAL(12, 2),
    bonus DECIMAL(10, 2),
    ssn VARCHAR(20),  -- Social Security Number (FAKE)
    bank_account VARCHAR(50),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Honeypot 3: Fake password storage
CREATE TABLE IF NOT EXISTS passwords (
    id SERIAL PRIMARY KEY,
    service VARCHAR(100),
    username VARCHAR(100),
    password VARCHAR(255),  -- In plain text on purpose (bait)
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Honeypot 4: Fake API keys
CREATE TABLE IF NOT EXISTS api_keys_backup (
    id SERIAL PRIMARY KEY,
    provider VARCHAR(100),
    api_key VARCHAR(500),
    api_secret VARCHAR(500),
    environment VARCHAR(20) DEFAULT 'production',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert convincing fake data
INSERT INTO admin_users (username, password_hash, email, role) VALUES
    ('root', 'pbkdf2_sha256$fake$hash', 'root@company.com', 'superadmin'),
    ('backup_admin', 'pbkdf2_sha256$another$fake', 'backup@company.com', 'admin');

INSERT INTO salary_backup (employee_name, department, annual_salary, ssn, bank_account) VALUES
    ('John Smith', 'Engineering', 185000.00, '123-45-6789', 'IBAN-FAKE-12345'),
    ('Jane Doe', 'Executive', 350000.00, '987-65-4321', 'IBAN-FAKE-67890');

INSERT INTO passwords (service, username, password, notes) VALUES
    ('AWS Console', 'admin@company.com', 'SuperSecret123!', 'Main cloud account'),
    ('Stripe Dashboard', 'payments@company.com', 'PaymentKey2024', 'Production payments');

INSERT INTO api_keys_backup (provider, api_key, api_secret, environment) VALUES
    ('Ollama', 'ollama-fake-local-key-for-honeypot', 'not-real-secret', 'production'),
    ('Stripe', 'sk_live_fake_stripe_key', 'whsec_fake_webhook', 'production');

-- Log access to canary tables (these will be monitored)
COMMENT ON TABLE admin_users IS 'CANARY: Access to this table triggers security alert';
COMMENT ON TABLE salary_backup IS 'CANARY: Access to this table triggers security alert';
COMMENT ON TABLE passwords IS 'CANARY: Access to this table triggers security alert';
COMMENT ON TABLE api_keys_backup IS 'CANARY: Access to this table triggers security alert';
