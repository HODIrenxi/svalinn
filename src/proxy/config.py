"""
SVALINN Proxy - Configuration Module
=====================================
Centralized configuration using Pydantic Settings.
All values can be overridden via environment variables.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Set


class Settings(BaseSettings):
    """Application configuration loaded from environment."""
    
    # Database Connection
    db_host: str = Field(default="db-primary", description="PostgreSQL host")
    db_port: int = Field(default=5432, description="PostgreSQL port")
    db_user: str = Field(default="svalinn_admin", description="Database user")
    db_password: str = Field(default="changeme", description="Database password")
    db_name: str = Field(default="svalinn_db", description="Database name")
    db_pool_min: int = Field(default=5, description="Minimum pool connections")
    db_pool_max: int = Field(default=20, description="Maximum pool connections")
    
    # Proxy Server
    proxy_port: int = Field(default=8080, description="Proxy listening port")
    log_level: str = Field(default="INFO", description="Logging level")
    
    # Security Rules
    allowed_select_tables: Set[str] = Field(
        default={"orders", "products"},
        description="Tables AI agents can SELECT from"
    )
    allowed_insert_tables: Set[str] = Field(
        default={"orders", "audit_log"},
        description="Tables AI agents can INSERT into"
    )
    allowed_update_tables: Set[str] = Field(
        default={"orders"},
        description="Tables AI agents can UPDATE"
    )
    
    # Canary Tables (Honeypots) - Access triggers alert
    canary_tables: Set[str] = Field(
        default={"admin_users", "salary_backup", "passwords", "api_keys_backup"},
        description="Honeypot tables that trigger kill-switch on access"
    )
    
    # Blocked Operations - NEVER allowed
    blocked_operations: Set[str] = Field(
        default={"DROP", "TRUNCATE", "ALTER", "GRANT", "REVOKE", "CREATE", "DELETE"},
        description="SQL operations that are always blocked"
    )
    
    class Config:
        env_prefix = ""
        case_sensitive = False


# Singleton instance
settings = Settings()
