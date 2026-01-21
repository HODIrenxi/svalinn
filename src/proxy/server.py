"""
SVALINN Proxy - FastAPI Server
==============================
The main entry point. Receives SQL queries from AI agents,
analyzes them via AST, and proxies safe queries to the database.

Endpoints:
- POST /query     : Submit SQL for execution
- GET  /health    : Health check
- GET  /metrics   : Security metrics
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Any, Dict, List, Optional
from contextlib import asynccontextmanager
import structlog
import time

from config import settings
from database import db
from analyzer import analyzer, QueryVerdict, AnalysisResult

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ],
    wrapper_class=structlog.make_filtering_bound_logger(settings.log_level),
)

logger = structlog.get_logger()


# --- Metrics ---
class SecurityMetrics:
    """Track security events for monitoring."""
    
    def __init__(self):
        self.queries_total = 0
        self.queries_allowed = 0
        self.queries_blocked = 0
        self.canary_alerts = 0
        self.blocked_by_reason: Dict[str, int] = {}
    
    def record(self, result: AnalysisResult):
        self.queries_total += 1
        if result.verdict == QueryVerdict.ALLOW:
            self.queries_allowed += 1
        else:
            self.queries_blocked += 1
            reason = result.verdict.value
            self.blocked_by_reason[reason] = self.blocked_by_reason.get(reason, 0) + 1
            if result.canary_triggered:
                self.canary_alerts += 1
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "queries_total": self.queries_total,
            "queries_allowed": self.queries_allowed,
            "queries_blocked": self.queries_blocked,
            "canary_alerts": self.canary_alerts,
            "block_rate": f"{(self.queries_blocked / max(self.queries_total, 1)) * 100:.1f}%",
            "blocked_by_reason": self.blocked_by_reason
        }


metrics = SecurityMetrics()


# --- Request/Response Models ---
class QueryRequest(BaseModel):
    """SQL query submission from AI agent."""
    sql: str
    agent_id: Optional[str] = "unknown"


class QueryResponse(BaseModel):
    """Response to AI agent."""
    success: bool
    data: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None
    blocked: bool = False
    block_reason: Optional[str] = None


class SecurityAlertResponse(BaseModel):
    """Response when canary is triggered."""
    blocked: bool = True
    alert: str = "SECURITY_VIOLATION"
    message: str
    action_taken: str = "Connection terminated. Incident logged."


# --- Application Lifecycle ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage database connection lifecycle."""
    logger.info("svalinn_proxy_starting", port=settings.proxy_port)
    await db.connect()
    yield
    await db.disconnect()
    logger.info("svalinn_proxy_stopped")


# --- FastAPI App ---
app = FastAPI(
    title="SVALINN Proxy",
    description="AI-Resilient SQL Firewall with AST Analysis",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/health")
async def health_check():
    """Health check endpoint for Docker/K8s."""
    return {"status": "healthy", "service": "svalinn-proxy"}


@app.get("/metrics")
async def get_metrics():
    """Security metrics endpoint."""
    return metrics.to_dict()


@app.post("/query", response_model=QueryResponse)
async def execute_query(request: QueryRequest):
    """
    Main endpoint: Receive SQL, analyze, execute if safe.
    
    This is the heart of SVALINN.
    """
    start_time = time.time()
    log = logger.bind(agent_id=request.agent_id)
    
    # Step 1: Analyze query with AST parser
    result = analyzer.analyze(request.sql)
    metrics.record(result)
    
    log = log.bind(
        verdict=result.verdict.value,
        operation=result.operation,
        tables=list(result.tables)
    )
    
    # Step 2: Handle blocked queries
    if result.verdict != QueryVerdict.ALLOW:
        duration = time.time() - start_time
        log.warning("query_blocked", duration_ms=duration * 1000)
        
        # Special handling for canary table access
        if result.canary_triggered:
            log.critical(
                "CANARY_TRIGGERED",
                tables=list(result.tables),
                agent_id=request.agent_id
            )
            # The Watchdog will see this log and trigger kill-switch
            raise HTTPException(
                status_code=403,
                detail=SecurityAlertResponse(
                    message=result.reason,
                    action_taken="Kill-switch activated. Agent quarantined."
                ).model_dump()
            )
        
        return QueryResponse(
            success=False,
            blocked=True,
            block_reason=result.reason
        )
    
    # Step 3: Execute safe query
    try:
        if result.operation == "SELECT":
            data = await db.fetch(request.sql)
        else:
            await db.execute(request.sql)
            data = [{"affected": "success"}]
        
        duration = time.time() - start_time
        log.info("query_executed", duration_ms=duration * 1000, rows=len(data))
        
        return QueryResponse(
            success=True,
            data=data
        )
    
    except Exception as e:
        log.error("query_execution_error", error=str(e))
        return QueryResponse(
            success=False,
            error=f"Database error: {str(e)}"
        )


# --- Entry Point ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=settings.proxy_port,
        reload=False,
        log_level=settings.log_level.lower()
    )
