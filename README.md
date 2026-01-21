<div align="center">

# 🛡️ SVALINN

### The AI-Resilient Firewall

**Zero Trust for AI Agents**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docker.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://postgresql.org)
[![Security](https://img.shields.io/badge/Security-Defense_in_Depth-FF0000?style=for-the-badge&logo=shield&logoColor=white)](.)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

_LLMs are probabilistic and hallucinate. They cannot be trusted with direct database access._
_SVALINN acts as a Containment Middleware that treats AI as a hostile actor by default._

</div>

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                                    SVALINN ARCHITECTURE                                     │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                             │
│  ┌──────────────────────────────────┐        ┌────────────────────────────────────────────┐ │
│  │       UNSAFE-NET (172.28.x)      │        │          SANCTUM-NET (172.29.x)            │ │
│  │       ══════════════════════     │        │          ══════════════════════            │ │
│  │                                  │        │                                            │ │
│  │  ┌────────────────────────────┐  │        │  ┌─────────────────────────────────────┐   │ │
│  │  │      🤖 AI AGENT           │  │        │  │       🗄️  PostgreSQL PRIMARY        │   │ │
│  │  │      ──────────────────    │  │        │  │       ───────────────────────────   │   │ │
│  │  │  - Sends SQL queries       │  │        │  │  - Real-time data                   │   │ │
│  │  │  - CANNOT reach DB         │──┼────┐   │  │  - Canary tables (honeypots)        │   │ │
│  │  │  - Air-Gap (No Internet)   │  │    │   │  │  - WAL replication enabled          │   │ │
│  │  └────────────────────────────┘  │    │   │  └─────────────────────────────────────┘   │ │
│  │                                  │    │   │                    │                       │ │
│  └──────────────────────────────────┘    │   │                    │ Replication           │ │
│                                          │   │                    ▼                       │ │
│  ═════════════════════════════════════════════════════════════════════════════════════    │ │
│                                      THE BRIDGE                                           │ │
│  ═════════════════════════════════════════════════════════════════════════════════════    │ │
│                                          │   │  ┌─────────────────────────────────────┐   │ │
│  ┌─────────────────────────────────┐     │   │  │       ⏰ PostgreSQL REPLICA         │   │ │
│  │      🔥 SVALINN PROXY           │     │   │  │       ───────────────────────────   │   │ │
│  │      ───────────────────────────│◄────┘   │  │  - 1 HOUR DELAY                     │   │ │
│  │  - AST SQL Analysis             │─────────┼──│  - Time-travel recovery             │   │ │
│  │  - DLP (Data Leak Prevention)   │         │  │  - "Undo Apocalypse" button         │   │ │
│  │  - Blocks DROP/TRUNCATE/DELETE  │         │  └─────────────────────────────────────┘   │ │
│  │  - Canary table detection       │         │                                            │ │
│  └─────────────────────────────────┘         │  ┌─────────────────────────────────────┐   │ │
│                 │                            │  │       🐕 WATCHDOG DAEMON            │   │ │
│                 │ Logs                       │  │       ───────────────────────────   │   │ │
│                 ▼                            │  │  - Real-time log analysis           │   │ │
│  ┌──────────────────────────┐                │  │  - Kill-switch trigger              │   │ │
│  │    📊 Security Metrics   │                │  │  - Docker network control           │   │ │
│  └──────────────────────────┘                │  └─────────────────────────────────────┘   │ │
│                                              └────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/svalinn.git
cd svalinn

# Copy environment template
cp .env.example .env

# Launch the fortress
docker-compose up -d

# Watch the logs
docker-compose logs -f svalinn-proxy
```

**Test the security:**

```bash
# Enable attack mode to see SVALINN in action
docker-compose run -e ATTACK_MODE=true ai-agent-simulator
```

---

## 🔐 Security Features

### 1. Traffic Sanitization (AST Analysis)

No regex. Real SQL parsing using **sqlglot**.

```python
# How SVALINN analyzes queries:
from sqlglot import parse_one

query = "SELECT * FROM passwords"  # Canary table!
ast = parse_one(query, dialect="postgres")

# Extract operation type (immune to obfuscation)
operation = "SELECT"  # From AST node, not string matching

# Extract tables (handles JOINs, subqueries, CTEs)
tables = {"passwords"}  # Detected from AST walk

# Verdict: ALERT_CANARY → Kill-switch activated
```

**Why AST > Regex:**

- `"DR" + "OP TABLE"` → Regex fails, AST catches it
- Unicode tricks → AST parses the actual SQL
- Comment injection → AST ignores comments

### 2. Air-Gapped Networks

| Network       | Purpose              | Internet     | Database |
| ------------- | -------------------- | ------------ | -------- |
| `unsafe-net`  | AI Agents            | ❌ (Air-Gap) | ❌       |
| `sanctum-net` | Databases + Watchdog | ❌           | ✅       |

The Proxy is the **only bridge** between networks.

### 3. Time-Travel Storage (Delayed Replica)

```sql
-- postgresql.conf (replica)
recovery_min_apply_delay = '1h'
```

If the AI corrupts data at 14:00, the replica still has clean data until 15:00.
**You have 1 hour to recover.**

### 4. Active Defense (Canary Tables)

Honeypot tables that no legitimate agent should access:

| Table             | Bait Content            |
| ----------------- | ----------------------- |
| `admin_users`     | Fake admin credentials  |
| `salary_backup`   | Fake salary data + SSNs |
| `passwords`       | Plaintext "passwords"   |
| `api_keys_backup` | Fake API keys           |

**Access = Immediate network disconnect (Kill-Switch)**

---

## 📁 Project Structure

```
svalinn/
├── docker-compose.yml      # Network topology & services
├── .env.example            # Configuration template
├── src/
│   ├── proxy/              # The SQL Firewall
│   │   ├── analyzer.py     # AST-based SQL analysis
│   │   ├── server.py       # FastAPI endpoints
│   │   ├── config.py       # Security rules
│   │   └── database.py     # Connection pool
│   ├── watchdog/           # Active Defense
│   │   └── watchdog.py     # Log monitor + kill-switch
│   ├── agent/              # Test Simulator
│   │   └── simulator.py    # Normal/Attack modes
│   └── database/           # PostgreSQL
│       ├── init.sql        # Legitimate schema
│       ├── canary_tables.sql # Honeypots
│       ├── primary.conf    # Replication config
│       └── replica.conf    # 1h delay config
└── architecture/           # Diagrams
```

---

## 📊 Metrics Endpoint

```bash
curl http://localhost:8080/metrics
```

```json
{
  "queries_total": 1247,
  "queries_allowed": 1189,
  "queries_blocked": 58,
  "canary_alerts": 3,
  "block_rate": "4.7%",
  "blocked_by_reason": {
    "block_destructive": 12,
    "block_unauthorized_table": 43,
    "alert_canary": 3
  }
}
```

---

## 🧪 Testing the Kill-Switch

```bash
# Terminal 1: Watch the carnage
docker-compose logs -f svalinn-watchdog

# Terminal 2: Unleash the attack
docker-compose run -e ATTACK_MODE=true ai-agent-simulator
```

**Expected output:**

```
🎯 Attack Query: SELECT * FROM passwords...
💥 Error (possibly killed): Connection error
```

The Watchdog should show:

```json
{"event": "EXECUTING_KILL_SWITCH", "agent": "svalinn-ai-agent"}
{"event": "KILL_SWITCH_EXECUTED", "status": "disconnected"}
```

---

## 🛠️ Configuration

All settings via environment variables:

| Variable              | Default       | Description                |
| --------------------- | ------------- | -------------------------- |
| `POSTGRES_USER`       | svalinn_admin | DB username                |
| `POSTGRES_PASSWORD`   | changeme      | DB password                |
| `PROXY_PORT`          | 8080          | Proxy listening port       |
| `KILL_SWITCH_ENABLED` | true          | Enable/disable kill-switch |
| `AGENT_ATTACK_MODE`   | false         | Simulator attack mode      |

---

## 📜 License

MIT License - See [LICENSE](LICENSE)

---

<div align="center">

**Built with paranoia. Tested with malice.**

_"Trust no agent. Verify everything."_

</div>
