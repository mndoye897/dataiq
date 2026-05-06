from fastapi import APIRouter, BackgroundTasks
from app.services.proactive_engine import analyze_business_opportunities, get_opportunities

router = APIRouter()

@router.post("/{session_id}/analyze")
async def trigger_analysis(session_id: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(analyze_business_opportunities, session_id)
    return {"status": "analysis_started"}

@router.get("/{session_id}")
async def get_analysis(session_id: str):
    result = get_opportunities(session_id)
    if not result:
        result = await analyze_business_opportunities(session_id)
    return result