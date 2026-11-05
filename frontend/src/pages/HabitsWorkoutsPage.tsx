import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  Dumbbell, Flame, Plus, CheckCircle, Clock,
  Calendar, Check, Sparkles, Activity, Shield
} from 'lucide-react';
import { api } from '../services/api';
import { useAuthStore } from '../store/authStore';
import { useQuestStore } from '../store/questStore';
import { Habit, Workout, WorkoutLog } from '../types';
import { GlowCard } from '../components/common/GlowCard';
import { sounds } from '../utils/sound';
import { capitalizeFirstLetter } from '../utils/text';

export const HabitsWorkoutsPage: React.FC = () => {
  const { user } = useAuthStore();
  const { soundEnabled } = useQuestStore();

  const [habits, setHabits] = useState<Habit[]>([]);
  const [workouts, setWorkouts] = useState<Workout[]>([]);
  const [workoutLogs, setWorkoutLogs] = useState<WorkoutLog[]>([]);
  const [loading, setLoading] = useState(true);

  // New Habit Modal
  const [showHabitModal, setShowHabitModal] = useState(false);
  const [newHabit, setNewHabit] = useState({
    name: '',
    frequency: 'daily',
    icon: '⚡',
    category: 'Discipline',
  });

  // Workout Logger Modal
  const [selectedWorkout, setSelectedWorkout] = useState<Workout | null>(null);
  const [workoutNotes, setWorkoutNotes] = useState('');
  const [loggingWorkout, setLoggingWorkout] = useState(false);

  const loadData = async () => {
    try {
      setLoading(true);
      const [habitsData, workoutsData, logsData] = await Promise.all([
        api.habits.getAll(),
        api.workouts.getAll(),
        api.workouts.getLogs(),
      ]);
      setHabits(habitsData);
      setWorkouts(workoutsData);
      setWorkoutLogs(logsData);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleToggleHabit = async (habitId: number) => {
    try {
      if (soundEnabled) sounds.playStartQuest();
      await api.habits.toggleLog(habitId);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreateHabit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.habits.create(newHabit);
      setShowHabitModal(false);
      setNewHabit({ name: '', frequency: 'daily', icon: '⚡', category: 'Discipline' });
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleLogWorkoutSubmit = async () => {
    if (!selectedWorkout) return;
    setLoggingWorkout(true);
    try {
      if (soundEnabled) sounds.playQuestComplete();
      await api.workouts.logWorkout(selectedWorkout.id, selectedWorkout.exercises_json, workoutNotes);
      setSelectedWorkout(null);
      setWorkoutNotes('');
      loadData();
    } catch (err) {
      console.error(err);
    } finally {
      setLoggingWorkout(false);
    }
  };

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <Dumbbell className="w-6 h-6 text-cyan-400" />
            <h1 className="text-2xl font-bold font-hud uppercase tracking-wider text-white">
              Habits & Physical Conditioning
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Build discipline with daily habit matrix and track progressive workout routines.
          </p>
        </div>

        <button
          onClick={() => setShowHabitModal(true)}
          className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider shadow-[0_0_20px_rgba(0,240,255,0.3)] transition-all flex items-center gap-1.5"
        >
          <Plus className="w-4 h-4" /> Add Habit
        </button>
      </div>

      {/* SECTION 1: HABIT MATRIX & STREAKS */}
      <GlowCard glowColor="gold" className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Flame className="w-5 h-5 text-amber-400 fill-amber-400" />
            <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white">
              Daily Habit Consistency Matrix
            </h2>
          </div>
          <span className="text-xs font-mono text-amber-400">+15 XP & DISC Points</span>
        </div>

        <div className="divide-y divide-slate-800/80">
          {habits.map((habit) => (
            <div
              key={habit.id}
              className="py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
            >
              {/* Left: Info */}
              <div className="flex items-center gap-3">
                <button
                  onClick={() => handleToggleHabit(habit.id)}
                  className={`w-7 h-7 rounded-lg border flex items-center justify-center transition-all ${
                    habit.today_completed
                      ? 'bg-cyan-500 border-cyan-400 text-slate-950 shadow-[0_0_15px_rgba(0,240,255,0.4)]'
                      : 'bg-slate-900 border-slate-700 text-transparent hover:border-cyan-500/50'
                  }`}
                >
                  <Check className="w-4 h-4 stroke-[3]" />
                </button>

                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-sm">{habit.icon}</span>
                    <span
                      className={`text-sm font-bold ${
                        habit.today_completed ? 'line-through text-slate-400' : 'text-slate-100'
                      }`}
                    >
                      {habit.name}
                    </span>
                    <span className="px-1.5 py-0.5 rounded bg-slate-900 text-[10px] font-mono text-slate-400">
                      {habit.category}
                    </span>
                  </div>
                  <div className="text-[11px] text-slate-500 font-mono mt-0.5">
                    {habit.frequency.toUpperCase()} PROTOCOL
                  </div>
                </div>
              </div>

              {/* Right: Streak & 7-Day Dots */}
              <div className="flex items-center gap-4">
                {/* 7-day mini heatmap dots */}
                <div className="flex items-center gap-1.5">
                  {habit.recent_history.map((h, idx) => (
                    <div
                      key={idx}
                      title={h.logged_date}
                      className={`w-3 h-3 rounded-full ${
                        h.completed ? 'bg-cyan-400 shadow-[0_0_6px_rgba(0,240,255,0.6)]' : 'bg-slate-800'
                      }`}
                    />
                  ))}
                </div>

                {/* Streak Badge */}
                <div className="flex items-center gap-1 px-3 py-1 rounded-xl bg-orange-950/60 border border-orange-500/40 text-orange-300 text-xs font-mono font-bold">
                  <Flame className="w-3.5 h-3.5 text-orange-400 fill-orange-400" />
                  {habit.streak}d
                </div>
              </div>
            </div>
          ))}
        </div>
      </GlowCard>

      {/* SECTION 2: WORKOUT ROUTINES */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <Activity className="w-5 h-5 text-cyan-400" />
          <h2 className="text-lg font-bold font-hud uppercase tracking-wider text-white">
            Conditioning & Calisthenics Routines
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {workouts.map((workout) => (
            <GlowCard key={workout.id} glowColor="cyan" className="flex flex-col justify-between">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-amber-400 font-mono">
                    {'★'.repeat(workout.difficulty)}
                  </span>
                  <div className="flex items-center gap-1 text-[11px] text-slate-400 font-mono">
                    <Clock className="w-3 h-3 text-cyan-400" /> {workout.duration_minutes}m
                  </div>
                </div>

                <h3 className="text-base font-bold text-white">{workout.title}</h3>

                {/* Exercise Preview */}
                <div className="space-y-1.5 py-1">
                  {workout.exercises_json?.slice(0, 4).map((ex: any, idx: number) => (
                    <div
                      key={idx}
                      className="flex items-center justify-between text-xs p-1.5 rounded-lg bg-slate-900/60 text-slate-300"
                    >
                      <span className="truncate">{ex.name}</span>
                      <span className="text-[10px] font-mono text-cyan-400 shrink-0 ml-2">
                        {ex.target_sets}x{ex.target_reps}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="pt-4 border-t border-slate-800 mt-4">
                <button
                  onClick={() => setSelectedWorkout(workout)}
                  className="w-full py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider shadow-[0_0_15px_rgba(0,240,255,0.3)] transition-all flex items-center justify-center gap-1.5"
                >
                  <Dumbbell className="w-3.5 h-3.5" /> Log & Complete Session
                </button>
              </div>
            </GlowCard>
          ))}
        </div>
      </div>

      {/* ADD HABIT MODAL */}
      {showHabitModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="w-full max-w-md bg-[#0B0F19] border border-cyan-500/40 rounded-2xl p-6 shadow-2xl space-y-4">
            <h2 className="text-xl font-bold font-hud uppercase text-cyan-300 tracking-wider">
              Forge New Habit
            </h2>

            <form onSubmit={handleCreateHabit} className="space-y-3">
              <div>
                <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Habit Name</label>
                <input
                  type="text"
                  required
                  autoCapitalize="sentences"
                  placeholder="e.g. Read 10 Pages, Cold Shower, No Sugar"
                  value={newHabit.name}
                  onChange={(e) => setNewHabit({ ...newHabit, name: capitalizeFirstLetter(e.target.value) })}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Icon</label>
                  <select
                    value={newHabit.icon}
                    onChange={(e) => setNewHabit({ ...newHabit, icon: e.target.value })}
                    className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2 py-1.5 text-xs text-white"
                  >
                    <option value="⚡">⚡ Lightning</option>
                    <option value="📚">📚 Book</option>
                    <option value="☀️">☀️ Morning</option>
                    <option value="🌙">🌙 Evening</option>
                    <option value="💧">💧 Hydration</option>
                    <option value="🧘">🧘 Mindfulness</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Category</label>
                  <select
                    value={newHabit.category}
                    onChange={(e) => setNewHabit({ ...newHabit, category: e.target.value })}
                    className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2 py-1.5 text-xs text-white"
                  >
                    <option value="Discipline">Discipline</option>
                    <option value="Health">Health</option>
                    <option value="Knowledge">Knowledge</option>
                    <option value="Focus">Focus</option>
                  </select>
                </div>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowHabitModal(false)}
                  className="flex-1 py-2.5 rounded-xl bg-slate-800 text-slate-300 text-xs font-semibold hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider"
                >
                  Create Habit
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* WORKOUT LOG MODAL */}
      {selectedWorkout && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="w-full max-w-md bg-[#0B0F19] border border-cyan-500/40 rounded-2xl p-6 shadow-2xl space-y-4">
            <h2 className="text-xl font-bold font-hud uppercase text-cyan-300 tracking-wider">
              Log Conditioning Session
            </h2>
            <p className="text-xs text-slate-400 font-bold text-white">{selectedWorkout.title}</p>

            <div className="space-y-2 max-h-48 overflow-y-auto">
              {selectedWorkout.exercises_json?.map((ex: any, idx: number) => (
                <div
                  key={idx}
                  className="flex items-center justify-between text-xs p-2 rounded-lg bg-slate-900 text-slate-200"
                >
                  <span>{ex.name}</span>
                  <span className="font-mono text-cyan-400">
                    {ex.target_sets} Sets x {ex.target_reps} Reps
                  </span>
                </div>
              ))}
            </div>

            <div>
              <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Session Notes</label>
              <textarea
                rows={2}
                autoCapitalize="sentences"
                placeholder="Reps completed, difficulty notes..."
                value={workoutNotes}
                onChange={(e) => setWorkoutNotes(capitalizeFirstLetter(e.target.value))}
                className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>

            <div className="flex gap-2 pt-2">
              <button
                type="button"
                onClick={() => setSelectedWorkout(null)}
                className="flex-1 py-2.5 rounded-xl bg-slate-800 text-slate-300 text-xs font-semibold hover:bg-slate-700"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={loggingWorkout}
                onClick={handleLogWorkoutSubmit}
                className="flex-1 py-2.5 rounded-xl bg-gradient-to-r from-emerald-400 to-cyan-500 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider"
              >
                {loggingWorkout ? 'Logging...' : 'Confirm (+STR & +END)'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
