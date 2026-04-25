"""Custom tool for database operations using DuckDB."""
from typing import Dict, Any, List, Optional
import duckdb
import pandas as pd
from datetime import datetime


class DatabaseTool:
    """
    Custom tool for database queries and storage.
    
    This tool allows agents to store structured research data and perform
    analytical queries on findings.
    
    Attributes:
        name (str): Tool identifier for the agent
        description (str): Human-readable description of tool functionality
    """
    
    def __init__(self, db_path: str = "research.duckdb"):
        self.name = "database"
        self.description = "Query and store structured research data"
        self.db_path = db_path
        self._init_database()
        
    def _init_database(self):
        """Initialize database with required tables."""
        conn = duckdb.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS research_notes (
                id INTEGER PRIMARY KEY,
                topic VARCHAR,
                content TEXT,
                source VARCHAR,
                created_at TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS analysis_results (
                id INTEGER PRIMARY KEY,
                topic VARCHAR,
                metric_name VARCHAR,
                metric_value FLOAT,
                notes TEXT,
                created_at TIMESTAMP
            )
        """)
        conn.close()
    
    def store_research(self, topic: str, content: str, source: str) -> Dict[str, Any]:
        """
        Store research findings in the database.
        
        Args:
            topic (str): Research topic
            content (str): Research content/notes
            source (str): Source of the information
            
        Returns:
            Dict[str, Any]: Result with record ID and timestamp
        """
        conn = duckdb.connect(self.db_path)
        conn.execute("""
            INSERT INTO research_notes (topic, content, source, created_at)
            VALUES (?, ?, ?, ?)
        """, [topic, content, source, datetime.now()])
        
        record_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.close()
        
        return {
            "success": True,
            "record_id": record_id,
            "timestamp": datetime.now().isoformat(),
            "message": f"Stored research for topic: {topic}"
        }
    
    def query_research(self, topic: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Query stored research by topic.
        
        Args:
            topic (str): Topic to search for
            limit (int): Maximum number of results
            
        Returns:
            List[Dict[str, Any]]: List of research records
        """
        conn = duckdb.connect(self.db_path)
        results = conn.execute("""
            SELECT id, topic, content, source, created_at
            FROM research_notes
            WHERE topic LIKE ?
            ORDER BY created_at DESC
            LIMIT ?
        """, [f"%{topic}%", limit]).fetchdf()
        conn.close()
        
        return results.to_dict('records')
    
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
                        "action": {
                            "type": "string",
                            "enum": ["store", "query"],
                            "description": "Action to perform"
                        },
                        "topic": {
                            "type": "string",
                            "description": "Research topic"
                        },
                        "content": {
                            "type": "string",
                            "description": "Content to store (for store action)"
                        },
                        "source": {
                            "type": "string",
                            "description": "Source of information"
                        }
                    },
                    "required": ["action", "topic"]
                }
            }
        }