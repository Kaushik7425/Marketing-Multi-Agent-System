from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Campaign(Base):
    __tablename__ = "campaigns"
    
    campaign_id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    objective = Column(String, nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    channel_mix = Column(JSON, nullable=False)
    daily_budget_usd = Column(Float, nullable=False)
    total_budget_usd = Column(Float, nullable=False)
    owner_email = Column(String, nullable=False)
    primary_region = Column(String, nullable=False)
    target_personas = Column(JSON, nullable=False)
    kpi = Column(String, nullable=False)
    
    # Relationships
    leads = relationship("Lead", back_populates="campaign")
    ab_variants = relationship("ABVariant", back_populates="campaign")
    daily_metrics = relationship("CampaignDaily", back_populates="campaign")


class ABVariant(Base):
    __tablename__ = "ab_variants"
    
    variant_id = Column(String, primary_key=True)
    campaign_id = Column(String, ForeignKey("campaigns.campaign_id"), nullable=False)
    channel = Column(String, nullable=False)
    creative_type = Column(String, nullable=False)
    subject_line = Column(String)
    call_to_action = Column(String)
    tone = Column(String)
    length_words = Column(Integer)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="ab_variants")


class Lead(Base):
    __tablename__ = "leads"
    
    lead_id = Column(String, primary_key=True)
    created_at = Column(DateTime, nullable=False)
    last_active_at = Column(DateTime, nullable=False)
    source = Column(String, nullable=False)
    campaign_id = Column(String, ForeignKey("campaigns.campaign_id"), nullable=False)
    triage_category = Column(String, nullable=False)
    lead_status = Column(String, nullable=False)
    lead_score = Column(Integer, nullable=False)
    company_size = Column(String, nullable=False)
    industry = Column(String, nullable=False)
    persona = Column(String, nullable=False)
    region = Column(String, nullable=False)
    preferred_channel = Column(String, nullable=False)
    gdpr_consent = Column(Boolean, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    assigned_engagement_agent = Column(String, nullable=False)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="leads")
    conversations = relationship("Conversation", back_populates="lead")
    interactions = relationship("Interaction", back_populates="lead")
    conversions = relationship("Conversion", back_populates="lead")


class Conversation(Base):
    __tablename__ = "conversations"
    
    conversation_id = Column(String, primary_key=True)
    lead_id = Column(String, ForeignKey("leads.lead_id"), nullable=False)
    opened_at = Column(DateTime, nullable=False)
    last_event_at = Column(DateTime, nullable=False)
    status = Column(String, nullable=False)
    
    # Relationships
    lead = relationship("Lead", back_populates="conversations")
    interactions = relationship("Interaction", back_populates="conversation")
    agent_actions = relationship("AgentAction", back_populates="conversation")


class Interaction(Base):
    __tablename__ = "interactions"
    
    interaction_id = Column(String, primary_key=True)
    conversation_id = Column(String, ForeignKey("conversations.conversation_id"), nullable=False)
    lead_id = Column(String, ForeignKey("leads.lead_id"), nullable=False)
    campaign_id = Column(String, ForeignKey("campaigns.campaign_id"), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    channel = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    agent_id = Column(String, nullable=False)
    variant_id = Column(String, ForeignKey("ab_variants.variant_id"))
    outcome = Column(String)
    metadata_json = Column(JSON)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="interactions")
    lead = relationship("Lead", back_populates="interactions")


class AgentAction(Base):
    __tablename__ = "agent_actions"
    
    action_id = Column(String, primary_key=True)
    timestamp = Column(DateTime, nullable=False)
    conversation_id = Column(String, ForeignKey("conversations.conversation_id"), nullable=False)
    lead_id = Column(String, ForeignKey("leads.lead_id"), nullable=False)
    action_type = Column(String, nullable=False)
    source_agent = Column(String, nullable=False)
    source_agent_type = Column(String, nullable=False)
    dest_agent_type = Column(String, nullable=False)
    handoff_context_json = Column(JSON)
    escalation_reason = Column(String)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="agent_actions")


class CampaignDaily(Base):
    __tablename__ = "campaign_daily"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    campaign_id = Column(String, ForeignKey("campaigns.campaign_id"), nullable=False)
    date = Column(DateTime, nullable=False)
    impressions = Column(Integer, nullable=False)
    clicks = Column(Integer, nullable=False)
    ctr = Column(Float, nullable=False)
    leads_created = Column(Integer, nullable=False)
    conversions = Column(Integer, nullable=False)
    cost_usd = Column(Float, nullable=False)
    revenue_usd = Column(Float, nullable=False)
    cpl_usd = Column(Float, nullable=False)
    roas = Column(Float, nullable=False)
    
    # Relationships
    campaign = relationship("Campaign", back_populates="daily_metrics")


class Conversion(Base):
    __tablename__ = "conversions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    lead_id = Column(String, ForeignKey("leads.lead_id"), nullable=False)
    campaign_id = Column(String, ForeignKey("campaigns.campaign_id"), nullable=False)
    converted_at = Column(DateTime, nullable=False)
    conversion_value_usd = Column(Float, nullable=False)
    conversion_type = Column(String, nullable=False)
    
    # Relationships
    lead = relationship("Lead", back_populates="conversions")


# Memory Models
class MemoryShortTerm(Base):
    __tablename__ = "memory_short_term"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(String, ForeignKey("conversations.conversation_id"), nullable=False)
    lead_id = Column(String, ForeignKey("leads.lead_id"), nullable=False)
    last_utterance_summary = Column(Text)
    active_intent = Column(String)
    slots_json = Column(JSON)
    expires_at = Column(DateTime, nullable=False)


class MemoryLongTerm(Base):
    __tablename__ = "memory_long_term"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    lead_id = Column(String, ForeignKey("leads.lead_id"), nullable=False, unique=True)
    region = Column(String)
    industry = Column(String)
    rfm_score = Column(Float)
    preferences_json = Column(JSON)
    last_updated_at = Column(DateTime, nullable=False)


class MemoryEpisodic(Base):
    __tablename__ = "memory_episodic"
    
    episode_id = Column(String, primary_key=True)
    scenario = Column(String, nullable=False)
    action_sequence_json = Column(JSON, nullable=False)
    outcome_score = Column(Float, nullable=False)
    notes = Column(Text)


class SemanticKGTriple(Base):
    __tablename__ = "semantic_kg_triples"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    subject = Column(String, nullable=False)
    predicate = Column(String, nullable=False)
    object = Column(String, nullable=False)
    weight = Column(Float, nullable=False)
    source = Column(String, nullable=False)


class Segment(Base):
    __tablename__ = "segments"
    
    segment_id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    rules_json = Column(JSON, nullable=False)
    description = Column(Text)


# MCP and Transport Models
class MCPJsonRPCCall(Base):
    __tablename__ = "mcp_jsonrpc_calls"
    
    rpc_id = Column(String, primary_key=True)
    timestamp = Column(DateTime, nullable=False)
    transport = Column(String, nullable=False)
    method = Column(String, nullable=False)
    params_bytes = Column(Integer, nullable=False)
    duration_ms = Column(Integer, nullable=False)
    status_code = Column(Integer, nullable=False)
    source_agent_type = Column(String, nullable=False)
    target_resource = Column(String, nullable=False)


class TransportWebSocketSession(Base):
    __tablename__ = "transport_websocket_sessions"
    
    session_id = Column(String, primary_key=True)
    timestamp = Column(DateTime, nullable=False)
    messages_sent = Column(Integer, nullable=False)
    messages_received = Column(Integer, nullable=False)
    bytes_in = Column(Integer, nullable=False)
    bytes_out = Column(Integer, nullable=False)


class TransportHTTPRequest(Base):
    __tablename__ = "transport_http_requests"
    
    request_id = Column(String, primary_key=True)
    timestamp = Column(DateTime, nullable=False)
    method = Column(String, nullable=False)
    status_code = Column(Integer, nullable=False)
    bytes_in = Column(Integer, nullable=False)
    bytes_out = Column(Integer, nullable=False)


class MCPResourceAccess(Base):
    __tablename__ = "mcp_resource_access"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    resource_uri = Column(String, nullable=False)
    timestamp = Column(DateTime, nullable=False)
    scope = Column(String, nullable=False)
    operation = Column(String, nullable=False)
    success = Column(Boolean, nullable=False)
    actor = Column(String, nullable=False)


class SecurityAuthEvent(Base):
    __tablename__ = "security_auth_events"
    
    event_id = Column(String, primary_key=True)
    timestamp = Column(DateTime, nullable=False)
    principal = Column(String, nullable=False)
    auth_mechanism = Column(String, nullable=False)
    scope = Column(String, nullable=False)
    result = Column(String, nullable=False)
    ip = Column(String, nullable=False)
