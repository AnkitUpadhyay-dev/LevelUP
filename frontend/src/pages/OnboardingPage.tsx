import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Sparkles, ArrowRight, ArrowLeft, Shield, Dumbbell,
  BookOpen, Heart, Flame, Clock, Plus, Trash2, CheckCircle2, X
} from 'lucide-react';
import { api } from '../services/api';
import { useAuthStore } from '../store/authStore';
import { sounds } from '../utils/sound';
import { capitalizeFirstLetter } from '../utils/text';

export const OnboardingPage: React.FC = () => {
  const navigate = useNavigate();
  const { user, setUser } = useAuthStore();

  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [ageError, setAgeError] = useState('');

  // Form State
  const [formData, setFormData] = useState({
    name: user?.name || 'Hunter',
    age: 21,
    height: 175,
    weight: 70,
    gender: 'Male',
    fitness_level: 'beginner',
    wake_time: '07:00',
    sleep_time: '23:00',
    schedules: [
      { day_of_week: -1, start_time: '09:00', end_time: '17:00', label: 'College Lectures & Commute', is_fixed: true }
    ],
    goals: [] as Array<{ title: string; category: string; priority: number }>,
    hobbies: [] as Array<{ name: string; is_primary: boolean; icon: string }>
  });

  // Scheduling helpers
  const [newSchedule, setNewSchedule] = useState({
    day_of_week: -1,
    start_time: '09:00',
    end_time: '17:00',
    label: 'College / Work',
    is_fixed: true
  });

  const [newGoal, setNewGoal] = useState({
    title: '',
    category: 'Knowledge',
    priority: 4
  });

  const [newHobby, setNewHobby] = useState({
    name: '',
    is_primary: false,
    icon: '🎸'
  });

  const handleNext = () => {
    if (step === 2) {
      if (!formData.name.trim()) {
        alert('Please enter your Hunter Name.');
        return;
      }
      if (!formData.age || formData.age < 1 || formData.age > 120) {
        setAgeError('Age must be strictly between 1 and 120 years.');
        return;
      }
    }
    setAgeError('');
    sounds.playStartQuest();
    setStep((prev) => prev + 1);
  };

  const handleBack = () => {
    setStep((prev) => prev - 1);
  };

  const handleFinishOnboarding = async () => {
    setLoading(true);
    try {
      sounds.playLevelUp();
      const updatedUser = await api.users.onboard(formData);
      setUser(updatedUser);
      navigate('/');
    } catch (err) {
      console.error(err);
      alert('Error initializing system. Please check your inputs.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 flex flex-col justify-center items-center p-4 sm:p-6 relative overflow-hidden">
      {/* Background ambient lighting */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-10 right-10 w-80 h-80 bg-purple-500/10 rounded-full blur-3xl pointer-events-none" />

      {/* Progress Indicator */}
      <div className="w-full max-w-xl mb-6">
        <div className="flex justify-between text-xs font-mono text-cyan-400 mb-2">
          <span>SYSTEM AWAKENING PROTOCOL</span>
          <span>STEP {step} OF 5</span>
        </div>
        <div className="w-full h-1.5 bg-slate-900 rounded-full overflow-hidden border border-slate-800">
          <div
            className="h-full bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-500 transition-all duration-300"
            style={{ width: `${(step / 5) * 100}%` }}
          />
        </div>
      </div>

      {/* Main Step Container */}
      <div className="w-full max-w-xl bg-[#0B0F19]/90 border border-cyan-500/40 rounded-2xl p-6 sm:p-8 backdrop-blur-xl shadow-[0_0_40px_rgba(0,240,255,0.15)] relative">
        <AnimatePresence mode="wait">
          {/* STEP 1: AWAKENING SCREEN */}
          {step === 1 && (
            <motion.div
              key="step1"
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="text-center space-y-6"
            >
              <div className="w-20 h-20 mx-auto rounded-3xl bg-cyan-950 border border-cyan-400 flex items-center justify-center shadow-[0_0_30px_rgba(0,240,255,0.4)] animate-pulse">
                <Sparkles className="w-10 h-10 text-cyan-300" />
              </div>

              <div>
                <span className="text-xs font-mono text-cyan-400 tracking-widest uppercase">
                  [ SYSTEM INITIALIZING... ]
                </span>
                <h1 className="text-3xl sm:text-4xl font-extrabold font-hud tracking-wider text-transparent bg-clip-text bg-gradient-to-r from-cyan-300 via-white to-purple-300 uppercase mt-1">
                  System Awakening
                </h1>
                <p className="text-slate-400 text-sm mt-2 leading-relaxed">
                  Welcome to LEVELUP. Your real-world identity is about to be converted into an RPG Player profile. Every goal, study block, habit, and workout will become quests yielding XP and attribute gains.
                </p>
              </div>

              <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800 text-left text-xs space-y-2 font-mono text-slate-300">
                <div className="text-cyan-400 font-bold">SYSTEM STATUS:</div>
                <div>⚔️ 8 RPG Attributes: STR, END, INT, FOC, DEX, DISC, SOC, CRE</div>
                <div>📈 Adaptive Progression: Ranks E → SSS</div>
                <div>🛡️ Constraint-Based Smart Scheduling Engine</div>
              </div>

              <button
                onClick={handleNext}
                className="w-full py-3.5 px-6 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold font-hud uppercase tracking-wider text-lg shadow-[0_0_25px_rgba(0,240,255,0.35)] transition-all flex items-center justify-center gap-2"
              >
                Initiate Awakening <ArrowRight className="w-5 h-5" />
              </button>
            </motion.div>
          )}

          {/* STEP 2: HUNTER PROFILE & SLEEP */}
          {step === 2 && (
            <motion.div
              key="step2"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              className="space-y-5"
            >
              <div>
                <h2 className="text-2xl font-bold font-hud uppercase text-cyan-300 tracking-wider">
                  Hunter Registration
                </h2>
                <p className="text-xs text-slate-400">Configure your physical baseline and daily circadian boundaries.</p>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Hunter Name</label>
                  <input
                    type="text"
                    autoCapitalize="words"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: capitalizeFirstLetter(e.target.value) })}
                    className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-cyan-400"
                    placeholder="e.g. Alex Hunter"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <div className="flex items-center justify-between mb-1">
                      <label className="block text-xs font-mono text-slate-400 uppercase">Age (1–120 Yrs)</label>
                      <span className="text-[10px] text-cyan-400 font-mono">1-120</span>
                    </div>
                    <input
                      type="number"
                      min={1}
                      max={120}
                      value={formData.age}
                      onChange={(e) => {
                        const raw = e.target.value;
                        if (raw === '') {
                          setFormData({ ...formData, age: '' as any });
                          setAgeError('Age is required (1-120).');
                          return;
                        }
                        const val = parseInt(raw, 10);
                        if (isNaN(val)) return;
                        if (val > 120) {
                          setFormData({ ...formData, age: 120 });
                          setAgeError('Maximum age limit is strictly 120 years.');
                        } else if (val < 1) {
                          setFormData({ ...formData, age: 1 });
                          setAgeError('Minimum age limit is strictly 1 year.');
                        } else {
                          setFormData({ ...formData, age: val });
                          setAgeError('');
                        }
                      }}
                      className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    />
                    {ageError && (
                      <p className="text-[10px] text-rose-400 font-mono mt-1">{ageError}</p>
                    )}
                  </div>
                  <div>
                    <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Fitness Level</label>
                    <select
                      value={formData.fitness_level}
                      onChange={(e) => setFormData({ ...formData, fitness_level: e.target.value })}
                      className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    >
                      <option value="sedentary">Sedentary (Beginner 0)</option>
                      <option value="beginner">Beginner (Level 1)</option>
                      <option value="intermediate">Intermediate (Level 2)</option>
                      <option value="advanced">Advanced (Level 3+)</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-mono text-slate-400 uppercase mb-1">
                      <Clock className="w-3.5 h-3.5 inline mr-1 text-cyan-400" /> Typical Wake Time
                    </label>
                    <input
                      type="time"
                      value={formData.wake_time}
                      onChange={(e) => setFormData({ ...formData, wake_time: e.target.value })}
                      className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-mono text-slate-400 uppercase mb-1">
                      <Clock className="w-3.5 h-3.5 inline mr-1 text-purple-400" /> Typical Sleep Time
                    </label>
                    <input
                      type="time"
                      value={formData.sleep_time}
                      onChange={(e) => setFormData({ ...formData, sleep_time: e.target.value })}
                      className="w-full bg-slate-900 border border-slate-700 rounded-xl px-4 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    />
                  </div>
                </div>
              </div>

              <div className="flex gap-3 pt-2">
                <button
                  onClick={handleBack}
                  className="px-4 py-3 rounded-xl bg-slate-800 text-slate-300 font-semibold text-sm hover:bg-slate-700 transition-colors flex items-center gap-1"
                >
                  <ArrowLeft className="w-4 h-4" /> Back
                </button>
                <button
                  onClick={handleNext}
                  className="flex-1 py-3 px-6 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 text-slate-950 font-bold font-hud uppercase tracking-wider text-sm shadow-[0_0_20px_rgba(0,240,255,0.3)] transition-all flex items-center justify-center gap-2"
                >
                  Next: Fixed Schedule <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </motion.div>
          )}

          {/* STEP 3: FIXED SCHEDULE BLOCKS */}
          {step === 3 && (
            <motion.div
              key="step3"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              className="space-y-5"
            >
              <div>
                <h2 className="text-2xl font-bold font-hud uppercase text-cyan-300 tracking-wider">
                  Fixed Schedule Blocks
                </h2>
                <p className="text-xs text-slate-400">
                  Add commitments (College classes, commute, office hours) that the system must strictly avoid.
                </p>
              </div>

              {/* List of current blocks */}
              <div className="space-y-2 max-h-48 overflow-y-auto pr-1">
                {formData.schedules.map((s, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between p-3 rounded-xl bg-slate-900 border border-slate-800 text-xs"
                  >
                    <div>
                      <span className="font-bold text-slate-200">{s.label}</span>
                      <div className="text-slate-400 font-mono text-[11px] mt-0.5">
                        {s.start_time} — {s.end_time} ({s.day_of_week === -1 ? 'Daily / Weekdays' : `Day ${s.day_of_week}`})
                      </div>
                    </div>
                    <button
                      onClick={() => {
                        const updated = formData.schedules.filter((_, i) => i !== idx);
                        setFormData({ ...formData, schedules: updated });
                      }}
                      className="p-1.5 rounded-lg text-slate-500 hover:text-rose-400 hover:bg-slate-800 transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>

              {/* Add Block Form */}
              <div className="p-3.5 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
                <div className="text-xs font-mono text-cyan-400 font-bold uppercase">Add New Commitment</div>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="text"
                    autoCapitalize="sentences"
                    placeholder="e.g. Lectures / Study Lab"
                    value={newSchedule.label}
                    onChange={(e) => setNewSchedule({ ...newSchedule, label: capitalizeFirstLetter(e.target.value) })}
                    className="col-span-2 bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white"
                  />
                  <div>
                    <label className="text-[10px] text-slate-400 font-mono">Start Time</label>
                    <input
                      type="time"
                      value={newSchedule.start_time}
                      onChange={(e) => setNewSchedule({ ...newSchedule, start_time: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-xs text-white"
                    />
                  </div>
                  <div>
                    <label className="text-[10px] text-slate-400 font-mono">End Time</label>
                    <input
                      type="time"
                      value={newSchedule.end_time}
                      onChange={(e) => setNewSchedule({ ...newSchedule, end_time: e.target.value })}
                      className="w-full bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-xs text-white"
                    />
                  </div>
                </div>
                <button
                  onClick={() => {
                    if (newSchedule.label) {
                      setFormData({
                        ...formData,
                        schedules: [...formData.schedules, newSchedule]
                      });
                      setNewSchedule({ ...newSchedule, label: '' });
                    }
                  }}
                  className="w-full py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-cyan-300 font-semibold text-xs transition-colors flex items-center justify-center gap-1.5"
                >
                  <Plus className="w-3.5 h-3.5" /> Add Commitment
                </button>
              </div>

              <div className="flex gap-3 pt-2">
                <button
                  onClick={handleBack}
                  className="px-4 py-3 rounded-xl bg-slate-800 text-slate-300 font-semibold text-sm hover:bg-slate-700 transition-colors flex items-center gap-1"
                >
                  <ArrowLeft className="w-4 h-4" /> Back
                </button>
                <button
                  onClick={handleNext}
                  className="flex-1 py-3 px-6 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 text-slate-950 font-bold font-hud uppercase tracking-wider text-sm shadow-[0_0_20px_rgba(0,240,255,0.3)] transition-all flex items-center justify-center gap-2"
                >
                  Next: Core Goals <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </motion.div>
          )}

          {/* STEP 4: CORE GOALS & PRIORITIES */}
          {step === 4 && (
            <motion.div
              key="step4"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              className="space-y-5"
            >
              <div>
                <h2 className="text-2xl font-bold font-hud uppercase text-cyan-300 tracking-wider">
                  Core Life Goals
                </h2>
                <p className="text-xs text-slate-400">
                  Assign priority (1-5). High priority goals receive 60-90 min allocations in daily quests.
                </p>
              </div>

              {/* Goal items */}
              {formData.goals.length === 0 && (
                <div className="p-3 rounded-xl bg-slate-900/40 border border-dashed border-slate-800 text-center space-y-2">
                  <p className="text-xs text-slate-500 font-mono">No goals added yet. Add custom ones below or tap a quick suggestion:</p>
                  <div className="flex flex-wrap justify-center gap-1.5">
                    {[
                      { title: 'Core Study / Exam Prep', category: 'Knowledge', priority: 5 },
                      { title: 'Strength & Conditioning', category: 'Fitness', priority: 4 },
                      { title: 'Daily Reading', category: 'Personal Development', priority: 3 },
                      { title: 'Skill / Project Work', category: 'Knowledge', priority: 4 },
                    ].map((sugg, i) => (
                      <button
                        key={i}
                        type="button"
                        onClick={() => setFormData({ ...formData, goals: [...formData.goals, sugg] })}
                        className="text-[11px] px-2.5 py-1 rounded-lg bg-slate-800/80 hover:bg-cyan-950 hover:text-cyan-300 border border-slate-700/60 text-slate-300 transition-colors"
                      >
                        + {sugg.title}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div className="space-y-2.5 max-h-48 overflow-y-auto pr-1">
                {formData.goals.map((g, idx) => (
                  <div
                    key={idx}
                    className="p-3 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-between gap-3 text-xs"
                  >
                    <div className="flex-1">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-200">{g.title}</span>
                        <span className="px-1.5 py-0.5 rounded bg-cyan-950 border border-cyan-500/40 text-[10px] text-cyan-300 font-mono">
                          {g.category}
                        </span>
                      </div>
                      <div className="text-[11px] text-amber-400 font-mono mt-1">
                        Priority {g.priority} / 5 {'★'.repeat(g.priority)}
                      </div>
                    </div>
                    <button
                      onClick={() => {
                        const updated = formData.goals.filter((_, i) => i !== idx);
                        setFormData({ ...formData, goals: updated });
                      }}
                      className="p-1.5 rounded-lg text-slate-500 hover:text-rose-400 transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>

              {/* Add Goal Form */}
              <div className="p-3.5 rounded-xl bg-slate-900/60 border border-slate-800 space-y-3">
                <div className="text-xs font-mono text-cyan-400 font-bold uppercase">Add New Goal</div>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="text"
                    autoCapitalize="sentences"
                    placeholder="e.g. Master algorithms, Run 5k"
                    value={newGoal.title}
                    onChange={(e) => setNewGoal({ ...newGoal, title: capitalizeFirstLetter(e.target.value) })}
                    className="col-span-2 bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white"
                  />
                  <select
                    value={newGoal.category}
                    onChange={(e) => setNewGoal({ ...newGoal, category: e.target.value })}
                    className="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-xs text-white"
                  >
                    <option value="Knowledge">Knowledge / Study</option>
                    <option value="Fitness">Fitness / Strength</option>
                    <option value="Personal Development">Personal Development</option>
                    <option value="Hobbies">Hobbies / Skill</option>
                  </select>
                  <select
                    value={newGoal.priority}
                    onChange={(e) => setNewGoal({ ...newGoal, priority: parseInt(e.target.value) })}
                    className="bg-slate-950 border border-slate-700 rounded-lg px-2 py-1 text-xs text-white"
                  >
                    <option value={5}>Priority 5 (High: 60-90m)</option>
                    <option value={4}>Priority 4 (High: 45-60m)</option>
                    <option value={3}>Priority 3 (Med: 30-45m)</option>
                    <option value={2}>Priority 2 (Med: 20-30m)</option>
                    <option value={1}>Priority 1 (Low: 15m)</option>
                  </select>
                </div>
                <button
                  onClick={() => {
                    if (newGoal.title) {
                      setFormData({
                        ...formData,
                        goals: [...formData.goals, newGoal]
                      });
                      setNewGoal({ ...newGoal, title: '' });
                    }
                  }}
                  className="w-full py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-cyan-300 font-semibold text-xs transition-colors flex items-center justify-center gap-1.5"
                >
                  <Plus className="w-3.5 h-3.5" /> Add Goal
                </button>
              </div>

              <div className="flex gap-3 pt-2">
                <button
                  onClick={handleBack}
                  className="px-4 py-3 rounded-xl bg-slate-800 text-slate-300 font-semibold text-sm hover:bg-slate-700 transition-colors flex items-center gap-1"
                >
                  <ArrowLeft className="w-4 h-4" /> Back
                </button>
                <button
                  onClick={handleNext}
                  className="flex-1 py-3 px-6 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 text-slate-950 font-bold font-hud uppercase tracking-wider text-sm shadow-[0_0_20px_rgba(0,240,255,0.3)] transition-all flex items-center justify-center gap-2"
                >
                  Next: Hobbies & Awakening <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </motion.div>
          )}

          {/* STEP 5: HOBBIES & FINAL AWAKENING */}
          {step === 5 && (
            <motion.div
              key="step5"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              className="space-y-5 text-center"
            >
              <div>
                <h2 className="text-2xl font-bold font-hud uppercase text-cyan-300 tracking-wider">
                  Hobbies & Final Awakening
                </h2>
                <p className="text-xs text-slate-400">
                  Select 1–3 hobbies to rotate into evening relaxation quest slots (boosts DEX & CRE).
                </p>
              </div>

              <div className="flex flex-wrap justify-center gap-2 mb-2">
                {formData.hobbies.length === 0 ? (
                  <div className="space-y-2 w-full">
                    <p className="text-xs text-slate-500 font-mono">No hobbies selected yet. Tap to quick-add, or enter your own below:</p>
                    <div className="flex flex-wrap justify-center gap-1.5">
                      {[
                        { name: 'Gym / Weight Training', icon: '🏋️' },
                        { name: 'Music / Instrument', icon: '🎵' },
                        { name: 'Coding Projects', icon: '💻' },
                        { name: 'Reading Books', icon: '📚' },
                        { name: 'Art & Drawing', icon: '🎨' },
                        { name: 'Chess / Tactics', icon: '♟️' },
                      ].map((sugg, i) => (
                        <button
                          key={i}
                          type="button"
                          onClick={() => setFormData({ ...formData, hobbies: [...formData.hobbies, { ...sugg, is_primary: formData.hobbies.length === 0 }] })}
                          className="text-[11px] px-2.5 py-1 rounded-lg bg-slate-800/80 hover:bg-purple-950 hover:text-purple-300 border border-slate-700/60 text-slate-300 transition-colors flex items-center gap-1"
                        >
                          <span>{sugg.icon}</span> {sugg.name}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : (
                  formData.hobbies.map((h, idx) => (
                    <span
                      key={idx}
                      className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-purple-950/60 border border-purple-500/40 text-purple-200 text-xs font-semibold"
                    >
                      <span>{h.icon}</span> {h.name} {h.is_primary && '(Primary)'}
                      <button
                        type="button"
                        onClick={() => {
                          const updated = formData.hobbies.filter((_, i) => i !== idx);
                          setFormData({ ...formData, hobbies: updated });
                        }}
                        className="p-0.5 hover:text-rose-400 transition-colors"
                        title="Remove Hobby"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                    </span>
                  ))
                )}
              </div>

              {/* Add Hobby input */}
              <div className="flex gap-2 max-w-sm mx-auto">
                <input
                  type="text"
                  autoCapitalize="words"
                  placeholder="e.g. Guitar, Gym, Drawing, Chess"
                  value={newHobby.name}
                  onChange={(e) => setNewHobby({ ...newHobby, name: capitalizeFirstLetter(e.target.value) })}
                  className="flex-1 bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
                />
                <button
                  type="button"
                  onClick={() => {
                    if (newHobby.name) {
                      setFormData({
                        ...formData,
                        hobbies: [...formData.hobbies, { ...newHobby, is_primary: formData.hobbies.length === 0 }]
                      });
                      setNewHobby({ ...newHobby, name: '' });
                    }
                  }}
                  className="px-3 py-2 rounded-xl bg-slate-800 text-cyan-300 text-xs font-semibold hover:bg-slate-700"
                >
                  Add
                </button>
              </div>

              {/* Summary Box */}
              <div className="p-4 rounded-xl bg-slate-900/80 border border-cyan-500/30 text-left text-xs space-y-2 font-mono text-slate-300">
                <div className="text-cyan-400 font-bold flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" /> AWAKENING PARAMETERS CONFIRMED:
                </div>
                <div>👤 Hunter: <strong className="text-white">{formData.name}</strong> (Age {formData.age})</div>
                <div>⏰ Wake: {formData.wake_time} | Sleep: {formData.sleep_time}</div>
                <div>🎯 Goals Registered: {formData.goals.length}</div>
                <div>🎸 Hobbies Registered: {formData.hobbies.length}</div>
                <div>🛡️ Starting Tokens: 3 Recovery Tokens awarded</div>
              </div>

              <div className="flex gap-3 pt-2">
                <button
                  onClick={handleBack}
                  disabled={loading}
                  className="px-4 py-3 rounded-xl bg-slate-800 text-slate-300 font-semibold text-sm hover:bg-slate-700 transition-colors flex items-center gap-1"
                >
                  <ArrowLeft className="w-4 h-4" /> Back
                </button>
                <button
                  onClick={handleFinishOnboarding}
                  disabled={loading}
                  className="flex-1 py-3.5 px-6 rounded-xl bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-600 hover:from-cyan-300 text-slate-950 font-bold font-hud uppercase tracking-wider text-base shadow-[0_0_30px_rgba(0,240,255,0.4)] transition-all flex items-center justify-center gap-2"
                >
                  {loading ? 'GENERATING DAILY PLAN...' : 'AWAKEN SYSTEM & GENERATE PLAN'}
                </button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
};
