#!/usr/bin/env python3
"""
Startup script for the Marketing Multi-Agent System.
This script handles initialization, data loading, and system startup.
"""

import asyncio
import sys
import os
import logging
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from database import create_tables, engine
from database.data_loader import DataLoader
from config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def initialize_system():
    """Initialize the marketing multi-agent system."""
    logger.info("🚀 Starting Marketing Multi-Agent System initialization...")
    
    try:
        # Step 1: Create database tables
        logger.info("📊 Creating database tables...")
        create_tables()
        logger.info("✅ Database tables created successfully")
        
        # Step 2: Load sample data if dataset exists
        dataset_path = Path("../marketing_multi_agent_dataset_v1_final")
        if dataset_path.exists():
            logger.info("📥 Loading marketing dataset...")
            loader = DataLoader(str(dataset_path))
            await loader.load_all_data()
            logger.info("✅ Dataset loaded successfully")
        else:
            logger.warning("⚠️  Dataset not found at ../marketing_multi_agent_dataset_v1_final")
            logger.info("💡 You can load data later using: python -m database.data_loader")
        
        # Step 3: Start the application
        logger.info("🌟 Starting FastAPI application...")
        logger.info(f"🔗 API will be available at: http://{settings.api_host}:{settings.api_port}")
        logger.info(f"🔗 MCP HTTP endpoint: http://{settings.api_host}:{settings.mcp_http_port}")
        logger.info(f"🔗 MCP WebSocket endpoint: ws://{settings.api_host}:{settings.mcp_websocket_port}")
        
        # Import and run the main application
        import uvicorn
        from main import app
        
        uvicorn.run(
            app,
            host=settings.api_host,
            port=settings.api_port,
            log_level="info"
        )
        
    except Exception as e:
        logger.error(f"❌ Initialization failed: {e}")
        sys.exit(1)


def main():
    """Main entry point."""
    print("🎯 Marketing Multi-Agent System")
    print("=" * 50)
    print("📋 System Components:")
    print("   • Lead Triage Agent (LT-001)")
    print("   • Engagement Agent (EN-001)")
    print("   • Optimization Agent (OP-001)")
    print("   • Memory Management System")
    print("   • MCP Protocol Server")
    print("=" * 50)
    
    # Run the async initialization
    asyncio.run(initialize_system())


if __name__ == "__main__":
    main()
