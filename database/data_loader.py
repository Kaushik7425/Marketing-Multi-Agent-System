import pandas as pd
import asyncio
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import AsyncSession
from database import AsyncSessionLocal, engine
from database.models import *
from datetime import datetime
import json
import os


class DataLoader:
    """Load CSV data into the database."""
    
    def __init__(self, data_path: str):
        self.data_path = data_path
    
    async def load_all_data(self):
        """Load all CSV files into the database."""
        print("Starting data loading process...")
        
        async with AsyncSessionLocal() as session:
            # Load in dependency order
            await self._load_campaigns(session)
            await self._load_ab_variants(session)
            await self._load_leads(session)
            await self._load_conversations(session)
            await self._load_interactions(session)
            await self._load_agent_actions(session)
            await self._load_campaign_daily(session)
            await self._load_conversions(session)
            await self._load_memory_data(session)
            await self._load_segments(session)
            await self._load_semantic_kg(session)
            await self._load_mcp_data(session)
            await self._load_transport_data(session)
            await self._load_security_data(session)
            
            await session.commit()
        
        print("Data loading completed successfully!")
    
    async def _load_campaigns(self, session: AsyncSession):
        """Load campaigns.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'campaigns.csv'))
        
        for _, row in df.iterrows():
            campaign = Campaign(
                campaign_id=row['campaign_id'],
                name=row['name'],
                objective=row['objective'],
                start_date=pd.to_datetime(row['start_date']),
                end_date=pd.to_datetime(row['end_date']),
                channel_mix=json.loads(row['channel_mix']),
                daily_budget_usd=float(row['daily_budget_usd']),
                total_budget_usd=float(row['total_budget_usd']),
                owner_email=row['owner_email'],
                primary_region=row['primary_region'],
                target_personas=json.loads(row['target_personas']),
                kpi=row['kpi']
            )
            session.add(campaign)
        
        print("Loaded campaigns data")
    
    async def _load_ab_variants(self, session: AsyncSession):
        """Load ab_variants.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'ab_variants.csv'))
        
        for _, row in df.iterrows():
            variant = ABVariant(
                variant_id=row['variant_id'],
                campaign_id=row['campaign_id'],
                channel=row['channel'],
                creative_type=row['creative_type'],
                subject_line=row.get('subject_line'),
                call_to_action=row.get('call_to_action'),
                tone=row.get('tone'),
                length_words=int(row['length_words']) if pd.notna(row['length_words']) else None
            )
            session.add(variant)
        
        print("Loaded A/B variants data")
    
    async def _load_leads(self, session: AsyncSession):
        """Load leads.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'leads.csv'))
        
        for _, row in df.iterrows():
            lead = Lead(
                lead_id=row['lead_id'],
                created_at=pd.to_datetime(row['created_at']),
                last_active_at=pd.to_datetime(row['last_active_at']),
                source=row['source'],
                campaign_id=row['campaign_id'],
                triage_category=row['triage_category'],
                lead_status=row['lead_status'],
                lead_score=int(row['lead_score']),
                company_size=row['company_size'],
                industry=row['industry'],
                persona=row['persona'],
                region=row['region'],
                preferred_channel=row['preferred_channel'],
                gdpr_consent=bool(row['gdpr_consent']),
                email=row['email'],
                phone=row['phone'],
                assigned_engagement_agent=row['assigned_engagement_agent']
            )
            session.add(lead)
        
        print("Loaded leads data")
    
    async def _load_conversations(self, session: AsyncSession):
        """Load conversations.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'conversations.csv'))
        
        for _, row in df.iterrows():
            conversation = Conversation(
                conversation_id=row['conversation_id'],
                lead_id=row['lead_id'],
                opened_at=pd.to_datetime(row['opened_at']),
                last_event_at=pd.to_datetime(row['last_event_at']),
                status=row['status']
            )
            session.add(conversation)
        
        print("Loaded conversations data")
    
    async def _load_interactions(self, session: AsyncSession):
        """Load interactions.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'interactions.csv'))
        
        for _, row in df.iterrows():
            interaction = Interaction(
                interaction_id=row['interaction_id'],
                conversation_id=row['conversation_id'],
                lead_id=row['lead_id'],
                campaign_id=row['campaign_id'],
                timestamp=pd.to_datetime(row['timestamp']),
                channel=row['channel'],
                event_type=row['event_type'],
                agent_id=row['agent_id'],
                variant_id=row.get('variant_id'),
                outcome=row.get('outcome'),
                metadata_json=json.loads(row['metadata_json']) if pd.notna(row['metadata_json']) else None
            )
            session.add(interaction)
        
        print("Loaded interactions data")
    
    async def _load_agent_actions(self, session: AsyncSession):
        """Load agent_actions.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'agent_actions.csv'))
        
        for _, row in df.iterrows():
            action = AgentAction(
                action_id=row['action_id'],
                timestamp=pd.to_datetime(row['timestamp']),
                conversation_id=row['conversation_id'],
                lead_id=row['lead_id'],
                action_type=row['action_type'],
                source_agent=row['source_agent'],
                source_agent_type=row['source_agent_type'],
                dest_agent_type=row['dest_agent_type'],
                handoff_context_json=json.loads(row['handoff_context_json']) if pd.notna(row['handoff_context_json']) else None,
                escalation_reason=row.get('escalation_reason')
            )
            session.add(action)
        
        print("Loaded agent actions data")
    
    async def _load_campaign_daily(self, session: AsyncSession):
        """Load campaign_daily.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'campaign_daily.csv'))
        
        for _, row in df.iterrows():
            daily = CampaignDaily(
                campaign_id=row['campaign_id'],
                date=pd.to_datetime(row['date']),
                impressions=int(row['impressions']),
                clicks=int(row['clicks']),
                ctr=float(row['ctr']),
                leads_created=int(row['leads_created']),
                conversions=int(row['conversions']),
                cost_usd=float(row['cost_usd']),
                revenue_usd=float(row['revenue_usd']),
                cpl_usd=float(row['cpl_usd']),
                roas=float(row['roas'])
            )
            session.add(daily)
        
        print("Loaded campaign daily data")
    
    async def _load_conversions(self, session: AsyncSession):
        """Load conversions.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'conversions.csv'))
        
        for _, row in df.iterrows():
            conversion = Conversion(
                lead_id=row['lead_id'],
                campaign_id=row['campaign_id'],
                converted_at=pd.to_datetime(row['converted_at']),
                conversion_value_usd=float(row['conversion_value_usd']),
                conversion_type=row['conversion_type']
            )
            session.add(conversion)
        
        print("Loaded conversions data")
    
    async def _load_memory_data(self, session: AsyncSession):
        """Load all memory CSV files"""
        # Short-term memory
        df = pd.read_csv(os.path.join(self.data_path, 'memory_short_term.csv'))
        for _, row in df.iterrows():
            memory = MemoryShortTerm(
                conversation_id=row['conversation_id'],
                lead_id=row['lead_id'],
                last_utterance_summary=row.get('last_utterance_summary'),
                active_intent=row.get('active_intent'),
                slots_json=json.loads(row['slots_json']) if pd.notna(row['slots_json']) else None,
                expires_at=pd.to_datetime(row['expires_at'])
            )
            session.add(memory)
        
        # Long-term memory
        df = pd.read_csv(os.path.join(self.data_path, 'memory_long_term.csv'))
        for _, row in df.iterrows():
            memory = MemoryLongTerm(
                lead_id=row['lead_id'],
                region=row.get('region'),
                industry=row.get('industry'),
                rfm_score=float(row['rfm_score']) if pd.notna(row['rfm_score']) else None,
                preferences_json=json.loads(row['preferences_json']) if pd.notna(row['preferences_json']) else None,
                last_updated_at=pd.to_datetime(row['last_updated_at'])
            )
            session.add(memory)
        
        # Episodic memory
        df = pd.read_csv(os.path.join(self.data_path, 'memory_episodic.csv'))
        for _, row in df.iterrows():
            memory = MemoryEpisodic(
                episode_id=row['episode_id'],
                scenario=row['scenario'],
                action_sequence_json=json.loads(row['action_sequence_json']),
                outcome_score=float(row['outcome_score']),
                notes=row.get('notes')
            )
            session.add(memory)
        
        print("Loaded memory data")
    
    async def _load_segments(self, session: AsyncSession):
        """Load segments.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'segments.csv'))
        
        for _, row in df.iterrows():
            segment = Segment(
                segment_id=row['segment_id'],
                name=row['name'],
                rules_json=json.loads(row['rules_json']),
                description=row.get('description')
            )
            session.add(segment)
        
        print("Loaded segments data")
    
    async def _load_semantic_kg(self, session: AsyncSession):
        """Load semantic_kg_triples.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'semantic_kg_triples.csv'))
        
        for _, row in df.iterrows():
            triple = SemanticKGTriple(
                subject=row['subject'],
                predicate=row['predicate'],
                object=row['object'],
                weight=float(row['weight']),
                source=row['source']
            )
            session.add(triple)
        
        print("Loaded semantic KG data")
    
    async def _load_mcp_data(self, session: AsyncSession):
        """Load MCP-related CSV files"""
        # JSON-RPC calls
        df = pd.read_csv(os.path.join(self.data_path, 'mcp_jsonrpc_calls.csv'))
        for _, row in df.iterrows():
            call = MCPJsonRPCCall(
                rpc_id=row['rpc_id'],
                timestamp=pd.to_datetime(row['timestamp']),
                transport=row['transport'],
                method=row['method'],
                params_bytes=int(row['params_bytes']),
                duration_ms=int(row['duration_ms']),
                status_code=int(row['status_code']),
                source_agent_type=row['source_agent_type'],
                target_resource=row['target_resource']
            )
            session.add(call)
        
        # Resource access
        df = pd.read_csv(os.path.join(self.data_path, 'mcp_resource_access.csv'))
        for _, row in df.iterrows():
            access = MCPResourceAccess(
                resource_uri=row['resource_uri'],
                timestamp=pd.to_datetime(row['timestamp']),
                scope=row['scope'],
                operation=row['operation'],
                success=bool(row['success']),
                actor=row['actor']
            )
            session.add(access)
        
        print("Loaded MCP data")
    
    async def _load_transport_data(self, session: AsyncSession):
        """Load transport-related CSV files"""
        # WebSocket sessions
        df = pd.read_csv(os.path.join(self.data_path, 'transport_websocket_sessions.csv'))
        for _, row in df.iterrows():
            session_obj = TransportWebSocketSession(
                session_id=row['session_id'],
                timestamp=pd.to_datetime(row['timestamp']),
                messages_sent=int(row['messages_sent']),
                messages_received=int(row['messages_received']),
                bytes_in=int(row['bytes_in']),
                bytes_out=int(row['bytes_out'])
            )
            session.add(session_obj)
        
        # HTTP requests
        df = pd.read_csv(os.path.join(self.data_path, 'transport_http_requests.csv'))
        for _, row in df.iterrows():
            request = TransportHTTPRequest(
                request_id=row['request_id'],
                timestamp=pd.to_datetime(row['timestamp']),
                method=row['method'],
                status_code=int(row['status_code']),
                bytes_in=int(row['bytes_in']),
                bytes_out=int(row['bytes_out'])
            )
            session.add(request)
        
        print("Loaded transport data")
    
    async def _load_security_data(self, session: AsyncSession):
        """Load security_auth_events.csv"""
        df = pd.read_csv(os.path.join(self.data_path, 'security_auth_events.csv'))
        
        for _, row in df.iterrows():
            event = SecurityAuthEvent(
                event_id=row['event_id'],
                timestamp=pd.to_datetime(row['timestamp']),
                principal=row['principal'],
                auth_mechanism=row['auth_mechanism'],
                scope=row['scope'],
                result=row['result'],
                ip=row['ip']
            )
            session.add(event)
        
        print("Loaded security data")


async def main():
    """Main function to run data loading."""
    data_path = "../marketing_multi_agent_dataset_v1_final"
    loader = DataLoader(data_path)
    await loader.load_all_data()


if __name__ == "__main__":
    asyncio.run(main())
