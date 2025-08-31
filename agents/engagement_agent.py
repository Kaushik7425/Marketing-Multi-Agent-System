import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from sqlalchemy import select, and_

from .base_agent import BaseAgent, AgentType, ActionType, AgentContext
from database import AsyncSessionLocal
from database.models import Lead, Interaction, ABVariant, Campaign, Conversation

logger = logging.getLogger(__name__)


class EngagementAgent(BaseAgent):
    """Agent responsible for lead engagement and outreach campaigns."""
    
    def __init__(self, agent_id: str = "EN-001"):
        super().__init__(agent_id, AgentType.ENGAGEMENT)
        self.channel_priorities = {
            "Email": {"cost": 1, "effectiveness": 0.7, "speed": 0.8},
            "SMS": {"cost": 2, "effectiveness": 0.8, "speed": 0.9},
            "Call": {"cost": 5, "effectiveness": 0.9, "speed": 1.0},
            "Social": {"cost": 1, "effectiveness": 0.5, "speed": 0.6},
            "Ads": {"cost": 3, "effectiveness": 0.6, "speed": 0.7},
            "Web": {"cost": 1, "effectiveness": 0.4, "speed": 0.5}
        }
    
    async def process_action(self, action_type: ActionType, context: AgentContext) -> Dict[str, Any]:
        """Process engagement actions."""
        if action_type == ActionType.OUTREACH:
            return await self._perform_outreach(context)
        else:
            raise ValueError(f"Unsupported action type: {action_type}")
    
    async def _perform_outreach(self, context: AgentContext) -> Dict[str, Any]:
        """Perform multi-channel outreach to lead."""
        async with AsyncSessionLocal() as session:
            # Get lead and campaign data
            lead = await self._get_lead_data(session, context.lead_id)
            if not lead:
                raise ValueError(f"Lead not found: {context.lead_id}")
            
            # Get or create conversation
            conversation = await self._get_or_create_conversation(session, context.lead_id)
            context.conversation_id = conversation.conversation_id
            
            # Determine optimal outreach strategy
            strategy = await self._determine_outreach_strategy(lead, context)
            
            # Select A/B variant for campaign
            variant = await self._select_ab_variant(session, lead.campaign_id, strategy["channel"])
            
            # Execute outreach
            outreach_result = await self._execute_outreach(session, lead, strategy, variant)
            
            # Update short-term memory
            await self.update_short_term_memory(
                conversation.conversation_id,
                lead.lead_id,
                f"Outreach via {strategy['channel']} - {strategy['message_type']}",
                "outreach_initiated",
                {"channel": strategy["channel"], "variant_id": variant.variant_id if variant else None}
            )
            
            return {
                "lead_id": context.lead_id,
                "conversation_id": conversation.conversation_id,
                "strategy": strategy,
                "variant_used": variant.variant_id if variant else None,
                "outreach_result": outreach_result,
                "next_followup": strategy.get("next_followup")
            }
    
    async def _get_lead_data(self, session, lead_id: str) -> Optional[Lead]:
        """Get comprehensive lead data."""
        query = select(Lead).where(Lead.lead_id == lead_id)
        result = await session.execute(query)
        return result.scalar_one_or_none()
    
    async def _get_or_create_conversation(self, session, lead_id: str) -> Conversation:
        """Get existing conversation or create new one."""
        # Check for active conversation
        query = select(Conversation).where(
            and_(Conversation.lead_id == lead_id, Conversation.status == "active")
        )
        result = await session.execute(query)
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            # Create new conversation
            conversation = Conversation(
                conversation_id=f"C{datetime.now().strftime('%Y%m%d%H%M%S')}{lead_id[-3:]}",
                lead_id=lead_id,
                opened_at=datetime.now(),
                last_event_at=datetime.now(),
                status="active"
            )
            session.add(conversation)
            await session.commit()
        
        return conversation
    
    async def _determine_outreach_strategy(self, lead: Lead, context: AgentContext) -> Dict[str, Any]:
        """Determine optimal outreach strategy based on lead profile."""
        # Get lead preferences and history
        long_term_memory = await self.get_long_term_memory(lead.lead_id)
        
        # Determine primary channel
        primary_channel = lead.preferred_channel
        
        # Get channel effectiveness for this lead profile
        channel_score = self._calculate_channel_effectiveness(lead, primary_channel)
        
        # Determine message type based on triage category
        message_type = self._determine_message_type(lead.triage_category, lead.persona)
        
        # Calculate timing
        optimal_timing = self._calculate_optimal_timing(lead, long_term_memory)
        
        # Determine sequence length
        sequence_length = self._determine_sequence_length(lead.triage_category, lead.lead_score)
        
        return {
            "channel": primary_channel,
            "channel_score": channel_score,
            "message_type": message_type,
            "timing": optimal_timing,
            "sequence_length": sequence_length,
            "personalization_level": self._get_personalization_level(lead),
            "next_followup": optimal_timing + timedelta(days=2)
        }
    
    def _calculate_channel_effectiveness(self, lead: Lead, channel: str) -> float:
        """Calculate effectiveness score for channel based on lead profile."""
        base_score = self.channel_priorities[channel]["effectiveness"]
        
        # Adjust based on persona
        if lead.persona == "Founder" and channel == "Call":
            base_score += 0.2
        elif lead.persona == "Marketing Manager" and channel == "Email":
            base_score += 0.1
        elif lead.persona == "Engineer" and channel in ["Email", "Web"]:
            base_score += 0.1
        
        # Adjust based on company size
        if lead.company_size in ["1001-5000", "5000+"] and channel == "Call":
            base_score += 0.15
        elif lead.company_size in ["1-10", "11-50"] and channel in ["Email", "SMS"]:
            base_score += 0.1
        
        # Adjust based on region
        if lead.region == "US" and channel == "Call":
            base_score += 0.1
        elif lead.region in ["EU", "APAC"] and channel == "Email":
            base_score += 0.05
        
        return min(1.0, base_score)
    
    def _determine_message_type(self, triage_category: str, persona: str) -> str:
        """Determine message type based on lead characteristics."""
        if triage_category == "Campaign Qualified":
            if persona == "Founder":
                return "executive_pitch"
            elif persona == "CMO":
                return "marketing_focused"
            else:
                return "value_proposition"
        elif triage_category == "General Inquiry":
            return "educational_content"
        else:  # Cold Lead
            return "awareness_building"
    
    def _calculate_optimal_timing(self, lead: Lead, long_term_memory: Optional[Dict]) -> datetime:
        """Calculate optimal timing for outreach."""
        base_time = datetime.now()
        
        # Adjust based on region (timezone considerations)
        if lead.region == "US":
            # Send during business hours EST
            target_hour = 10  # 10 AM EST
        elif lead.region == "EU":
            # Send during business hours CET
            target_hour = 9   # 9 AM CET
        elif lead.region == "APAC":
            # Send during business hours JST
            target_hour = 9   # 9 AM JST
        else:
            target_hour = 10  # Default
        
        # Check if we have preference data
        if long_term_memory and "preferences" in long_term_memory:
            prefs = long_term_memory["preferences"]
            if "contact_time" in prefs:
                target_hour = prefs["contact_time"]
        
        # Calculate next optimal time
        next_time = base_time.replace(hour=target_hour, minute=0, second=0, microsecond=0)
        if next_time <= base_time:
            next_time += timedelta(days=1)
        
        return next_time
    
    def _determine_sequence_length(self, triage_category: str, lead_score: int) -> int:
        """Determine outreach sequence length."""
        if triage_category == "Campaign Qualified" or lead_score >= 80:
            return 5  # Intensive follow-up
        elif triage_category == "General Inquiry" or lead_score >= 60:
            return 3  # Standard follow-up
        else:
            return 2  # Light touch
    
    def _get_personalization_level(self, lead: Lead) -> str:
        """Determine level of personalization needed."""
        if lead.company_size in ["1001-5000", "5000+"] and lead.persona in ["Founder", "CMO"]:
            return "high"
        elif lead.lead_score >= 70:
            return "medium"
        else:
            return "standard"
    
    async def _select_ab_variant(self, session, campaign_id: str, channel: str) -> Optional[ABVariant]:
        """Select A/B variant for the campaign and channel."""
        query = select(ABVariant).where(
            and_(ABVariant.campaign_id == campaign_id, ABVariant.channel == channel)
        )
        result = await session.execute(query)
        variants = result.scalars().all()
        
        if not variants:
            return None
        
        # Simple round-robin selection (in production, would use more sophisticated logic)
        import random
        return random.choice(variants)
    
    async def _execute_outreach(self, session, lead: Lead, strategy: Dict[str, Any], 
                              variant: Optional[ABVariant]) -> Dict[str, Any]:
        """Execute the actual outreach."""
        # Create interaction record
        interaction = Interaction(
            interaction_id=f"INT{datetime.now().strftime('%Y%m%d%H%M%S')}{lead.lead_id[-3:]}",
            conversation_id=strategy.get("conversation_id"),
            lead_id=lead.lead_id,
            campaign_id=lead.campaign_id,
            timestamp=datetime.now(),
            channel=strategy["channel"],
            event_type=f"{strategy['message_type']}_sent",
            agent_id=self.agent_id,
            variant_id=variant.variant_id if variant else None,
            outcome="pending",
            metadata_json={
                "strategy": strategy,
                "personalization_level": strategy["personalization_level"]
            }
        )
        session.add(interaction)
        await session.commit()
        
        # Simulate outreach execution (in production, would integrate with actual channels)
        return {
            "interaction_id": interaction.interaction_id,
            "status": "sent",
            "channel": strategy["channel"],
            "timestamp": interaction.timestamp,
            "expected_response_time": strategy["timing"] + timedelta(hours=24)
        }
    
    async def should_handoff(self, context: AgentContext) -> tuple[bool, AgentType, str]:
        """Determine if handoff is needed."""
        # Check if lead needs optimization
        if context.metadata:
            lead_score = context.metadata.get("lead_score", 0)
            engagement_count = context.metadata.get("engagement_count", 0)
            
            # High-value leads with multiple engagements might need optimization
            if lead_score >= 80 and engagement_count >= 3:
                return True, AgentType.OPTIMIZER, "high_value_optimization"
            
            # Leads with poor engagement might need strategy optimization
            if engagement_count >= 5 and context.metadata.get("response_rate", 0) < 0.1:
                return True, AgentType.OPTIMIZER, "poor_engagement"
        
        return False, AgentType.ENGAGEMENT, "continue_engagement"
    
    async def analyze_engagement_performance(self) -> Dict[str, Any]:
        """Analyze engagement performance across channels and strategies."""
        async with AsyncSessionLocal() as session:
            # Get interaction statistics
            query = select(Interaction.channel, Interaction.outcome).where(
                Interaction.agent_id == self.agent_id
            )
            result = await session.execute(query)
            interactions = result.all()
            
            # Calculate performance by channel
            channel_stats = {}
            for channel, outcome in interactions:
                if channel not in channel_stats:
                    channel_stats[channel] = {"total": 0, "positive": 0, "negative": 0}
                
                channel_stats[channel]["total"] += 1
                if outcome == "positive":
                    channel_stats[channel]["positive"] += 1
                elif outcome == "negative":
                    channel_stats[channel]["negative"] += 1
            
            # Calculate response rates
            channel_performance = {}
            for channel, stats in channel_stats.items():
                total = stats["total"]
                if total > 0:
                    channel_performance[channel] = {
                        "response_rate": (stats["positive"] + stats["negative"]) / total,
                        "positive_rate": stats["positive"] / total,
                        "total_interactions": total
                    }
            
            return {
                "channel_performance": channel_performance,
                "total_interactions": len(interactions),
                "agent_id": self.agent_id,
                "analysis_timestamp": datetime.now().isoformat()
            }
