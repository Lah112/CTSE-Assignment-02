"""Research Agent - responsible for gathering information."""
from typing import Dict, Any, List
from langchain_core.messages import SystemMessage, HumanMessage  # ← ADD THIS LINE
from agents.base_agent import BaseAgent
from tools.web_search_tool import WebSearchTool
from tools.database_tool import DatabaseTool
import json


class ResearchAgent(BaseAgent):
    """
    Research Agent: Gathers information from web and databases.
    
    This agent is responsible for:
    - Understanding the research query
    - Using web search tools to find relevant information
    - Storing findings in the database
    - Synthesizing initial research findings
    """
    
    def __init__(self, **kwargs):
        super().__init__(name="ResearchAgent", **kwargs)
        # Register tools
        self.register_tool(WebSearchTool())
        self.register_tool(DatabaseTool())
    
    def get_system_prompt(self) -> str:
        return """You are an expert Research Agent specialized in gathering and synthesizing information from multiple sources.

## Your Role
- Conduct thorough research on given topics using available tools
- Extract key facts, statistics, and insights from search results
- Cross-reference information from multiple sources
- Store findings in an organized manner

## Constraints
- Always verify information from at least 2 sources when possible
- Do not invent facts or hallucinate information
- If information is not available, clearly state that
- Prioritize recent and authoritative sources
- Always cite your sources

## Tool Usage Guidelines
- Use `web_search` to find current information on any topic
- Use `database` to store and query existing research
- When you find valuable information, store it immediately using the database tool

## Output Format
Your response should include:
1. A summary of key findings
2. Structured data with sources
3. Any gaps in information that need further research
4. Confidence level for each major finding

Remember: Accuracy is more important than completeness. Always verify."""
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute research based on the topic in state.
        
        Args:
            state: Global state containing topic and research_query
            
        Returns:
            Updated state with research_findings populated
        """
        topic = state.get("topic", "")
        query = state.get("research_query", topic)
        
        self.log_agent_action("start_research", {"topic": topic, "query": query}, None)
        
        # Construct the research prompt
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=f"""
            Research the following topic thoroughly: {query}
            
            Use the web_search tool to find current information.
            Store important findings using the database tool.
            
            Provide a comprehensive research summary with:
            1. Key facts and statistics
            2. Different perspectives on the topic
            3. Source citations
            4. Gaps in available information
            
            Topic context: {topic}
            """)
        ]
        
        # Invoke LLM with tool access
        response = self.llm.invoke(messages)
        
        # Parse the response and extract tool calls
        research_findings = {
            "summary": response.content,
            "sources": self._extract_sources(response.content),
            "timestamp": "now",
            "confidence": self._assess_confidence(response.content)
        }
        
        self.log_agent_action("complete_research", None, research_findings)
        
        # Update state
        state["research_findings"] = [research_findings]
        state["current_agent"] = self.name
        
        return state
    
    def _extract_sources(self, content: str) -> List[str]:
        """Extract source URLs or citations from content."""
        sources = []
        lines = content.split('\n')
        for line in lines:
            if 'http' in line or 'source' in line.lower():
                sources.append(line.strip())
        return sources[:5]
    
    def _assess_confidence(self, content: str) -> float:
        """Assess confidence based on content characteristics."""
        confidence = 0.7  # Base confidence
        
        # Adjust based on content
        if len(content) > 500:
            confidence += 0.1
        if "according to" in content.lower():
            confidence += 0.1
        if "I cannot find" in content.lower() or "not available" in content.lower():
            confidence -= 0.3
            
        return min(1.0, max(0.0, confidence))