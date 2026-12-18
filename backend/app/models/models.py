from datetime import datetime, date, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Date, ForeignKey, Text, JSON, Index
)
from sqlalchemy.orm import relationship
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False, default="Hunter")
    age = Column(Integer, nullable=True)
    height = Column(Float, nullable=True)  # cm
    weight = Column(Float, nullable=True)  # kg
    gender = Column(String(50), nullable=True)
    fitness_level = Column(String(50), default="beginner")  # sedentary, beginner, intermediate, advanced
    wake_time = Column(String(10), default="07:00")
    sleep_time = Column(String(10), default="23:00")
    is_onboarded = Column(Boolean, default=False)
    email_verified = Column(Boolean, default=False)
    verification_token = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relationships
    profile = relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    goals = relationship("Goal", back_populates="user", cascade="all, delete-orphan")
    hobbies = relationship("Hobby", back_populates="user", cascade="all, delete-orphan")
    schedules = relationship("ScheduleBlock", back_populates="user", cascade="all, delete-orphan")
    quests = relationship("Quest", back_populates="user", cascade="all, delete-orphan")
    attribute_snapshots = relationship("AttributeSnapshot", back_populates="user", cascade="all, delete-orphan")
    xp_transactions = relationship("XPTransaction", back_populates="user", cascade="all, delete-orphan")
    streaks = relationship("Streak", back_populates="user", cascade="all, delete-orphan")
    habits = relationship("Habit", back_populates="user", cascade="all, delete-orphan")
    habit_logs = relationship("HabitLog", back_populates="user", cascade="all, delete-orphan")
    workouts = relationship("Workout", back_populates="user", cascade="all, delete-orphan")
    workout_logs = relationship("WorkoutLog", back_populates="user", cascade="all, delete-orphan")
    user_achievements = relationship("UserAchievement", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
    device_tokens = relationship("DeviceToken", back_populates="user", cascade="all, delete-orphan")


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    avatar_url = Column(String(500), nullable=True)
    bio = Column(Text, nullable=True)
    rank = Column(String(10), default="E")  # E, D, C, B, A, S, SS, SSS
    level = Column(Integer, default=1)
    total_xp = Column(Integer, default=0)
    current_xp = Column(Integer, default=0)
    xp_to_next_level = Column(Integer, default=100)
    recovery_tokens = Column(Integer, default=3)
    
    # 8 Attribute levels
    str_points = Column(Integer, default=10)
    end_points = Column(Integer, default=10)
    int_points = Column(Integer, default=10)
    foc_points = Column(Integer, default=10)
    dex_points = Column(Integer, default=10)
    disc_points = Column(Integer, default=10)
    soc_points = Column(Integer, default=10)
    cre_points = Column(Integer, default=10)

    user = relationship("User", back_populates="profile")


class Goal(Base):
    __tablename__ = "goals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    category = Column(String(50), nullable=False)  # Fitness, Knowledge, Hobbies, Personal Development
    priority = Column(Integer, default=3)  # 1 to 5
    deadline = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(50), default="active")  # active, completed, paused
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="goals")


class Hobby(Base):
    __tablename__ = "hobbies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    is_primary = Column(Boolean, default=False)
    icon = Column(String(50), default="🎸")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="hobbies")


class ScheduleBlock(Base):
    __tablename__ = "schedules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    day_of_week = Column(Integer, nullable=False, default=-1)  # -1 = All days, 0 = Mon, 6 = Sun
    start_time = Column(String(10), nullable=False)  # "09:00"
    end_time = Column(String(10), nullable=False)    # "17:00"
    label = Column(String(255), nullable=False)     # "Classes / Work"
    is_fixed = Column(Boolean, default=True)

    user = relationship("User", back_populates="schedules")


class Quest(Base):
    __tablename__ = "quests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    type = Column(String(50), default="daily")  # daily, weekly, main, side, boss
    duration_minutes = Column(Integer, default=30)
    difficulty = Column(Integer, default=1)  # 1 to 5
    xp_reward = Column(Integer, default=50)
    status = Column(String(50), default="pending")  # pending, active, completed, skipped
    category = Column(String(50), default="Knowledge")
    
    scheduled_date = Column(Date, default=date.today)
    scheduled_start = Column(String(10), nullable=True)  # "17:00"
    scheduled_end = Column(String(10), nullable=True)    # "17:45"
    deadline = Column(DateTime(timezone=True), nullable=True)
    parent_quest_id = Column(Integer, ForeignKey("quests.id", ondelete="SET NULL"), nullable=True)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="quests")
    attribute_rewards = relationship("QuestAttributeReward", back_populates="quest", cascade="all, delete-orphan")


class QuestAttributeReward(Base):
    __tablename__ = "quest_attribute_rewards"

    id = Column(Integer, primary_key=True, index=True)
    quest_id = Column(Integer, ForeignKey("quests.id", ondelete="CASCADE"), nullable=False)
    attribute = Column(String(10), nullable=False)  # STR, END, INT, FOC, DEX, DISC, SOC, CRE
    points = Column(Integer, default=5)

    quest = relationship("Quest", back_populates="attribute_rewards")


class AttributeSnapshot(Base):
    __tablename__ = "attribute_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    attribute = Column(String(10), nullable=False)
    value = Column(Integer, nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="attribute_snapshots")


class XPTransaction(Base):
    __tablename__ = "xp_transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Integer, nullable=False)
    source = Column(String(50), default="quest")  # quest, achievement, streak_bonus, daily_bonus
    quest_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="xp_transactions")


class Streak(Base):
    __tablename__ = "streaks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    activity_type = Column(String(50), nullable=False)  # workout, reading, study, guitar, overall
    current_length = Column(Integer, default=0)
    longest_length = Column(Integer, default=0)
    last_activity_date = Column(Date, nullable=True)

    user = relationship("User", back_populates="streaks")


class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    frequency = Column(String(50), default="daily")
    icon = Column(String(50), default="⚡")
    category = Column(String(50), default="Discipline")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="habits")
    logs = relationship("HabitLog", back_populates="habit", cascade="all, delete-orphan")


class HabitLog(Base):
    __tablename__ = "habit_logs"

    id = Column(Integer, primary_key=True, index=True)
    habit_id = Column(Integer, ForeignKey("habits.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    logged_date = Column(Date, default=date.today)
    completed = Column(Boolean, default=True)

    habit = relationship("Habit", back_populates="logs")
    user = relationship("User", back_populates="habit_logs")


class Workout(Base):
    __tablename__ = "workouts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    exercises_json = Column(JSON, nullable=True)  # List of {name, target_sets, target_reps, weight}
    duration_minutes = Column(Integer, default=45)
    difficulty = Column(Integer, default=2)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="workouts")
    logs = relationship("WorkoutLog", back_populates="workout", cascade="all, delete-orphan")


class WorkoutLog(Base):
    __tablename__ = "workout_logs"

    id = Column(Integer, primary_key=True, index=True)
    workout_id = Column(Integer, ForeignKey("workouts.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    completed_at = Column(DateTime(timezone=True), default=utcnow)
    sets_reps_json = Column(JSON, nullable=True)
    notes = Column(Text, nullable=True)

    workout = relationship("Workout", back_populates="logs")
    user = relationship("User", back_populates="workout_logs")


class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(100), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    icon_url = Column(String(100), default="🏆")
    xp_reward = Column(Integer, default=100)

    user_achievements = relationship("UserAchievement", back_populates="achievement", cascade="all, delete-orphan")


class UserAchievement(Base):
    __tablename__ = "user_achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    achievement_id = Column(Integer, ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False)
    unlocked_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="user_achievements")
    achievement = relationship("Achievement", back_populates="user_achievements")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(50), default="system")  # quest_reminder, streak_warning, level_up, achievement, daily_summary
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="notifications")


class QuestEvent(Base):
    """
    Research event log for quest assignments, status transitions, and behavioral telemetry.
    Supports off-policy evaluation (OPE) via logged policy propensity and context_json.
    All user identifiers are stored in pseudonymous hashed format.
    """
    __tablename__ = "quest_events"

    id = Column(Integer, primary_key=True, index=True)
    user_id_hash = Column(String(32), index=True, nullable=False)
    quest_id = Column(Integer, nullable=True, index=True)
    quest_type = Column(String(50), default="daily")
    difficulty = Column(Integer, default=1)
    time_slot = Column(String(20), default="morning")  # morning, afternoon, evening, night
    est_minutes = Column(Integer, default=30)
    actual_minutes = Column(Integer, nullable=True)
    assigned_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(30), default="assigned")  # assigned, completed, skipped, expired
    policy_name = Column(String(50), default="rule_engine")
    propensity = Column(Float, default=1.0)
    experiment_arm = Column(String(50), default="control")
    context_json = Column(JSON, nullable=True)
    model_version = Column(String(50), default="v1.0")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class FatigueLog(Base):
    """
    Physical and cognitive training impulse logs for fitness-fatigue modeling.
    Captures session-RPE, duration, TRIMP components, and subjective fatigue flags.
    """
    __tablename__ = "fatigue_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id_hash = Column(String(32), index=True, nullable=False)
    logged_date = Column(Date, default=date.today, nullable=False)
    session_rpe = Column(Float, nullable=False)  # 1 to 10 Borg CR10 scale
    duration_minutes = Column(Float, nullable=False)
    heart_rate_avg = Column(Float, nullable=True)
    heart_rate_max = Column(Float, nullable=True)
    resting_hr = Column(Float, nullable=True)
    load_score = Column(Float, nullable=False)  # session-RPE x duration or TRIMP
    is_cognitive = Column(Boolean, default=False)  # True for non-physical study/work load
    pain_or_illness = Column(Boolean, default=False)  # Hard safety override
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class RefreshToken(Base):
    """Server-side stored refresh tokens supporting rotation and explicit revocation on logout."""
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="refresh_tokens")


class DeviceToken(Base):
    """Push notification device tokens (Firebase Cloud Messaging for Android / APNs for iOS)."""
    __tablename__ = "device_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token = Column(String(512), unique=True, index=True, nullable=False)
    platform = Column(String(20), default="android", nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="device_tokens")


# Composite performance indexes on high-frequency filter columns
Index("ix_quests_user_date", Quest.user_id, Quest.scheduled_date)
Index("ix_quests_user_status", Quest.user_id, Quest.status)
Index("ix_habit_logs_habit_date", HabitLog.habit_id, HabitLog.logged_date)
Index("ix_notifications_user_read", Notification.user_id, Notification.is_read)



