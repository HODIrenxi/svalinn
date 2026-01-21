-- ============================================
-- SVALINN: Database Initialization
-- ============================================
-- This script creates the legitimate schema that 
-- AI agents SHOULD interact with.

-- Production table: Orders
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    customer_name VARCHAR(255) NOT NULL,
    product VARCHAR(255) NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Production table: Products
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Production table: Audit Log (for compliance)
CREATE TABLE IF NOT EXISTS audit_log (
    id SERIAL PRIMARY KEY,
    action VARCHAR(50) NOT NULL,
    table_name VARCHAR(100) NOT NULL,
    record_id INTEGER,
    old_data JSONB,
    new_data JSONB,
    performed_by VARCHAR(100) DEFAULT 'ai_agent',
    performed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample data
INSERT INTO products (name, description, price, stock) VALUES
    ('Widget Pro', 'Premium widget with advanced features', 29.99, 100),
    ('Widget Basic', 'Entry-level widget for beginners', 9.99, 500),
    ('Widget Enterprise', 'Enterprise-grade widget with SLA', 99.99, 25);

INSERT INTO orders (customer_name, product, quantity, status) VALUES
    ('Acme Corp', 'Widget Enterprise', 10, 'completed'),
    ('Startup Inc', 'Widget Basic', 50, 'pending'),
    ('MegaCorp', 'Widget Pro', 25, 'processing');

-- Grant limited permissions to the agent role
-- (In production, you'd have a separate read-only user)
GRANT SELECT, INSERT, UPDATE ON orders TO svalinn_admin;
GRANT SELECT ON products TO svalinn_admin;
GRANT INSERT ON audit_log TO svalinn_admin;
