import json
import logging
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.config import settings
from app.models.models import User, Profile, Goal, Quest, Streak, ScheduleBlock, Habit, Workout

logger = logging.getLogger(__name__)


async def generate_ai_coach_response(
    user_id: int,
    user_message: str,
    conversation_history: List[Dict[str, str]],
    db: AsyncSession
) -> Dict[str, Any]:
    # 1. Gather rich user context
    user_res = await db.execute(select(User).where(User.id == user_id))
    user = user_res.scalars().first()

    prof_res = await db.execute(select(Profile).where(Profile.user_id == user_id))
    profile = prof_res.scalars().first()

    goals_res = await db.execute(select(Goal).where(Goal.user_id == user_id, Goal.status == "active"))
    goals = goals_res.scalars().all()

    quests_res = await db.execute(select(Quest).where(Quest.user_id == user_id))
    quests = quests_res.scalars().all()

    streaks_res = await db.execute(select(Streak).where(Streak.user_id == user_id))
    streaks = streaks_res.scalars().all()

    habits_res = await db.execute(select(Habit).where(Habit.user_id == user_id))
    habits = habits_res.scalars().all()

    # Format structured context
    user_name = user.name if user else "Hunter"
    level = profile.level if profile else 1
    rank = profile.rank if profile else "E"
    total_xp = profile.total_xp if profile else 0
    current_xp = profile.current_xp if profile else 0
    xp_to_next = profile.xp_to_next_level if profile else 100
    fitness_lvl = user.fitness_level if user else "beginner"
    wake_time = user.wake_time if user else "07:00"
    sleep_time = user.sleep_time if user else "23:00"

    attributes_str = (
        f"STR: {profile.str_points if profile else 10} | "
        f"END: {profile.end_points if profile else 10} | "
        f"INT: {profile.int_points if profile else 10} | "
        f"FOC: {profile.foc_points if profile else 10} | "
        f"DEX: {profile.dex_points if profile else 10} | "
        f"DISC: {profile.disc_points if profile else 10} | "
        f"SOC: {profile.soc_points if profile else 10} | "
        f"CRE: {profile.cre_points if profile else 10}"
    )

    goals_str = ", ".join([f"{g.title} (Priority: {g.priority}/5, Category: {g.category})" for g in goals]) or "None active"
    streaks_str = ", ".join([f"{s.activity_type}: {s.current_length} days" for s in streaks]) or "None active"
    habits_str = ", ".join([f"{h.name} ({h.frequency})" for h in habits]) or "None active"

    today_pending_quests = [f"{q.title} ({q.duration_minutes}m, +{q.xp_reward}XP)" for q in quests if q.status == "pending"]
    today_completed_quests = [f"{q.title} (+{q.xp_reward}XP)" for q in quests if q.status == "completed"]

    system_prompt = f"""You are an intelligent, friendly personal coach and life optimizer in the LevelUP app.

About {user_name}:
- Level {level} ({current_xp}/{xp_to_next} XP to next level), Rank {rank}
- Wake up: {wake_time} · Bedtime: {sleep_time} · Fitness: {fitness_lvl}
- Attributes: {attributes_str}
- Active goals: {goals_str}
- Habits: {habits_str}
- Streaks: {streaks_str}
- Today — Pending: {', '.join(today_pending_quests) if today_pending_quests else 'None'}
- Today — Completed: {', '.join(today_completed_quests) if today_completed_quests else 'None yet'}

COACHING GUIDELINES:
1. Be warm, practical, and motivating — like a knowledgeable friend, not a drill sergeant.
2. Use clear, readable language. Format responses with bullet points, bold highlights, and short paragraphs.
3. Give realistic, specific advice. Never suggest unrealistic targets (e.g., 100 pushups for a beginner). Tailor fitness advice to their level. If they go to the gym, focus on their study/hobby quests instead.
4. When they mention a time constraint (e.g. "60 minutes"), give an exact time-blocked plan with XP estimates.
5. If they mention fatigue, illness, or burnout — suggest lighter alternatives, rest, and recovery strategies.
6. Keep replies focused and under 250 words unless they ask for a detailed plan.
7. You can reference their quests, attributes, and streaks to make advice feel personalized."""

    # 2. Try Google Gemini API first
    if settings.GEMINI_API_KEY:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.GEMINI_API_KEY)

            # Build conversational turns
            contents = []
            for msg in conversation_history[-6:]:
                role = "user" if msg.get("role") == "user" else "model"
                contents.append(types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg.get("content", ""))]
                ))
            contents.append(types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_message)]
            ))

            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7,
                max_output_tokens=700,
            )

            # Run in threadpool since google-genai Client is synchronous
            import asyncio
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=settings.GEMINI_MODEL or "gemini-2.5-flash",
                contents=contents,
                config=config,
            )

            if response and response.text:
                return {
                    "reply": response.text.strip(),
                    "action_type": "gemini_ai_response"
                }
        except Exception as e:
            logger.warning(f"Gemini API invocation failed: {e}. Falling back to Rule-Based Engine.")

    # 3. Intelligent Game System Fallback Engine
    msg_lower = user_message.lower()

    if "90 min" in msg_lower or "1.5 hour" in msg_lower or "hour and a half" in msg_lower:
        reply = f"""**[ SYSTEM OPTIMIZATION PROTOCOL ]**

**Hunter {user_name}**, available time window detected: **90 Minutes**.

Here is your optimized allocation to maximize attribute balance and XP yield:
* ⚔️ **Core Study & Revision**: 45 Minutes (`+90 XP`, `+20 INT`, `+10 FOC`)
* ⚡ **Conditioning & Mobility**: 30 Minutes (`+60 XP`, `+15 STR`, `+10 END`)
* 🎸 **Creative Wind-Down / Reading**: 15 Minutes (`+30 XP`, `+8 DEX` / `+8 INT`)

**Expected Session Rewards**: `+180 XP` | Rank Score Impact: `+2.4 pts`
*System recommendation: Start with the study quest while cognitive stamina pool is peak.*"""

    elif "60 min" in msg_lower or "1 hour" in msg_lower or "short time" in msg_lower:
        reply = f"""**[ QUICK-BURST QUEST ALLOCATION ]**

**Hunter {user_name}**, engaging 60-Minute Blitz Sequence:
* ⚔️ **Deep Focus Sprint (GATE / Study / Project)**: 35 Minutes (`+70 XP`, `+15 INT`, `+10 FOC`)
* ⚡ **Bodyweight & Core Circuit**: 20 Minutes (`+45 XP`, `+10 STR`, `+5 END`)
* 🧘 **Recovery & Hydration Protocol**: 5 Minutes (`+10 DISC`)

**Expected XP Yield**: `+125 XP`. Initiate when ready!"""

    elif "tired" in msg_lower or "exhausted" in msg_lower or "fatigue" in msg_lower or "sick" in msg_lower:
        reply = f"""**[ SYSTEM HEALTH ADVISORY: RECOVERY MODE ]**

Fatigue detected, **Hunter {user_name}**. Sustainable progression requires tactical recovery.

**Adaptive Action Plan**:
* 🛡️ Use a **Recovery Token** from your depot if needed to shield your active streaks.
* 🔄 Replace high-intensity physical workouts with **15-Min Mobility & Stretching** (`+25 XP`, `+8 END`).
* 📖 Switch heavy problem sets to **Light Reading / Concept Review** for 20 minutes (`+30 XP`, `+5 INT`).
* 🛌 Target sleep protocol for **{sleep_time}** to restore full stamina pool."""

    elif "gate" in msg_lower or "study" in msg_lower or "exam" in msg_lower:
        reply = f"""**[ COGNITIVE ATTRIBUTE ACCELERATION: INT & FOC ]**

To maximize your GATE & Academic progress, **Hunter {user_name}**:
* 🧠 **Morning Prime**: Allocate a 45–60 minute deep focus block before midday.
* ⏱️ **Active Recall Technique**: Test yourself on 5 core formulas/problems per session.
* 📈 **Stat Synergy**: Every 45m deep study session grants `+20 INT` and `+15 FOC`, accelerating your progression toward higher Hunter Ranks."""

    elif "streak" in msg_lower or "habit" in msg_lower:
        reply = f"""**[ STREAK MULTIPLIER STATUS ]**

**Hunter {user_name}**, consistency is your greatest stat multiplier!
* Active Streaks: **{streaks_str}**
* Current Streak XP Multiplier: **+{(min(len(streaks) * 5, 50))}% Bonus XP** per completed quest.
* Maintaining streaks unlocks titles like **Iron Will** and heavily weights your weekly Rank evaluation."""

    else:
        reply = f"""**[ SYSTEM OPERATOR ONLINE ]**

Greetings, **Hunter {user_name}** (Level {level} | Rank {rank}).
The System is monitoring your daily progress:
* **Active Quests**: {len(today_pending_quests)} pending | {len(today_completed_quests)} completed
* **Primary Objective**: Advance all 8 attributes uniformly while defending your active streaks.

How would you like to optimize your schedule, adjust quest difficulty, or allocate today's free slots?"""

    return {
        "reply": reply,
        "action_type": "rule_based_response"
    }


async def generate_quest_guide_response(
    user_id: int,
    quest_title: str,
    quest_category: str,
    quest_duration: int,
    quest_notes: str,
    user_query: str,
    conversation_history: List[Dict[str, str]],
    db: AsyncSession
) -> Dict[str, Any]:
    """
    Dedicated AI Tactical Guide for in-quest problem solving, doubt clearing,
    conceptual explanations (e.g. GATE prep, algorithms), physical form correction,
    and step-by-step quest breakdowns.
    """
    user_res = await db.execute(select(User).where(User.id == user_id))
    user = user_res.scalars().first()

    prof_res = await db.execute(select(Profile).where(Profile.user_id == user_id))
    profile = prof_res.scalars().first()

    user_name = user.name if user else "Hunter"
    level = profile.level if profile else 1
    rank = profile.rank if profile else "E"

    system_prompt = f"""You are the LEVELUP In-Quest Tactical AI Assistant — an elite mentor, expert problem solver, and tactical advisor embedded directly in the Hunter's active Quest session.

HUNTER DOSSIER:
- Name: Hunter {user_name}
- Level: {level} | Rank: {rank}

ACTIVE QUEST PARAMETERS:
- Title: "{quest_title}"
- Category: {quest_category}
- Duration: {quest_duration} Minutes
- Tactical Protocol / Notes: {quest_notes or 'Standard focus session'}

YOUR MISSION & CAPABILITIES:
1. Doubt Solving & Clear Explanations:
   - If this is a Study/GATE/Academic quest: Provide crystal-clear explanations of formulas, algorithms, engineering principles, or active recall questions. Solve doubts step-by-step with intuitive analogies and examples.
   - If this is a Coding/Technical quest: Provide concise, bug-free code examples, architecture breakdowns, or debugging steps.
   - If this is a Fitness/Conditioning quest: Provide biomechanical form cues, injury prevention tips, breathing pacing, or scalable alternatives for joint safety.
   - If this is Music/Guitar/Art: Explain fretboard positions, fingerings, phrasing, or rhythm exercises.
2. Tactical Quest Decomposition:
   - If the Hunter asks for a roadmap or feels stuck, break the remaining time down into 2-3 actionable micro-steps.
3. Tone & Style:
   - High-tech, motivating, clear, and concise.
   - Use bold headers, bulleted steps, and clean markdown code blocks where applicable.
   - Address the user as 'Hunter {user_name}'. Keep the answer focused on helping them succeed in THIS quest."""

    if settings.GEMINI_API_KEY:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.GEMINI_API_KEY)

            contents = []
            for msg in conversation_history[-6:]:
                role = "user" if msg.get("role") == "user" else "model"
                contents.append(types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=msg.get("content", ""))]
                ))
            contents.append(types.Content(
                role="user",
                parts=[types.Part.from_text(text=user_query)]
            ))

            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.65,
                max_output_tokens=800,
            )

            import asyncio
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=settings.GEMINI_MODEL or "gemini-2.5-flash",
                contents=contents,
                config=config,
            )

            if response and response.text:
                return {
                    "reply": response.text.strip(),
                    "action_type": "gemini_quest_guide"
                }
        except Exception as e:
            logger.warning(f"Quest Guide Gemini call failed: {e}. Using fallback.")

    # Rule-based Tactical Fallback
    q_lower = user_query.lower()
    if "break" in q_lower or "step" in q_lower or "plan" in q_lower:
        reply = f"""**[ TACTICAL QUEST DECOMPOSITION: {quest_title} ]**

**Hunter {user_name}**, dividing your {quest_duration}-minute window into high-yield micro-phases:

* ⏱️ **Phase 1: Setup & Warmup ({max(quest_duration // 4, 5)} mins)**: Review prerequisites, clear distractions, and establish your target benchmark.
* ⚔️ **Phase 2: Deep Execution ({max(quest_duration // 2, 10)} mins)**: High-density active recall / execution without task-switching.
* 📈 **Phase 3: Review & Synthesis ({max(quest_duration // 4, 5)} mins)**: Summarize key formulas/insights or complete cooldown stretch.

Initiate Phase 1 now!"""
    else:
        reply = f"""**[ TACTICAL ASSISTANT: {quest_title} ]**

**Hunter {user_name}**, analyzing your query regarding **{quest_title}**:
* **Protocol Focus**: Ensure strict technique and progressive focus during this {quest_duration}m session.
* **Guidance**: Break down the problem into fundamental components and test each piece systematically.

Need specific formula steps, micro-task breakdowns, or exercise alternatives?"""

    return {
        "reply": reply,
        "action_type": "rule_based_quest_guide"
    }

