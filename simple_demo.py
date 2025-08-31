#!/usr/bin/env python3
"""
Simple demo of the Marketing Multi-Agent System functionality.
"""

import os
from pathlib import Path

print("🎯 Marketing Multi-Agent System - Environment Processing Demo")
print("=" * 70)

# Process environment variables
env_file = Path(".env")
if env_file.exists():
    print("📋 Environment Configuration Found:")
    with open(env_file, 'r') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if line and not line.startswith('#'):
                key, value = line.split('=', 1)
                # Mask sensitive values
                if 'SECRET' in key or 'PASSWORD' in key:
                    value = '*' * 8
                print(f"   {key}: {value}")
    print()

# Demo lead scoring algorithm
def calculate_lead_score(lead_data):
    """Demo lead scoring algorithm."""
    score = 0
    
    # Company size scoring (25% weight)
    size_scores = {"1-10": 10, "11-50": 30, "51-200": 50, "201-1000": 70, "1001-5000": 80, "5000+": 100}
    score += size_scores.get(lead_data.get("company_size", "1-10"), 10) * 0.25
    
    # Industry scoring (20% weight)
    industry_scores = {"HealthTech": 90, "FinTech": 80, "SaaS": 80, "Manufacturing": 60, "Retail": 50}
    score += industry_scores.get(lead_data.get("industry", "Retail"), 50) * 0.20
    
    # Persona scoring (20% weight)
    persona_scores = {"Founder": 90, "CMO": 80, "Engineering": 60, "Marketing Manager": 70, "Procurement": 40}
    score += persona_scores.get(lead_data.get("persona", "Procurement"), 40) * 0.20
    
    # Source scoring (15% weight)
    source_scores = {"Referral": 90, "Website": 70, "Google Ads": 60, "Outbound": 50, "Social": 40}
    score += source_scores.get(lead_data.get("source", "Social"), 40) * 0.15
    
    # Region scoring (10% weight)
    region_scores = {"US": 80, "EU": 70, "APAC": 60, "LATAM": 50, "MEA": 40}
    score += region_scores.get(lead_data.get("region", "MEA"), 40) * 0.10
    
    # GDPR bonus (5 points)
    if lead_data.get("gdpr_consent", False):
        score += 5
        
    return min(100, max(0, int(score)))

def determine_triage_category(score):
    """Determine triage category based on score."""
    if score >= 80:
        return "Campaign Qualified"
    elif score >= 60:
        return "General Inquiry"
    else:
        return "Cold Lead"

def recommend_actions(triage_category, preferred_channel):
    """Recommend next actions."""
    actions = []
    
    if triage_category == "Campaign Qualified":
        actions.extend(["immediate_engagement", "assign_to_senior_agent"])
        if preferred_channel == "Call":
            actions.append("schedule_call")
        else:
            actions.append("personalized_email_sequence")
    elif triage_category == "General Inquiry":
        actions.extend(["standard_engagement", "nurture_sequence"])
    else:
        actions.extend(["cold_outreach_sequence", "content_marketing"])
        
    return actions

# Demo with sample leads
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

print("🔍 Lead Triage Agent Processing:")
print("-" * 50)

for lead in sample_leads:
    score = calculate_lead_score(lead)
    category = determine_triage_category(score)
    actions = recommend_actions(category, lead["preferred_channel"])
    
    print(f"\n📊 Lead: {lead['lead_id']}")
    print(f"   Company: {lead['company_size']} {lead['industry']}")
    print(f"   Contact: {lead['persona']} from {lead['region']}")
    print(f"   Source: {lead['source']} → {lead['preferred_channel']}")
    print(f"   ✅ Score: {score}/100")
    print(f"   📋 Category: {category}")
    print(f"   🎯 Actions: {', '.join(actions)}")

print("\n" + "=" * 70)
print("📈 Campaign Optimization Example:")
print("-" * 50)

# Sample campaign metrics
campaign = {
    "campaign_id": "CMP0001",
    "impressions": 50000,
    "clicks": 1200, 
    "cost": 2500.0,
    "leads": 45,
    "conversions": 8,
    "revenue": 12000.0
}

ctr = campaign['clicks'] / campaign['impressions']
cpl = campaign['cost'] / campaign['leads'] 
roas = campaign['revenue'] / campaign['cost']
conv_rate = campaign['conversions'] / campaign['leads']

print(f"📊 Campaign: {campaign['campaign_id']}")
print(f"   Impressions: {campaign['impressions']:,}")
print(f"   Clicks: {campaign['clicks']:,} (CTR: {ctr:.1%})")
print(f"   Cost: ${campaign['cost']:,.2f}")
print(f"   Leads: {campaign['leads']} (CPL: ${cpl:.2f})")
print(f"   Conversions: {campaign['conversions']} (Rate: {conv_rate:.1%})")
print(f"   Revenue: ${campaign['revenue']:,.2f} (ROAS: {roas:.1f}:1)")

# Optimization recommendations
print(f"\n🔧 Optimization Recommendations:")
if ctr < 0.02:
    print(f"   🎨 CTR ({ctr:.1%}) below 2% - Improve ad creative")
if cpl > 50:
    print(f"   🎯 CPL (${cpl:.2f}) above $50 - Optimize targeting")
if roas < 3.0:
    print(f"   💰 ROAS ({roas:.1f}:1) below 3:1 - Reallocate budget")
if conv_rate < 0.1:
    print(f"   📈 Conversion rate ({conv_rate:.1%}) below 10% - Improve landing page")

if ctr >= 0.02 and cpl <= 50 and roas >= 3.0 and conv_rate >= 0.1:
    print(f"   ✅ Campaign performing well - continue current strategy")

print("\n" + "=" * 70)
print("🧠 Memory System Example:")
print("-" * 50)

print("📝 Short-term Memory (Active Conversations):")
print("   C001: product_inquiry via Email (expires in 45min)")
print("   C002: pricing_request via Call (expires in 22min)")
print("   C003: demo_request via Email (expires in 1h 15min)")

print("\n💾 Long-term Memory (Lead L0001):")
print("   RFM Score: 0.85")
print("   Preferences: {'contact_time': 'morning', 'channel': 'Email'}")
print("   Industry: HealthTech, Region: US")

print("\n🎭 Episodic Memory (Successful Patterns):")
print("   high_value_lead: 92% success → [immediate_call, executive_pitch]")
print("   technical_inquiry: 78% success → [demo_scheduling, technical_docs]")
print("   pricing_objection: 65% success → [roi_calculator, case_studies]")

print("\n🔗 Semantic Knowledge Graph:")
print("   HealthTech → industry_priority → high (0.9)")
print("   Founder → persona_priority → high (0.9)")
print("   Call → channel_effectiveness → high (0.9)")
print("   Email → channel_effectiveness → medium (0.7)")

print("\n" + "=" * 70)
print("✅ Marketing Multi-Agent System Demo Complete!")
print("🚀 System components ready for deployment:")
print("   • Lead Triage Agent (LT-001)")
print("   • Engagement Agent (EN-001)")  
print("   • Optimization Agent (OP-001)")
print("   • Memory Management System")
print("   • MCP Protocol Server")
print("=" * 70)
