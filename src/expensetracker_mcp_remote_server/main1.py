from fastmcp import FastMCP
import random
import json

# Create an instance of FastMCP 
mcp = FastMCP("Remote-ExpenseTracker")

#Tool:Add two numbers
@mcp.tool
def add_numbers(a: int, b: int) -> int:
    """Add two numbers and return the result.
    Args:
        a (int): The first number.
        b (int): The second number.
    """
    return a + b

#Tool:Generate a random expense
@mcp.tool
def random_number(min_value: int=1, max_value: int=100) -> int:
    """Generate a random number between min_value and max_value.
    Args:
        min_value (int): The minimum value.
        max_value (int): The maximum value.
    """
    return random.randint(min_value, max_value)

#Resource: Server information
@mcp.resource("info://server")
def server_info() -> dict:
    """Return information about the server."""
    info= {
        "name": "Remote Expense Tracker Server",
        "version": "1.0.0",
        "description": "A remote server for tracking expenses.",
        "tools": [
            "add_numbers",
            "random_number"
        ],
        "Author": "Sanjay Kumar",
    }
    return json.dumps(info, indent=2)


#Start the FastMCP server
if __name__ == "__main__":
    mcp.start(host="0.0.0.0", port=8000, transport="http") 