-- Initialize database with required extensions and initial data

-- Create extensions if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_leads_campaign_id ON leads(campaign_id);
CREATE INDEX IF NOT EXISTS idx_leads_triage_category ON leads(triage_category);
CREATE INDEX IF NOT EXISTS idx_leads_lead_score ON leads(lead_score);
CREATE INDEX IF NOT EXISTS idx_interactions_lead_id ON interactions(lead_id);
CREATE INDEX IF NOT EXISTS idx_interactions_timestamp ON interactions(timestamp);
CREATE INDEX IF NOT EXISTS idx_agent_actions_timestamp ON agent_actions(timestamp);
CREATE INDEX IF NOT EXISTS idx_memory_short_term_expires ON memory_short_term(expires_at);
CREATE INDEX IF NOT EXISTS idx_semantic_kg_subject ON semantic_kg_triples(subject);
CREATE INDEX IF NOT EXISTS idx_semantic_kg_weight ON semantic_kg_triples(weight);

-- Insert initial semantic knowledge
INSERT INTO semantic_kg_triples (subject, predicate, object, weight, source) VALUES
('HealthTech', 'industry_priority', 'high', 0.9, 'system'),
('FinTech', 'industry_priority', 'high', 0.8, 'system'),
('SaaS', 'industry_priority', 'high', 0.8, 'system'),
('Founder', 'persona_priority', 'high', 0.9, 'system'),
('CMO', 'persona_priority', 'high', 0.8, 'system'),
('Email', 'channel_effectiveness', 'medium', 0.7, 'system'),
('Call', 'channel_effectiveness', 'high', 0.9, 'system'),
('SMS', 'channel_effectiveness', 'medium', 0.6, 'system')
ON CONFLICT DO NOTHING;
