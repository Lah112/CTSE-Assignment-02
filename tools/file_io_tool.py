"""Custom tool for file operations with strict type hinting."""
from typing import Dict, Any, List, Optional
from pathlib import Path
import json
import os
from datetime import datetime


class FileIOTool:
    """
    Custom tool for reading from and writing to local files.
    
    This tool enables agents to persist research findings, save generated
    content, and read reference materials from the file system.
    
    Attributes:
        name (str): Tool identifier for the agent
        description (str): Human-readable description of tool functionality
    """
    
    def __init__(self, workspace_dir: str = "./research_workspace"):
        self.name = "file_io"
        self.description = "Read from and write to files in the local filesystem"
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(exist_ok=True)
        
    def write_file(self, filename: str, content: str, append: bool = False) -> Dict[str, Any]:
        """
        Write content to a file in the workspace directory.
        
        Args:
            filename (str): Name of the file to write
            content (str): Content to write to the file
            append (bool): If True, append to existing file; otherwise overwrite
            
        Returns:
            Dict[str, Any]: Result containing filepath, bytes_written, and timestamp
            
        Raises:
            ValueError: If filename contains path traversal attempts
            IOError: If file operations fail
        """
        # Security: Prevent path traversal
        if ".." in filename or filename.startswith("/"):
            raise ValueError("Invalid filename: path traversal not allowed")
        
        filepath = self.workspace_dir / filename
        mode = 'a' if append else 'w'
        
        try:
            with open(filepath, mode, encoding='utf-8') as f:
                bytes_written = f.write(content)
                
            return {
                "success": True,
                "filepath": str(filepath),
                "bytes_written": bytes_written,
                "timestamp": datetime.now().isoformat(),
                "message": f"Successfully wrote {bytes_written} bytes to {filename}"
            }
        except IOError as e:
            raise IOError(f"Failed to write file {filename}: {str(e)}")
    
    def read_file(self, filename: str) -> Dict[str, Any]:
        """
        Read content from a file in the workspace directory.
        
        Args:
            filename (str): Name of the file to read
            
        Returns:
            Dict[str, Any]: Result containing content, filepath, and metadata
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If filename contains path traversal
        """
        if ".." in filename or filename.startswith("/"):
            raise ValueError("Invalid filename: path traversal not allowed")
        
        filepath = self.workspace_dir / filename
        
        if not filepath.exists():
            raise FileNotFoundError(f"File {filename} not found in workspace")
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                
            return {
                "success": True,
                "content": content,
                "filepath": str(filepath),
                "bytes_read": len(content),
                "timestamp": datetime.now().isoformat()
            }
        except IOError as e:
            raise IOError(f"Failed to read file {filename}: {str(e)}")
    
    def list_files(self, pattern: str = "*") -> List[str]:
        """
        List files in the workspace directory matching a pattern.
        
        Args:
            pattern (str): Glob pattern to match files (default: "*")
            
        Returns:
            List[str]: List of filenames matching the pattern
        """
        return [str(f.relative_to(self.workspace_dir)) 
                for f in self.workspace_dir.glob(pattern) 
                if f.is_file()]
    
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
                            "enum": ["write", "read", "list"],
                            "description": "Action to perform"
                        },
                        "filename": {
                            "type": "string",
                            "description": "Name of the file to operate on"
                        },
                        "content": {
                            "type": "string",
                            "description": "Content to write (for write action)"
                        },
                        "append": {
                            "type": "boolean",
                            "description": "Whether to append to existing file",
                            "default": False
                        }
                    },
                    "required": ["action", "filename"]
                }
            }
        }