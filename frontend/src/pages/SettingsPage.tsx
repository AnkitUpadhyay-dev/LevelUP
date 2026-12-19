import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Settings, User, Shield, Download, CheckCircle2, Clock,
  Plus, Trash2, Edit2, Sparkles, BookOpen, Wind, Feather, Droplets,
  Heart, X, AlertTriangle, QrCode
} from 'lucide-react';
import { InstallAppModal } from '../components/common/InstallAppModal';
import { useAuthStore } from '../store/authStore';
import { useQuestStore } from '../store/questStore';
import { api } from '../services/api';
import { GlowCard } from '../components/common/GlowCard';
import { Hobby, Goal } from '../types';
import { capitalizeFirstLetter } from '../utils/text';

const COMMON_ICONS = ['🎸', '🏋️', '📚', '💻', '🎨', '♟️', '🥋', '🏊', '✍️', '🎮', '🍳', '🔬'];

const OPTIONAL_ROUTINES = [
  {
    id: 'reading_routine',
    title: '📖 Read 15-20 Pages & Reflect',
    category: 'Knowledge',
    duration: 15,
    icon: BookOpen,
    desc: 'Daily concept absorption & mental expansion from non-fiction, technical papers, or literature.',
    statYield: '+10 INT, +5 DISC'
  },
  {
    id: 'breathwork_routine',
    title: '🧘 10-Min Breathwork & Mindfulness',
    category: 'Personal Development',
    duration: 10,
    icon: Wind,
    desc: 'Downregulate nervous system, sharpen concentration, and lower cortisol pools.',
    statYield: '+8 FOC, +8 DISC'
  },
  {
    id: 'journaling_routine',
    title: '✍️ Daily Journaling & Synthesis',
    category: 'Personal Development',
    duration: 10,
    icon: Feather,
    desc: 'Review lessons learned, formulate key breakthroughs, and decompress before sleep.',
    statYield: '+8 CRE, +6 DISC'
  },
  {
    id: 'hydration_routine',
    title: '💧 Hydration & Cold Shower Reset',
    category: 'Fitness',
    duration: 5,
    icon: Droplets,
    desc: 'Rapid dopamine spike, thermal conditioning, and cellular hydration.',
    statYield: '+6 END, +8 DISC'
  }
];

export const SettingsPage: React.FC = () => {
  const { user, setUser, deleteAccount } = useAuthStore();
  const { soundEnabled, toggleSound } = useQuestStore();

  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [showInstallQR, setShowInstallQR] = useState(false);
  const [deletePassword, setDeletePassword] = useState('');
  const [deleteError, setDeleteError] = useState('');
  const [deleting, setDeleting] = useState(false);

  const [name, setName] = useState(user?.name || '');
  const [age, setAge] = useState<number>(user?.age || 21);
  const [ageError, setAgeError] = useState('');
  const [fitnessLevel, setFitnessLevel] = useState(user?.fitness_level || 'beginner');
  const [wakeTime, setWakeTime] = useState(user?.wake_time || '07:00');
  const [sleepTime, setSleepTime] = useState(user?.sleep_time || '23:00');
  const [saved, setSaved] = useState(false);
  const [tokenMsg, setTokenMsg] = useState('');

  // Hobbies state
  const [hobbies, setHobbies] = useState<Hobby[]>([]);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [loadingHobbies, setLoadingHobbies] = useState(false);
  const [showAddHobby, setShowAddHobby] = useState(false);
  const [editingHobby, setEditingHobby] = useState<Hobby | null>(null);
  const [newHobbyName, setNewHobbyName] = useState('');
  const [newHobbyIcon, setNewHobbyIcon] = useState('🎸');
  const [newHobbyNotes, setNewHobbyNotes] = useState('');
  const [newHobbyPrimary, setNewHobbyPrimary] = useState(false);

  const fetchUserData = async () => {
    try {
      setLoadingHobbies(true);
      const [hList, gList] = await Promise.all([
        api.goals.getHobbies(),
        api.goals.getAll()
      ]);
      setHobbies(hList);
      setGoals(gList);
    } catch (err) {
      console.error('Error fetching hobbies/goals:', err);
    } finally {
      setLoadingHobbies(false);
    }
  };

  useEffect(() => {
    fetchUserData();
  }, []);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (age < 1 || age > 120) {
      setAgeError('Age must be strictly between 1 and 120 years.');
      return;
    }
    setAgeError('');
    try {
      const updated = await api.users.updateProfile({
        name,
        age: Math.min(120, Math.max(1, age)),
        fitness_level: fitnessLevel,
        wake_time: wakeTime,
        sleep_time: sleepTime,
      });
      setUser(updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err) {
      console.error(err);
    }
  };

  const handleUseRecoveryToken = async (act: string) => {
    try {
      const res = await api.users.useRecoveryToken(act);
      setTokenMsg(res.message);
      setTimeout(() => setTokenMsg(''), 3000);
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Could not use token');
    }
  };

  const handleAddOrUpdateHobby = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newHobbyName.trim()) return;

    try {
      if (editingHobby) {
        await api.goals.updateHobby(editingHobby.id, {
          name: newHobbyName.trim(),
          icon: newHobbyIcon,
          is_primary: newHobbyPrimary,
          notes: newHobbyNotes.trim() || undefined,
        });
      } else {
        await api.goals.addHobby({
          name: newHobbyName.trim(),
          icon: newHobbyIcon,
          is_primary: newHobbyPrimary,
          notes: newHobbyNotes.trim() || undefined,
        });
      }
      setNewHobbyName('');
      setNewHobbyNotes('');
      setNewHobbyIcon('🎸');
      setNewHobbyPrimary(false);
      setShowAddHobby(false);
      setEditingHobby(null);
      fetchUserData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Error saving hobby');
    }
  };

  const handleDeleteHobby = async (id: number) => {
    if (!window.confirm('Remove this hobby from your Hunter profile?')) return;
    try {
      await api.goals.deleteHobby(id);
      setHobbies((prev) => prev.filter((h) => h.id !== id));
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Could not delete hobby');
    }
  };

  const handleStartEditHobby = (hobby: Hobby) => {
    setEditingHobby(hobby);
    setNewHobbyName(hobby.name);
    setNewHobbyIcon(hobby.icon);
    setNewHobbyPrimary(hobby.is_primary);
    setNewHobbyNotes(hobby.notes || '');
    setShowAddHobby(true);
  };

  const handleToggleRoutine = async (routine: typeof OPTIONAL_ROUTINES[0]) => {
    const existing = goals.find((g) => g.title.toLowerCase().includes(routine.title.toLowerCase()) || g.title.includes(routine.title.slice(2)));
    if (existing) {
      if (window.confirm(`Remove "${routine.title}" from your active goals?`)) {
        await api.goals.delete(existing.id);
        fetchUserData();
      }
    } else {
      await api.goals.create({
        title: routine.title,
        category: routine.category,
        priority: 3,
      });
      fetchUserData();
    }
  };

  const handleExportData = () => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(user, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", `levelup_hunter_profile_${user?.id}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-12">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2">
          <Settings className="w-6 h-6 text-cyan-400" />
          <h1 className="text-2xl font-bold font-hud uppercase tracking-wider text-white">
            System Configuration
          </h1>
        </div>
        <p className="text-xs text-slate-400 mt-1">
          Manage your Hunter profile, hobbies, optional daily routines, and recovery shields.
        </p>
      </div>

      {saved && (
        <div className="p-3.5 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-300 text-xs font-mono flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" /> System parameters updated and synced.
        </div>
      )}

      {tokenMsg && (
        <div className="p-3.5 rounded-xl bg-cyan-950/60 border border-cyan-500/40 text-cyan-300 text-xs font-mono flex items-center gap-2">
          <Shield className="w-4 h-4" /> {tokenMsg}
        </div>
      )}

      {/* Profile & Circadian Settings */}
      <GlowCard glowColor="cyan">
        <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white mb-4 flex items-center gap-2">
          <User className="w-4 h-4 text-cyan-400" /> Hunter Bio & Circadian Bounds
        </h2>

        <form onSubmit={handleSaveProfile} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Hunter Call-Sign</label>
              <input
                type="text"
                autoCapitalize="words"
                placeholder="e.g. Alex Hunter"
                value={name}
                onChange={(e) => setName(capitalizeFirstLetter(e.target.value))}
                className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-xs font-mono text-slate-400 uppercase">Age (1–120 Yrs)</label>
                <span className="text-[10px] text-cyan-400 font-mono">1-120</span>
              </div>
              <input
                type="number"
                min={1}
                max={120}
                value={age}
                onChange={(e) => {
                  const raw = e.target.value;
                  if (raw === '') {
                    setAge('' as any);
                    setAgeError('Age is required (1-120).');
                    return;
                  }
                  const val = parseInt(raw, 10);
                  if (isNaN(val)) return;
                  if (val > 120) {
                    setAge(120);
                    setAgeError('Maximum age limit is strictly 120 years.');
                  } else if (val < 1) {
                    setAge(1);
                    setAgeError('Minimum age limit is strictly 1 year.');
                  } else {
                    setAge(val);
                    setAgeError('');
                  }
                }}
                className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
              {ageError && <p className="text-[10px] text-rose-400 font-mono mt-1">{ageError}</p>}
            </div>

            <div>
              <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Fitness Calibration</label>
              <select
                value={fitnessLevel}
                onChange={(e) => setFitnessLevel(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              >
                <option value="sedentary">Sedentary (Beginner 0 - Mobility)</option>
                <option value="beginner">Beginner (Level 1 - Bodyweight Basics)</option>
                <option value="intermediate">Intermediate (Level 2 - Calisthenics)</option>
                <option value="advanced">Advanced (Level 3+ - High-Threshold)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-mono text-slate-400 uppercase mb-1">
                <Clock className="w-3.5 h-3.5 inline mr-1 text-cyan-400" /> Target Wake Time
              </label>
              <input
                type="time"
                value={wakeTime}
                onChange={(e) => setWakeTime(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>

            <div>
              <label className="block text-xs font-mono text-slate-400 uppercase mb-1">
                <Clock className="w-3.5 h-3.5 inline mr-1 text-purple-400" /> Target Sleep Time
              </label>
              <input
                type="time"
                value={sleepTime}
                onChange={(e) => setSleepTime(e.target.value)}
                className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
              />
            </div>
          </div>

          <button
            type="submit"
            className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider shadow-[0_0_15px_rgba(0,240,255,0.3)] transition-all"
          >
            Save Parameters
          </button>
        </form>
      </GlowCard>

      {/* HOBBIES & SKILL DISCIPLINES (Add / Edit / Delete) */}
      <GlowCard glowColor="purple">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-purple-400" /> Hunter Hobbies & Skill Disciplines
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Add or remove hobbies anytime. Gym hobbies automatically tell the system you handle your own workouts.
            </p>
          </div>
          <button
            onClick={() => {
              setEditingHobby(null);
              setNewHobbyName('');
              setNewHobbyNotes('');
              setNewHobbyIcon('🎸');
              setNewHobbyPrimary(false);
              setShowAddHobby(!showAddHobby);
            }}
            className="px-3.5 py-1.5 rounded-xl bg-purple-950/80 hover:bg-purple-900 border border-purple-500/40 text-xs font-mono text-purple-300 font-bold flex items-center gap-1.5 transition-colors"
          >
            {showAddHobby ? <X className="w-3.5 h-3.5" /> : <Plus className="w-3.5 h-3.5" />}
            {showAddHobby ? 'Cancel' : 'Add Hobby'}
          </button>
        </div>

        {/* Add / Edit Form */}
        {showAddHobby && (
          <form onSubmit={handleAddOrUpdateHobby} className="p-4 rounded-xl bg-slate-900 border border-purple-500/30 space-y-3 mb-4">
            <h3 className="text-xs font-bold font-hud uppercase text-purple-300 tracking-wider">
              {editingHobby ? 'Edit Hobby' : 'Register New Hobby'}
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] font-mono text-slate-400 uppercase mb-1">Hobby Name</label>
                <input
                  type="text"
                  required
                  autoCapitalize="words"
                  placeholder="e.g. Guitar Solos, Gym & Lifting, Chess"
                  value={newHobbyName}
                  onChange={(e) => setNewHobbyName(capitalizeFirstLetter(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white"
                />
              </div>

              <div>
                <label className="block text-[11px] font-mono text-slate-400 uppercase mb-1">Insignia / Icon</label>
                <div className="flex flex-wrap gap-1.5">
                  {COMMON_ICONS.map((ico) => (
                    <button
                      type="button"
                      key={ico}
                      onClick={() => setNewHobbyIcon(ico)}
                      className={`w-7 h-7 rounded-lg text-sm flex items-center justify-center transition-all ${
                        newHobbyIcon === ico ? 'bg-purple-600 border border-purple-300 scale-110 shadow-sm' : 'bg-slate-800 hover:bg-slate-700'
                      }`}
                    >
                      {ico}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div className="flex items-center gap-4 pt-1">
              <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-300 font-mono">
                <input
                  type="checkbox"
                  checked={newHobbyPrimary}
                  onChange={(e) => setNewHobbyPrimary(e.target.checked)}
                  className="rounded bg-slate-950 border-slate-700 text-purple-500 focus:ring-0"
                />
                Set as Primary Active Hobby
              </label>

              <button
                type="submit"
                className="ml-auto px-4 py-1.5 rounded-lg bg-gradient-to-r from-purple-500 to-cyan-500 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider"
              >
                {editingHobby ? 'Update Hobby' : 'Save Hobby'}
              </button>
            </div>
          </form>
        )}

        {/* Existing Hobbies List */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {hobbies.length === 0 ? (
            <p className="text-xs text-slate-500 font-mono col-span-2 py-3 text-center">
              No hobbies registered yet. Click "Add Hobby" to log your creative, musical, athletic, or skill interests.
            </p>
          ) : (
            hobbies.map((hobby) => (
              <div
                key={hobby.id}
                className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 hover:border-purple-500/40 transition-all flex items-center justify-between gap-2"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <span className="text-xl">{hobby.icon}</span>
                  <div className="truncate">
                    <div className="text-xs font-bold text-slate-200 flex items-center gap-1.5 truncate">
                      {hobby.name}
                      {hobby.is_primary && (
                        <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-purple-950 text-purple-300 border border-purple-500/30">
                          PRIMARY
                        </span>
                      )}
                    </div>
                    {hobby.notes && <p className="text-[10px] text-slate-400 truncate">{hobby.notes}</p>}
                  </div>
                </div>

                <div className="flex items-center gap-1">
                  <button
                    onClick={() => handleStartEditHobby(hobby)}
                    className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-cyan-300 transition-colors"
                    title="Edit Hobby"
                  >
                    <Edit2 className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => handleDeleteHobby(hobby.id)}
                    className="p-1.5 rounded-lg bg-slate-800 hover:bg-rose-950/60 text-slate-400 hover:text-rose-400 transition-colors"
                    title="Delete Hobby (Mistake Removal)"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </GlowCard>

      {/* OPTIONAL AUXILIARY ROUTINES & MICRO-QUESTS (OPT-IN ONLY) */}
      <GlowCard glowColor="cyan">
        <div className="mb-4">
          <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-cyan-400" /> Optional Daily Routines & Micro-Quests
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Select only the daily routines you genuinely want to practice. These are 100% optional and will not be auto-selected.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {OPTIONAL_ROUTINES.map((routine) => {
            const isActivated = goals.some((g) =>
              g.title.toLowerCase().includes(routine.title.toLowerCase()) ||
              g.title.includes(routine.title.slice(2))
            );
            const Icon = routine.icon;

            return (
              <div
                key={routine.id}
                className={`p-3.5 rounded-xl border transition-all flex flex-col justify-between ${
                  isActivated
                    ? 'bg-cyan-950/40 border-cyan-500/50 shadow-[0_0_15px_rgba(0,240,255,0.1)]'
                    : 'bg-slate-900/60 border-slate-800 opacity-80 hover:opacity-100'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-1.5">
                    <div className="flex items-center gap-2">
                      <Icon className={`w-4 h-4 ${isActivated ? 'text-cyan-400' : 'text-slate-400'}`} />
                      <span className="text-xs font-bold text-white font-hud tracking-wide">
                        {routine.title}
                      </span>
                    </div>
                    <span className="text-[10px] font-mono text-cyan-300">
                      {routine.duration}m
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-400 leading-relaxed mb-2">
                    {routine.desc}
                  </p>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-slate-800/80">
                  <span className="text-[10px] font-mono text-purple-300 font-semibold">
                    Yield: {routine.statYield}
                  </span>
                  <button
                    onClick={() => handleToggleRoutine(routine)}
                    className={`px-3 py-1 rounded-lg text-[11px] font-mono font-bold uppercase transition-all ${
                      isActivated
                        ? 'bg-cyan-500 hover:bg-rose-600 text-slate-950 hover:text-white'
                        : 'bg-slate-800 hover:bg-slate-700 text-slate-300'
                    }`}
                  >
                    {isActivated ? 'Active (Click to Remove)' : '+ Enable Quest'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </GlowCard>

      {/* Recovery Tokens & Streak Shields */}
      <GlowCard glowColor="gold">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <Shield className="w-5 h-5 text-amber-400" />
            <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white">
              Recovery Token Shield Depot
            </h2>
          </div>
          <span className="text-xs font-mono text-amber-300 font-bold">
            Available: {user?.profile?.recovery_tokens ?? 3} Tokens
          </span>
        </div>

        <p className="text-xs text-slate-400 mb-4 leading-relaxed">
          Consume a recovery token to shield an active streak from resetting if you miss a quest due to illness, travel, or exams.
        </p>

        <div className="flex flex-wrap gap-2">
          {['workout', 'study', 'reading', 'overall'].map((act) => (
            <button
              key={act}
              onClick={() => handleUseRecoveryToken(act)}
              className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-amber-950/60 border border-slate-800 hover:border-amber-500/40 text-xs font-mono text-slate-200 hover:text-amber-300 transition-colors flex items-center gap-1.5"
            >
              <Shield className="w-3.5 h-3.5 text-amber-400" />
              Shield {act.toUpperCase()} Streak
            </button>
          ))}
        </div>
      </GlowCard>

      {/* Data Export & Account Deletion (Play Store / GDPR Compliance) */}
      <GlowCard glowColor="none">
        <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white mb-2 flex items-center gap-2">
          <Download className="w-4 h-4 text-slate-400" /> Data Ownership, Privacy & Account Deletion
        </h2>
        <p className="text-xs text-slate-400 mb-4">
          Export your leveling history as JSON, review our Privacy Policy, or permanently delete your account and all data.
        </p>
        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={handleExportData}
            className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-xs font-mono text-cyan-300 transition-colors flex items-center gap-2"
          >
            <Download className="w-3.5 h-3.5" /> Export Hunter Data (JSON)
          </button>
          <Link
            to="/privacy-policy"
            className="px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-xs font-mono text-slate-300 transition-colors"
          >
            Privacy Policy
          </Link>
          <button
            type="button"
            onClick={() => setShowInstallQR(true)}
            className="px-4 py-2 rounded-xl bg-cyan-950/60 hover:bg-cyan-900/60 border border-cyan-500/40 text-xs font-mono text-cyan-300 transition-colors flex items-center gap-2"
          >
            <QrCode className="w-3.5 h-3.5" /> Install on Phone (QR)
          </button>
          <button
            type="button"
            onClick={() => { setShowDeleteModal(true); setDeleteError(''); setDeletePassword(''); }}
            className="px-4 py-2 rounded-xl bg-rose-950/60 hover:bg-rose-900/70 border border-rose-500/40 text-xs font-mono text-rose-300 transition-colors flex items-center gap-2"
          >
            <Trash2 className="w-3.5 h-3.5" /> Delete Account & All Data
          </button>
        </div>
      </GlowCard>

      {showDeleteModal && (
        <div className="fixed inset-0 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="max-w-md w-full bg-[#0B0F19] border border-rose-500/40 rounded-2xl p-6 space-y-4">
            <div className="flex items-center gap-2 text-rose-400">
              <AlertTriangle className="w-5 h-5" />
              <h3 className="text-base font-bold font-hud uppercase">Permanently Delete Account</h3>
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              This action is irreversible. Your profile, quests, XP, streaks, habits, workouts, and logs will be permanently erased. Enter your password to confirm.
            </p>
            {deleteError && (
              <div className="p-2.5 rounded-lg bg-rose-950/60 border border-rose-500/40 text-rose-300 text-xs font-mono">
                {deleteError}
              </div>
            )}
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!deletePassword) return;
                setDeleting(true);
                setDeleteError('');
                try {
                  await deleteAccount(deletePassword);
                } catch (err: any) {
                  setDeleteError(err?.response?.data?.detail || 'Failed to delete account.');
                  setDeleting(false);
                }
              }}
              className="space-y-3"
            >
              <input
                type="password"
                required
                placeholder="Confirm your password"
                value={deletePassword}
                onChange={(e) => setDeletePassword(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700 text-sm text-white focus:outline-none focus:border-rose-500"
              />
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowDeleteModal(false)}
                  disabled={deleting}
                  className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-mono text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={deleting}
                  className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-xs font-mono font-bold text-white disabled:opacity-50"
                >
                  {deleting ? 'Deleting...' : 'Delete Forever'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      <InstallAppModal isOpen={showInstallQR} onClose={() => setShowInstallQR(false)} />
    </div>
  );
};
