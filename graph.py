"""
LangGraph StateGraph orchestration.

Defines a 3-node graph:
  START → run_browser_agent → [conditional] → validate_and_format → END
                 ↑                  |
                 └── increment_retry ←── (on error, up to 2 retries)
"""

import logging
from typing import Any

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError
from typing_extensions import TypedDict

from schemas import TruckListing, TruckListingsResult, SearchInput

logger = logging.getLogger(__name__)


# ── State Schema ──────────────────────────────────────────────────


class AgentState(TypedDict):
    """State that flows through every node in the graph."""

    search_input: dict  # Raw validated form data (serialized SearchInput)
    raw_listings: list[dict]  # Raw dicts extracted by the browser agent
    validated_result: dict  # Final TruckListingsResult as dict
    error: str | None  # Top-level error message, if any
    retry_count: int  # Current retry attempt number


# ── Node: Run Browser Agent ──────────────────────────────────────


async def run_browser_agent(state: AgentState) -> dict:
    """Launches browser-use agent to navigate budgettruck.com,
    fill the search form, and extract raw truck listing data."""

    # Import here to avoid circular imports and keep the graph module lean
    from agent import scrape_truck_listings

    try:
        search_input = SearchInput(**state["search_input"])
        raw_listings = await scrape_truck_listings(search_input)
        return {
            "raw_listings": raw_listings,
            "error": None,
        }
    except Exception as e:
        logger.error(f"Browser agent failed (attempt {state.get('retry_count', 0) + 1}): {e}")
        return {
            "raw_listings": [],
            "error": f"Browser agent error: {str(e)}",
        }


# ── Node: Validate & Format ──────────────────────────────────────


async def validate_and_format(state: AgentState) -> dict:
    """Takes raw listing dicts, validates each through Pydantic.
    Valid records are kept; invalid ones are skipped with a logged reason.
    """

    # If there's a top-level error (e.g. site down, all retries exhausted),
    # propagate it to the response.
    if state.get("error"):
        result = TruckListingsResult(
            listings=[],
            errors=[state["error"]],
        )
        return {"validated_result": result.model_dump()}

    valid_listings: list[TruckListing] = []
    errors: list[str] = []

    for i, raw in enumerate(state["raw_listings"]):
        try:
            listing = TruckListing(**raw)
            valid_listings.append(listing)
        except ValidationError as e:
            first_error = e.errors()[0]["msg"] if e.errors() else "unknown"
            msg = f"Record {i} skipped: {e.error_count()} validation error(s) — {first_error}"
            logger.warning(msg)
            errors.append(msg)

    result = TruckListingsResult(listings=valid_listings, errors=errors)
    logger.info(f"Validated {len(valid_listings)} listings, skipped {len(errors)}")
    return {"validated_result": result.model_dump()}


# ── Node: Increment Retry ────────────────────────────────────────


async def increment_retry(state: AgentState) -> dict:
    """Bumps retry count before re-entering the browser agent."""
    new_count = state.get("retry_count", 0) + 1
    logger.info(f"Retrying browser agent (attempt {new_count + 1})...")
    return {"retry_count": new_count, "error": None}


# ── Conditional Edge ──────────────────────────────────────────────


def should_retry(state: AgentState) -> str:
    """If the browser agent returned an error and we haven't
    exceeded 2 retries, route back to retry."""
    if state.get("error") and state.get("retry_count", 0) < 2:
        return "retry"
    return "continue"


# ── Build the Graph ───────────────────────────────────────────────


def build_graph():
    """Compiles and returns the LangGraph workflow."""
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("run_browser_agent", run_browser_agent)
    graph.add_node("validate_and_format", validate_and_format)
    graph.add_node("increment_retry", increment_retry)

    # Wire edges
    graph.add_edge(START, "run_browser_agent")

    graph.add_conditional_edges(
        "run_browser_agent",
        should_retry,
        {
            "retry": "increment_retry",
            "continue": "validate_and_format",
        },
    )
    graph.add_edge("increment_retry", "run_browser_agent")
    graph.add_edge("validate_and_format", END)

    return graph.compile()
