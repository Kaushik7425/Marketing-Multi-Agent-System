import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from mcp import MCPClient
from database import AsyncSessionLocal
from database.models import AgentAction, MemoryShortTerm, MemoryLongTerm, MemoryEpisodic

logger = logging.getLogger(__name__)


class AgentType(Enum):
    LEAD_TRIAGE = "LeadTriage"
    ENGAGEMENT = "Engagement"
    OPTIMIZER = "Optimizer"
    MANAGER = "Manager"


class ActionType(Enum):
    TRIAGE = "triage"
    OUTREACH = "outreach"
    OPTIMIZE = "optimize"
    HANDOFF = "handoff"
    ESCALATE = "escalate"
    UPDATE_SEGMENT = "update_segment"
    PAUSE_CAMPAIGN = "pause_campaign"


@dataclass
class AgentContext:
    """Context passed between agents during handoffs."""
    lead_id: str
    conversation_id: str
    summary: str
    confidence: float
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "lead_id": self.lead_id,
            "conversation_id": self.conversation_id,
            "summary": self.summary,
            "confidence": self.confidence,
            "metadata": self.metadata or {}
        }


class BaseAgent(ABC):
    """Base class for all marketing agents."""
    
    def __init__(self, agent_id: str, agent_type: AgentType, mcp_client: MCPClient = None):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.mcp_client = mcp_client or MCPClient()
        self.active_conversations: Dict[str, AgentContext] = {}
        self.memory_cache: Dict[str, Any] = {}
    
    @abstractmethod
    async def process_action(self, action_type: ActionType, context: AgentContext) -> Dict[str, Any]:
        """Process an action with given context."""
        pass
    
    @abstractmethod
    async def should_handoff(self, context: AgentContext) -> tuple[bool, AgentType, str]:
        """Determine if handoff is needed. Returns (should_handoff, target_agent_type, reason)."""
        pass
    
    async def execute_action(self, action_type: ActionType, context: AgentContext) -> Dict[str, Any]:
        """Execute an action and log it."""
        start_time = datetime.now()
        
        try:
            # Process the action
            result = await self.process_action(action_type, context)
            
            # Log the action
            await self._log_action(action_type, context, result)
            
            # Check if handoff is needed
            should_handoff, target_agent, reason = await self.should_handoff(context)
            
            if should_handoff:
                await self.handoff_to_agent(target_agent, context, reason)
            
            return result
            
        except Exception as e:
            logger.error(f"Error executing action {action_type} for agent {self.agent_id}: {e}")
            raise
    
    async def handoff_to_agent(self, target_agent_type: AgentType, context: AgentContext, reason: str = "none"):
        """Hand off conversation to another agent."""
        try:
            # Call the target agent via MCP
            handoff_data = {
                "source_agent": self.agent_id,
                "source_agent_type": self.agent_type.value,
                "target_agent_type": target_agent_type.value,
                "context": context.to_dict(),
                "reason": reason
            }
            
            result = await self.mcp_client.call_method("agent.handoff", handoff_data)
            
            # Log the handoff
            await self._log_action(ActionType.HANDOFF, context, {
                "target_agent_type": target_agent_type.value,
                "reason": reason
            })
            
            # Remove from active conversations
            if context.conversation_id in self.active_conversations:
                del self.active_conversations[context.conversation_id]
            
            logger.info(f"Handed off conversation {context.conversation_id} to {target_agent_type.value}")
            return result
            
        except Exception as e:
            logger.error(f"Error during handoff: {e}")
            raise
    
    async def escalate(self, context: AgentContext, escalation_reason: str):
        """Escalate to manager."""
        await self.handoff_to_agent(AgentType.MANAGER, context, escalation_reason)
        
        await self._log_action(ActionType.ESCALATE, context, {
            "escalation_reason": escalation_reason
        })
    
    async def _log_action(self, action_type: ActionType, context: AgentContext, result: Dict[str, Any]):
        """Log agent action to database."""
        async with AsyncSessionLocal() as session:
            action = AgentAction(
                action_id=f"ACT{datetime.now().strftime('%Y%m%d%H%M%S')}{self.agent_id}",
                timestamp=datetime.now(),
                conversation_id=context.conversation_id,
                lead_id=context.lead_id,
                action_type=action_type.value,
                source_agent=self.agent_id,
                source_agent_type=self.agent_type.value,
                dest_agent_type=result.get("target_agent_type", self.agent_type.value),
                handoff_context_json=context.to_dict(),
                escalation_reason=result.get("escalation_reason", "none")
            )
            session.add(action)
            await session.commit()
    
    async def get_short_term_memory(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve short-term memory for conversation."""
        if conversation_id in self.memory_cache:
            return self.memory_cache[conversation_id]
        
        async with AsyncSessionLocal() as session:
            memory = await session.get(MemoryShortTerm, conversation_id)
            if memory and memory.expires_at > datetime.now():
                memory_data = {
                    "last_utterance_summary": memory.last_utterance_summary,
                    "active_intent": memory.active_intent,
                    "slots": memory.slots_json
                }
                self.memory_cache[conversation_id] = memory_data
                return memory_data
        return None
    
    async def update_short_term_memory(self, conversation_id: str, lead_id: str, 
                                     utterance_summary: str, intent: str, slots: Dict[str, Any]):
        """Update short-term memory."""
        async with AsyncSessionLocal() as session:
            memory = MemoryShortTerm(
                conversation_id=conversation_id,
                lead_id=lead_id,
                last_utterance_summary=utterance_summary,
                active_intent=intent,
                slots_json=slots,
                expires_at=datetime.now() + timedelta(hours=1)
            )
            session.merge(memory)
            await session.commit()
            
            # Update cache
            self.memory_cache[conversation_id] = {
                "last_utterance_summary": utterance_summary,
                "active_intent": intent,
                "slots": slots
            }
    
    async def get_long_term_memory(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve long-term memory for lead."""
        async with AsyncSessionLocal() as session:
            memory = await session.get(MemoryLongTerm, lead_id)
            if memory:
                return {
                    "region": memory.region,
                    "industry": memory.industry,
                    "rfm_score": memory.rfm_score,
                    "preferences": memory.preferences_json
                }
        return None
    
    async def get_episodic_memories(self, scenario: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Retrieve relevant episodic memories."""
        async with AsyncSessionLocal() as session:
            from sqlalchemy import select
            
            query = select(MemoryEpisodic).where(
                MemoryEpisodic.scenario == scenario
            ).order_by(MemoryEpisodic.outcome_score.desc()).limit(limit)
            
            result = await session.execute(query)
            memories = result.scalars().all()
            
            return [
                {
                    "episode_id": memory.episode_id,
                    "scenario": memory.scenario,
                    "action_sequence": memory.action_sequence_json,
                    "outcome_score": memory.outcome_score,
                    "notes": memory.notes
                }
                for memory in memories
            ]
    
    async def store_episodic_memory(self, scenario: str, action_sequence: List[Dict], 
                                  outcome_score: float, notes: str = ""):
        """Store successful interaction pattern."""
        async with AsyncSessionLocal() as session:
            episode_id = f"EP{datetime.now().strftime('%Y%m%d%H%M%S')}{self.agent_id}"
            
            memory = MemoryEpisodic(
                episode_id=episode_id,
                scenario=scenario,
                action_sequence_json=action_sequence,
                outcome_score=outcome_score,
                notes=notes
            )
            session.add(memory)
            await session.commit()
    
    async def start(self):
        """Start the agent."""
        logger.info(f"Starting agent {self.agent_id} ({self.agent_type.value})")
        # Register with MCP server
        await self.mcp_client.call_method("agent.register", {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type.value
        })
    
    async def stop(self):
        """Stop the agent."""
        logger.info(f"Stopping agent {self.agent_id}")
        await self.mcp_client.close()
