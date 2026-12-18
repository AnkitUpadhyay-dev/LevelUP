from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rate_limit import rate_limit_ai
from app.core.security import get_current_user
from app.models.models import User
from app.schemas.schemas import (
    AICoachChatRequest, AICoachChatResponse,
    QuestGuideRequest, QuestGuideResponse
)
from app.services.ai_coach_service import (
    generate_ai_coach_response,
    generate_quest_guide_response
)

router = APIRouter(prefix="/ai", tags=["AI Coach"])


@router.post("/coach", response_model=AICoachChatResponse, dependencies=[Depends(rate_limit_ai)])
async def chat_with_coach(
    req: AICoachChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    history_dicts = [{"role": m.role, "content": m.content} for m in req.history]
    result = await generate_ai_coach_response(
        user_id=current_user.id,
        user_message=req.message,
        conversation_history=history_dicts,
        db=db
    )
    return AICoachChatResponse(
        reply=result["reply"],
        action_type=result.get("action_type", "advice"),
        suggested_quests=result.get("suggested_quests")
    )


@router.post("/quest-guide", response_model=QuestGuideResponse, dependencies=[Depends(rate_limit_ai)])
async def quest_tactical_guide(
    req: QuestGuideRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    history_dicts = [{"role": m.role, "content": m.content} for m in req.history]
    result = await generate_quest_guide_response(
        user_id=current_user.id,
        quest_title=req.quest_title,
        quest_category=req.quest_category,
        quest_duration=req.quest_duration,
        quest_notes=req.quest_notes or "",
        user_query=req.user_query,
        conversation_history=history_dicts,
        db=db
    )
    return QuestGuideResponse(
        reply=result["reply"],
        action_type=result.get("action_type", "tactical_guide")
    )
