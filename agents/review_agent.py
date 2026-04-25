"""Review Agent - responsible for quality assurance."""
from typing import Dict, Any, List
from agents.base_agent import BaseAgent
from tools.file_io_tool import FileIOTool
from langchain_core.messages import SystemMessage, HumanMessage
import re


class ReviewAgent(BaseAgent):
    """
    Review Agent: Reviews and validates content quality.
    
    This agent is responsible for:
    - Checking factual accuracy against research
    - Evaluating content quality and readability
    - Identifying potential issues or improvements
    - Providing structured feedback for revisions
    """
    
    def __init__(self, **kwargs):
        super().__init__(name="ReviewAgent", temperature=0.3, **kwargs)
        self.register_tool(FileIOTool())
    
    def get_system_prompt(self) -> str:
        return """You are a strict Quality Assurance Agent specialized in content review.

## Your Role
- Review generated content for factual accuracy
- Evaluate content quality, clarity, and structure
- Identify potential issues (bias, errors, omissions)
- Provide actionable feedback for improvement
- Ensure content meets quality standards

## Constraints
- Be thorough and critical - quality matters more than speed
- Base fact-checking strictly on provided research
- Distinguish between major issues and minor improvements
- Provide specific, actionable feedback (not vague criticism)
- Maintain professional, constructive tone

## Evaluation Criteria
1. **Accuracy**: Does content match research findings?
2. **Completeness**: Are key points covered?
3. **Clarity**: Is content easy to understand?
4. **Structure**: Is content well-organized?
5. **Citations**: Are sources properly credited?

## Output Format
Your review should include:
1. Overall assessment (Pass/Needs Revision/Fail)
2. Score (1-10) for each evaluation criterion
3. Specific issues identified with line references
4. Recommendations for revision
5. Final verdict with justification

Remember: Your goal is to ensure quality, not to be harsh."""
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Review generated content against research.
        
        Args:
            state: Global state containing research_findings and generated_content
            
        Returns:
            Updated state with review_feedback and final_content
        """
        content = state.get("generated_content", "")
        findings = state.get("research_findings", [])
        analysis = state.get("analysis_results", {})
        
        self.log_agent_action("start_review", 
                              {"content_length": len(content), 
                               "findings_count": len(findings)}, None)
        
        if not content:
            state["review_feedback"] = ["ERROR: No content generated for review"]
            state["status"] = "failed"
            return state
        
        findings_text = "\n\n".join([f.get("summary", "")[:800] for f in findings])
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=f"""
            Review this content for quality and accuracy:
            
            --- CONTENT TO REVIEW ---
            {content}
            
            --- REFERENCE RESEARCH ---
            {findings_text}
            
            --- ANALYSIS CONTEXT ---
            {analysis.get('analysis', 'No analysis available')[:500]}
            
            Provide a comprehensive review including:
            1. Overall assessment and score (1-10)
            2. Accuracy check against research
            3. Quality evaluation (clarity, structure, completeness)
            4. Specific issues or concerns
            5. Recommendations for improvement
            6. Final verdict (APPROVE, REVISE, or REJECT)
            """)
        ]
        
        response = self.llm.invoke(messages)
        
        review_results = {
            "review": response.content,
            "score": self._extract_score(response.content),
            "verdict": self._extract_verdict(response.content),
            "issues": self._extract_issues(response.content),
            "recommendations": self._extract_recommendations(response.content)
        }
        
        # Determine if content is approved
        if review_results["verdict"] == "APPROVE":
            state["final_content"] = content
            state["status"] = "completed"
        elif review_results["verdict"] == "REVISE":
            state["final_content"] = content  # Will be revised
            state["status"] = "needs_revision"
        else:
            state["status"] = "rejected"
        
        state["review_feedback"] = [response.content]
        state["current_agent"] = self.name
        
        # Save review to file
        file_tool = FileIOTool()
        topic = state.get("topic", "unknown")
        try:
            file_tool.write_file(
                f"{topic.replace(' ', '_')}_review.md", 
                f"# Review for: {topic}\n\n{response.content}"
            )
        except Exception as e:
            self.logger.error(f"Failed to save review: {str(e)}")
        
        self.log_agent_action("complete_review", None, 
                              {"score": review_results["score"], 
                               "verdict": review_results["verdict"]})
        
        return state
    
    def _extract_score(self, content: str) -> float:
        """Extract numerical score from review."""
        match = re.search(r'score:?\s*(\d+(?:\.\d+)?)', content.lower())
        if match:
            return float(match.group(1))
        return 5.0
    
    def _extract_verdict(self, content: str) -> str:
        """Extract final verdict from review."""
        content_upper = content.upper()
        if "APPROVE" in content_upper:
            return "APPROVE"
        elif "REJECT" in content_upper:
            return "REJECT"
        elif "REVISE" in content_upper:
            return "REVISE"
        return "REVISE"
    
    def _extract_issues(self, content: str) -> List[str]:
        """Extract identified issues from review."""
        issues = []
        lines = content.split('\n')
        for line in lines:
            if 'issue' in line.lower() or 'error' in line.lower() or 'incorrect' in line.lower():
                issues.append(line.strip())
        return issues[:5]
    
    def _extract_recommendations(self, content: str) -> List[str]:
        """Extract recommendations from review."""
        recommendations = []
        lines = content.split('\n')
        for line in lines:
            if 'recommend' in line.lower() or 'suggest' in line.lower() or 'should' in line.lower():
                recommendations.append(line.strip())
        return recommendations[:3]