import os
from typing import Optional
from pydantic import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://postgres:postgres@localhost:5432/marketing_agents"
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = True
    
    # MCP Protocol
    mcp_websocket_port: int = 8001
    mcp_http_port: int = 8002
    
    # Agent Configuration
    max_concurrent_actions: int = 10
    agent_timeout_seconds: int = 30
    
    # Memory System
    short_term_memory_ttl: int = 3600  # 1 hour
    episodic_memory_max_size: int = 1000
    
    # Security
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    class Config:
        env_file = ".env"


settings = Settings()
