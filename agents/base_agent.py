"""Base agent class for all agents in the system."""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from langchain_ollama import ChatOllama # pyright: ignore[reportMissingImports]
from langchain_core.messages import HumanMessage, SystemMessage # type: ignore
import logging
from datetime import datetime


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the multi-agent system.
    
    This class provides common functionality for LLM interaction,
    tool usage, and logging that all agents inherit.
    """
    
    def __init__(self, name: str, model: str = "llama3.2:3b", 
                 temperature: float = 0.7, log_dir: str = "./logs"):
        """
        Initialize the base agent.
        
        Args:
            name (str): Agent identifier
            model (str): Ollama model to use
            temperature (float): LLM temperature (0.0 to 1.0)
            log_dir (str): Directory for logs
        """
        self.name = name
        self.model = model
        self.temperature = temperature
        self.llm = ChatOllama(model=model, temperature=temperature)
        self.tools = []
        self.logger = self._setup_logger(log_dir)
        
    def _setup_logger(self, log_dir: str) -> logging.Logger:
        """Setup logging for the agent."""
        import os
        os.makedirs(log_dir, exist_ok=True)
        
        logger = logging.getLogger(self.name)
        logger.setLevel(logging.INFO)
        
        # File handler
        fh = logging.FileHandler(f"{log_dir}/{self.name}_{datetime.now().strftime('%Y%m%d')}.log")
        fh.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        logger.addHandler(fh)
        
        return logger
    
    def register_tool(self, tool):
        """Register a tool that this agent can use."""
        self.tools.append(tool)
        self.logger.info(f"Registered tool: {tool.name}")
    
    def log_agent_action(self, action: str, input_data: Any, output_data: Any, 
                         tool_calls: List[str] = None):
        """Log agent actions for observability."""
        self.logger.info({
            "agent": self.name,
            "action": action,
            "timestamp": datetime.now().isoformat(),
            "input": str(input_data)[:500] if input_data else None,
            "output": str(output_data)[:500] if output_data else None,
            "tool_calls": tool_calls or []
        })
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """
        Get the system prompt for this agent.
        
        Each agent must define its own persona, constraints, and behavior.
        """
        pass
    
    @abstractmethod
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the agent's primary task.
        
        Args:
            state (Dict[str, Any]): Current global state
            
        Returns:
            Dict[str, Any]: Updated state with agent's output
        """
        pass