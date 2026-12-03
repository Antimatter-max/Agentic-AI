"""
mcp_trip_server.py - the Trip Planner's search tools as an MCP server (Session 19 applied).

Two tools run in a SEPARATE PROCESS here, so any MCP client (my agent, a desktop AI app, another
team's agent) can use them. One of them can fail on purpose: search_flights returns an
'error: ...' for a past date, an unknown city or a Dubai->Dubai trip.

Run on its own:   python mcp_trip_server.py          (waits on stdio; Ctrl+C to stop)
The agent starts it automatically when USE_MCP=1 (see project.py).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp.server.fastmcp import FastMCP
import tools

mcp = FastMCP("uae-trip-search")


@mcp.tool()
def search_flights(destination: str, date: str) -> str:
    """List return flights from Dubai to ONE destination city on a date (YYYY-MM-DD).
    Use this for flight options and fares. Fares may be quoted in AED, OMR or QAR, so convert
    them before comparing with a budget. Returns 'error: ...' for an unknown city or a past date."""
    return tools.search_flights(destination, date)


@mcp.tool()
def search_hotels(city: str, nights: int) -> str:
    """List hotels in ONE city with the total price for a number of nights (1-14), in local
    currency. Use this for accommodation, not for flights."""
    return tools.search_hotels(city, nights)


if __name__ == "__main__":
    mcp.run()
