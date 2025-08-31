import asyncio
import logging
from typing import Dict, Any, List
from datetime import datetime
from sqlalchemy import select

from .base_agent import BaseAgent, AgentType, ActionType, AgentContext
from database import AsyncSessionLocal
from database.models import Lead, Campaign, Interaction, MemoryLongTerm

logger = logging.getLogger(__name__)


class LeadTriageAgent(BaseAgent):
    """Agent responsible for lead scoring, categorization, and initial routing."""
    
    def __init__(self, agent_id: str = "LT-001"):
        super().__init__(agent_id, AgentType.LEAD_TRIAGE)
        self.scoring_weights = {
            "company_size": {"1-10": 0.1, "11-50": 0.3, "51-200": 0.5, "201-1000": 0.7, "1001-5000": 0.8, "5000+": 1.0},
            "industry": {"HealthTech": 0.9, "FinTech": 0.8, "SaaS": 0.8, "Manufacturing": 0.6, "Retail": 0.5},
            "persona": {"Founder": 0.9, "CMO": 0.8, "Engineering": 0.6, "Marketing Manager": 0.7, "Procurement": 0.4},
            "source": {"Referral": 0.9, "Website": 0.7, "Google Ads": 0.6, "Outbound": 0.5, "Social": 0.4},
            "region": {"US": 0.8, "EU": 0.7, "APAC": 0.6, "LATAM": 0.5, "MEA": 0.4}
        }
    
    async def process_action(self, action_type: ActionType, context: AgentContext) -> Dict[str, Any]:
        """Process triage actions."""
        if action_type == ActionType.TRIAGE:
            return await self._perform_triage(context)
        else:
            raise ValueError(f"Unsupported action type: {action_type}")
    
    async def _perform_triage(self, context: AgentContext) -> Dict[str, Any]:
        """Perform comprehensive lead triage."""
        async with AsyncSessionLocal() as session:
            # Get lead data
            lead_query = select(Lead).where(Lead.lead_id == context.lead_id)
            result = await session.execute(lead_query)
            lead = result.scalar_one_or_none()
            
            if not lead:
                raise ValueError(f"Lead not found: {context.lead_id}")
            
            # Calculate lead score
            calculated_score = await self._calculate_lead_score(lead)
            
            # Determine triage category
            triage_category = await self._determine_triage_category(lead, calculated_score)
            
            # Get engagement history
            engagement_history = await self._get_engagement_history(session, context.lead_id)
            
            # Determine next actions
            recommended_actions = await self._recommend_actions(lead, triage_category, engagement_history)
            
            # Update context with triage results
            context.metadata = {
                "calculated_score": calculated_score,
                "triage_category": triage_category,
                "recommended_actions": recommended_actions,
                "engagement_history_count": len(engagement_history)
            }
            
            return {
                "lead_id": context.lead_id,
                "original_score": lead.lead_score,
                "calculated_score": calculated_score,
                "triage_category": triage_category,
                "recommended_actions": recommended_actions,
                "confidence": context.confidence
            }
    
    async def _calculate_lead_score(self, lead: Lead) -> int:
        """Calculate lead score based on multiple factors."""
        score = 0.0
        
        # Company size weight
        company_size_score = self.scoring_weights["company_size"].get(lead.company_size, 0.3)
        score += company_size_score * 25
        
        # Industry weight
        industry_score = self.scoring_weights["industry"].get(lead.industry, 0.5)
        score += industry_score * 20
        
        # Persona weight
        persona_score = self.scoring_weights["persona"].get(lead.persona, 0.5)
        score += persona_score * 20
        
        # Source weight
        source_score = self.scoring_weights["source"].get(lead.source, 0.5)
        score += source_score * 15
        
        # Region weight
        region_score = self.scoring_weights["region"].get(lead.region, 0.5)
        score += region_score * 10
        
        # GDPR consent bonus
        if lead.gdpr_consent:
            score += 5
        
        # Recency factor (newer leads get slight boost)
        days_since_creation = (datetime.now() - lead.created_at).days
        if days_since_creation <= 7:
            score += 5
        elif days_since_creation <= 30:
            score += 2
        
        return min(100, max(0, int(score)))
    
    async def _determine_triage_category(self, lead: Lead, calculated_score: int) -> str:
        """Determine triage category based on score and other factors."""
        # High-value leads
        if calculated_score >= 80:
            return "Campaign Qualified"
        
        # Medium-value leads with good engagement potential
        elif calculated_score >= 60:
            if lead.persona in ["Founder", "CMO"] or lead.company_size in ["1001-5000", "5000+"]:
                return "Campaign Qualified"
            else:
                return "General Inquiry"
        
        # Lower-value leads
        elif calculated_score >= 40:
            return "General Inquiry"
        
        # Cold leads
        else:
            return "Cold Lead"
    
    async def _get_engagement_history(self, session, lead_id: str) -> List[Dict[str, Any]]:
        """Get recent engagement history for the lead."""
        query = select(Interaction).where(
            Interaction.lead_id == lead_id
        ).order_by(Interaction.timestamp.desc()).limit(10)
        
        result = await session.execute(query)
        interactions = result.scalars().all()
        
        return [
            {
                "timestamp": interaction.timestamp,
                "channel": interaction.channel,
                "event_type": interaction.event_type,
                "outcome": interaction.outcome
            }
            for interaction in interactions
        ]
    
    async def _recommend_actions(self, lead: Lead, triage_category: str, 
                                engagement_history: List[Dict]) -> List[str]:
        """Recommend next actions based on triage results."""
        actions = []
        
        if triage_category == "Campaign Qualified":
            actions.append("immediate_engagement")
            actions.append("assign_to_senior_agent")
            if lead.preferred_channel == "Call":
                actions.append("schedule_call")
            else:
                actions.append("personalized_email_sequence")
        
        elif triage_category == "General Inquiry":
            actions.append("standard_engagement")
            actions.append("nurture_sequence")
            if len(engagement_history) == 0:
                actions.append("welcome_email")
        
        elif triage_category == "Cold Lead":
            actions.append("cold_outreach_sequence")
            actions.append("content_marketing")
            actions.append("social_media_engagement")
        
        # Add channel-specific recommendations
        if lead.preferred_channel == "Email":
            actions.append("email_campaign")
        elif lead.preferred_channel == "SMS":
            actions.append("sms_campaign")
        elif lead.preferred_channel == "Social":
            actions.append("social_engagement")
        
        return actions
    
    async def should_handoff(self, context: AgentContext) -> tuple[bool, AgentType, str]:
        """Determine if handoff to engagement agent is needed."""
        if context.metadata and context.metadata.get("triage_category") in ["Campaign Qualified", "General Inquiry"]:
            return True, AgentType.ENGAGEMENT, "qualified_lead"
        
        # Keep cold leads for further nurturing
        if context.metadata and context.metadata.get("calculated_score", 0) < 40:
            return False, AgentType.LEAD_TRIAGE, "requires_nurturing"
        
        return True, AgentType.ENGAGEMENT, "standard_handoff"
    
    async def analyze_lead_patterns(self) -> Dict[str, Any]:
        """Analyze patterns in lead data for optimization."""
        async with AsyncSessionLocal() as session:
            # Get lead statistics by source
            source_query = select(Lead.source, Lead.lead_score).where(Lead.lead_score > 0)
            result = await session.execute(source_query)
            leads_data = result.all()
            
            # Calculate average scores by source
            source_stats = {}
            for source, score in leads_data:
                if source not in source_stats:
                    source_stats[source] = []
                source_stats[source].append(score)
            
            source_averages = {
                source: sum(scores) / len(scores)
                for source, scores in source_stats.items()
            }
            
            # Get conversion rates by triage category
            conversion_query = select(Lead.triage_category, Lead.lead_status)
            result = await session.execute(conversion_query)
            status_data = result.all()
            
            category_stats = {}
            for category, status in status_data:
                if category not in category_stats:
                    category_stats[category] = {"total": 0, "converted": 0}
                category_stats[category]["total"] += 1
                if status == "Converted":
                    category_stats[category]["converted"] += 1
            
            conversion_rates = {
                category: stats["converted"] / stats["total"] if stats["total"] > 0 else 0
                for category, stats in category_stats.items()
            }
            
            return {
                "source_performance": source_averages,
                "conversion_rates": conversion_rates,
                "total_leads_analyzed": len(leads_data),
                "analysis_timestamp": datetime.now().isoformat()
            }
