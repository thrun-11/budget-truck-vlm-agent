import logging
from langgraph.graph import StateGraph, END
from typing import TypedDict, List
from app.agent.nodes import (
    AgentState,
    navigate_to_budget_truck,
    fill_search_form,
    submit_search,
    scrape_listings
)
from app.agent.browser_use import BrowserManager

logger = logging.getLogger(__name__)


def create_agent_graph():
    """Create and return the LangGraph agent."""

    # Create a wrapper class to handle async operations
    class AgentGraph:
        def __init__(self):
            self.browser = BrowserManager(headless=True)

        async def ainvoke(self, input_data: dict) -> dict:
            """Execute the agent graph."""
            logger.info("=" * 60)
            logger.info("VLM AGENT STARTED")
            logger.info("=" * 60)
            logger.info(f"Search data: {input_data['search_data']}")

            await self.browser.start()

            try:
                state: AgentState = {
                    "search_data": input_data["search_data"],
                    "listings": input_data.get("listings", []),
                    "error": "",
                    "current_step": "start"
                }

                # Navigate
                result = await navigate_to_budget_truck(state, self.browser)
                state.update(result)

                if state.get("error"):
                    logger.error(f"Agent stopped due to error: {state.get('error')}")
                    return state

                # Fill form
                result = await fill_search_form(state, self.browser)
                state.update(result)

                if state.get("error"):
                    logger.error(f"Agent stopped due to error: {state.get('error')}")
                    return state

                # Submit search
                result = await submit_search(state, self.browser)
                state.update(result)

                if state.get("error"):
                    logger.error(f"Agent stopped due to error: {state.get('error')}")
                    return state

                # Scrape listings
                result = await scrape_listings(state, self.browser)
                state.update(result)

                logger.info("=" * 60)
                logger.info(f"VLM AGENT COMPLETED - Found {len(state.get('listings', []))} listings")
                logger.info("=" * 60)
                return state
            finally:
                await self.browser.close()

    return AgentGraph()
