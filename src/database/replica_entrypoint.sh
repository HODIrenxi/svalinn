#!/bin/bash
# ============================================
# SVALINN: Replica Initialization Script
# ============================================
# This script configures the replica to connect to primary
# and sets up the replication slot.

set -e

echo "🛡️ SVALINN Replica: Initializing delayed replication..."

# Wait for primary to be ready
until pg_isready -h db-primary -p 5432 -U ${POSTGRES_USER:-svalinn_admin}; do
    echo "⏳ Waiting for primary database..."
    sleep 2
done

echo "✅ Primary is ready. Setting up replication..."

# Create replication slot on primary (if not exists)
PGPASSWORD=${POSTGRES_PASSWORD:-changeme} psql -h db-primary -U ${POSTGRES_USER:-svalinn_admin} -d ${POSTGRES_DB:-svalinn_db} -c "
SELECT pg_create_physical_replication_slot('replica_slot', true)
WHERE NOT EXISTS (
    SELECT 1 FROM pg_replication_slots WHERE slot_name = 'replica_slot'
);" || true

# Create standby.signal to indicate this is a replica
touch /var/lib/postgresql/data/standby.signal

echo "🚀 SVALINN Replica: Delayed replication configured (1h delay)"
echo "⏰ Changes from primary will apply with 1 HOUR delay"
