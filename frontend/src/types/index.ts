export interface User {
  id: number;
  email: string;
  name: string;
  age?: number;
  height?: number;
  weight?: number;
  gender?: string;
  fitness_level: string;
  wake_time: string;
  sleep_time: string;
  is_onboarded: boolean;
  created_at: string;
  profile?: Profile;
}

export interface Profile {
  id: number;
  user_id: number;
  avatar_url?: string;
  bio?: string;
  rank: 'E' | 'D' | 'C' | 'B' | 'A' | 'S' | 'SS' | 'SSS';
  level: number;
  total_xp: number;
  current_xp: number;
  xp_to_next_level: number;
  recovery_tokens: number;
  
  // 8 RPG Attributes
  str_points: number;
  end_points: number;
  int_points: number;
  foc_points: number;
  dex_points: number;
  disc_points: number;
  soc_points: number;
  cre_points: number;
}

export interface QuestAttributeReward {
  id?: number;
  attribute: 'STR' | 'END' | 'INT' | 'FOC' | 'DEX' | 'DISC' | 'SOC' | 'CRE';
  points: number;
}

export interface Quest {
  id: number;
  user_id: number;
  title: string;
  type: 'daily' | 'weekly' | 'main' | 'side' | 'boss';
  duration_minutes: number;
  difficulty: number;
  xp_reward: number;
  status: 'pending' | 'active' | 'completed' | 'skipped';
  category: string;
  scheduled_date?: string;
  scheduled_start?: string;
  scheduled_end?: string;
  deadline?: string;
  parent_quest_id?: number;
  notes?: string;
  created_at: string;
  completed_at?: string;
  attribute_rewards: QuestAttributeReward[];
}

export interface QuestCompletionResult {
  quest: Quest;
  xp_awarded: number;
  new_level: number;
  leveled_up: boolean;
  current_xp: number;
  xp_to_next_level: number;
  total_xp: number;
  rank: string;
  attributes_gained: Record<string, number>;
  streak_update?: {
    current: number;
    longest: number;
    status: string;
  };
  new_achievements: Array<{
    code: string;
    name: string;
    description: string;
    icon_url: string;
    xp_reward: number;
  }>;
}

export interface Goal {
  id: number;
  user_id: number;
  title: string;
  category: string;
  priority: number;
  deadline?: string;
  status: string;
  created_at: string;
}

export interface Hobby {
  id: number;
  user_id: number;
  name: string;
  is_primary: boolean;
  icon: string;
  notes?: string;
  created_at: string;
}

export interface ScheduleBlock {
  id: number;
  user_id: number;
  day_of_week: number;
  start_time: string;
  end_time: string;
  label: string;
  is_fixed: boolean;
}

export interface FreeTimeSlot {
  start_time: string;
  end_time: string;
  duration_minutes: number;
}

export interface AttributeRadarItem {
  attribute: string;
  value: number;
  fullMark: number;
}

export interface RankInfo {
  current_rank: string;
  next_rank?: string;
  score: number;
  xp_component: number;
  completion_rate_component: number;
  streak_component: number;
  attribute_component: number;
  rank_ladder: string[];
}

export interface ProgressionOverview {
  profile: Profile;
  attributes_radar: AttributeRadarItem[];
  rank_info: RankInfo;
  recent_xp_transactions: Array<{
    id: number;
    amount: number;
    source: string;
    created_at: string;
  }>;
  active_streaks: Array<{
    id: number;
    activity_type: string;
    current_length: number;
    longest_length: number;
    last_activity_date?: string;
  }>;
}

export interface Habit {
  id: number;
  user_id: number;
  name: string;
  frequency: string;
  icon: string;
  category: string;
  created_at: string;
  today_completed: boolean;
  streak: number;
  recent_history: Array<{
    logged_date: string;
    completed: boolean;
  }>;
}

export interface Workout {
  id: number;
  user_id: number;
  title: string;
  exercises_json?: Array<{
    name: string;
    target_sets: number;
    target_reps: number | string;
    weight?: string;
  }>;
  duration_minutes: number;
  difficulty: number;
  created_at: string;
}

export interface WorkoutLog {
  id: number;
  workout_id: number;
  user_id: number;
  completed_at: string;
  sets_reps_json?: any;
  notes?: string;
}

export interface DailyReport {
  date: string;
  total_xp_earned: number;
  quests_completed: number;
  quests_total: number;
  completion_rate: number;
  day_rank: 'A' | 'B' | 'C' | 'D' | 'F';
  attributes_gained: Record<string, number>;
  message: string;
}

export interface WeeklyReport {
  start_date: string;
  end_date: string;
  total_xp: number;
  quest_completion_rate: number;
  category_breakdown: Record<string, number>;
  daily_xp_trend: Array<{
    date: string;
    xp: number;
    completed: number;
    total: number;
  }>;
  streaks_summary: Array<{
    activity: string;
    streak: number;
    best: number;
  }>;
  ai_insights: string;
}

export interface Achievement {
  id: number;
  code: string;
  name: string;
  description: string;
  icon_url: string;
  xp_reward: number;
  unlocked: boolean;
  unlocked_at?: string;
}

export interface NotificationItem {
  id: number;
  user_id: number;
  type: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}
