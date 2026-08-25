import pytest
from app.services.progression_engine import calculate_xp_for_level, calculate_quest_xp
from app.services.scheduling_engine import calculate_free_slots
from app.services.fitness_engine import is_gym_goer, generate_realistic_fitness_quest
from app.models.models import ScheduleBlock, Hobby, Goal


def test_progression_formulas():
    # Test level 1, 2, 5 formulas: floor(100 * level^1.5)
    assert calculate_xp_for_level(1) == 100
    assert calculate_xp_for_level(2) == 282
    assert calculate_xp_for_level(5) == 1118

    # Test XP with difficulty & streak bonuses
    # base 50, diff 1, streak 0 -> 50 * (1 + 0.2) = 60
    assert calculate_quest_xp(base_xp=50, difficulty=1, streak_length=0) == 60
    # base 50, diff 3, streak 5 -> 50 * (1.6) * (1 + 0.25) = 100
    assert calculate_quest_xp(base_xp=50, difficulty=3, streak_length=5) == 100


def test_scheduling_free_slots():
    # Wake at 07:00 (420 min), sleep at 23:00 (1380 min)
    # Fixed block: 09:00 (540 min) to 17:00 (1020 min)
    block = ScheduleBlock(
        user_id=1,
        day_of_week=0,
        start_time="09:00",
        end_time="17:00",
        label="College",
        is_fixed=True
    )
    free_slots = calculate_free_slots("07:00", "23:00", [block])
    
    # Expect 2 free slots: (07:00 to 09:00 -> 420 to 540) and (17:00 to 23:00 -> 1020 to 1380)
    assert len(free_slots) == 2
    assert free_slots[0] == (420, 540)
    assert free_slots[1] == (1020, 1380)


def test_fitness_engine_gym_detection_and_realistic_plans():
    # 1. Gym Detection
    gym_hobby = Hobby(user_id=1, name="Gym & Weightlifting", is_primary=True)
    guitar_hobby = Hobby(user_id=1, name="Guitar Soloing", is_primary=False)
    
    assert is_gym_goer([gym_hobby, guitar_hobby]) is True
    assert is_gym_goer([guitar_hobby]) is False

    # 2. Realistic Fitness Plan Generation (No naive 100 pushups or 10km runs)
    sedentary_quest = generate_realistic_fitness_quest(fitness_level="sedentary", available_duration=30)
    assert "Mobility" in sedentary_quest["title"] or "Foundation" in sedentary_quest["title"]
    assert sedentary_quest["duration"] <= 20
    assert "Wall pushups" in sedentary_quest["notes"] or "Incline" in sedentary_quest["notes"]
    assert "100 pushups" not in sedentary_quest["notes"]

    intermediate_quest = generate_realistic_fitness_quest(fitness_level="intermediate", available_duration=40)
    assert "Calisthenics" in intermediate_quest["title"]
    assert intermediate_quest["duration"] <= 35
    assert "pushups" in intermediate_quest["notes"]
