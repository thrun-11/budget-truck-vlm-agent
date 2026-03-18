import logging
from fastapi import APIRouter
from app.schemas import SearchRequest, SearchResponse
from app.agent.graph import create_agent_graph

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")


@router.post("/search", response_model=SearchResponse)
async def search_trucks(request: SearchRequest):
    """Search for available trucks using VLM agent."""
    logger.info("-" * 60)
    logger.info("SEARCH REQUEST RECEIVED")
    logger.info("-" * 60)
    logger.info(f"Pick-up: {request.pick_up_location}")
    logger.info(f"Return to same: {request.return_to_same_location}")
    if not request.return_to_same_location:
        logger.info(f"Drop-off: {request.drop_off_location}")
    logger.info(f"Date: {request.pickup_date}, Time: {request.pickup_time}")
    logger.info(f"Email: {request.email}")

    try:
        agent_graph = create_agent_graph()
        result = await agent_graph.ainvoke({
            "search_data": request.model_dump(),
            "listings": []
        })

        if result.get("error"):
            logger.error(f"Search failed: {result.get('error')}")
        else:
            logger.info(f"Search successful - {len(result.get('listings', []))} listings found")

        return SearchResponse(
            success=True,
            listings=result.get("listings", [])
        )
    except Exception as e:
        logger.exception(f"Search failed with exception: {e}")
        return SearchResponse(
            success=False,
            error=str(e),
            listings=[]
        )
