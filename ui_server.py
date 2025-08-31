#!/usr/bin/env python3
"""
UI Server for Marketing Multi-Agent System Dashboard
Serves the web interface and provides real-time data endpoints
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List
from pathlib import Path

try:
    from fastapi import FastAPI, WebSocket, WebSocketDisconnect
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import HTMLResponse
    from fastapi.middleware.cors import CORSMiddleware
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError:
    print("FastAPI not installed. Please run: pip install fastapi uvicorn")
    FASTAPI_AVAILABLE = False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Simulated data store
class DataStore:
    def __init__(self):
        self.leads = [
            {
                "id": "L0001",
                "company": "HealthTech Inc",
                "industry": "HealthTech",
                "persona": "Founder",
                "source": "Referral",
                "region": "US",
                "score": 95,
                "category": "Campaign Qualified",
                "timestamp": datetime.now() - timedelta(minutes=2),
                "preferred_channel": "Call",
                "gdpr_consent": True
            },
            {
                "id": "L0002", 
                "company": "RetailCorp",
                "industry": "Retail",
                "persona": "Marketing Manager",
                "source": "Website",
                "region": "EU",
                "score": 62,
                "category": "General Inquiry",
                "timestamp": datetime.now() - timedelta(minutes=5),
                "preferred_channel": "Email",
                "gdpr_consent": True
            },
            {
                "id": "L0003",
                "company": "FinTech Solutions",
                "industry": "FinTech", 
                "persona": "CMO",
                "source": "Google Ads",
                "region": "APAC",
                "score": 75,
                "category": "General Inquiry",
                "timestamp": datetime.now() - timedelta(minutes=8),
                "preferred_channel": "SMS",
                "gdpr_consent": False
            }
        ]
        
        self.campaigns = [
            {
                "id": "CMP0001",
                "name": "Q3 HealthTech Push",
                "budget": 50000,
                "spent": 32500,
                "leads": 45,
                "conversions": 8,
                "roas": 4.8,
                "status": "Active",
                "ctr": 0.024,
                "cpl": 55.56
            },
            {
                "id": "CMP0002",
                "name": "Enterprise Outreach",
                "budget": 75000,
                "spent": 28900,
                "leads": 23,
                "conversions": 4,
                "roas": 3.2,
                "status": "Active",
                "ctr": 0.018,
                "cpl": 62.30
            }
        ]
        
        self.agents = [
            {
                "id": "LT-001",
                "name": "Lead Triage Agent",
                "type": "LeadTriage",
                "description": "Intelligent lead scoring and categorization",
                "actions_today": 45,
                "success_rate": 94,
                "avg_response_time": "1.2s",
                "status": "active"
            },
            {
                "id": "EN-001", 
                "name": "Engagement Agent",
                "type": "Engagement",
                "description": "Multi-channel outreach optimization",
                "actions_today": 38,
                "success_rate": 87,
                "avg_response_time": "2.1s",
                "status": "active"
            },
            {
                "id": "OP-001",
                "name": "Optimization Agent", 
                "type": "Optimizer",
                "description": "Campaign performance analysis",
                "actions_today": 12,
                "success_rate": 91,
                "avg_response_time": "3.5s",
                "status": "active"
            }
        ]
        
        self.activity_feed = [
            {
                "id": 1,
                "type": "triage",
                "message": "Lead L0001 scored 95/100 and categorized as Campaign Qualified",
                "timestamp": datetime.now() - timedelta(minutes=2),
                "agent": "LT-001"
            },
            {
                "id": 2,
                "type": "engagement", 
                "message": "Initiated executive pitch sequence for L0001 via Call",
                "timestamp": datetime.now() - timedelta(minutes=3),
                "agent": "EN-001"
            },
            {
                "id": 3,
                "type": "optimization",
                "message": "Campaign CMP0001 optimization score: 78.5/100",
                "timestamp": datetime.now() - timedelta(minutes=5),
                "agent": "OP-001"
            }
        ]
        
        self.memory_stats = {
            "short_term": 12,
            "long_term": 1247,
            "episodic": 89
        }
        
        self.system_stats = {
            "total_leads": 1247,
            "active_campaigns": 8,
            "interactions_today": 156,
            "conversions": 23
        }

# Global data store
data_store = DataStore()

# FastAPI app
app = FastAPI(title="Marketing Multi-Agent System UI")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket connections
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass

manager = ConnectionManager()

# Serve static files
app.mount("/static", StaticFiles(directory="ui"), name="static")

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    """Serve the main dashboard."""
    ui_path = Path("ui/index.html")
    if ui_path.exists():
        return HTMLResponse(content=ui_path.read_text(), status_code=200)
    else:
        return HTMLResponse(content="<h1>Dashboard not found</h1>", status_code=404)

@app.get("/api/system-stats")
async def get_system_stats():
    """Get overall system statistics."""
    return data_store.system_stats

@app.get("/api/agents")
async def get_agents():
    """Get agent status information."""
    return data_store.agents

@app.get("/api/leads")
async def get_leads():
    """Get recent leads."""
    leads_data = []
    for lead in data_store.leads:
        leads_data.append({
            **lead,
            "timestamp": lead["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
        })
    return leads_data

@app.get("/api/campaigns")
async def get_campaigns():
    """Get campaign information."""
    return data_store.campaigns

@app.get("/api/activity-feed")
async def get_activity_feed():
    """Get recent activity feed."""
    activities = []
    for activity in data_store.activity_feed:
        activities.append({
            **activity,
            "timestamp": activity["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
        })
    return activities

@app.get("/api/memory-stats")
async def get_memory_stats():
    """Get memory system statistics."""
    return data_store.memory_stats

@app.get("/api/lead/{lead_id}")
async def get_lead_details(lead_id: str):
    """Get detailed information for a specific lead."""
    lead = next((l for l in data_store.leads if l["id"] == lead_id), None)
    if lead:
        return {
            **lead,
            "timestamp": lead["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
        }
    return {"error": "Lead not found"}

@app.post("/api/trigger-triage/{lead_id}")
async def trigger_triage(lead_id: str):
    """Trigger triage for a specific lead."""
    lead = next((l for l in data_store.leads if l["id"] == lead_id), None)
    if not lead:
        return {"error": "Lead not found"}
    
    # Simulate triage processing
    result = {
        "lead_id": lead_id,
        "action": "triage",
        "score": lead["score"],
        "category": lead["category"],
        "timestamp": datetime.now().isoformat(),
        "agent": "LT-001"
    }
    
    # Add to activity feed
    data_store.activity_feed.insert(0, {
        "id": len(data_store.activity_feed) + 1,
        "type": "triage",
        "message": f"Manual triage triggered for {lead_id}: {lead['category']}",
        "timestamp": datetime.now(),
        "agent": "LT-001"
    })
    
    # Broadcast update
    await manager.broadcast(json.dumps({
        "type": "triage_completed",
        "data": result
    }))
    
    return result

@app.post("/api/trigger-engagement/{lead_id}")
async def trigger_engagement(lead_id: str):
    """Trigger engagement for a specific lead."""
    lead = next((l for l in data_store.leads if l["id"] == lead_id), None)
    if not lead:
        return {"error": "Lead not found"}
    
    # Simulate engagement processing
    result = {
        "lead_id": lead_id,
        "action": "engagement",
        "channel": lead["preferred_channel"],
        "strategy": "personalized_outreach",
        "timestamp": datetime.now().isoformat(),
        "agent": "EN-001"
    }
    
    # Add to activity feed
    data_store.activity_feed.insert(0, {
        "id": len(data_store.activity_feed) + 1,
        "type": "engagement",
        "message": f"Engagement initiated for {lead_id} via {lead['preferred_channel']}",
        "timestamp": datetime.now(),
        "agent": "EN-001"
    })
    
    # Broadcast update
    await manager.broadcast(json.dumps({
        "type": "engagement_started",
        "data": result
    }))
    
    return result

@app.post("/api/optimize-campaign/{campaign_id}")
async def optimize_campaign(campaign_id: str):
    """Trigger optimization for a specific campaign."""
    campaign = next((c for c in data_store.campaigns if c["id"] == campaign_id), None)
    if not campaign:
        return {"error": "Campaign not found"}
    
    # Simulate optimization
    optimization_score = 78.5
    recommendations = []
    
    if campaign["cpl"] > 50:
        recommendations.append("Optimize targeting to reduce CPL")
    if campaign["ctr"] < 0.02:
        recommendations.append("Improve ad creative for better CTR")
    if campaign["roas"] < 3.0:
        recommendations.append("Reallocate budget to top performers")
    
    result = {
        "campaign_id": campaign_id,
        "optimization_score": optimization_score,
        "recommendations": recommendations,
        "timestamp": datetime.now().isoformat(),
        "agent": "OP-001"
    }
    
    # Add to activity feed
    data_store.activity_feed.insert(0, {
        "id": len(data_store.activity_feed) + 1,
        "type": "optimization",
        "message": f"Campaign {campaign_id} optimized - Score: {optimization_score}/100",
        "timestamp": datetime.now(),
        "agent": "OP-001"
    })
    
    # Broadcast update
    await manager.broadcast(json.dumps({
        "type": "optimization_completed",
        "data": result
    }))
    
    return result

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates."""
    await manager.connect(websocket)
    try:
        while True:
            # Send periodic updates
            await asyncio.sleep(10)
            
            # Simulate random activity
            import random
            if random.random() > 0.7:
                activity_types = ["triage", "engagement", "optimization"]
                activity_type = random.choice(activity_types)
                
                messages = {
                    "triage": "New lead processed and scored",
                    "engagement": "Engagement sequence initiated", 
                    "optimization": "Campaign optimization completed"
                }
                
                new_activity = {
                    "id": len(data_store.activity_feed) + 1,
                    "type": activity_type,
                    "message": messages[activity_type],
                    "timestamp": datetime.now(),
                    "agent": f"{activity_type.upper()[:2]}-001"
                }
                
                data_store.activity_feed.insert(0, new_activity)
                
                # Keep only last 20 activities
                if len(data_store.activity_feed) > 20:
                    data_store.activity_feed.pop()
                
                # Update stats
                data_store.system_stats["interactions_today"] += random.randint(1, 3)
                if random.random() > 0.8:
                    data_store.system_stats["conversions"] += 1
                
                await manager.broadcast(json.dumps({
                    "type": "new_activity",
                    "data": {
                        **new_activity,
                        "timestamp": new_activity["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
                    }
                }))
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)

async def simulate_system_activity():
    """Background task to simulate system activity."""
    while True:
        await asyncio.sleep(30)  # Update every 30 seconds
        
        # Simulate agent actions
        for agent in data_store.agents:
            if agent["status"] == "active":
                agent["actions_today"] += 1
        
        logger.info("System activity simulated")

def main():
    """Start the UI server."""
    if not FASTAPI_AVAILABLE:
        print("❌ FastAPI not available. Installing dependencies...")
        import subprocess
        import sys
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "fastapi", "uvicorn"])
            print("✅ Dependencies installed. Please restart the server.")
            return
        except subprocess.CalledProcessError:
            print("❌ Failed to install dependencies. Please run manually:")
            print("pip install fastapi uvicorn")
            return
    
    print("🎯 Marketing Multi-Agent System - UI Dashboard")
    print("=" * 60)
    print("🌐 Starting web interface...")
    print("📊 Dashboard URL: http://localhost:8080")
    print("🔗 API Documentation: http://localhost:8080/docs")
    print("=" * 60)
    
    # Start server
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8080,
        log_level="info"
    )

if __name__ == "__main__":
    main()
