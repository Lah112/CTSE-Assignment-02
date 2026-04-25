"""Global state management for multi-agent system."""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json
import hashlib


class AgentRole(Enum):
    """Agent roles in the system."""
    RESEARCHER = "researcher"
    ANALYST = "analyst"
    CONTENT_CREATOR = "content_creator"
    REVIEWER = "reviewer"


class TaskStatus(Enum):
    """Status of a task."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class AgentOutput:
    """Structured output from an agent."""
    agent_name: str
    role: AgentRole
    output: Any
    timestamp: datetime
    tool_calls_used: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            "agent_name": self.agent_name,
            "role": self.role.value,
            "output": self.output,
            "timestamp": self.timestamp.isoformat(),
            "tool_calls_used": self.tool_calls_used
        }


@dataclass
class ResearchState:
    """
    Global state that persists across all agents.
    This is the single source of truth for the multi-agent system.
    """
    # Core research data
    topic: str = ""
    research_query: str = ""
    
    # Agent outputs
    research_findings: List[Dict] = field(default_factory=list)
    analysis_results: Dict = field(default_factory=dict)
    generated_content: str = ""
    review_feedback: List[str] = field(default_factory=list)
    final_content: str = ""
    
    # Execution tracking
    current_agent: Optional[str] = None
    completed_agents: List[str] = field(default_factory=list)
    agent_outputs: List[AgentOutput] = field(default_factory=list)
    execution_history: List[Dict] = field(default_factory=list)
    
    # Metadata
    session_id: str = ""
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    status: str = "initialized"
    
    def __post_init__(self):
        if not self.session_id:
            self.session_id = hashlib.md5(
                f"{self.topic}{datetime.now().isoformat()}".encode()
            ).hexdigest()[:8]
    
    def add_agent_output(self, agent_name: str, role: AgentRole, 
                         output: Any, tool_calls: List[str] = None):
        """Add output from an agent to the global state."""
        agent_output = AgentOutput(
            agent_name=agent_name,
            role=role,
            output=output,
            timestamp=datetime.now(),
            tool_calls_used=tool_calls or []
        )
        self.agent_outputs.append(agent_output)
        self.completed_agents.append(agent_name)
        
        # Log execution
        self.execution_history.append({
            "agent": agent_name,
            "timestamp": datetime.now().isoformat(),
            "output_preview": str(output)[:200]
        })
    
    def get_context_for_agent(self, agent_name: str) -> Dict:
        """Provide relevant context to an agent based on its role."""
        context = {
            "topic": self.topic,
            "research_query": self.research_query,
            "completed_agents": self.completed_agents,
            "session_id": self.session_id
        }
        
        # Add role-specific context
        if "analysis" in agent_name.lower():
            context["research_findings"] = self.research_findings
        elif "content" in agent_name.lower():
            context["analysis_results"] = self.analysis_results
        elif "review" in agent_name.lower():
            context["generated_content"] = self.generated_content
            context["analysis_results"] = self.analysis_results
            
        return context
    
    def to_json(self) -> str:
        """Serialize state to JSON for logging."""
        return json.dumps({
            "session_id": self.session_id,
            "topic": self.topic,
            "status": self.status,
            "completed_agents": self.completed_agents,
            "execution_history": self.execution_history,
            "agent_outputs": [ao.to_dict() for ao in self.agent_outputs]
        }, indent=2)
    
    def save_checkpoint(self, filepath: str):
        """Save state checkpoint for recovery."""
        with open(filepath, 'w') as f:
            f.write(self.to_json())