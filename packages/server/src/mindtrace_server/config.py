"""
Server configuration management.
"""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """
    Server configuration with environment variable support.
    
    All settings can be overridden via environment variables prefixed with MINDTRACE_.
    """
    
    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Database
    database_path: str = "./mindtrace.duckdb"
    
    # CORS
    cors_origins: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    # Collector
    max_spans_per_request: int = 1000
    batch_insert_size: int = 100
    
    # WebSocket
    ws_heartbeat_interval: int = 30
    
    # Time-travel (state forking)
    enable_state_capture: bool = True
    max_state_size_kb: int = 1024
    
    class Config:
        env_prefix = "MINDTRACE_"
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
