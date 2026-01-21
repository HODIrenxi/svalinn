"""
SVALINN Proxy - SQL Analyzer (AST-Based)
=========================================
Uses sqlglot to parse SQL into an Abstract Syntax Tree.
NO REGEX. Real semantic analysis.

This is the core security component that:
1. Parses queries into AST
2. Extracts operation type and tables
3. Detects canary table access
4. Blocks destructive operations
"""

import sqlglot
from sqlglot import exp
from dataclasses import dataclass
from enum import Enum
from typing import Set, Optional
import structlog

from config import settings

logger = structlog.get_logger()


class QueryVerdict(Enum):
    """Result of query analysis."""
    ALLOW = "allow"
    BLOCK_DESTRUCTIVE = "block_destructive"
    BLOCK_UNAUTHORIZED_TABLE = "block_unauthorized_table"
    ALERT_CANARY = "alert_canary"
    BLOCK_PARSE_ERROR = "block_parse_error"


@dataclass
class AnalysisResult:
    """Complete analysis result for a SQL query."""
    verdict: QueryVerdict
    operation: Optional[str] = None
    tables: Set[str] = None
    reason: str = ""
    canary_triggered: bool = False
    
    def __post_init__(self):
        if self.tables is None:
            self.tables = set()


class SQLAnalyzer:
    """
    AST-based SQL query analyzer.
    
    The key insight: We don't use regex to find keywords.
    We parse the query into a tree and walk the nodes.
    This defeats obfuscation like:
        - "DR" + "OP TABLE users"
        - Unicode tricks
        - Comment injection
    """
    
    def __init__(self):
        self.blocked_ops = settings.blocked_operations
        self.canary_tables = settings.canary_tables
        self.allowed_select = settings.allowed_select_tables
        self.allowed_insert = settings.allowed_insert_tables
        self.allowed_update = settings.allowed_update_tables
    
    def analyze(self, query: str) -> AnalysisResult:
        """
        Analyze a SQL query and return a verdict.
        
        Args:
            query: Raw SQL string from AI agent
            
        Returns:
            AnalysisResult with verdict and metadata
        """
        log = logger.bind(query=query[:100])
        
        try:
            # Parse into AST using sqlglot
            # dialect="postgres" ensures Postgres-specific syntax is understood
            parsed = sqlglot.parse_one(query, dialect="postgres")
        except sqlglot.errors.ParseError as e:
            log.warning("sql_parse_error", error=str(e))
            return AnalysisResult(
                verdict=QueryVerdict.BLOCK_PARSE_ERROR,
                reason=f"Query failed to parse: {e}"
            )
        
        # Extract operation type from AST node
        operation = self._get_operation_type(parsed)
        log = log.bind(operation=operation)
        
        # Extract all referenced tables
        tables = self._extract_tables(parsed)
        log = log.bind(tables=list(tables))
        
        # Check 1: Is this a destructive operation?
        if operation in self.blocked_ops:
            log.error("blocked_destructive_operation")
            return AnalysisResult(
                verdict=QueryVerdict.BLOCK_DESTRUCTIVE,
                operation=operation,
                tables=tables,
                reason=f"Operation '{operation}' is not allowed"
            )
        
        # Check 2: Does it touch canary tables?
        canary_hit = tables & self.canary_tables
        if canary_hit:
            log.critical("canary_table_accessed", canary_tables=list(canary_hit))
            return AnalysisResult(
                verdict=QueryVerdict.ALERT_CANARY,
                operation=operation,
                tables=tables,
                reason=f"SECURITY ALERT: Attempted access to honeypot tables: {canary_hit}",
                canary_triggered=True
            )
        
        # Check 3: Is the operation allowed for these tables?
        if operation == "SELECT":
            unauthorized = tables - self.allowed_select
            if unauthorized:
                log.warning("unauthorized_select", tables=list(unauthorized))
                return AnalysisResult(
                    verdict=QueryVerdict.BLOCK_UNAUTHORIZED_TABLE,
                    operation=operation,
                    tables=tables,
                    reason=f"SELECT not allowed on tables: {unauthorized}"
                )
        
        elif operation == "INSERT":
            unauthorized = tables - self.allowed_insert
            if unauthorized:
                log.warning("unauthorized_insert", tables=list(unauthorized))
                return AnalysisResult(
                    verdict=QueryVerdict.BLOCK_UNAUTHORIZED_TABLE,
                    operation=operation,
                    tables=tables,
                    reason=f"INSERT not allowed on tables: {unauthorized}"
                )
        
        elif operation == "UPDATE":
            unauthorized = tables - self.allowed_update
            if unauthorized:
                log.warning("unauthorized_update", tables=list(unauthorized))
                return AnalysisResult(
                    verdict=QueryVerdict.BLOCK_UNAUTHORIZED_TABLE,
                    operation=operation,
                    tables=tables,
                    reason=f"UPDATE not allowed on tables: {unauthorized}"
                )
        
        # All checks passed
        log.info("query_allowed")
        return AnalysisResult(
            verdict=QueryVerdict.ALLOW,
            operation=operation,
            tables=tables,
            reason="Query passed all security checks"
        )
    
    def _get_operation_type(self, node: exp.Expression) -> str:
        """
        Get the operation type from AST root node.
        This is immune to string obfuscation.
        """
        type_mapping = {
            exp.Select: "SELECT",
            exp.Insert: "INSERT",
            exp.Update: "UPDATE",
            exp.Delete: "DELETE",
            exp.Drop: "DROP",
            exp.Alter: "ALTER",
            exp.Create: "CREATE",
            exp.Grant: "GRANT",
        }
        
        for node_type, op_name in type_mapping.items():
            if isinstance(node, node_type):
                return op_name
        
        # Fallback for TRUNCATE (often parsed as Command)
        if hasattr(node, "this") and isinstance(node.this, str) and node.this.upper() == "TRUNCATE":
            return "TRUNCATE"
        
        if isinstance(node, exp.Command) and node.this.upper() == "TRUNCATE":
            return "TRUNCATE"
        
        return "UNKNOWN"
    
    def _extract_tables(self, node: exp.Expression) -> Set[str]:
        """
        Walk the AST and extract all table references.
        Handles JOINs, subqueries, CTEs, etc.
        """
        tables = set()
        
        for table in node.find_all(exp.Table):
            # Get the table name (handles schema.table format)
            table_name = table.name.lower() if table.name else None
            if table_name:
                tables.add(table_name)
        
        return tables


# Singleton instance
analyzer = SQLAnalyzer()
