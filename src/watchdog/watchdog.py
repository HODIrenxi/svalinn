"""
SVALINN Watchdog - Active Defense Daemon
==========================================
Monitors proxy logs in real-time.
Triggers Kill-Switch when canary tables are accessed.

The Kill-Switch disconnects the malicious AI agent from
the network, effectively "lobotomizing" it.
"""

import docker
import time
import re
import os
import sys
from typing import Optional
import structlog

# Configure logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer()
    ]
)

logger = structlog.get_logger()


class Watchdog:
    """
    Active defense daemon that monitors proxy logs
    and triggers kill-switch on security violations.
    """
    
    # Patterns that indicate hostile activity
    THREAT_PATTERNS = [
        r"CANARY_TRIGGERED",
        r"canary_table_accessed",
        r'"verdict":\s*"alert_canary"',
    ]
    
    def __init__(
        self,
        proxy_container: str,
        agent_container: str,
        unsafe_network: str,
        kill_switch_enabled: bool = True,
        poll_interval: int = 1
    ):
        self.proxy_container = proxy_container
        self.agent_container = agent_container
        self.unsafe_network = unsafe_network
        self.kill_switch_enabled = kill_switch_enabled
        self.poll_interval = poll_interval
        
        # Connect to Docker daemon
        self.docker_client = docker.from_env()
        
        # Compile threat patterns
        self.threat_regex = [re.compile(p) for p in self.THREAT_PATTERNS]
        
        # Track last processed log position
        self.last_log_position = 0
        
        logger.info(
            "watchdog_initialized",
            proxy=proxy_container,
            agent=agent_container,
            network=unsafe_network,
            kill_switch=kill_switch_enabled
        )
    
    def _get_proxy_container(self) -> Optional[docker.models.containers.Container]:
        """Get the proxy container object."""
        try:
            return self.docker_client.containers.get(self.proxy_container)
        except docker.errors.NotFound:
            logger.error("proxy_container_not_found", container=self.proxy_container)
            return None
    
    def _get_agent_container(self) -> Optional[docker.models.containers.Container]:
        """Get the AI agent container object."""
        try:
            return self.docker_client.containers.get(self.agent_container)
        except docker.errors.NotFound:
            logger.warning("agent_container_not_found", container=self.agent_container)
            return None
    
    def _check_for_threats(self, log_line: str) -> bool:
        """Check if log line contains threat indicators."""
        for pattern in self.threat_regex:
            if pattern.search(log_line):
                return True
        return False
    
    def execute_kill_switch(self) -> bool:
        """
        Execute the Kill-Switch: Disconnect agent from network.
        
        This is the nuclear option. The agent loses all network
        connectivity and cannot communicate with anything.
        """
        if not self.kill_switch_enabled:
            logger.warning("kill_switch_disabled_skipping")
            return False
        
        agent = self._get_agent_container()
        if not agent:
            logger.error("cannot_execute_kill_switch_no_agent")
            return False
        
        try:
            logger.critical(
                "EXECUTING_KILL_SWITCH",
                agent=self.agent_container,
                network=self.unsafe_network
            )
            
            # Disconnect agent from network
            network = self.docker_client.networks.get(self.unsafe_network)
            network.disconnect(agent)
            
            logger.critical(
                "KILL_SWITCH_EXECUTED",
                agent=self.agent_container,
                status="disconnected",
                action="Agent lobotomized - no network access"
            )
            
            return True
            
        except docker.errors.APIError as e:
            logger.error("kill_switch_failed", error=str(e))
            return False
    
    def monitor_logs(self) -> None:
        """
        Main monitoring loop.
        Tails proxy logs and checks for threats.
        """
        proxy = self._get_proxy_container()
        if not proxy:
            logger.error("cannot_start_monitoring")
            return
        
        logger.info("starting_log_monitoring", container=self.proxy_container)
        
        try:
            # Stream logs in real-time
            for log in proxy.logs(stream=True, follow=True, timestamps=True):
                log_line = log.decode("utf-8", errors="ignore")
                
                # Check for threat patterns
                if self._check_for_threats(log_line):
                    logger.critical(
                        "THREAT_DETECTED",
                        log_excerpt=log_line[:200]
                    )
                    
                    # EXECUTE KILL-SWITCH
                    self.execute_kill_switch()
                    
                    # Continue monitoring (don't exit)
                    # There might be other agents to watch
                
        except KeyboardInterrupt:
            logger.info("watchdog_stopped_by_user")
        except Exception as e:
            logger.error("monitoring_error", error=str(e))
    
    def run(self) -> None:
        """Main entry point for the Watchdog daemon."""
        logger.info(
            "watchdog_starting",
            mode="active_defense",
            kill_switch=self.kill_switch_enabled
        )
        
        # Wait for containers to be ready
        time.sleep(2)
        
        # Start monitoring
        self.monitor_logs()


def main():
    """Entry point with configuration from environment."""
    watchdog = Watchdog(
        proxy_container=os.getenv("PROXY_CONTAINER", "svalinn-proxy"),
        agent_container=os.getenv("AGENT_CONTAINER", "svalinn-ai-agent"),
        unsafe_network=os.getenv("UNSAFE_NETWORK", "svalinn_unsafe-net"),
        kill_switch_enabled=os.getenv("KILL_SWITCH_ENABLED", "true").lower() == "true",
        poll_interval=int(os.getenv("POLL_INTERVAL", "1"))
    )
    
    watchdog.run()


if __name__ == "__main__":
    main()
