import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import json

from database import AsyncSessionLocal
from database.models import (
    MemoryShortTerm, MemoryLongTerm, MemoryEpisodic, 
    SemanticKGTriple, Lead, Interaction
)
from sqlalchemy import select, and_, or_, func

logger = logging.getLogger(__name__)


@dataclass
class MemoryQuery:
    """Structure for memory queries."""
    lead_id: Optional[str] = None
    conversation_id: Optional[str] = None
    scenario: Optional[str] = None
    subject: Optional[str] = None
    predicate: Optional[str] = None
    limit: int = 10


class MemoryManager:
    """Centralized memory management for the multi-agent system."""
    
    def __init__(self):
        self.short_term_cache: Dict[str, Dict[str, Any]] = {}
        self.long_term_cache: Dict[str, Dict[str, Any]] = {}
        self.semantic_cache: Dict[str, List[Dict[str, Any]]] = {}
    
    # Short-term Memory Management
    async def store_short_term_memory(self, conversation_id: str, lead_id: str,
                                    utterance_summary: str, intent: str, 
                                    slots: Dict[str, Any], ttl_hours: int = 1) -> bool:
        """Store short-term memory with TTL."""
        try:
            async with AsyncSessionLocal() as session:
                expires_at = datetime.now() + timedelta(hours=ttl_hours)
                
                memory = MemoryShortTerm(
                    conversation_id=conversation_id,
                    lead_id=lead_id,
                    last_utterance_summary=utterance_summary,
                    active_intent=intent,
                    slots_json=slots,
                    expires_at=expires_at
                )
                
                # Use merge to handle updates
                session.merge(memory)
                await session.commit()
                
                # Update cache
                self.short_term_cache[conversation_id] = {
                    "lead_id": lead_id,
                    "utterance_summary": utterance_summary,
                    "intent": intent,
                    "slots": slots,
                    "expires_at": expires_at
                }
                
                logger.info(f"Stored short-term memory for conversation {conversation_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error storing short-term memory: {e}")
            return False
    
    async def get_short_term_memory(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve short-term memory for conversation."""
        # Check cache first
        if conversation_id in self.short_term_cache:
            cached = self.short_term_cache[conversation_id]
            if cached["expires_at"] > datetime.now():
                return cached
            else:
                # Remove expired cache entry
                del self.short_term_cache[conversation_id]
        
        # Query database
        try:
            async with AsyncSessionLocal() as session:
                query = select(MemoryShortTerm).where(
                    and_(
                        MemoryShortTerm.conversation_id == conversation_id,
                        MemoryShortTerm.expires_at > datetime.now()
                    )
                )
                result = await session.execute(query)
                memory = result.scalar_one_or_none()
                
                if memory:
                    memory_data = {
                        "lead_id": memory.lead_id,
                        "utterance_summary": memory.last_utterance_summary,
                        "intent": memory.active_intent,
                        "slots": memory.slots_json,
                        "expires_at": memory.expires_at
                    }
                    
                    # Update cache
                    self.short_term_cache[conversation_id] = memory_data
                    return memory_data
                
        except Exception as e:
            logger.error(f"Error retrieving short-term memory: {e}")
        
        return None
    
    async def cleanup_expired_short_term_memory(self):
        """Clean up expired short-term memory entries."""
        try:
            async with AsyncSessionLocal() as session:
                # Delete expired entries
                from sqlalchemy import delete
                
                delete_query = delete(MemoryShortTerm).where(
                    MemoryShortTerm.expires_at <= datetime.now()
                )
                await session.execute(delete_query)
                await session.commit()
                
                # Clean cache
                expired_keys = [
                    key for key, value in self.short_term_cache.items()
                    if value["expires_at"] <= datetime.now()
                ]
                for key in expired_keys:
                    del self.short_term_cache[key]
                
                logger.info(f"Cleaned up {len(expired_keys)} expired short-term memory entries")
                
        except Exception as e:
            logger.error(f"Error cleaning up short-term memory: {e}")
    
    # Long-term Memory Management
    async def store_long_term_memory(self, lead_id: str, region: str = None,
                                   industry: str = None, rfm_score: float = None,
                                   preferences: Dict[str, Any] = None) -> bool:
        """Store or update long-term memory for a lead."""
        try:
            async with AsyncSessionLocal() as session:
                # Check if memory exists
                query = select(MemoryLongTerm).where(MemoryLongTerm.lead_id == lead_id)
                result = await session.execute(query)
                memory = result.scalar_one_or_none()
                
                if memory:
                    # Update existing
                    if region is not None:
                        memory.region = region
                    if industry is not None:
                        memory.industry = industry
                    if rfm_score is not None:
                        memory.rfm_score = rfm_score
                    if preferences is not None:
                        memory.preferences_json = preferences
                    memory.last_updated_at = datetime.now()
                else:
                    # Create new
                    memory = MemoryLongTerm(
                        lead_id=lead_id,
                        region=region,
                        industry=industry,
                        rfm_score=rfm_score,
                        preferences_json=preferences or {},
                        last_updated_at=datetime.now()
                    )
                    session.add(memory)
                
                await session.commit()
                
                # Update cache
                self.long_term_cache[lead_id] = {
                    "region": memory.region,
                    "industry": memory.industry,
                    "rfm_score": memory.rfm_score,
                    "preferences": memory.preferences_json,
                    "last_updated": memory.last_updated_at
                }
                
                logger.info(f"Stored long-term memory for lead {lead_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error storing long-term memory: {e}")
            return False
    
    async def get_long_term_memory(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve long-term memory for a lead."""
        # Check cache first
        if lead_id in self.long_term_cache:
            return self.long_term_cache[lead_id]
        
        try:
            async with AsyncSessionLocal() as session:
                query = select(MemoryLongTerm).where(MemoryLongTerm.lead_id == lead_id)
                result = await session.execute(query)
                memory = result.scalar_one_or_none()
                
                if memory:
                    memory_data = {
                        "region": memory.region,
                        "industry": memory.industry,
                        "rfm_score": memory.rfm_score,
                        "preferences": memory.preferences_json,
                        "last_updated": memory.last_updated_at
                    }
                    
                    # Update cache
                    self.long_term_cache[lead_id] = memory_data
                    return memory_data
                
        except Exception as e:
            logger.error(f"Error retrieving long-term memory: {e}")
        
        return None
    
    # Episodic Memory Management
    async def store_episodic_memory(self, scenario: str, action_sequence: List[Dict[str, Any]],
                                  outcome_score: float, notes: str = "") -> str:
        """Store episodic memory of successful interactions."""
        try:
            episode_id = f"EP{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            async with AsyncSessionLocal() as session:
                memory = MemoryEpisodic(
                    episode_id=episode_id,
                    scenario=scenario,
                    action_sequence_json=action_sequence,
                    outcome_score=outcome_score,
                    notes=notes
                )
                session.add(memory)
                await session.commit()
                
                logger.info(f"Stored episodic memory {episode_id} for scenario {scenario}")
                return episode_id
                
        except Exception as e:
            logger.error(f"Error storing episodic memory: {e}")
            return ""
    
    async def get_episodic_memories(self, scenario: str = None, min_score: float = 0.0,
                                  limit: int = 10) -> List[Dict[str, Any]]:
        """Retrieve episodic memories by scenario and score."""
        try:
            async with AsyncSessionLocal() as session:
                query = select(MemoryEpisodic).where(
                    MemoryEpisodic.outcome_score >= min_score
                )
                
                if scenario:
                    query = query.where(MemoryEpisodic.scenario == scenario)
                
                query = query.order_by(MemoryEpisodic.outcome_score.desc()).limit(limit)
                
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
                
        except Exception as e:
            logger.error(f"Error retrieving episodic memories: {e}")
            return []
    
    # Semantic Knowledge Graph Management
    async def store_semantic_triple(self, subject: str, predicate: str, object_val: str,
                                  weight: float = 1.0, source: str = "system") -> bool:
        """Store semantic knowledge graph triple."""
        try:
            async with AsyncSessionLocal() as session:
                triple = SemanticKGTriple(
                    subject=subject,
                    predicate=predicate,
                    object=object_val,
                    weight=weight,
                    source=source
                )
                session.add(triple)
                await session.commit()
                
                logger.info(f"Stored semantic triple: {subject} -> {predicate} -> {object_val}")
                return True
                
        except Exception as e:
            logger.error(f"Error storing semantic triple: {e}")
            return False
    
    async def query_semantic_knowledge(self, subject: str = None, predicate: str = None,
                                     object_val: str = None, min_weight: float = 0.0,
                                     limit: int = 50) -> List[Dict[str, Any]]:
        """Query semantic knowledge graph."""
        try:
            async with AsyncSessionLocal() as session:
                query = select(SemanticKGTriple).where(
                    SemanticKGTriple.weight >= min_weight
                )
                
                if subject:
                    query = query.where(SemanticKGTriple.subject == subject)
                if predicate:
                    query = query.where(SemanticKGTriple.predicate == predicate)
                if object_val:
                    query = query.where(SemanticKGTriple.object == object_val)
                
                query = query.order_by(SemanticKGTriple.weight.desc()).limit(limit)
                
                result = await session.execute(query)
                triples = result.scalars().all()
                
                return [
                    {
                        "subject": triple.subject,
                        "predicate": triple.predicate,
                        "object": triple.object,
                        "weight": triple.weight,
                        "source": triple.source
                    }
                    for triple in triples
                ]
                
        except Exception as e:
            logger.error(f"Error querying semantic knowledge: {e}")
            return []
    
    # Memory Consolidation
    async def consolidate_memories(self, lead_id: str) -> Dict[str, Any]:
        """Consolidate memories for a lead to extract insights."""
        try:
            # Get all memory types for the lead
            short_term = await self.get_short_term_memory_by_lead(lead_id)
            long_term = await self.get_long_term_memory(lead_id)
            episodic = await self.get_episodic_memories_by_lead(lead_id)
            semantic = await self.get_semantic_knowledge_by_lead(lead_id)
            
            # Analyze patterns
            insights = await self._analyze_memory_patterns(short_term, long_term, episodic, semantic)
            
            # Update long-term memory with insights
            if insights.get("preferences"):
                await self.store_long_term_memory(
                    lead_id=lead_id,
                    preferences=insights["preferences"]
                )
            
            return {
                "lead_id": lead_id,
                "consolidation_timestamp": datetime.now().isoformat(),
                "insights": insights,
                "memory_counts": {
                    "short_term": len(short_term),
                    "episodic": len(episodic),
                    "semantic": len(semantic)
                }
            }
            
        except Exception as e:
            logger.error(f"Error consolidating memories for lead {lead_id}: {e}")
            return {}
    
    async def get_short_term_memory_by_lead(self, lead_id: str) -> List[Dict[str, Any]]:
        """Get all short-term memories for a lead."""
        try:
            async with AsyncSessionLocal() as session:
                query = select(MemoryShortTerm).where(
                    and_(
                        MemoryShortTerm.lead_id == lead_id,
                        MemoryShortTerm.expires_at > datetime.now()
                    )
                )
                result = await session.execute(query)
                memories = result.scalars().all()
                
                return [
                    {
                        "conversation_id": memory.conversation_id,
                        "utterance_summary": memory.last_utterance_summary,
                        "intent": memory.active_intent,
                        "slots": memory.slots_json
                    }
                    for memory in memories
                ]
                
        except Exception as e:
            logger.error(f"Error getting short-term memories for lead: {e}")
            return []
    
    async def get_episodic_memories_by_lead(self, lead_id: str) -> List[Dict[str, Any]]:
        """Get episodic memories related to a lead."""
        # This would require linking episodic memories to leads
        # For now, return general episodic memories
        return await self.get_episodic_memories(limit=20)
    
    async def get_semantic_knowledge_by_lead(self, lead_id: str) -> List[Dict[str, Any]]:
        """Get semantic knowledge related to a lead."""
        # Query for lead-related semantic knowledge
        return await self.query_semantic_knowledge(subject=lead_id, limit=20)
    
    async def _analyze_memory_patterns(self, short_term: List, long_term: Dict,
                                     episodic: List, semantic: List) -> Dict[str, Any]:
        """Analyze memory patterns to extract insights."""
        insights = {}
        
        # Analyze short-term patterns
        if short_term:
            intents = [mem.get("intent") for mem in short_term if mem.get("intent")]
            if intents:
                insights["dominant_intent"] = max(set(intents), key=intents.count)
        
        # Analyze episodic patterns
        if episodic:
            successful_scenarios = [ep["scenario"] for ep in episodic if ep["outcome_score"] > 0.7]
            if successful_scenarios:
                insights["successful_scenarios"] = list(set(successful_scenarios))
        
        # Extract preferences from patterns
        preferences = {}
        if long_term and long_term.get("preferences"):
            preferences.update(long_term["preferences"])
        
        # Add inferred preferences from short-term memory
        if short_term:
            channels = [mem.get("slots", {}).get("channel") for mem in short_term]
            channels = [ch for ch in channels if ch]
            if channels:
                preferences["preferred_channel"] = max(set(channels), key=channels.count)
        
        if preferences:
            insights["preferences"] = preferences
        
        return insights
