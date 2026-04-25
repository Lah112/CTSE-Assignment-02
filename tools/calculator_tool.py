"""Calculator tool for mathematical operations."""
from typing import Dict, Any
import ast
import operator


class CalculatorTool:
    """
    Safe calculator tool for mathematical operations.
    
    This tool allows agents to perform mathematical calculations
    without arbitrary code execution risks.
    """
    
    def __init__(self):
        self.name = "calculator"
        self.description = "Perform mathematical calculations safely"
        
        # Allowed operations
        self.ops = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
            ast.Pow: operator.pow,
            ast.USub: operator.neg
        }
    
    def calculate(self, expression: str) -> Dict[str, Any]:
        """
        Safely evaluate a mathematical expression.
        
        Args:
            expression (str): Mathematical expression to evaluate
            
        Returns:
            Dict[str, Any]: Result of calculation
            
        Raises:
            ValueError: If expression contains unsafe operations
        """
        try:
            # Parse and evaluate safely
            tree = ast.parse(expression, mode='eval')
            result = self._eval_expr(tree.body)
            
            return {
                "success": True,
                "expression": expression,
                "result": result,
                "message": f"{expression} = {result}"
            }
        except Exception as e:
            return {
                "success": False,
                "expression": expression,
                "error": str(e),
                "message": f"Failed to calculate: {str(e)}"
            }
    
    def _eval_expr(self, node):
        """Safely evaluate an AST node."""
        if isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.BinOp):
            left = self._eval_expr(node.left)
            right = self._eval_expr(node.right)
            return self.ops[type(node.op)](left, right)
        elif isinstance(node, ast.UnaryOp):
            operand = self._eval_expr(node.operand)
            return self.ops[type(node.op)](operand)
        elif hasattr(ast, 'Num') and isinstance(node, ast.Num):  # Python 3.7 compatibility
            return node.n
        else:
            raise ValueError(f"Unsupported operation: {type(node)}")
    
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
                        "expression": {
                            "type": "string",
                            "description": "Mathematical expression to evaluate (e.g., '2 + 2', '10 * 5')"
                        }
                    },
                    "required": ["expression"]
                }
            }
        }