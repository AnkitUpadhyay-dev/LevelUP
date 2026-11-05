import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.core.database import init_db, engine, Base


@pytest.mark.asyncio
async def test_full_system_flow():
    # Drop and recreate all tables so schema changes are always applied fresh
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Health check
        res = await client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "online"

        # 2. Register
        import uuid
        test_email = f"alex.hunter.{uuid.uuid4().hex[:8]}@example.com"
        reg_payload = {
            "email": test_email,
            "password": "Password123!",
            "name": "Alex Hunter"
        }
        res = await client.post("/api/auth/register", json=reg_payload)
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        token = data["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Test Invalid Age Bounds (< 1 and > 120)
        invalid_young = {
            "name": "Alex Hunter",
            "age": 0,
            "height": 175.0,
            "weight": 70.0,
            "fitness_level": "beginner",
            "wake_time": "07:00",
            "sleep_time": "23:00",
            "schedules": [],
            "goals": [],
            "hobbies": []
        }
        res_young = await client.post("/api/users/onboard", json=invalid_young, headers=headers)
        assert res_young.status_code in (400, 422)

        invalid_old = dict(invalid_young, age=121)
        res_old = await client.post("/api/users/onboard", json=invalid_old, headers=headers)
        assert res_old.status_code in (400, 422)

        # 4. Complete Valid Onboarding
        onboard_payload = {
            "name": "Alex Hunter",
            "age": 21,
            "height": 175.0,
            "weight": 70.0,
            "fitness_level": "beginner",
            "wake_time": "07:00",
            "sleep_time": "23:00",
            "schedules": [
                {
                    "day_of_week": -1,
                    "start_time": "09:00",
                    "end_time": "17:00",
                    "label": "College Lectures & Commute",
                    "is_fixed": True
                }
            ],
            "goals": [
                {"title": "GATE Prep Revision", "category": "Knowledge", "priority": 5},
                {"title": "Upper Body Strength", "category": "Fitness", "priority": 4},
                {"title": "Learn Guitar Solos", "category": "Hobbies", "priority": 3}
            ],
            "hobbies": [
                {"name": "Guitar", "is_primary": True, "icon": "🎸"}
            ]
        }
        res = await client.post("/api/users/onboard", json=onboard_payload, headers=headers)
        assert res.status_code == 200
        assert res.json()["is_onboarded"] is True

        # 4. Fetch Quests generated today
        res = await client.get("/api/quests", headers=headers)
        assert res.status_code == 200
        quests = res.json()
        assert len(quests) >= 2
        quest_to_test = quests[0]

        # 5. Start and Complete Quest
        res = await client.post(f"/api/quests/{quest_to_test['id']}/start", headers=headers)
        assert res.status_code == 200
        assert res.json()["status"] == "active"

        res = await client.post(f"/api/quests/{quest_to_test['id']}/complete", headers=headers)
        assert res.status_code == 200
        comp_data = res.json()
        assert comp_data["xp_awarded"] > 0
        assert comp_data["total_xp"] >= comp_data["xp_awarded"]

        # 6. Progression Overview
        res = await client.get("/api/progression/overview", headers=headers)
        assert res.status_code == 200
        prog = res.json()
        assert len(prog["attributes_radar"]) == 8
        assert prog["profile"]["total_xp"] >= comp_data["xp_awarded"]

        # 7. AI Coach query
        res = await client.post(
            "/api/ai/coach",
            json={"message": "I only have 90 minutes today, what should I do?"},
            headers=headers
        )
        assert res.status_code == 200
        ai_res = res.json()
        assert "reply" in ai_res and len(ai_res["reply"]) > 20
        assert "90" in ai_res["reply"] or "Hunter" in ai_res["reply"] or "minute" in ai_res["reply"].lower()

        # 8. Daily Analytics Report
        res = await client.get("/api/analytics/daily", headers=headers)
        assert res.status_code == 200
        daily_rep = res.json()
        assert daily_rep["quests_completed"] >= 1

        # 9. Hobby CRUD (Add, Update, Delete)
        res = await client.post(
            "/api/goals/hobbies/add",
            json={"name": "Chess Mastery", "icon": "♟️", "is_primary": False},
            headers=headers
        )
        assert res.status_code == 200
        hobby_data = res.json()
        assert hobby_data["name"] == "Chess Mastery"
        hobby_id = hobby_data["id"]

        # Update hobby
        res = await client.put(
            f"/api/goals/hobbies/{hobby_id}",
            json={"name": "Grandmaster Chess", "icon": "♟️"},
            headers=headers
        )
        assert res.status_code == 200
        assert res.json()["name"] == "Grandmaster Chess"

        # Delete hobby (mistake removal)
        res = await client.delete(f"/api/goals/hobbies/{hobby_id}", headers=headers)
        assert res.status_code == 200

        # 10. Quest Tactical Guide (Doubts & Assistance)
        res = await client.post(
            "/api/ai/quest-guide",
            json={
                "quest_id": quest_to_test["id"],
                "quest_title": quest_to_test["title"],
                "quest_category": quest_to_test["category"],
                "quest_duration": quest_to_test["duration_minutes"],
                "quest_notes": quest_to_test.get("notes") or "",
                "user_query": "How do I break this quest down into 3 steps?"
            },
            headers=headers
        )
        assert res.status_code == 200
        guide_res = res.json()
        assert "reply" in guide_res and len(guide_res["reply"]) > 20
