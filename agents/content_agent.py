"""Content Agent - responsible for generating final content."""
from typing import Dict, Any, List
from agents.base_agent import BaseAgent
from tools.file_io_tool import FileIOTool
from tools.database_tool import DatabaseTool
from langchain_core.messages import SystemMessage, HumanMessage


class ContentAgent(BaseAgent):
    """
    Content Agent: Creates final content based on research and analysis.
    
    This agent is responsible for:
    - Synthesizing research and analysis into coherent content
    - Writing in appropriate tone and style for the target audience
    - Organizing content with proper structure
    - Saving content to files for review
    """
    
    def __init__(self, **kwargs):
        super().__init__(name="ContentAgent", **kwargs)
        self.register_tool(FileIOTool())
        self.register_tool(DatabaseTool())
    
    def get_system_prompt(self) -> str:
        return """You are an expert Content Creator Agent specializing in transforming research into engaging, informative content.

## Your Role
- Synthesize research findings and analysis into coherent content
- Adapt writing style to the target audience (general public, experts, students, etc.)
- Create well-structured content with clear sections
- Ensure factual accuracy while maintaining readability
- Include appropriate citations and references

## Constraints
- Never fabricate information - only use provided research
- Distinguish between facts, interpretations, and speculation
- Do not plagiarize - always paraphrase and cite
- Avoid biased or inflammatory language
- Include disclaimers for uncertain or controversial information

## Tool Usage Guidelines
- Use `file_io` to save generated content to files
- Use `database` to store content metadata and versions
- Save intermediate drafts for review

## Output Format
Your content should include:
1. Engaging title and introduction
2. Well-organized sections with headers
3. Evidence and citations for key claims
4. Visual/structural elements (lists, tables as appropriate)
5. Conclusion and key takeaways
6. References section

Remember: Clear communication of accurate information is your primary goal."""
    
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate content based on research and analysis.
        
        Args:
            state: Global state containing research_findings and analysis_results
            
        Returns:
            Updated state with generated_content populated
        """
        topic = state.get("topic", "")
        findings = state.get("research_findings", [])
        analysis = state.get("analysis_results", {})
        
        self.log_agent_action("start_content_generation", 
                              {"topic": topic, "has_findings": bool(findings), 
                               "has_analysis": bool(analysis)}, None)
        
        # Prepare context
        findings_text = "\n\n".join([f.get("summary", "")[:500] for f in findings])
        analysis_text = analysis.get("analysis", "")[:500]
        
        messages = [
            SystemMessage(content=self.get_system_prompt()),
            HumanMessage(content=f"""
            Create comprehensive content on the topic: {topic}
            
            Based on this research:
            {findings_text}
            
            And this analysis:
            {analysis_text}
            
            Generate content that:
            1. Has a clear, engaging title
            2. Is well-organized with sections
            3. Presents information clearly and accurately
            4. Includes key insights from the analysis
            5. Has a proper conclusion
            
            After generating, save the content using the file_io tool.
            """)
        ]
        
        response = self.llm.invoke(messages)
        
        generated_content = {
            "title": self._extract_title(response.content),
            "content": response.content,
            "word_count": len(response.content.split()),
            "sections": self._extract_sections(response.content)
        }
        
        # Save to file using the tool
        file_tool = FileIOTool()
        filename = f"{topic.replace(' ', '_')}_content.md"
        
        try:
            save_result = file_tool.write_file(filename, response.content)
            generated_content["saved_to"] = save_result.get("filepath")
            self.logger.info(f"Content saved to {save_result.get('filepath')}")
        except Exception as e:
            self.logger.error(f"Failed to save content: {str(e)}")
            generated_content["save_error"] = str(e)
        
        self.log_agent_action("complete_content_generation", None, 
                              {"word_count": generated_content["word_count"], 
                               "saved": "saved_to" in generated_content})
        
        state["generated_content"] = response.content
        state["current_agent"] = self.name
        
        return state
    
    def _extract_title(self, content: str) -> str:
        """Extract the title from content."""
        lines = content.split('\n')
        for line in lines:
            if line.startswith('#') and len(line) < 100:
                return line.strip('# ').strip()
        return "Generated Content"
    
    def _extract_sections(self, content: str) -> List[str]:
        """Extract section headers from content."""
        sections = []
        lines = content.split('\n')
        for line in lines:
            if line.startswith('##') and len(line) < 100:
                sections.append(line.strip('# ').strip())
        return sections