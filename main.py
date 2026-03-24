"""
FastAPI entrypoint for the Budget Truck VLM Agent.

- Serves the static HTML form at /
- Exposes POST /api/search to trigger the LangGraph agent workflow
"""

import logging

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from graph import build_graph
from schemas import SearchInput, TruckListingsResult

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Budget Truck VLM Agent",
    description="VLM browser agent that searches Budget Truck for rental listings using AI vision",
    version="1.0.0",
)

# Serve static files (the form)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Compile the LangGraph workflow once at startup
workflow = build_graph()


@app.get("/")
async def serve_form():
    """Serve the input form."""
    return FileResponse("static/index.html")


@app.post("/api/search", response_model=TruckListingsResult)
async def search_trucks(search_input: SearchInput):
    """Receives form data, runs the LangGraph agent workflow,
    and returns validated truck listings.
    """

    # Business-rule validation: one-way rentals need a drop-off location
    if not search_input.return_same_location and not search_input.dropoff_location:
        raise HTTPException(
            status_code=422,
            detail="Drop-off location is required for one-way rentals",
        )

    try:
        initial_state = {
            "search_input": search_input.model_dump(),
            "raw_listings": [],
            "validated_result": {},
            "error": None,
            "retry_count": 0,
        }

        final_state = await workflow.ainvoke(initial_state)
        result = TruckListingsResult(**final_state["validated_result"])

        logger.info(
            f"Search complete: {len(result.listings)} valid listing(s), "
            f"{len(result.errors)} skipped"
        )
        return result

    except Exception as e:
        logger.error(f"Search failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}. Please try again.",
        )
