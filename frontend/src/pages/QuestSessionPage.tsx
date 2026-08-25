import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Play, Pause, RotateCcw, Plus, CheckCircle2, ArrowLeft,
  Volume2, VolumeX, Sparkles, Shield, Trophy, Bot, HelpCircle
} from 'lucide-react';
import { useQuestStore } from '../store/questStore';
import { useAuthStore } from '../store/authStore';
import { api } from '../services/api';
import { sounds } from '../utils/sound';
import { QuestTacticalGuideModal } from '../components/common/QuestTacticalGuideModal';

export const QuestSessionPage: React.FC = () => {
  const navigate = useNavigate();
  const { updateProfileState } = useAuthStore();
  const {
    activeQuest,
    isTimerRunning,
    timerSecondsLeft,
    timerTotalSeconds,
    startTimer,
    pauseTimer,
    resumeTimer,
    tickTimer,
    openRewardModal,
    soundEnabled,
  } = useQuestStore();

  const [sessionNotes, setSessionNotes] = useState('');
  const [completing, setCompleting] = useState(false);
  const [showAiGuide, setShowAiGuide] = useState(false);

  // Initialize timer if not started
  useEffect(() => {
    if (activeQuest && timerTotalSeconds === 0) {
      startTimer(activeQuest.duration_minutes);
    }
  }, [activeQuest]);

  // Timer Tick Interval
  useEffect(() => {
    let interval: any = null;
    if (isTimerRunning && timerSecondsLeft > 0) {
      interval = setInterval(() => {
        tickTimer();
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [isTimerRunning, timerSecondsLeft]);

  // Format MM:SS
  const formatTime = (totalSeconds: number) => {
    const mins = Math.floor(totalSeconds / 60);
    const secs = totalSeconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  const progressPercent =
    timerTotalSeconds > 0
      ? Math.round(((timerTotalSeconds - timerSecondsLeft) / timerTotalSeconds) * 100)
      : 0;

  const handleToggleTimer = () => {
    if (isTimerRunning) {
      pauseTimer();
    } else {
      sounds.playStartQuest();
      resumeTimer();
    }
  };

  const handleAddFiveMin = () => {
    startTimer(Math.round(timerSecondsLeft / 60) + 5);
  };

  const handleComplete = async () => {
    if (!activeQuest) return;
    setCompleting(true);
    try {
      const res = await api.quests.complete(activeQuest.id);
      openRewardModal(res);
      updateProfileState({
        level: res.new_level,
        current_xp: res.current_xp,
        xp_to_next_level: res.xp_to_next_level,
        total_xp: res.total_xp,
        rank: res.rank as any,
      });
      navigate('/quests');
    } catch (err) {
      console.error(err);
      alert('Error completing quest.');
    } finally {
      setCompleting(false);
    }
  };

  if (!activeQuest) {
    return (
      <div className="max-w-xl mx-auto text-center py-20 space-y-4">
        <h2 className="text-2xl font-bold font-hud uppercase text-slate-300">No Active Quest in Chamber</h2>
        <p className="text-sm text-slate-400">Select a daily quest from your quest log to enter the focus session.</p>
        <button
          onClick={() => navigate('/quests')}
          className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider"
        >
          Open Quest Log
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-12">
      {/* Top Header Navigation */}
      <div className="flex items-center justify-between">
        <button
          onClick={() => navigate('/quests')}
          className="px-3.5 py-1.5 rounded-xl bg-slate-900 border border-slate-800 text-xs text-slate-400 hover:text-slate-200 transition-colors flex items-center gap-1.5"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Quests
        </button>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowAiGuide(true)}
            className="px-3.5 py-1.5 rounded-xl bg-cyan-950/90 hover:bg-cyan-900 border border-cyan-500/50 text-xs font-mono text-cyan-300 font-bold flex items-center gap-1.5 shadow-[0_0_15px_rgba(0,240,255,0.25)] transition-all animate-pulse"
          >
            <Bot className="w-4 h-4 text-cyan-400" /> Ask Tactical AI Guide
          </button>

          <div className="hidden sm:flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-cyan-400 animate-pulse" />
            <span className="text-xs font-mono text-cyan-400 uppercase font-bold tracking-widest">
              FOCUS CHAMBER ACTIVE
            </span>
          </div>
        </div>
      </div>

      {/* Main Focus Chamber Box */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-b from-[#0F172A] to-[#070B14] border border-cyan-500/40 p-6 sm:p-10 shadow-[0_0_50px_rgba(0,240,255,0.15)] text-center">
        {/* Glow ambient background */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-cyan-500/10 rounded-full blur-3xl pointer-events-none" />

        {/* Quest Info */}
        <div className="space-y-2 mb-8 relative z-10">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-950/80 border border-cyan-500/40 text-cyan-300 text-xs font-mono">
            <span>⚔️ CATEGORY: {activeQuest.category.toUpperCase()}</span>
            <span>| REWARD: +{activeQuest.xp_reward} XP</span>
          </div>
          <h1 className="text-2xl sm:text-4xl font-extrabold font-hud tracking-wider text-white uppercase mt-2">
            {activeQuest.title}
          </h1>
          <p className="text-slate-400 text-xs sm:text-sm max-w-lg mx-auto">
            Eliminate all distractions. Sustained deep focus accelerates attribute acquisition.
          </p>

          {activeQuest.notes && (
            <div className="mt-4 p-4 rounded-xl bg-slate-900/80 border border-cyan-500/30 text-left max-w-xl mx-auto backdrop-blur-sm shadow-[0_0_20px_rgba(0,240,255,0.08)]">
              <div className="text-[10px] font-mono font-bold text-cyan-400 uppercase tracking-wider mb-1 flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5" /> SYSTEM TACTICAL PROTOCOL & PRESCRIPTION
              </div>
              <div className="text-xs text-slate-300 whitespace-pre-line leading-relaxed font-sans">
                {activeQuest.notes}
              </div>
            </div>
          )}
        </div>

        {/* Circular Focus Timer Display */}
        <div className="relative w-64 h-64 sm:w-72 sm:h-72 mx-auto mb-8 flex items-center justify-center">
          {/* SVG Progress Ring */}
          <svg className="w-full h-full -rotate-90">
            <circle
              cx="50%"
              cy="50%"
              r="44%"
              className="stroke-slate-800"
              strokeWidth="8"
              fill="transparent"
            />
            <motion.circle
              cx="50%"
              cy="50%"
              r="44%"
              className="stroke-cyan-400"
              strokeWidth="8"
              strokeDasharray="276%"
              strokeDashoffset={`${276 - (276 * progressPercent) / 100}%`}
              strokeLinecap="round"
              fill="transparent"
              style={{ filter: 'drop-shadow(0 0 12px rgba(0, 240, 255, 0.6))' }}
            />
          </svg>

          {/* Center Digital Clock */}
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-5xl sm:text-6xl font-extrabold font-mono text-white tracking-tighter drop-shadow-[0_0_20px_rgba(255,255,255,0.4)]">
              {formatTime(timerSecondsLeft)}
            </span>
            <span className="text-xs font-mono text-cyan-400 uppercase tracking-widest mt-1">
              {isTimerRunning ? 'FOCUS LOCK ENGAGED' : 'SESSION PAUSED'}
            </span>
          </div>
        </div>

        {/* Timer Controls */}
        <div className="flex flex-wrap justify-center items-center gap-4 mb-8 relative z-10">
          <button
            onClick={handleToggleTimer}
            className={`px-8 py-3.5 rounded-2xl font-bold font-hud uppercase tracking-wider text-base transition-all flex items-center gap-2 shadow-lg ${
              isTimerRunning
                ? 'bg-amber-500 hover:bg-amber-400 text-slate-950 shadow-amber-500/20'
                : 'bg-gradient-to-r from-cyan-400 to-blue-600 hover:from-cyan-300 text-slate-950 shadow-cyan-500/30'
            }`}
          >
            {isTimerRunning ? (
              <>
                <Pause className="w-5 h-5 fill-slate-950" /> Pause Timer
              </>
            ) : (
              <>
                <Play className="w-5 h-5 fill-slate-950" /> Start Session
              </>
            )}
          </button>

          <button
            onClick={handleAddFiveMin}
            className="px-4 py-3.5 rounded-2xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-300 text-xs font-mono font-semibold transition-colors flex items-center gap-1.5"
          >
            <Plus className="w-4 h-4" /> +5 Min
          </button>

          <button
            onClick={() => startTimer(activeQuest.duration_minutes)}
            className="p-3.5 rounded-2xl bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-400 hover:text-slate-200 transition-colors"
            title="Reset Timer"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>

        {/* Complete Quest Button */}
        <div className="pt-6 border-t border-slate-800/80 max-w-md mx-auto relative z-10">
          <button
            onClick={handleComplete}
            disabled={completing}
            className="w-full py-4 px-6 rounded-2xl bg-gradient-to-r from-emerald-400 via-teal-500 to-cyan-500 hover:from-emerald-300 text-slate-950 font-extrabold font-hud uppercase tracking-wider text-lg shadow-[0_0_30px_rgba(16,185,129,0.4)] transition-all flex items-center justify-center gap-2"
          >
            <CheckCircle2 className="w-6 h-6" />
            {completing ? 'PROCESSING REWARDS...' : 'COMPLETE QUEST & CLAIM REWARDS'}
          </button>
        </div>
      </div>

      {/* Tactical AI Guide Modal */}
      <QuestTacticalGuideModal
        quest={activeQuest}
        isOpen={showAiGuide}
        onClose={() => setShowAiGuide(false)}
      />
    </div>
  );
};
