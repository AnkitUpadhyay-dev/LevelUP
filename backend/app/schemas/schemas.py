from datetime import datetime, date
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# ================= AUTH & USER =================

class Token(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    expires_in: Optional[int] = None
    user: "UserResponse"


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class DeleteAccountRequest(BaseModel):
    password: str


class DeviceTokenRequest(BaseModel):
    token: str = Field(..., min_length=10, max_length=512)
    platform: str = Field("android", pattern="^(android|ios|web)$")


class TokenPayload(BaseModel):
    sub: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str = "Hunter"


class UserBase(BaseModel):
    name: str
    email: str
    age: Optional[int] = Field(None, ge=1, le=120, description="Age in years strictly between 1 and 120")
    height: Optional[float] = None
    weight: Optional[float] = None
    gender: Optional[str] = None
    fitness_level: Optional[str] = "beginner"
    wake_time: Optional[str] = "07:00"
    sleep_time: Optional[str] = "23:00"
    is_onboarded: Optional[bool] = False


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str


class UserUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = Field(None, ge=1, le=120, description="Age in years strictly between 1 and 120")
    height: Optional[float] = None
    weight: Optional[float] = None
    gender: Optional[str] = None
    fitness_level: Optional[str] = None
    wake_time: Optional[str] = None
    sleep_time: Optional[str] = None


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    rank: str = "E"
    level: int = 1
    total_xp: int = 0
    current_xp: int = 0
    xp_to_next_level: int = 100
    recovery_tokens: int = 3
    
    # 8 RPG Attributes
    str_points: int = 10
    end_points: int = 10
    int_points: int = 10
    foc_points: int = 10
    dex_points: int = 10
    disc_points: int = 10
    soc_points: int = 10
    cre_points: int = 10


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    profile: Optional[ProfileResponse] = None


# ================= ONBOARDING =================

class FixedScheduleInput(BaseModel):
    day_of_week: int = -1  # -1 = daily, 0=Mon..6=Sun
    start_time: str
    end_time: str
    label: str
    is_fixed: bool = True


class GoalInput(BaseModel):
    title: str
    category: str
    priority: int = 3
    deadline: Optional[datetime] = None


class HobbyInput(BaseModel):
    name: str
    is_primary: bool = False
    icon: str = "🎸"


class OnboardingRequest(BaseModel):
    name: str
    age: Optional[int] = Field(None, ge=1, le=120, description="Age in years strictly between 1 and 120")
    height: Optional[float] = None
    weight: Optional[float] = None
    gender: Optional[str] = None
    fitness_level: str = "beginner"
    wake_time: str = "07:00"
    sleep_time: str = "23:00"
    schedules: List[FixedScheduleInput] = []
    goals: List[GoalInput] = []
    hobbies: List[HobbyInput] = []


# ================= GOALS & HOBBIES =================

class GoalCreate(BaseModel):
    title: str
    category: str
    priority: int = Field(default=3, ge=1, le=5)
    deadline: Optional[datetime] = None


class GoalUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[int] = Field(default=None, ge=1, le=5)
    deadline: Optional[datetime] = None
    status: Optional[str] = None


class GoalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    category: str
    priority: int
    deadline: Optional[datetime] = None
    status: str
    created_at: datetime


class HobbyCreate(BaseModel):
    name: str
    is_primary: bool = False
    icon: str = "🎸"
    notes: Optional[str] = None


class HobbyUpdate(BaseModel):
    name: Optional[str] = None
    is_primary: Optional[bool] = None
    icon: Optional[str] = None
    notes: Optional[str] = None


class HobbyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    is_primary: bool
    icon: str
    notes: Optional[str] = None
    created_at: datetime


# ================= SCHEDULE =================

class ScheduleBlockCreate(BaseModel):
    day_of_week: int = -1
    start_time: str
    end_time: str
    label: str
    is_fixed: bool = True


class ScheduleBlockUpdate(BaseModel):
    day_of_week: Optional[int] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    label: Optional[str] = None
    is_fixed: Optional[bool] = None


class ScheduleBlockResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    day_of_week: int
    start_time: str
    end_time: str
    label: str
    is_fixed: bool


class FreeTimeSlot(BaseModel):
    start_time: str
    end_time: str
    duration_minutes: int


# ================= QUESTS =================

class QuestAttributeRewardSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    attribute: str
    points: int


class QuestCreate(BaseModel):
    title: str
    type: str = "daily"  # daily, weekly, main, side, boss
    duration_minutes: int = 30
    difficulty: int = Field(default=1, ge=1, le=5)
    category: str = "Knowledge"
    scheduled_date: Optional[date] = None
    scheduled_start: Optional[str] = None
    scheduled_end: Optional[str] = None
    deadline: Optional[datetime] = None
    notes: Optional[str] = None
    attribute_rewards: List[QuestAttributeRewardSchema] = []


class QuestUpdate(BaseModel):
    title: Optional[str] = None
    duration_minutes: Optional[int] = None
    difficulty: Optional[int] = None
    status: Optional[str] = None
    scheduled_start: Optional[str] = None
    scheduled_end: Optional[str] = None
    deadline: Optional[datetime] = None
    notes: Optional[str] = None


class QuestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    type: str
    duration_minutes: int
    difficulty: int
    xp_reward: int
    status: str
    category: str
    scheduled_date: Optional[date] = None
    scheduled_start: Optional[str] = None
    scheduled_end: Optional[str] = None
    deadline: Optional[datetime] = None
    parent_quest_id: Optional[int] = None
    notes: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    attribute_rewards: List[QuestAttributeRewardSchema] = []


class RescheduleRequest(BaseModel):
    action: str  # "move", "shorten", "skip"
    new_start_time: Optional[str] = None
    new_end_time: Optional[str] = None
    shorter_duration_minutes: Optional[int] = None


class QuestCompletionResponse(BaseModel):
    quest: QuestResponse
    xp_awarded: int
    new_level: int
    leveled_up: bool
    current_xp: int
    xp_to_next_level: int
    total_xp: int
    rank: str
    attributes_gained: Dict[str, int]
    streak_update: Optional[Dict[str, Any]] = None
    new_achievements: List[Dict[str, Any]] = []


# ================= PROGRESSION & ATTRIBUTES =================

class AttributeRadarItem(BaseModel):
    attribute: str
    value: int
    fullMark: int = 100


class RankInfo(BaseModel):
    current_rank: str
    next_rank: Optional[str]
    score: float
    xp_component: float
    completion_rate_component: float
    streak_component: float
    attribute_component: float
    rank_ladder: List[str] = ["E", "D", "C", "B", "A", "S", "SS", "SSS"]


class ProgressionOverviewResponse(BaseModel):
    profile: ProfileResponse
    attributes_radar: List[AttributeRadarItem]
    rank_info: RankInfo
    recent_xp_transactions: List[Dict[str, Any]]
    active_streaks: List[Dict[str, Any]]


# ================= HABITS & WORKOUTS =================

class HabitCreate(BaseModel):
    name: str
    frequency: str = "daily"
    icon: str = "⚡"
    category: str = "Discipline"


class HabitLogEntry(BaseModel):
    logged_date: date
    completed: bool


class HabitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    frequency: str
    icon: str
    category: str
    created_at: datetime
    today_completed: bool = False
    streak: int = 0
    recent_history: List[HabitLogEntry] = []


class WorkoutCreate(BaseModel):
    title: str
    exercises_json: Optional[Any] = None
    duration_minutes: int = 45
    difficulty: int = 2


class WorkoutResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    exercises_json: Optional[Any] = None
    duration_minutes: int
    difficulty: int
    created_at: datetime


class WorkoutLogCreate(BaseModel):
    workout_id: int
    sets_reps_json: Optional[Any] = None
    notes: Optional[str] = None


class WorkoutLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workout_id: int
    user_id: int
    completed_at: datetime
    sets_reps_json: Optional[Any] = None
    notes: Optional[str] = None


# ================= ANALYTICS =================

class DailyReportResponse(BaseModel):
    date: date
    total_xp_earned: int
    quests_completed: int
    quests_total: int
    completion_rate: float
    day_rank: str  # A, B, C, D, F
    attributes_gained: Dict[str, int]
    message: str


class WeeklyReportResponse(BaseModel):
    start_date: date
    end_date: date
    total_xp: int
    quest_completion_rate: float
    category_breakdown: Dict[str, int]
    daily_xp_trend: List[Dict[str, Any]]
    streaks_summary: List[Dict[str, Any]]
    ai_insights: str


# ================= AI COACH =================

class AICoachMessage(BaseModel):
    role: str  # user, assistant, system
    content: str


class AICoachChatRequest(BaseModel):
    message: str
    history: List[AICoachMessage] = []


class AICoachChatResponse(BaseModel):
    reply: str
    action_type: Optional[str] = None  # "plan_recommendation", "advice", "cheer"
    suggested_quests: Optional[List[Dict[str, Any]]] = None


class QuestGuideRequest(BaseModel):
    quest_id: Optional[int] = None
    quest_title: str
    quest_category: str = "Knowledge"
    quest_duration: int = 30
    quest_notes: Optional[str] = None
    user_query: str
    history: List[AICoachMessage] = []


class QuestGuideResponse(BaseModel):
    reply: str
    action_type: str = "tactical_guide"
    key_takeaways: Optional[List[str]] = None


# ================= ACHIEVEMENTS & NOTIFICATIONS =================

class AchievementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    description: str
    icon_url: str
    xp_reward: int
    unlocked: bool = False
    unlocked_at: Optional[datetime] = None


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    type: str
    title: str
    message: str
    is_read: bool
    created_at: datetime

