from fastapi import APIRouter
from app.schemas import SearchRequest, SearchResponse
from app.agent.graph import create_agent_graph

router = APIRouter(prefix="/api")


@router.post("/search", response_model=SearchResponse)
async def search_trucks(request: SearchRequest):
    """Search for available trucks using VLM agent."""
    try:
        agent_graph = create_agent_graph()
        result = await agent_graph.ainvoke({
            "search_data": request.model_dump(),
            "listings": []
        })

        return SearchResponse(
            success=True,
            listings=result.get("listings", [])
        )
    except Exception as e:
        return SearchResponse(
            success=False,
            error=str(e),
            listings=[]
        )
