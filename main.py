import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from config import settings
from database import create_tables, get_db
from mcp import MCPServer
from agents import LeadTriageAgent, EngagementAgent, OptimizationAgent, AgentContext, ActionType
from memory import MemoryManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global instances
mcp_server = MCPServer(
    host=settings.api_host,
    http_port=settings.mcp_http_port,
    ws_port=settings.mcp_websocket_port
)
memory_manager = MemoryManager()
agents = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Marketing Multi-Agent System...")
    
    # Create database tables
    create_tables()
    
    # Initialize agents
    agents["triage"] = LeadTriageAgent("LT-001")
    agents["engagement"] = EngagementAgent("EN-001")
    agents["optimization"] = OptimizationAgent("OP-001")
    
    # Register MCP handlers
    await register_mcp_handlers()
    
    # Start MCP server
    await mcp_server.start()
    
    # Start agents
    for agent in agents.values():
        await agent.start()
    
    logger.info("System startup complete")
    
    yield
    
    # Shutdown
    logger.info("Shutting down system...")
    for agent in agents.values():
        await agent.stop()


app = FastAPI(
    title="Marketing Multi-Agent System",
    description="AI-powered marketing automation with lead triage, engagement, and optimization",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def register_mcp_handlers():
    """Register MCP protocol handlers."""
    
    async def agent_register(params):
        """Register an agent with the system."""
        agent_id = params.get("agent_id")
        agent_type = params.get("agent_type")
        logger.info(f"Agent registered: {agent_id} ({agent_type})")
        return {"status": "registered", "agent_id": agent_id}
    
    async def agent_handoff(params):
        """Handle agent handoff requests."""
        source_agent = params.get("source_agent")
        target_agent_type = params.get("target_agent_type")
        context_data = params.get("context")
        
        # Find target agent
        target_agent = None
        if target_agent_type == "LeadTriage":
            target_agent = agents["triage"]
        elif target_agent_type == "Engagement":
            target_agent = agents["engagement"]
        elif target_agent_type == "Optimizer":
            target_agent = agents["optimization"]
        
        if not target_agent:
            raise Exception(f"Target agent not found: {target_agent_type}")
        
        # Create context
        context = AgentContext(
            lead_id=context_data["lead_id"],
            conversation_id=context_data["conversation_id"],
            summary=context_data["summary"],
            confidence=context_data["confidence"],
            metadata=context_data.get("metadata")
        )
        
        # Add to target agent's active conversations
        target_agent.active_conversations[context.conversation_id] = context
        
        logger.info(f"Handoff completed: {source_agent} -> {target_agent.agent_id}")
        return {"status": "handoff_completed", "target_agent": target_agent.agent_id}
    
    async def memory_store(params):
        """Store memory via MCP."""
        memory_type = params.get("type")
        data = params.get("data")
        
        if memory_type == "short_term":
            result = await memory_manager.store_short_term_memory(**data)
        elif memory_type == "long_term":
            result = await memory_manager.store_long_term_memory(**data)
        elif memory_type == "episodic":
            result = await memory_manager.store_episodic_memory(**data)
        else:
            raise Exception(f"Unknown memory type: {memory_type}")
        
        return {"status": "stored", "success": result}
    
    async def memory_retrieve(params):
        """Retrieve memory via MCP."""
        memory_type = params.get("type")
        query_params = params.get("query", {})
        
        if memory_type == "short_term":
            result = await memory_manager.get_short_term_memory(query_params.get("conversation_id"))
        elif memory_type == "long_term":
            result = await memory_manager.get_long_term_memory(query_params.get("lead_id"))
        elif memory_type == "episodic":
            result = await memory_manager.get_episodic_memories(**query_params)
        else:
            raise Exception(f"Unknown memory type: {memory_type}")
        
        return {"data": result}
    
    # Register handlers
    mcp_server.register_handler("agent.register", agent_register)
    mcp_server.register_handler("agent.handoff", agent_handoff)
    mcp_server.register_handler("memory.store", memory_store)
    mcp_server.register_handler("memory.retrieve", memory_retrieve)


# REST API Endpoints
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Marketing Multi-Agent System",
        "version": "1.0.0",
        "status": "running",
        "agents": list(agents.keys())
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": "2025-08-31T11:33:39+05:30",
        "agents_active": len(agents),
        "memory_cache_size": len(memory_manager.short_term_cache)
    }


@app.post("/leads/{lead_id}/triage")
async def triage_lead(lead_id: str, db=Depends(get_db)):
    """Trigger lead triage process."""
    try:
        context = AgentContext(
            lead_id=lead_id,
            conversation_id=f"C{lead_id}",
            summary="Manual triage request",
            confidence=1.0
        )
        
        result = await agents["triage"].execute_action(ActionType.TRIAGE, context)
        return {"status": "success", "result": result}
        
    except Exception as e:
        logger.error(f"Error triaging lead {lead_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/leads/{lead_id}/engage")
async def engage_lead(lead_id: str, db=Depends(get_db)):
    """Trigger lead engagement process."""
    try:
        context = AgentContext(
            lead_id=lead_id,
            conversation_id=f"C{lead_id}",
            summary="Manual engagement request",
            confidence=1.0
        )
        
        result = await agents["engagement"].execute_action(ActionType.OUTREACH, context)
        return {"status": "success", "result": result}
        
    except Exception as e:
        logger.error(f"Error engaging lead {lead_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/campaigns/{campaign_id}/optimize")
async def optimize_campaign(campaign_id: str, db=Depends(get_db)):
    """Trigger campaign optimization."""
    try:
        context = AgentContext(
            lead_id="",
            conversation_id="",
            summary="Manual optimization request",
            confidence=1.0,
            metadata={"campaign_id": campaign_id}
        )
        
        result = await agents["optimization"].execute_action(ActionType.OPTIMIZE, context)
        return {"status": "success", "result": result}
        
    except Exception as e:
        logger.error(f"Error optimizing campaign {campaign_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics/lead-patterns")
async def get_lead_patterns():
    """Get lead analysis patterns."""
    try:
        result = await agents["triage"].analyze_lead_patterns()
        return result
    except Exception as e:
        logger.error(f"Error analyzing lead patterns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics/engagement-performance")
async def get_engagement_performance():
    """Get engagement performance analytics."""
    try:
        result = await agents["engagement"].analyze_engagement_performance()
        return result
    except Exception as e:
        logger.error(f"Error analyzing engagement performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics/optimization-report/{campaign_id}")
async def get_optimization_report(campaign_id: str):
    """Get optimization report for campaign."""
    try:
        result = await agents["optimization"].generate_optimization_report(campaign_id)
        return result
    except Exception as e:
        logger.error(f"Error generating optimization report: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/memory/consolidate/{lead_id}")
async def consolidate_memory(lead_id: str):
    """Consolidate memories for a lead."""
    try:
        result = await memory_manager.consolidate_memories(lead_id)
        return result
    except Exception as e:
        logger.error(f"Error consolidating memory: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/memory/short-term/{conversation_id}")
async def get_short_term_memory(conversation_id: str):
    """Get short-term memory for conversation."""
    try:
        result = await memory_manager.get_short_term_memory(conversation_id)
        return {"data": result}
    except Exception as e:
        logger.error(f"Error retrieving short-term memory: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/memory/semantic")
async def query_semantic_knowledge(
    subject: str = None,
    predicate: str = None,
    object_val: str = None,
    limit: int = 10
):
    """Query semantic knowledge graph."""
    try:
        result = await memory_manager.query_semantic_knowledge(
            subject=subject,
            predicate=predicate,
            object_val=object_val,
            limit=limit
        )
        return {"data": result}
    except Exception as e:
        logger.error(f"Error querying semantic knowledge: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug
    )
