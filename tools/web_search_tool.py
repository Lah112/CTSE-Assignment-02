"""Custom tool for web searching using free APIs."""
from typing import Dict, Any, List, Optional
import requests
import json
from datetime import datetime


class WebSearchTool:
    """
    Custom tool for performing web searches using free APIs.
    
    This tool allows agents to fetch real-time information from the web
    without relying solely on the LLM's internal knowledge.
    
    Attributes:
        name (str): Tool identifier for the agent
        description (str): Human-readable description of tool functionality
    """
    
    def __init__(self):
        self.name = "web_search"
        self.description = "Search the web for current information on any topic"
        
    def search(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        """
        Perform a web search using DuckDuckGo HTML API (free, no API key).
        
        Args:
            query (str): The search query string
            max_results (int): Maximum number of results to return
            
        Returns:
            List[Dict[str, str]]: List of search results with title, snippet, and URL
            
        Raises:
            Exception: If the search request fails
        """
        try:
            # Using DuckDuckGo's free endpoint
            url = "https://api.duckduckgo.com/"
            params = {
                "q": query,
                "format": "json",
                "no_html": 1,
                "skip_disambig": 1
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            results = []
            
            # Extract abstract if available
            if data.get("Abstract"):
                results.append({
                    "title": data.get("Heading", "Summary"),
                    "snippet": data.get("Abstract", ""),
                    "url": data.get("AbstractURL", "")
                })
            
            # Add related topics
            for topic in data.get("RelatedTopics", [])[:max_results - len(results)]:
                if isinstance(topic, dict) and topic.get("Text"):
                    results.append({
                        "title": topic.get("Text", "")[:100],
                        "snippet": topic.get("Text", ""),
                        "url": topic.get("FirstURL", "")
                    })
                    
            return results
            
        except requests.RequestException as e:
            raise Exception(f"Web search failed: {str(e)}")
    
    def get_tool_definition(self) -> Dict[str, Any]:
        """Return tool definition for agent integration."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The search query to look up"
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of results to return",
                            "default": 5
                        }
                    },
                    "required": ["query"]
                }
            }
        }