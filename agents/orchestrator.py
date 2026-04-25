"""Orchestrator for managing multi-agent workflow."""
from typing import Dict, Any, List
from datetime import datetime
import asyncio
import json
import os

from agents.research_agent import ResearchAgent
from agents.analysis_agent import AnalysisAgent
from agents.content_agent import ContentAgent
from agents.review_agent import ReviewAgent


class MultiAgentOrchestrator:
    """
    Orchestrator for the multi-agent system.
    
    This class manages:
    - Agent initialization and coordination
    - Sequential execution of agents
    - State management between agents
    - Logging and observability
    """
    
    def __init__(self, log_dir: str = "./logs"):
        """
        Initialize the orchestrator with all agents.
        
        Args:
            log_dir (str): Directory for logs
        """
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        # Initialize agents
        self.agents = {
            "researcher": ResearchAgent(log_dir=log_dir),
            "analyst": AnalysisAgent(log_dir=log_dir),
            "content_creator": ContentAgent(log_dir=log_dir),
            "reviewer": ReviewAgent(log_dir=log_dir)
        }
        
        self.execution_order = ["researcher", "analyst", "content_creator", "reviewer"]
        
    async def run(self, topic: str, research_query: str = None) -> Dict[str, Any]:
        """
        Run the complete multi-agent workflow.
        
        Args:
            topic (str): Main topic for research
            research_query (str): Specific query for research (defaults to topic)
            
        Returns:
            Dict[str, Any]: Final results and state information
        """
        print(f"\n{'='*60}")
        print(f"Starting Multi-Agent Research System")
        print(f"Topic: {topic}")
        print(f"{'='*60}\n")
        
        # Initialize state
        from state.research_state import ResearchState
        state = ResearchState(
            topic=topic,
            research_query=research_query or topic,
            start_time=datetime.now()
        )
        
        # Execute agents in sequence
        for agent_name in self.execution_order:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Running {agent_name}...")
            
            agent = self.agents.get(agent_name)
            if not agent:
                print(f"  Warning: Agent {agent_name} not found")
                continue
            
            try:
                # Execute agent
                state_dict = await agent.execute(state.__dict__)
                # Convert back to ResearchState object
                state = ResearchState(**state_dict)
                
                # Log completion
                print(f"  ✓ {agent_name} completed")
                
                # Save checkpoint
                checkpoint_file = f"{self.log_dir}/checkpoint_{agent_name}_{state.session_id}.json"
                with open(checkpoint_file, 'w') as f:
                    f.write(state.to_json())
                        
            except Exception as e:
                print(f"  ✗ {agent_name} failed: {str(e)}")
                state.status = f"failed_at_{agent_name}"
                state.end_time = datetime.now()
                
                # Log error
                error_log = f"{self.log_dir}/error_{state.session_id}.json"
                with open(error_log, 'w') as f:
                    json.dump({
                        "session_id": state.session_id,
                        "failed_agent": agent_name,
                        "error": str(e),
                        "timestamp": datetime.now().isoformat()
                    }, f)
                
                return {
                    "success": False,
                    "error": str(e),
                    "failed_agent": agent_name,
                    "state": state.__dict__
                }
        
        state.end_time = datetime.now()
        state.status = "completed"
        
        # Save final state
        self._save_final_results(state)
        
        # Print summary
        print(f"\n{'='*60}")
        print(f"Workflow Completed!")
        print(f"Session ID: {state.session_id}")
        print(f"Duration: {(state.end_time - state.start_time).total_seconds():.2f} seconds")
        print(f"Status: {state.status}")
        print(f"{'='*60}\n")
        
        return {
            "success": True,
            "session_id": state.session_id,
            "topic": topic,
            "final_content": state.final_content or state.generated_content,
            "review_score": self._get_review_score(state),
            "duration_seconds": (state.end_time - state.start_time).total_seconds()
        }
    
    def _save_final_results(self, state):
        """Save final results to file."""
        results = {
            "session_id": state.session_id,
            "topic": state.topic,
            "status": state.status,
            "start_time": state.start_time.isoformat() if state.start_time else None,
            "end_time": state.end_time.isoformat() if state.end_time else None,
            "execution_history": state.execution_history,
            "final_content_preview": (state.final_content or state.generated_content)[:500]
        }
        
        output_file = f"{self.log_dir}/final_results_{state.session_id}.json"
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        # Also save final content as markdown
        if state.final_content or state.generated_content:
            content_file = f"{self.log_dir}/final_content_{state.session_id}.md"
            with open(content_file, 'w') as f:
                f.write(f"# Research Report: {state.topic}\n\n")
                f.write(f"Session: {state.session_id}\n")
                f.write(f"Generated: {datetime.now().isoformat()}\n\n")
                f.write("---\n\n")
                f.write(state.final_content or state.generated_content)
    
    def _get_review_score(self, state) -> float:
        """Extract review score from state."""
        if state.review_feedback:
            # Simple extraction - in production, parse properly
            content = " ".join(state.review_feedback)
            import re
            match = re.search(r'score:?\s*(\d+(?:\.\d+)?)', content.lower())
            if match:
                return float(match.group(1))
        return 0.0