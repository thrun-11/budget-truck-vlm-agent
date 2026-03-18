from fastapi import APIRouter
from app.schemas import SearchRequest, SearchResponse

router = APIRouter(prefix="/api")


@router.post("/search", response_model=SearchResponse)
async def search_trucks(request: SearchRequest):
    """Search for available trucks using VLM agent."""
    # Placeholder - will be implemented with agent
    return SearchResponse(
        success=True,
        listings=[]
    )
