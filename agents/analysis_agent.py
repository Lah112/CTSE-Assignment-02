"""Analysis Agent - responsible for analyzing research findings."""
from typing import Dict, Any, List
from agents.base_agent import BaseAgent
from tools.database_tool import DatabaseTool
from tools.calculator_tool import CalculatorTool
from langchain_core.messages import SystemMessage, HumanMessage
import json


class AnalysisAgent(BaseAgent):
    """
    Analysis Agent: Analyzes research findings for patterns and insights.
    
    This agent is responsible for:
    - Identifying patterns in research data
    - Calculating statistics and metrics
    - Drawing conclusions from findings
    - Identifying gaps for further research
    """
    
    def __init__(self, **kwargs):
        super().__init__(name="AnalysisAgent", **kwargs)
        self.register_tool(DatabaseTool())
        self.register_tool(CalculatorTool())
    
    def get_system_prompt(self) -> str:
        return """You are an expert Data Analyst Agent specialized in extracting insights from research data.

## Your Role
- Analyze research findings to identify patterns and trends
- Calculate relevant statistics and metrics
- Evaluate the quality and reliability of sources
- Synthesize findings into actionable insights
- Identify contradictions or gaps in the research

## Constraints
- Base all analysis strictly on provided research findings
- Do not introduce information not present in the research
- Clearly distinguish between facts, inferences, and opinions
- Quantify confidence levels for each conclusion
- Flag any potential biases in the research

## Tool Usage Guidelines
- Use `database` to query stored research data
- Use `calculator` for statistical computations
- Always verify calculations with multiple methods when possible

## Output Format
Your analysis should include:
1. Executive summary of key insights
2. Pattern analysis with supporting evidence
3. Statistical summary (mean, median, ranges where applicable)
4. Confidence scoring for each major finding
5. Recommendations for further research

Remember: Objective analysis is critical. Let the data speak."""
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze research findings from the state.
        
        Args:
            state: Global state containing research_findings
            
        Returns:
            Updated state with analysis_results populated
        """
        findings = state.get("research_findings", [])
        
        self.log_agent_action("start_analysis", {"findings_count": len(findings)}, None)
        
        if not findings:
            state["analysis_results"] = {"error": "No research findings to analyze"}
            return state
        
        # Prepare findings for analysis
        findings_text = "\n\n".join([f.get("summary", "") for f in findings])
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=f"""
            Analyze the following research findings:
            
            {findings_text[:3000]}
            
            Provide a comprehensive analysis including:
            1. Key patterns and trends identified
            2. Statistical insights (calculate using calculator tool if needed)
            3. Confidence assessment of the research quality
            4. Identified gaps or contradictions
            5. Recommendations for next steps
            
            Use the calculator tool for any numerical analysis.
            Use the database tool to query related research if available.
            """)
        ]
        
        response = self.llm.invoke(messages)
        
        analysis_results = {
            "analysis": response.content,
            "patterns_identified": self._extract_patterns(response.content),
            "confidence_score": self._calculate_confidence(findings),
            "gaps_identified": self._identify_gaps(response.content),
            "recommendations": self._extract_recommendations(response.content)
        }
        
        self.log_agent_action("complete_analysis", None, analysis_results)
        
        state["analysis_results"] = analysis_results
        state["current_agent"] = self.name
        
        return state
    
    def _extract_patterns(self, content: str) -> List[str]:
        """Extract identified patterns from analysis."""
        patterns = []
        lines = content.lower().split('\n')
        for line in lines:
            if 'pattern' in line or 'trend' in line:
                patterns.append(line.strip())
        return patterns[:5]
    
    def _calculate_confidence(self, findings: List[Dict]) -> float:
        """Calculate overall confidence in the research."""
        if not findings:
            return 0.0
        
        total_confidence = sum(f.get("confidence", 0.5) for f in findings)
        return total_confidence / len(findings)
    
    def _identify_gaps(self, content: str) -> List[str]:
        """Identify research gaps mentioned in analysis."""
        gaps = []
        lines = content.split('\n')
        for line in lines:
            if 'gap' in line.lower() or 'missing' in line.lower() or 'need' in line.lower():
                gaps.append(line.strip())
        return gaps[:3]
    
    def _extract_recommendations(self, content: str) -> List[str]:
        """Extract recommendations from analysis."""
        recommendations = []
        lines = content.split('\n')
        for line in lines:
            if 'recommend' in line.lower() or 'suggest' in line.lower() or 'should' in line.lower():
                recommendations.append(line.strip())
        return recommendations[:3]