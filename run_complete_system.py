#!/usr/bin/env python3
"""
Complete Marketing Multi-Agent System Runner
Runs the full system with simulated database and services
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List
import threading
import time
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Simulated database
class SimulatedDB:
    def __init__(self):
        self.leads = {}
        self.campaigns = {}
        self.interactions = {}
        self.agent_actions = {}
        self.memory_short_term = {}
        self.memory_long_term = {}
        self.memory_episodic = {}
        self.semantic_kg = {}
        
    def add_lead(self, lead_data):
        self.leads[lead_data['lead_id']] = lead_data
        
    def get_lead(self, lead_id):
        return self.leads.get(lead_id)
        
    def add_interaction(self, interaction_data):
        self.interactions[interaction_data['interaction_id']] = interaction_data
        
    def add_agent_action(self, action_data):
        self.agent_actions[action_data['action_id']] = action_data

# Global simulated database
db = SimulatedDB()

@dataclass
class AgentContext:
    lead_id: str
    conversation_id: str
    summary: str
    confidence: float
    metadata: Dict[str, Any] = None

class LeadTriageAgent:
    def __init__(self, agent_id="LT-001"):
        self.agent_id = agent_id
        self.scoring_weights = {
            "company_size": {"1-10": 0.1, "11-50": 0.3, "51-200": 0.5, "201-1000": 0.7, "1001-5000": 0.8, "5000+": 1.0},
            "industry": {"HealthTech": 0.9, "FinTech": 0.8, "SaaS": 0.8, "Manufacturing": 0.6, "Retail": 0.5},
            "persona": {"Founder": 0.9, "CMO": 0.8, "Engineering": 0.6, "Marketing Manager": 0.7, "Procurement": 0.4},
            "source": {"Referral": 0.9, "Website": 0.7, "Google Ads": 0.6, "Outbound": 0.5, "Social": 0.4},
            "region": {"US": 0.8, "EU": 0.7, "APAC": 0.6, "LATAM": 0.5, "MEA": 0.4}
        }
    
    def calculate_lead_score(self, lead_data):
        score = 0.0
        score += self.scoring_weights["company_size"].get(lead_data.get("company_size", "1-10"), 0.3) * 25
        score += self.scoring_weights["industry"].get(lead_data.get("industry", "Retail"), 0.5) * 20
        score += self.scoring_weights["persona"].get(lead_data.get("persona", "Procurement"), 0.5) * 20
        score += self.scoring_weights["source"].get(lead_data.get("source", "Social"), 0.5) * 15
        score += self.scoring_weights["region"].get(lead_data.get("region", "MEA"), 0.5) * 10
        
        if lead_data.get("gdpr_consent", False):
            score += 5
            
        days_since_creation = (datetime.now() - datetime.fromisoformat(lead_data.get("created_at", datetime.now().isoformat()))).days
        if days_since_creation <= 7:
            score += 5
        elif days_since_creation <= 30:
            score += 2
            
        return min(100, max(0, int(score)))
    
    def determine_triage_category(self, score):
        if score >= 80:
            return "Campaign Qualified"
        elif score >= 60:
            return "General Inquiry"
        else:
            return "Cold Lead"
    
    def process_triage(self, context: AgentContext):
        lead = db.get_lead(context.lead_id)
        if not lead:
            return {"error": "Lead not found"}
            
        score = self.calculate_lead_score(lead)
        category = self.determine_triage_category(score)
        
        # Log action
        action_data = {
            "action_id": f"ACT{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "timestamp": datetime.now().isoformat(),
            "lead_id": context.lead_id,
            "action_type": "triage",
            "source_agent": self.agent_id,
            "result": {"score": score, "category": category}
        }
        db.add_agent_action(action_data)
        
        return {
            "agent_id": self.agent_id,
            "lead_id": context.lead_id,
            "calculated_score": score,
            "triage_category": category,
            "timestamp": datetime.now().isoformat()
        }

class EngagementAgent:
    def __init__(self, agent_id="EN-001"):
        self.agent_id = agent_id
        self.channel_priorities = {
            "Email": {"cost": 1, "effectiveness": 0.7},
            "SMS": {"cost": 2, "effectiveness": 0.8},
            "Call": {"cost": 5, "effectiveness": 0.9},
            "Social": {"cost": 1, "effectiveness": 0.5}
        }
    
    def determine_engagement_strategy(self, lead_data):
        preferred_channel = lead_data.get("preferred_channel", "Email")
        persona = lead_data.get("persona", "Marketing Manager")
        
        if persona == "Founder":
            message_type = "executive_pitch"
            sequence_length = 5
        elif persona == "CMO":
            message_type = "marketing_focused"
            sequence_length = 4
        else:
            message_type = "value_proposition"
            sequence_length = 3
            
        return {
            "channel": preferred_channel,
            "message_type": message_type,
            "sequence_length": sequence_length,
            "timing": datetime.now() + timedelta(hours=2)
        }
    
    def process_engagement(self, context: AgentContext):
        lead = db.get_lead(context.lead_id)
        if not lead:
            return {"error": "Lead not found"}
            
        strategy = self.determine_engagement_strategy(lead)
        
        # Create interaction
        interaction_data = {
            "interaction_id": f"INT{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "lead_id": context.lead_id,
            "timestamp": datetime.now().isoformat(),
            "channel": strategy["channel"],
            "event_type": f"{strategy['message_type']}_sent",
            "agent_id": self.agent_id,
            "outcome": "sent"
        }
        db.add_interaction(interaction_data)
        
        return {
            "agent_id": self.agent_id,
            "lead_id": context.lead_id,
            "strategy": strategy,
            "interaction_id": interaction_data["interaction_id"],
            "timestamp": datetime.now().isoformat()
        }

class OptimizationAgent:
    def __init__(self, agent_id="OP-001"):
        self.agent_id = agent_id
        self.thresholds = {
            "min_ctr": 0.02,
            "max_cpl": 50.0,
            "min_roas": 2.0
        }
    
    def analyze_campaign_performance(self, campaign_data):
        metrics = campaign_data.get("metrics", {})
        
        ctr = metrics.get("ctr", 0)
        cpl = metrics.get("cpl", 0)
        roas = metrics.get("roas", 0)
        
        opportunities = []
        if ctr < self.thresholds["min_ctr"]:
            opportunities.append("improve_ctr")
        if cpl > self.thresholds["max_cpl"]:
            opportunities.append("reduce_cpl")
        if roas < self.thresholds["min_roas"]:
            opportunities.append("improve_roas")
            
        score = 0
        score += min(25, (ctr / 0.05) * 25)
        score += max(0, 25 - (cpl / 100) * 25)
        score += min(25, (roas / 5) * 25)
        score += 25  # Base score
        
        return {
            "optimization_score": round(score, 2),
            "opportunities": opportunities,
            "recommendations": self.generate_recommendations(opportunities)
        }
    
    def generate_recommendations(self, opportunities):
        recommendations = []
        for opp in opportunities:
            if opp == "improve_ctr":
                recommendations.append("Update ad creative and copy")
            elif opp == "reduce_cpl":
                recommendations.append("Optimize audience targeting")
            elif opp == "improve_roas":
                recommendations.append("Reallocate budget to top performers")
        return recommendations
    
    def process_optimization(self, context: AgentContext):
        campaign_data = context.metadata or {}
        analysis = self.analyze_campaign_performance(campaign_data)
        
        return {
            "agent_id": self.agent_id,
            "campaign_analysis": analysis,
            "timestamp": datetime.now().isoformat()
        }

class MemoryManager:
    def __init__(self):
        self.short_term_cache = {}
        self.long_term_cache = {}
    
    def store_short_term_memory(self, conversation_id, data):
        self.short_term_cache[conversation_id] = {
            **data,
            "expires_at": datetime.now() + timedelta(hours=1)
        }
    
    def get_short_term_memory(self, conversation_id):
        memory = self.short_term_cache.get(conversation_id)
        if memory and memory["expires_at"] > datetime.now():
            return memory
        return None
    
    def store_long_term_memory(self, lead_id, data):
        self.long_term_cache[lead_id] = {
            **data,
            "last_updated": datetime.now()
        }
    
    def get_long_term_memory(self, lead_id):
        return self.long_term_cache.get(lead_id)

class MCPServer:
    def __init__(self):
        self.agents = {}
        self.message_queue = []
    
    def register_agent(self, agent_id, agent):
        self.agents[agent_id] = agent
        logger.info(f"Agent registered: {agent_id}")
    
    def send_message(self, method, params):
        message = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
            "id": f"msg_{len(self.message_queue)}"
        }
        self.message_queue.append(message)
        return {"status": "sent", "message_id": message["id"]}

class MarketingMultiAgentSystem:
    def __init__(self):
        self.triage_agent = LeadTriageAgent()
        self.engagement_agent = EngagementAgent()
        self.optimization_agent = OptimizationAgent()
        self.memory_manager = MemoryManager()
        self.mcp_server = MCPServer()
        
        # Register agents
        self.mcp_server.register_agent("LT-001", self.triage_agent)
        self.mcp_server.register_agent("EN-001", self.engagement_agent)
        self.mcp_server.register_agent("OP-001", self.optimization_agent)
    
    def load_sample_data(self):
        """Load sample leads and campaigns into the simulated database."""
        sample_leads = [
            {
                "lead_id": "L0001",
                "created_at": "2025-08-30T10:00:00",
                "company_size": "5000+",
                "industry": "HealthTech",
                "persona": "Founder",
                "source": "Referral",
                "region": "US",
                "preferred_channel": "Call",
                "gdpr_consent": True,
                "email": "founder@healthtech.com",
                "phone": "+1-555-0001"
            },
            {
                "lead_id": "L0002",
                "created_at": "2025-08-30T11:00:00",
                "company_size": "11-50",
                "industry": "Retail",
                "persona": "Marketing Manager",
                "source": "Website",
                "region": "EU",
                "preferred_channel": "Email",
                "gdpr_consent": True,
                "email": "marketing@retailco.com",
                "phone": "+44-555-0002"
            },
            {
                "lead_id": "L0003",
                "created_at": "2025-08-30T12:00:00",
                "company_size": "201-1000",
                "industry": "FinTech",
                "persona": "CMO",
                "source": "Google Ads",
                "region": "APAC",
                "preferred_channel": "SMS",
                "gdpr_consent": False,
                "email": "cmo@fintech.com",
                "phone": "+81-555-0003"
            }
        ]
        
        for lead in sample_leads:
            db.add_lead(lead)
        
        logger.info(f"Loaded {len(sample_leads)} sample leads")
    
    def process_lead_workflow(self, lead_id):
        """Process complete lead workflow through all agents."""
        logger.info(f"Starting workflow for lead {lead_id}")
        
        # Step 1: Triage
        triage_context = AgentContext(
            lead_id=lead_id,
            conversation_id=f"C{lead_id}",
            summary="New lead for triage",
            confidence=1.0
        )
        
        triage_result = self.triage_agent.process_triage(triage_context)
        logger.info(f"Triage result: {triage_result}")
        
        # Step 2: Engagement (if qualified)
        if triage_result.get("triage_category") in ["Campaign Qualified", "General Inquiry"]:
            engagement_context = AgentContext(
                lead_id=lead_id,
                conversation_id=f"C{lead_id}",
                summary="Qualified lead for engagement",
                confidence=0.9
            )
            
            engagement_result = self.engagement_agent.process_engagement(engagement_context)
            logger.info(f"Engagement result: {engagement_result}")
            
            # Store in short-term memory
            self.memory_manager.store_short_term_memory(
                f"C{lead_id}",
                {
                    "lead_id": lead_id,
                    "last_action": "engagement",
                    "triage_score": triage_result.get("calculated_score"),
                    "engagement_strategy": engagement_result.get("strategy")
                }
            )
        
        return {
            "lead_id": lead_id,
            "triage": triage_result,
            "workflow_completed": True,
            "timestamp": datetime.now().isoformat()
        }
    
    def run_campaign_optimization(self):
        """Run campaign optimization analysis."""
        sample_campaign = {
            "campaign_id": "CMP0001",
            "metrics": {
                "impressions": 50000,
                "clicks": 1200,
                "ctr": 0.024,
                "cost": 2500.0,
                "leads": 45,
                "cpl": 55.56,
                "conversions": 8,
                "revenue": 12000.0,
                "roas": 4.8
            }
        }
        
        optimization_context = AgentContext(
            lead_id="",
            conversation_id="",
            summary="Campaign optimization request",
            confidence=1.0,
            metadata=sample_campaign
        )
        
        optimization_result = self.optimization_agent.process_optimization(optimization_context)
        logger.info(f"Optimization result: {optimization_result}")
        
        return optimization_result
    
    def display_system_status(self):
        """Display comprehensive system status."""
        print("\n" + "=" * 80)
        print("🎯 MARKETING MULTI-AGENT SYSTEM - LIVE STATUS")
        print("=" * 80)
        
        print(f"📅 System Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🤖 Active Agents: {len(self.mcp_server.agents)}")
        print(f"📊 Leads in Database: {len(db.leads)}")
        print(f"💬 Interactions Logged: {len(db.interactions)}")
        print(f"⚡ Agent Actions: {len(db.agent_actions)}")
        print(f"🧠 Short-term Memories: {len(self.memory_manager.short_term_cache)}")
        
        print("\n🤖 AGENT STATUS:")
        print("-" * 50)
        for agent_id, agent in self.mcp_server.agents.items():
            print(f"   ✅ {agent_id}: {type(agent).__name__} - ACTIVE")
        
        print("\n📊 RECENT AGENT ACTIONS:")
        print("-" * 50)
        for action_id, action in list(db.agent_actions.items())[-5:]:
            timestamp = action['timestamp'][:19]
            print(f"   {timestamp} | {action['source_agent']} | {action['action_type']}")
        
        print("\n🧠 MEMORY STATUS:")
        print("-" * 50)
        for conv_id, memory in self.memory_manager.short_term_cache.items():
            expires = memory['expires_at'].strftime('%H:%M:%S')
            print(f"   {conv_id}: expires at {expires}")
    
    async def run_continuous_processing(self):
        """Run continuous processing loop."""
        logger.info("Starting continuous processing...")
        
        while True:
            try:
                # Process any new leads
                for lead_id in db.leads.keys():
                    if lead_id not in [action['lead_id'] for action in db.agent_actions.values() if action.get('lead_id')]:
                        self.process_lead_workflow(lead_id)
                
                # Run optimization every 30 seconds
                if len(db.agent_actions) % 10 == 0:
                    self.run_campaign_optimization()
                
                # Display status
                self.display_system_status()
                
                await asyncio.sleep(10)  # Process every 10 seconds
                
            except KeyboardInterrupt:
                logger.info("Shutting down system...")
                break
            except Exception as e:
                logger.error(f"Error in processing loop: {e}")
                await asyncio.sleep(5)

def main():
    """Main system entry point."""
    print("🚀 STARTING MARKETING MULTI-AGENT SYSTEM")
    print("=" * 80)
    
    # Initialize system
    system = MarketingMultiAgentSystem()
    
    # Load sample data
    system.load_sample_data()
    
    # Process initial workflows
    print("\n🔄 PROCESSING INITIAL LEAD WORKFLOWS...")
    for lead_id in db.leads.keys():
        result = system.process_lead_workflow(lead_id)
        print(f"✅ Processed {lead_id}: {result['triage']['triage_category']}")
    
    # Run campaign optimization
    print("\n📈 RUNNING CAMPAIGN OPTIMIZATION...")
    optimization_result = system.run_campaign_optimization()
    print(f"✅ Optimization Score: {optimization_result['campaign_analysis']['optimization_score']}/100")
    
    # Display final status
    system.display_system_status()
    
    print("\n" + "=" * 80)
    print("✅ MARKETING MULTI-AGENT SYSTEM RUNNING SUCCESSFULLY!")
    print("🔗 System Components:")
    print("   • Lead Triage Agent (LT-001) - Intelligent scoring & categorization")
    print("   • Engagement Agent (EN-001) - Multi-channel outreach optimization")
    print("   • Optimization Agent (OP-001) - Campaign performance analysis")
    print("   • Memory Management System - Cross-agent knowledge sharing")
    print("   • MCP Protocol Server - Agent communication infrastructure")
    print("=" * 80)
    
    # Start continuous processing
    try:
        asyncio.run(system.run_continuous_processing())
    except KeyboardInterrupt:
        print("\n👋 System shutdown complete.")

if __name__ == "__main__":
    main()
