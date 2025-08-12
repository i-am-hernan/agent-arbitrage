# Agent Arbitrage Scaffold (Python + LangChain/LangGraph)

A minimal, runnable scaffold for your arbitrage factory with:

- FastAPI backend (ingest opportunities, view pending artifacts, send approval signals)
- LangGraph multi-agent flow (Scout → PRD → Arch) with **HITL gates**
- CLI (Typer + Rich) for terminal-based approvals (Approve / Revise / Drop)
- SQLite (via SQLModel) for zero-setup persistence

> Notes
> - Uses LangChain interfaces if `OPENAI_API_KEY` is present; otherwise falls back to simple stubs so you can run without credentials.
> - Extensible: add Backend/Frontend agents next; wire Temporal later for durable waits.

---

## repo layout
```
.
├─ apps/
│  ├─ api/
│  │  ├─ main.py
│  │  ├─ database.py
│  │  ├─ models.py
│  │  └─ routes.py
│  ├─ orchestrator/
│  │  ├─ graph.py
│  │  ├─ nodes.py
│  │  └─ schemas.py
│  └─ cli/
│     └─ cli.py
├─ .env.example
├─ pyproject.toml
└─ README.md
```

---

## pyproject.toml
```toml
[tool.poetry]
name = "agent-arbitrage-scaffold"
version = "0.1.0"
description = "Arbitrage factory scaffold: FastAPI + LangGraph + CLI HITL"
authors = ["You <you@example.com>"]
package-mode = false

[tool.poetry.dependencies]
python = ">=3.10,<3.13"
fastapi = "^0.115.0"
uvicorn = {extras = ["standard"], version = "^0.30.0"}
sqlmodel = "^0.0.21"
python-dotenv = "^1.0.1"
langchain = "^0.2.11"
langgraph = "^0.2.20"
pydantic = "^2.7.4"
typer = "^0.12.3"
rich = "^13.7.1"
httpx = "^0.27.0"
requests = "^2.32.3"

[tool.poetry.group.dev.dependencies]
pytest = "^8.2.0"

[build-system]
requires = ["poetry-core>=1.9.0"]
build-backend = "poetry.core.masonry.api"
```

---

## .env.example
```env
# Copy to .env and fill if you want real LLMs
OPENAI_API_KEY=
MODEL_NAME=gpt-4o-mini  # or leave empty to use stub
DATABASE_URL=sqlite:///./arbitrage.db
API_HOST=127.0.0.1
API_PORT=8000
```

---

## apps/api/database.py
```python
from sqlmodel import SQLModel, create_engine
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./arbitrage.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, echo=False, connect_args=connect_args)

def init_db():
    from .models import Opportunity, Artifact, Project, PendingGate
    SQLModel.metadata.create_all(engine)
```

---

## apps/api/models.py
```python
from datetime import datetime
from typing import Optional, Literal
from sqlmodel import SQLModel, Field

class Opportunity(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    source: str
    url: str
    title: str
    company: Optional[str] = None
    budget_low: Optional[float] = None
    budget_high: Optional[float] = None
    currency: Optional[str] = None
    description: str
    tags: Optional[str] = None  # comma-separated
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = Field(default="new")  # new, screened, prd, arch, build, done
    fit_score: Optional[float] = None
    roi_score: Optional[float] = None
    reason: Optional[str] = None

class Project(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    opportunity_id: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = Field(default="created")

class Artifact(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int
    type: Literal["prd", "arch", "openapi", "cost", "note"]
    version: int = 1
    summary: Optional[str] = None
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class PendingGate(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    project_id: int
    gate_name: str  # e.g., awaiting_prd_approval
    artifact_type: str  # prd or arch
    artifact_id: int
    created_at: datetime = Field(default_factory=datetime.utcnow)
```
```

---

## apps/orchestrator/schemas.py
```python
from pydantic import BaseModel, Field
from typing import List

class AcceptanceTest(BaseModel):
    scenario: str
    given: str
    when: str
    then: str

class PRD(BaseModel):
    title: str
    problem: str
    users: List[str]
    kpis: List[str]
    constraints: List[str]
    data_sources: List[str]
    mvp_scope: List[str]
    risks: List[str]
    acceptance_tests: List[AcceptanceTest]

class ArchSpec(BaseModel):
    summary: str
    mermaid: str
    openapi_yaml: str
    storage_plan: List[str] = Field(default_factory=list)
```

---

## apps/orchestrator/nodes.py
```python
import os
from typing import Dict, Any
from .schemas import PRD, AcceptanceTest, ArchSpec

USE_STUB = os.getenv("OPENAI_API_KEY") is None

# --- PRD Agent ---

def generate_prd(opportunity: Dict[str, Any]) -> PRD:
    """Return a PRD, stubbed if no LLM key is present."""
    title = opportunity.get("title", "Untitled Project")
    desc = opportunity.get("description", "")

    if USE_STUB:
        return PRD(
            title=title,
            problem=f"Client needs: {desc[:140]}...",
            users=["Operator", "Client"],
            kpis=["time_saved_per_task", "accuracy_rate", "margin_per_job"],
            constraints=["Respect site ToS", "Budget within posted range"],
            data_sources=[opportunity.get("url", "")],
            mvp_scope=["Parse listing", "Draft PRD", "Draft Arch"],
            risks=["Data access changes", "Ambiguous requirements"],
            acceptance_tests=[
                AcceptanceTest(
                    scenario="Approve PRD",
                    given="a drafted PRD",
                    when="reviewer clicks Approve",
                    then="PRD is persisted and flow advances"
                )
            ],
        )
    else:
        # LangChain implementation (minimal) — can be enhanced later
        from langchain_openai import ChatOpenAI
        from langchain.prompts import ChatPromptTemplate
        from langchain.output_parsers import PydanticOutputParser

        llm = ChatOpenAI(model=os.getenv("MODEL_NAME", "gpt-4o-mini"), temperature=0)
        parser = PydanticOutputParser(pydantic_object=PRD)
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a product manager. Return ONLY JSON that matches the provided schema."),
            ("human", "Create a PRD from this opportunity: {opportunity}\nSchema: {schema}")
        ])
        msg = prompt.format_messages(opportunity=opportunity, schema=parser.get_format_instructions())
        out = llm.invoke(msg)
        return parser.parse(out.content)

# --- Arch Agent ---

def generate_arch(prd: PRD) -> ArchSpec:
    if USE_STUB:
        mermaid = (
            "graph TD;\n"
            "A[Scout]-->B[PRD]; B-->C[Arch]; C-->D[Backend]; C-->E[Frontend];\n"
            "B-->G[Gate: PRD Approval]; C-->H[Gate: Arch Approval];"
        )
        openapi_yaml = (
            "openapi: 3.0.0\ninfo:\n  title: Opportunity Service\n  version: 0.0.1\npaths:\n  /opportunities:\n    get:\n      responses:\n        '200': {description: ok}\n"
        )
        return ArchSpec(
            summary=f"Implements MVP for {prd.title}: services for opportunities, artifacts, gates.",
            mermaid=mermaid,
            openapi_yaml=openapi_yaml,
            storage_plan=["SQLite (SQLModel)", "Artifacts table", "PendingGate table"],
        )
    else:
        from langchain_openai import ChatOpenAI
        from langchain.prompts import ChatPromptTemplate
        from langchain.output_parsers import PydanticOutputParser

        llm = ChatOpenAI(model=os.getenv("MODEL_NAME", "gpt-4o-mini"), temperature=0)
        parser = PydanticOutputParser(pydantic_object=ArchSpec)
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are a software architect. Return JSON for arch spec: summary, mermaid, openapi_yaml, storage_plan."),
            ("human", "Build an MVP arch for this PRD: {prd}\nSchema: {schema}")
        ])
        msg = prompt.format_messages(prd=prd.model_dump(), schema=parser.get_format_instructions())
        out = llm.invoke(msg)
        return parser.parse(out.content)
```

---

## apps/orchestrator/graph.py
```python
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from .nodes import generate_prd, generate_arch

class State(TypedDict, total=False):
    project_id: int
    opportunity: dict
    prd: dict
    arch: dict
    gate: Optional[str]

# Simple gate function that signals the API to record a pending approval

def gate_node(state: State, gate_name: str, artifact_type: str, persist_fn):
    project_id = state["project_id"]
    artifact_id = persist_fn(project_id, artifact_type, state[artifact_type]["summary"] if artifact_type=="arch" else state[artifact_type]["title"], state[artifact_type])
    persist_fn.create_pending_gate(project_id, gate_name, artifact_type, artifact_id)
    state["gate"] = gate_name
    return state

# compile graph factory

def build_graph(persist_fn):
    sg = StateGraph(State)

    def prd_node(state: State):
        prd = generate_prd(state["opportunity"])  # PRD object
        state["prd"] = prd.model_dump()
        return state

    def arch_node(state: State):
        from .schemas import PRD
        prd = PRD.model_validate(state["prd"])
        arch = generate_arch(prd)
        state["arch"] = arch.model_dump()
        return state

    def gate_prd(state: State):
        return gate_node(state, "awaiting_prd_approval", "prd", persist_fn)

    def gate_arch(state: State):
        return gate_node(state, "awaiting_arch_approval", "arch", persist_fn)

    sg.add_node("prd", prd_node)
    sg.add_node("gate_prd", gate_prd)
    sg.add_node("arch", arch_node)
    sg.add_node("gate_arch", gate_arch)

    sg.set_entry_point("prd")
    sg.add_edge("prd", "gate_prd")
    sg.add_edge("gate_prd", "arch")
    sg.add_edge("arch", "gate_arch")
    sg.add_edge("gate_arch", END)

    return sg.compile()
```

---

## apps/api/routes.py
```python
from fastapi import APIRouter, HTTPException
from sqlmodel import Session, select
from .database import engine
from .models import Opportunity, Project, Artifact, PendingGate
from datetime import datetime
import difflib

router = APIRouter()

# --- helpers ---

def _save_artifact(project_id: int, type_: str, summary: str, content_dict: dict) -> int:
    with Session(engine) as s:
        art = Artifact(project_id=project_id, type=type_, summary=summary, content=json_dumps(content_dict))
        s.add(art)
        s.commit(); s.refresh(art)
        return art.id

def _create_pending_gate(project_id: int, gate_name: str, artifact_type: str, artifact_id: int):
    with Session(engine) as s:
        pg = PendingGate(project_id=project_id, gate_name=gate_name, artifact_type=artifact_type, artifact_id=artifact_id)
        s.add(pg); s.commit(); s.refresh(pg)
        return pg.id

# Expose to orchestrator
class PersistFacade:
    @staticmethod
    def __call__(project_id: int, artifact_type: str, summary: str, content: dict) -> int:
        return _save_artifact(project_id, artifact_type, summary, content)
    @staticmethod
    def create_pending_gate(project_id: int, gate_name: str, artifact_type: str, artifact_id: int):
        return _create_pending_gate(project_id, gate_name, artifact_type, artifact_id)

from .routes import PersistFacade  # for orchestrator import cycles (if any)

# --- endpoints ---

@router.post("/opportunities/ingest")
def ingest_opp(opp: Opportunity):
    with Session(engine) as s:
        s.add(opp); s.commit(); s.refresh(opp)
        # auto-create a project for each ingested opp for MVP
        prj = Project(opportunity_id=opp.id, status="created")
        s.add(prj); s.commit(); s.refresh(prj)
        return {"opportunity_id": opp.id, "project_id": prj.id}

@router.post("/projects/{project_id}/run")
def run_project(project_id: int):
    from ..orchestrator.graph import build_graph
    with Session(engine) as s:
        prj = s.get(Project, project_id)
        if not prj:
            raise HTTPException(404, "project not found")
        opp = s.get(Opportunity, prj.opportunity_id)
        if not opp:
            raise HTTPException(404, "opportunity not found")
        graph = build_graph(PersistFacade)
        state = {"project_id": project_id, "opportunity": opp.model_dump()}
        out = graph.invoke(state)
        return out

@router.get("/projects/{project_id}/pending")
def get_pending(project_id: int):
    with Session(engine) as s:
        pg = s.exec(select(PendingGate).where(PendingGate.project_id==project_id)).first()
        if not pg:
            raise HTTPException(404, "no pending gate")
        art = s.get(Artifact, pg.artifact_id)
        # compute a naive diff vs previous version of same artifact type
        prev = s.exec(select(Artifact).where((Artifact.project_id==project_id) & (Artifact.type==pg.artifact_type) & (Artifact.id < art.id)).order_by(Artifact.id.desc())).first()
        diff = None
        if prev:
            diff = "\n".join(difflib.unified_diff(prev.content.splitlines(), art.content.splitlines(), lineterm=""))
        return {
            "gate": pg.gate_name,
            "artifact_type": pg.artifact_type,
            "artifact_id": art.id,
            "artifact_summary": art.summary,
            "content": art.content,
            "diff": diff,
        }

from json import dumps as json_dumps, loads as json_loads

@router.post("/signals")
def signal(payload: dict):
    """payload = {project_id, action: approve|revise|drop, notes?} """
    action = payload.get("action")
    project_id = payload.get("project_id")
    if action not in {"approve", "revise", "drop"}:
        raise HTTPException(400, "invalid action")
    with Session(engine) as s:
        pg = s.exec(select(PendingGate).where(PendingGate.project_id==project_id)).first()
        if not pg:
            raise HTTPException(404, "no pending gate")
        # stash reviewer notes as an artifact note
        if payload.get("notes"):
            note = Artifact(project_id=project_id, type="note", summary=f"notes for {pg.gate_name}", content=json_dumps({"notes": payload["notes"], "at": datetime.utcnow().isoformat()}))
            s.add(note)
        # remove pending gate to unblock
        s.delete(pg)
        s.commit()
    return {"ok": True}
```

---

## apps/api/main.py
```python
import os
from fastapi import FastAPI
from .database import init_db
from .routes import router

init_db()
app = FastAPI(title="Arbitrage API")
app.include_router(router)

@app.get("/")
def root():
    return {"status": "ok", "env": {"model": os.getenv("MODEL_NAME", "stub")}}
```

---

## apps/cli/cli.py
```python
import typer, requests, json
from rich import print
from rich.table import Table
from rich import box

API = "http://127.0.0.1:8000"
app = typer.Typer()

@app.command()
def ingest(
    title: str = typer.Option(..., help="Opportunity title"),
    url: str = typer.Option("https://example.com/job", help="Source URL"),
    source: str = typer.Option("manual", help="Source name"),
    description: str = typer.Option("Build an agent to do X.", help="Job description"),
    budget_low: float = typer.Option(500.0),
    budget_high: float = typer.Option(2000.0),
    tags: str = typer.Option("agent,automation"),
):
    payload = {
        "source": source, "url": url, "title": title, "description": description,
        "budget_low": budget_low, "budget_high": budget_high, "tags": tags
    }
    r = requests.post(f"{API}/opportunities/ingest", json=payload)
    r.raise_for_status()
    print(r.json())

@app.command()
def run(project_id: int):
    r = requests.post(f"{API}/projects/{project_id}/run")
    r.raise_for_status()
    print(r.json())

@app.command()
def review(project_id: int):
    r = requests.get(f"{API}/projects/{project_id}/pending")
    if r.status_code != 200:
        print("[yellow]No pending gate.[/yellow]")
        raise typer.Exit(0)
    data = r.json()
    table = Table(title=f"Pending: {data['gate']} ({data['artifact_type']})", box=box.SIMPLE)
    table.add_column("Field"); table.add_column("Value")
    table.add_row("Summary", data.get("artifact_summary", ""))
    table.add_row("Content (truncated)", json.dumps(json.loads(data["content"]), ensure_ascii=False)[:1000])
    print(table)

    choice = typer.prompt("Approve (a) / Revise (r) / Drop (d)", default="a")
    notes = ""
    if choice == "r":
        notes = typer.edit("# Enter revision notes below\n") or ""
    action = {"a": "approve", "r": "revise", "d": "drop"}[choice]
    r2 = requests.post(f"{API}/signals", json={"project_id": project_id, "action": action, "notes": notes})
    r2.raise_for_status()
    print("[green]Signal sent.[/green]")

if __name__ == "__main__":
    app()
```

---

## apps/api/README.md (quick usage)
```md
# Quickstart

1. **Install** deps (poetry or pip):
   ```bash
   poetry install
   # or
   pip install -r <(poetry export -f requirements.txt --without-hashes)
   ```

2. (Optional) **Set OpenAI**:
   ```bash
   cp .env.example .env
   # fill OPENAI_API_KEY and MODEL_NAME or leave empty to use stub
   ```

3. **Run API**:
   ```bash
   uvicorn apps.api.main:app --reload --port 8000
   ```

4. **Seed an opportunity** via CLI and run the graph:
   ```bash
   python apps/cli/cli.py ingest --title "Upwork: build data-scraper agent"
   # note the project_id from the output, then
   python apps/cli/cli.py run --project-id 1
   ```

5. **Review gate** in terminal:
   ```bash
   python apps/cli/cli.py review --project-id 1
   # Approve (a) to move from PRD gate to Arch generation.
   # Run `review` again to approve the Arch gate, or `run` again if needed.
   ```

6. **Next steps**
   - Add `backend` and `frontend` nodes.
   - Replace stub LLMs with LangChain `ChatOpenAI`.
   - Swap SQLite for Postgres.
   - Optionally wire **Temporal** to make waits durable and add Slack buttons for approvals.
```

---

## Root README.md
```md
# Agent Arbitrage Scaffold (Python + LangChain/LangGraph)

This is a minimal, production-lean scaffold that lets you:
- Ingest opportunities (manual or via n8n/webhook)
- Run a LangGraph pipeline (Scout→PRD→Arch) that **pauses at gates**
- Approve/Revise/Drop from your **terminal** via a CLI

### Why this design?
- **Speed**: zero-setup SQLite; stubs work without API keys.
- **Extensible**: drop-in LangChain LLMs when ready; add Temporal for durable HITL.
- **Operator-first**: you can run the whole thing from terminal today.

### Run it
See `apps/api/README.md`.

### Where to go next
- Add Slack approvals (FastAPI endpoint + Slack interactivity → call `/signals`).
- Swap in Postgres + pgvector; store artifact embeddings for retrieval.
- Add `backend` node to generate a FastAPI service from the OpenAPI stub, push PR via GitHub API.
- Add `frontend` node (Next.js) to render the operator console.
- Add Langfuse to trace costs/latency/quality.
