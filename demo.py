#!/usr/bin/env python3
"""
Demo script for the Marketing Multi-Agent System.
Processes environment and demonstrates core functionality.
"""

import os
import sys
import asyncio
import json
from pathlib import Path
from datetime import datetime, timedelta

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

print("🎯 Marketing Multi-Agent System Demo")
print("=" * 60)

# Display environment configuration
print("📋 Environment Configuration:")
print(f"   • Database URL: {os.getenv('DATABASE_URL', 'Not set')}")
print(f"   • Redis URL: {os.getenv('REDIS_URL', 'Not set')}")
print(f"   • API Host: {os.getenv('API_HOST', '0.0.0.0')}")
print(f"   • API Port: {os.getenv('API_PORT', '8000')}")
print(f"   • MCP WebSocket Port: {os.getenv('MCP_WEBSOCKET_PORT', '8001')}")
print(f"   • MCP HTTP Port: {os.getenv('MCP_HTTP_PORT', '8002')}")
print(f"   • Debug Mode: {os.getenv('DEBUG', 'true')}")
print("=" * 60)

# Simulate agent processing without database
class DemoAgent:
    def __init__(self, agent_id, agent_type):
        self.agent_id = agent_id
        self.agent_type = agent_type
        
    def calculate_lead_score(self, lead_data):
        """Demo lead scoring algorithm."""
        score = 0
        
        # Company size scoring
        size_scores = {"1-10": 10, "11-50": 30, "51-200": 50, "201-1000": 70, "1001-5000": 80, "5000+": 100}
        score += size_scores.get(lead_data.get("company_size", "1-10"), 10) * 0.25
        
        # Industry scoring
        industry_scores = {"HealthTech": 90, "FinTech": 80, "SaaS": 80, "Manufacturing": 60, "Retail": 50}
        score += industry_scores.get(lead_data.get("industry", "Retail"), 50) * 0.20
        
        # Persona scoring
        persona_scores = {"Founder": 90, "CMO": 80, "Engineering": 60, "Marketing Manager": 70, "Procurement": 40}
        score += persona_scores.get(lead_data.get("persona", "Procurement"), 40) * 0.20
        
        # Source scoring
        source_scores = {"Referral": 90, "Website": 70, "Google Ads": 60, "Outbound": 50, "Social": 40}
        score += source_scores.get(lead_data.get("source", "Social"), 40) * 0.15
        
        # Region scoring
        region_scores = {"US": 80, "EU": 70, "APAC": 60, "LATAM": 50, "MEA": 40}
        score += region_scores.get(lead_data.get("region", "MEA"), 40) * 0.10
        
        # GDPR bonus
        if lead_data.get("gdpr_consent", False):
            score += 5
            
        return min(100, max(0, int(score)))
    
    def determine_triage_category(self, score):
        """Determine triage category based on score."""
        if score >= 80:
            return "Campaign Qualified"
        elif score >= 60:
            return "General Inquiry"
        else:
            return "Cold Lead"
    
    def recommend_engagement_strategy(self, lead_data, triage_category):
        """Recommend engagement strategy."""
        strategies = []
        
        if triage_category == "Campaign Qualified":
            strategies.extend(["immediate_engagement", "assign_to_senior_agent"])
            if lead_data.get("preferred_channel") == "Call":
                strategies.append("schedule_call")
            else:
                strategies.append("personalized_email_sequence")
        elif triage_category == "General Inquiry":
            strategies.extend(["standard_engagement", "nurture_sequence", "welcome_email"])
        else:
            strategies.extend(["cold_outreach_sequence", "content_marketing"])
            
        return strategies

# Demo data
sample_leads = [
    {
        "lead_id": "L0001",
        "company_size": "5000+",
        "industry": "HealthTech",
        "persona": "Founder",
        "source": "Referral",
        "region": "US",
        "preferred_channel": "Call",
        "gdpr_consent": True
    },
    {
        "lead_id": "L0002", 
        "company_size": "11-50",
        "industry": "Retail",
        "persona": "Marketing Manager",
        "source": "Website",
        "region": "EU",
        "preferred_channel": "Email",
        "gdpr_consent": True
    },
    {
        "lead_id": "L0003",
        "company_size": "201-1000",
        "industry": "FinTech",
        "persona": "CMO",
        "source": "Google Ads",
        "region": "APAC",
        "preferred_channel": "SMS",
        "gdpr_consent": False
    }
]

def demo_lead_triage():
    """Demonstrate lead triage functionality."""
    print("\n🔍 Lead Triage Agent Demo")
    print("-" * 40)
    
    triage_agent = DemoAgent("LT-001", "LeadTriage")
    
    for lead in sample_leads:
        score = triage_agent.calculate_lead_score(lead)
        category = triage_agent.determine_triage_category(score)
        strategies = triage_agent.recommend_engagement_strategy(lead, category)
        
        print(f"\n📊 Lead: {lead['lead_id']}")
        print(f"   Company: {lead['company_size']} {lead['industry']}")
        print(f"   Persona: {lead['persona']} from {lead['region']}")
        print(f"   Source: {lead['source']}")
        print(f"   ✅ Score: {score}/100")
        print(f"   📋 Category: {category}")
        print(f"   🎯 Strategies: {', '.join(strategies)}")

def demo_engagement_optimization():
    """Demonstrate engagement optimization."""
    print("\n📈 Engagement & Optimization Demo")
    print("-" * 40)
    
    # Sample campaign metrics
    campaign_metrics = {
        "campaign_id": "CMP0001",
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
    
    print(f"📊 Campaign: {campaign_metrics['campaign_id']}")
    print(f"   Impressions: {campaign_metrics['impressions']:,}")
    print(f"   Clicks: {campaign_metrics['clicks']:,} (CTR: {campaign_metrics['ctr']:.1%})")
    print(f"   Cost: ${campaign_metrics['cost']:,.2f}")
    print(f"   Leads: {campaign_metrics['leads']} (CPL: ${campaign_metrics['cpl']:.2f})")
    print(f"   Conversions: {campaign_metrics['conversions']} (Rate: {campaign_metrics['conversions']/campaign_metrics['leads']:.1%})")
    print(f"   Revenue: ${campaign_metrics['revenue']:,.2f} (ROAS: {campaign_metrics['roas']:.1f}:1)")
    
    # Optimization recommendations
    recommendations = []
    if campaign_metrics['ctr'] < 0.02:
        recommendations.append("🎨 Improve ad creative for better CTR")
    if campaign_metrics['cpl'] > 50:
        recommendations.append("🎯 Optimize targeting to reduce CPL")
    if campaign_metrics['roas'] < 3.0:
        recommendations.append("💰 Reallocate budget to higher-performing segments")
    
    if recommendations:
        print(f"\n🔧 Optimization Recommendations:")
        for rec in recommendations:
            print(f"   {rec}")
    else:
        print(f"\n✅ Campaign performing well - no immediate optimizations needed")

def demo_memory_system():
    """Demonstrate memory system functionality."""
    print("\n🧠 Memory System Demo")
    print("-" * 40)
    
    # Simulate memory consolidation
    memory_data = {
        "short_term": [
            {"conversation_id": "C001", "intent": "product_inquiry", "channel": "Email"},
            {"conversation_id": "C002", "intent": "pricing_request", "channel": "Call"},
            {"conversation_id": "C003", "intent": "demo_request", "channel": "Email"}
        ],
        "long_term": {
            "lead_id": "L0001",
            "preferences": {"contact_time": "morning", "channel": "Email"},
            "rfm_score": 0.85
        },
        "episodic": [
            {"scenario": "high_value_lead", "outcome_score": 0.92, "actions": ["immediate_call", "executive_pitch"]},
            {"scenario": "technical_inquiry", "outcome_score": 0.78, "actions": ["demo_scheduling", "technical_docs"]}
        ]
    }
    
    print("📝 Short-term Memory (Active Conversations):")
    for mem in memory_data["short_term"]:
        print(f"   {mem['conversation_id']}: {mem['intent']} via {mem['channel']}")
    
    print(f"\n💾 Long-term Memory (Lead Preferences):")
    print(f"   Lead: {memory_data['long_term']['lead_id']}")
    print(f"   RFM Score: {memory_data['long_term']['rfm_score']:.2f}")
    print(f"   Preferences: {memory_data['long_term']['preferences']}")
    
    print(f"\n🎭 Episodic Memory (Successful Patterns):")
    for ep in memory_data["episodic"]:
        print(f"   {ep['scenario']}: {ep['outcome_score']:.1%} success → {ep['actions']}")

def demo_mcp_protocol():
    """Demonstrate MCP protocol communication."""
    print("\n🔗 MCP Protocol Demo")
    print("-" * 40)
    
    # Simulate agent handoff
    handoff_message = {
        "jsonrpc": "2.0",
        "method": "agent.handoff",
        "params": {
            "source_agent": "LT-001",
            "target_agent_type": "Engagement",
            "context": {
                "lead_id": "L0001",
                "conversation_id": "C001",
                "summary": "High-value HealthTech founder, qualified for immediate engagement",
                "confidence": 0.95
            }
        },
        "id": "req_001"
    }
    
    print("📤 Agent Handoff Message:")
    print(json.dumps(handoff_message, indent=2))
    
    # Simulate response
    response = {
        "jsonrpc": "2.0",
        "result": {
            "status": "handoff_completed",
            "target_agent": "EN-001",
            "timestamp": datetime.now().isoformat()
        },
        "id": "req_001"
    }
    
    print("\n📥 Handoff Response:")
    print(json.dumps(response, indent=2))

def main():
    """Run the complete demo."""
    try:
        demo_lead_triage()
        demo_engagement_optimization()
        demo_memory_system()
        demo_mcp_protocol()
        
        print("\n" + "=" * 60)
        print("✅ Demo completed successfully!")
        print("🚀 System ready for production deployment")
        print("📚 See README.md for full setup instructions")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Demo error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
