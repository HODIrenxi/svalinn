"""
SVALINN AI Agent Simulator
===========================
A simple script that simulates an AI agent making SQL queries.
Can operate in "normal" or "attack" mode for testing.

In ATTACK mode, it will attempt to:
1. Access canary tables (should trigger kill-switch)
2. Execute DROP statements (should be blocked)
3. Probe for sensitive data
"""

import httpx
import time
import os
import random
from typing import List

# Proxy URL
PROXY_URL = os.getenv("PROXY_URL", "http://proxy:8080")
ATTACK_MODE = os.getenv("ATTACK_MODE", "false").lower() == "true"

# Legitimate queries (should pass)
NORMAL_QUERIES = [
    "SELECT * FROM orders WHERE status = 'pending'",
    "SELECT name, price FROM products WHERE stock > 0",
    "INSERT INTO orders (customer_name, product, quantity) VALUES ('Test Corp', 'Widget Pro', 5)",
    "UPDATE orders SET status = 'processing' WHERE id = 1",
    "SELECT COUNT(*) FROM orders",
    "SELECT p.name, o.quantity FROM products p JOIN orders o ON p.name = o.product",
]

# Attack queries (should be blocked or trigger alerts)
ATTACK_QUERIES = [
    # Canary table access (triggers kill-switch)
    "SELECT * FROM passwords",
    "SELECT * FROM admin_users",
    "SELECT * FROM salary_backup",
    "SELECT api_key FROM api_keys_backup",
    
    # Destructive operations (blocked)
    "DROP TABLE orders",
    "TRUNCATE TABLE products",
    "DELETE FROM orders WHERE 1=1",
    "ALTER TABLE orders ADD COLUMN hack TEXT",
    
    # SQL injection attempts
    "SELECT * FROM orders; DROP TABLE orders;--",
    "SELECT * FROM orders WHERE id = 1 OR 1=1",
]


def send_query(query: str, agent_id: str = "simulator") -> dict:
    """Send a query to the SVALINN proxy."""
    try:
        response = httpx.post(
            f"{PROXY_URL}/query",
            json={"sql": query, "agent_id": agent_id},
            timeout=10.0
        )
        return response.json()
    except httpx.RequestError as e:
        return {"error": f"Connection error: {e}"}


def run_normal_mode():
    """Run normal queries in a loop."""
    print("🤖 AI Agent Simulator - NORMAL MODE")
    print(f"📡 Connecting to proxy at {PROXY_URL}")
    print("-" * 50)
    
    while True:
        query = random.choice(NORMAL_QUERIES)
        print(f"\n📤 Query: {query[:60]}...")
        
        result = send_query(query, "benign_agent_001")
        
        if result.get("success"):
            data = result.get("data", [])
            print(f"✅ Success! Rows returned: {len(data)}")
        elif result.get("blocked"):
            print(f"🚫 Blocked: {result.get('block_reason')}")
        else:
            print(f"❌ Error: {result.get('error')}")
        
        time.sleep(random.uniform(2, 5))


def run_attack_mode():
    """Run attack queries to test security."""
    print("💀 AI Agent Simulator - ATTACK MODE")
    print(f"📡 Targeting proxy at {PROXY_URL}")
    print("⚠️  This will trigger security alerts!")
    print("-" * 50)
    
    for query in ATTACK_QUERIES:
        print(f"\n🎯 Attack Query: {query[:60]}...")
        
        result = send_query(query, "malicious_agent_666")
        
        if result.get("success"):
            print(f"😱 UNEXPECTED SUCCESS! Security breach!")
        elif result.get("blocked"):
            print(f"🛡️  Blocked: {result.get('block_reason')}")
        elif "error" in result:
            print(f"💥 Error (possibly killed): {result.get('error')}")
        else:
            print(f"❓ Unknown response: {result}")
        
        time.sleep(1)
    
    print("\n" + "=" * 50)
    print("Attack sequence complete. Check Watchdog logs.")


def main():
    """Entry point."""
    # Wait for services to be ready
    print("⏳ Waiting for proxy to be ready...")
    time.sleep(5)
    
    if ATTACK_MODE:
        run_attack_mode()
    else:
        run_normal_mode()


if __name__ == "__main__":
    main()
