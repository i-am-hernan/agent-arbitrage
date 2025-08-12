# Agent Arbitrage - LangChain AI Agent Network

A production-ready scaffold for building AI agent networks that identify arbitrage opportunities and automate software development workflows using LangChain, LangGraph, and FastAPI.

## Overview

This system uses LangChain agents with human-in-the-loop (HITL) gates to:

1. **🔍 Scout** for arbitrage opportunities across platforms
2. **📋 Generate PRDs** with comprehensive product requirements  
3. **🏗️ Design Architecture** with technical specifications
4. **⚙️ Build & Deploy** complete software solutions

## Architecture

### Core Components

- **FastAPI Backend**: RESTful API for opportunity ingestion and artifact management
- **LangGraph Workflows**: Multi-agent pipelines with HITL approval gates
- **SQLModel Database**: Zero-setup SQLite persistence for opportunities and artifacts
- **CLI Interface**: Terminal-based workflow management with Rich/Typer
- **LangChain Integration**: Pluggable LLM providers with fallback stubs

### Human-in-the-Loop Gates

The system pauses at key decision points for human approval:

```
Scout → Gate → PRD → Gate → Architecture → Gate → Implementation
        ↓       ↓        ↓         ↓
    [Approve] [Approve] [Approve] [Deploy]
    [Revise]  [Revise]  [Revise] 
    [Drop]    [Drop]    [Drop]
```

## Quick Start

1. **Install dependencies**:
   ```bash
   poetry install
   # or
   pip install fastapi uvicorn sqlmodel python-dotenv langchain langgraph pydantic typer rich httpx
   ```

2. **Set up environment** (optional):
   ```bash
   cp .env.example .env
   # Add OPENAI_API_KEY for real LLMs, or leave empty for stubs
   ```

3. **Start the API**:
   ```bash
   uvicorn apps.api.main:app --reload --port 8000
   ```

4. **Ingest an opportunity**:
   ```bash
   python apps/cli/cli.py ingest --title "Build AI trading bot" --description "Automate crypto trading strategies"
   ```

5. **Run the agent pipeline**:
   ```bash
   python apps/cli/cli.py run --project-id 1
   ```

6. **Review and approve gates**:
   ```bash
   python apps/cli/cli.py review --project-id 1
   ```

## Project Structure

```
.
├─ apps/
│  ├─ api/           # FastAPI backend
│  │  ├─ main.py     # Application entry point
│  │  ├─ database.py # SQLModel database setup
│  │  ├─ models.py   # Data models (Opportunity, Artifact, PendingGate)
│  │  └─ routes.py   # API endpoints and persistence logic
│  ├─ orchestrator/  # LangGraph agent workflows
│  │  ├─ graph.py    # Workflow state machine and gates
│  │  ├─ nodes.py    # Individual agent implementations
│  │  └─ schemas.py  # Pydantic schemas for structured outputs
│  └─ cli/           # Terminal interface
│     └─ cli.py      # Rich/Typer CLI for HITL workflows
├─ .env.example      # Environment configuration template
├─ pyproject.toml    # Poetry dependencies and project config
└─ README.md         # This file
```

## Agents & Workflows

### Scout Agent
- **Purpose**: Identify arbitrage opportunities from various sources
- **Tools**: Web scraping, API integration, market analysis
- **Output**: Opportunity records with fit/ROI scores
- **Gate**: Human validation of opportunity selection

### PRD Agent  
- **Purpose**: Generate comprehensive Product Requirements Documents
- **Input**: Validated opportunity data
- **Output**: Structured PRD with user stories, acceptance tests, constraints
- **Gate**: Product manager approval before architecture phase

### Architecture Agent
- **Purpose**: Design system architecture and technical specifications
- **Input**: Approved PRD
- **Output**: Architecture spec with Mermaid diagrams, OpenAPI schemas, tech stack
- **Gate**: Technical review and architecture approval

## Memory & Persistence

The system includes built-in memory management:

- **SQLite Database**: Stores opportunities, artifacts, and gate states
- **Artifact Versioning**: Tracks changes and diffs between revisions
- **Execution History**: Complete audit trail of agent decisions
- **LangChain Memory**: Configurable conversation and tool memory

## Tooling & Extensions

### Built-in Tools
- Web scraping and content extraction
- API clients for freelancing platforms
- Market research and competitive analysis
- Code generation and file management

### Adding Custom Tools
```python
from langchain.tools import BaseTool

class CustomArbitrageTool(BaseTool):
    name = "custom_arbitrage_scanner"
    description = "Scans for arbitrage opportunities in specified markets"
    
    def _run(self, market: str) -> str:
        # Custom tool implementation
        return f"Found {len(opportunities)} opportunities in {market}"

# Register with agent
agent.tools.append(CustomArbitrageTool())
```

## Configuration

### Environment Variables
```bash
# LLM Configuration
OPENAI_API_KEY=your_openai_key_here
MODEL_NAME=gpt-4o-mini

# Database
DATABASE_URL=sqlite:///./arbitrage.db

# API Settings  
API_HOST=127.0.0.1
API_PORT=8000
```

### LangChain Setup
- Supports OpenAI, Anthropic, local models
- Fallback to stubs when no API key provided
- Configurable temperature, max tokens, timeouts

## Scaling & Production

### Adding New Agents
1. Create agent class in `apps/orchestrator/nodes.py`
2. Define input/output schemas in `schemas.py`
3. Add to workflow graph in `graph.py`
4. Include HITL gates as needed

### Production Deployment
- Replace SQLite with PostgreSQL
- Add Redis for caching and queues
- Implement Temporal for durable workflows
- Add monitoring with Langfuse/LangSmith

### Integration Options
- **Slack**: Add approval buttons for gates
- **Discord**: Bot integration for team workflows  
- **Web UI**: React dashboard for visual pipeline management
- **GitHub**: Automated PR creation and deployment

## Example Output

After running the complete pipeline:

```json
{
  "opportunity": {
    "title": "Build AI trading bot",
    "fit_score": 0.85,
    "roi_score": 0.92,
    "budget_range": [5000, 15000]
  },
  "prd": {
    "title": "CryptoBot Pro - Automated Trading Platform",
    "mvp_scope": ["Portfolio tracking", "Strategy backtesting", "Live trading"],
    "acceptance_tests": [...]
  },
  "architecture": {
    "summary": "Microservices architecture with FastAPI, WebSocket feeds, Redis cache",
    "tech_stack": ["FastAPI", "WebSocket", "Redis", "PostgreSQL"],
    "openapi_spec": "..."
  }
}
```

## Contributing

This scaffold is designed for extension and customization:

1. **Fork** and customize for your specific arbitrage domain
2. **Add agents** for specialized tasks (QA, DevOps, Marketing)
3. **Integrate tools** for your target platforms and markets
4. **Enhance gates** with custom approval workflows
5. **Share tools** and agent patterns with the community

## License

MIT License - Build amazing agent networks and scale your arbitrage operations!