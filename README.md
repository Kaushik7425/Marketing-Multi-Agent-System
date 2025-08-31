# Marketing Multi-Agent System

A comprehensive AI-powered marketing automation system with three specialized agents: Lead Triage, Engagement, and Campaign Optimization. Built with FastAPI, PostgreSQL, and MCP (Model Context Protocol) for inter-agent communication.

## System Architecture

### Core Components
- **Lead Triage Agent**: Scores and categorizes leads based on multiple factors
- **Engagement Agent**: Manages multi-channel outreach and A/B testing
- **Optimization Agent**: Analyzes and optimizes campaign performance
- **Memory System**: Short-term, long-term, episodic, and semantic knowledge management
- **MCP Protocol**: JSON-RPC 2.0 communication over HTTP/WebSocket

### Key Features
- **Intelligent Lead Scoring**: 0-100 scoring based on company size, industry, persona, source, and region
- **Multi-Channel Engagement**: Email, SMS, Call, Social, Ads, Web
- **A/B Testing Framework**: Automated variant selection and performance tracking
- **Campaign Optimization**: Real-time KPI monitoring and automatic adjustments
- **Memory Consolidation**: Cross-agent knowledge sharing and pattern recognition
- **Real-time Analytics**: Performance dashboards and reporting

## Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 15+
- Redis 7+
- Docker & Docker Compose (optional)

### Installation

1. **Clone and navigate to the project:**
```bash
cd marketing_agents
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Start with Docker Compose (recommended):**
```bash
docker-compose up -d
```

5. **Or start services manually:**
```bash
# Start PostgreSQL and Redis
# Then run:
python main.py
```

### Load Sample Data

```bash
# Load the marketing dataset
python -m database.data_loader
```

## API Endpoints

### Lead Management
- `POST /leads/{lead_id}/triage` - Trigger lead triage
- `POST /leads/{lead_id}/engage` - Start engagement sequence
- `POST /memory/consolidate/{lead_id}` - Consolidate lead memories

### Campaign Management
- `POST /campaigns/{campaign_id}/optimize` - Optimize campaign
- `GET /analytics/optimization-report/{campaign_id}` - Get optimization report

### Analytics
- `GET /analytics/lead-patterns` - Lead analysis patterns
- `GET /analytics/engagement-performance` - Engagement metrics
- `GET /health` - System health check

### Memory System
- `GET /memory/short-term/{conversation_id}` - Get conversation memory
- `GET /memory/semantic` - Query knowledge graph

## Agent Workflows

### Lead Triage Process
1. **Lead Scoring**: Calculate 0-100 score based on multiple factors
2. **Categorization**: Classify as Campaign Qualified/General Inquiry/Cold Lead
3. **Routing**: Determine next actions and agent handoff
4. **Memory Update**: Store triage results in short-term memory

### Engagement Process
1. **Strategy Selection**: Choose optimal channel and message type
2. **A/B Variant Selection**: Pick best-performing creative variant
3. **Timing Optimization**: Calculate optimal send time by region
4. **Execution**: Send outreach and track interactions
5. **Follow-up Sequencing**: Schedule appropriate follow-up actions

### Optimization Process
1. **Performance Analysis**: Analyze campaign metrics (CTR, CPL, ROAS)
2. **Opportunity Identification**: Find optimization opportunities
3. **Recommendation Generation**: Create actionable recommendations
4. **Auto-execution**: Implement high-priority optimizations
5. **Reporting**: Generate comprehensive optimization reports

## Memory System

### Short-term Memory
- **Purpose**: Conversation context and active intents
- **TTL**: 1 hour (configurable)
- **Storage**: Redis cache + PostgreSQL

### Long-term Memory
- **Purpose**: Lead preferences and RFM scoring
- **Persistence**: Permanent with updates
- **Usage**: Personalization and targeting

### Episodic Memory
- **Purpose**: Successful interaction patterns
- **Structure**: Scenario → Action Sequence → Outcome Score
- **Usage**: Learning from past successes

### Semantic Knowledge Graph
- **Purpose**: Domain knowledge and relationships
- **Format**: Subject → Predicate → Object triples
- **Usage**: Decision making and inference

## MCP Protocol

The system uses Model Context Protocol for inter-agent communication:

### Supported Methods
- `agent.register` - Register agent with system
- `agent.handoff` - Transfer conversation between agents
- `memory.store` - Store memory data
- `memory.retrieve` - Retrieve memory data

### Transport Layers
- **HTTP**: Port 8002 (REST-like requests)
- **WebSocket**: Port 8001 (Real-time communication)

## Configuration

### Environment Variables
```bash
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/marketing_agents

# Redis
REDIS_URL=redis://localhost:6379

# API
API_HOST=0.0.0.0
API_PORT=8000

# MCP
MCP_WEBSOCKET_PORT=8001
MCP_HTTP_PORT=8002
```

### Agent Thresholds
```python
# Lead Triage Scoring Weights
scoring_weights = {
    "company_size": {"5000+": 1.0, "1001-5000": 0.8, ...},
    "industry": {"HealthTech": 0.9, "FinTech": 0.8, ...},
    "persona": {"Founder": 0.9, "CMO": 0.8, ...}
}

# Optimization Thresholds
optimization_thresholds = {
    "min_ctr": 0.02,      # 2% CTR minimum
    "max_cpl": 50.0,      # $50 max cost per lead
    "min_roas": 2.0,      # 2:1 minimum ROAS
}
```

## Monitoring

### Health Checks
- System health: `GET /health`
- Agent status: Check active conversations count
- Memory usage: Cache size monitoring

### Logging
- Structured logging with timestamps
- Agent action tracking
- MCP call monitoring
- Performance metrics

## Dataset Schema

The system works with 20 CSV files covering:
- **Core Data**: Campaigns, leads, interactions, conversions
- **Agent Data**: Actions, handoffs, escalations
- **Memory Data**: Short/long/episodic/semantic memories
- **Transport Data**: MCP calls, WebSocket sessions, HTTP requests
- **Security Data**: Authentication events

## Development

### Adding New Agents
1. Inherit from `BaseAgent`
2. Implement `process_action()` and `should_handoff()`
3. Register with MCP server
4. Add to main.py agents dictionary

### Extending Memory Types
1. Add new model to `database/models.py`
2. Extend `MemoryManager` with new methods
3. Add MCP handlers for new memory type

### Custom Optimization Rules
1. Extend `OptimizationAgent.optimization_thresholds`
2. Add new opportunity types in `_identify_optimization_opportunities()`
3. Implement execution logic in `_execute_optimizations()`

## Production Deployment

### Security
- Change default SECRET_KEY
- Use environment-specific database credentials
- Enable HTTPS for MCP endpoints
- Implement rate limiting

### Scaling
- Use Redis Cluster for memory caching
- PostgreSQL read replicas for analytics
- Load balancer for multiple API instances
- Celery workers for background tasks

### Monitoring
- Prometheus metrics collection
- Grafana dashboards
- Error tracking with Sentry
- Performance monitoring with APM tools

## License

This project is part of the PurpleMerit AI/ML assessment framework.
