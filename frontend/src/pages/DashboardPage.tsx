import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Swords, Play, CheckCircle, RefreshCw, Bot, ArrowRight, Sparkles, Loader2
} from "lucide-react";
import { useAuthStore } from "../store/authStore";
import { useQuestStore } from "../store/questStore";
import { api } from "../services/api";
import { Quest, DailyReport } from "../types";
import { GlowCard } from "../components/common/GlowCard";
import { sounds } from "../utils/sound";

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const { user, updateProfileState } = useAuthStore();
  const { setActiveQuest, openRewardModal } = useQuestStore();

  const [quests, setQuests] = useState<Quest[]>([]);
  const [dailyReport, setDailyReport] = useState<DailyReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const profile = user?.profile;
  const level = profile?.level || 1;
  const rank = profile?.rank || "E";
  const currentXp = profile?.current_xp || 0;
  const xpToNext = profile?.xp_to_next_level || 100;
  const xpPercent = Math.min(Math.round((currentXp / Math.max(xpToNext, 1)) * 100), 100);

  const loadData = async () => {
    try {
      setLoading(true);
      const [questsData, reportData] = await Promise.all([
        api.quests.getQuests(),
        api.analytics.getDaily(),
      ]);
      setQuests(questsData);
      setDailyReport(reportData);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadData(); }, []);

  const handleGenerateQuests = async () => {
    setGenerating(true);
    try {
      const newQuests = await api.quests.generate();
      setQuests(newQuests);
      sounds.playStartQuest();
    } catch (err) { console.error(err); } finally { setGenerating(false); }
  };

  const handleStartQuest = async (quest: Quest) => {
    try {
      sounds.playStartQuest();
      await api.quests.start(quest.id);
      setActiveQuest(quest);
      navigate("/session");
    } catch (err) { console.error(err); }
  };

  const handleQuickComplete = async (questId: number) => {
    try {
      const res = await api.quests.complete(questId);
      openRewardModal(res);
      updateProfileState({
        level: res.new_level,
        current_xp: res.current_xp,
        xp_to_next_level: res.xp_to_next_level,
        total_xp: res.total_xp,
        rank: res.rank as any,
      });
      loadData();
    } catch (err) { console.error(err); }
  };

  const completedQuests = quests.filter((q) => q.status === "completed");
  const pendingQuests = quests.filter((q) => q.status === "pending" || q.status === "active");
  const todayXp = dailyReport?.total_xp_earned || 0;
  const bestStreak = dailyReport ? Math.max(0, dailyReport.quests_completed) : 0;

  return (
    <div className="space-y-5 max-w-7xl mx-auto pb-12">
      {/* Hero Banner */}
      <div className="relative overflow-hidden rounded-2xl bg-gradient-to-r from-[#0E172A] via-[#111C38] to-[#1E1138] border border-cyan-500/30 p-5 sm:p-6 shadow-[0_0_30px_rgba(0,240,255,0.1)]">
        <div className="absolute top-0 right-0 w-64 h-64 bg-cyan-500/8 rounded-full blur-3xl pointer-events-none" />

        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4 relative z-10">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded-full bg-cyan-950/80 border border-cyan-400/50 text-cyan-300 text-xs font-mono font-bold">
                Lv.{level} &middot; Rank {rank}
              </span>
            </div>
            <h1 className="text-xl sm:text-2xl font-bold text-white">
              Hey {user?.name} 👋
            </h1>
            <p className="text-slate-400 text-xs sm:text-sm">
              Today you can earn <span className="text-cyan-400 font-semibold">+{quests.reduce((a, q) => a + q.xp_reward, 0)} XP</span> from {pendingQuests.length} pending quests.
            </p>
          </div>

          {/* Quick Stats Row */}
          <div className="flex items-center justify-around sm:justify-start gap-2 sm:gap-3 bg-[#0B0F19]/80 border border-slate-800 rounded-xl p-3 shrink-0 w-full sm:w-auto">
            <div className="text-center px-2.5">
              <div className="text-[10px] text-slate-500 font-mono uppercase">Done</div>
              <div className="text-lg font-bold text-cyan-300 font-mono">{completedQuests.length}/{quests.length}</div>
            </div>
            <div className="w-px h-8 bg-slate-800" />
            <div className="text-center px-2.5">
              <div className="text-[10px] text-slate-500 font-mono uppercase">XP Today</div>
              <div className="text-lg font-bold text-emerald-400 font-mono">+{todayXp}</div>
            </div>
            <div className="w-px h-8 bg-slate-800" />
            <div className="text-center px-2.5">
              <div className="text-[10px] text-slate-500 font-mono uppercase">Grade</div>
              <div className="text-lg font-bold text-amber-400 font-mono">{dailyReport?.day_rank || "—"}</div>
            </div>
          </div>
        </div>

        {/* XP Bar */}
        <div className="mt-4 pt-3 border-t border-slate-800/80">
          <div className="flex justify-between text-xs text-slate-400 mb-1">
            <span>Level {level} — {xpPercent}% to next</span>
            <span className="text-cyan-300 font-mono font-semibold">{currentXp} / {xpToNext} XP</span>
          </div>
          <div className="w-full h-2 bg-slate-900 rounded-full overflow-hidden border border-slate-800">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: `${xpPercent}%` }}
              transition={{ duration: 0.8 }}
              className="h-full bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-500 rounded-full"
            />
          </div>
        </div>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Quest List (2 cols) */}
        <div className="lg:col-span-2 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Swords className="w-4 h-4 text-cyan-400" />
              <h2 className="text-base font-semibold text-white">Today&apos;s Quests</h2>
            </div>
            <button
              onClick={handleGenerateQuests}
              disabled={generating}
              className="px-3 py-1.5 rounded-lg bg-[#161F33] hover:bg-[#1E293B] border border-cyan-500/20 text-cyan-300 text-xs font-medium flex items-center gap-1.5 transition-colors"
            >
              <RefreshCw className={`w-3 h-3 ${generating ? "animate-spin" : ""}`} />
              {generating ? "Regenerating..." : "New Plan"}
            </button>
          </div>

          {loading ? (
            <div className="flex items-center justify-center p-12 text-slate-400">
              <Loader2 className="w-5 h-5 animate-spin mr-2 text-cyan-400" />
              <span className="text-sm">Loading your quests...</span>
            </div>
          ) : quests.length === 0 ? (
            <GlowCard className="text-center py-10">
              <Sparkles className="w-8 h-8 text-cyan-400 mx-auto mb-3 opacity-60" />
              <p className="text-slate-300 font-medium mb-1">No quests for today yet</p>
              <p className="text-slate-500 text-sm mb-4">Generate your personalized plan to get started!</p>
              <button
                onClick={handleGenerateQuests}
                className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold text-sm uppercase tracking-wider"
              >
                Generate Plan
              </button>
            </GlowCard>
          ) : (
            <div className="space-y-2.5">
              {quests.map((quest) => {
                const isCompleted = quest.status === "completed";
                const isActive = quest.status === "active";
                return (
                  <motion.div
                    key={quest.id}
                    layout
                    className={`relative rounded-xl p-4 border transition-all ${
                      isCompleted
                        ? "bg-[#0E1626]/50 border-emerald-500/20 opacity-60"
                        : isActive
                        ? "bg-[#131F38] border-cyan-400/60 shadow-[0_0_20px_rgba(0,240,255,0.12)]"
                        : "bg-[#111827]/90 border-slate-800 hover:border-slate-700"
                    }`}
                  >
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                      <div className="space-y-1.5 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          {quest.scheduled_start && (
                            <span className="px-1.5 py-0.5 rounded bg-slate-900 border border-slate-700 text-[11px] font-mono text-cyan-300">
                              {quest.scheduled_start}–{quest.scheduled_end}
                            </span>
                          )}
                          <span className="px-1.5 py-0.5 rounded bg-purple-950/60 border border-purple-500/20 text-[10px] font-mono text-purple-300 uppercase">
                            {quest.category}
                          </span>
                          <span className="text-amber-400 text-[11px]">{"★".repeat(quest.difficulty)}</span>
                        </div>

                        <h3 className={`text-sm font-semibold text-white ${isCompleted ? "line-through text-slate-500" : ""}`}>
                          {quest.title}
                        </h3>

                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="text-xs font-mono font-bold text-cyan-300 bg-cyan-950/60 px-1.5 py-0.5 rounded border border-cyan-500/20">
                            +{quest.xp_reward} XP
                          </span>
                          {quest.attribute_rewards?.slice(0, 3).map((r, i) => (
                            <span key={i} className="text-[11px] font-mono text-slate-400 bg-slate-900 px-1.5 py-0.5 rounded border border-slate-800">
                              +{r.points} {r.attribute}
                            </span>
                          ))}
                        </div>

                        {quest.notes && (
                          <p className="text-[11px] text-slate-400 leading-relaxed mt-1 border-l-2 border-cyan-500/30 pl-2">
                            💡 {quest.notes.split("\n")[0]}
                          </p>
                        )}
                      </div>

                      <div className="flex items-center gap-2 shrink-0">
                        {isCompleted ? (
                          <div className="flex items-center gap-1 text-emerald-400 text-xs font-semibold">
                            <CheckCircle className="w-4 h-4" /> Done
                          </div>
                        ) : (
                          <>
                            <button
                              onClick={() => handleStartQuest(quest)}
                              className="px-3 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 text-slate-950 font-bold text-xs uppercase font-mono tracking-wider shadow-[0_0_12px_rgba(0,240,255,0.25)] transition-all flex items-center gap-1.5"
                            >
                              <Play className="w-3.5 h-3.5 fill-slate-950" /> Start
                            </button>
                            <button
                              onClick={() => handleQuickComplete(quest.id)}
                              className="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-emerald-400 transition-colors"
                              title="Mark as complete"
                            >
                              <CheckCircle className="w-4 h-4" />
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right Panel */}
        <div className="space-y-4">
          {/* AI Coach CTA */}
          <GlowCard glowColor="purple" className="space-y-3">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-purple-950 border border-purple-400/50 flex items-center justify-center">
                <Bot className="w-4 h-4 text-purple-300" />
              </div>
              <div>
                <h3 className="text-sm font-semibold text-white">AI Coach</h3>
                <p className="text-[10px] text-slate-400">Gemini 2.5 Flash</p>
              </div>
            </div>
            <p className="text-xs text-slate-300 leading-relaxed">
              Ask me to help plan your day, optimize your schedule, or deal with fatigue.
            </p>
            <button
              onClick={() => navigate("/coach")}
              className="w-full py-2.5 rounded-xl bg-gradient-to-r from-purple-600 to-cyan-600 hover:from-purple-500 text-white font-semibold text-sm flex items-center justify-center gap-2 transition-all"
            >
              Chat with AI Coach <ArrowRight className="w-4 h-4" />
            </button>
          </GlowCard>

          {/* Daily Summary */}
          {dailyReport && (
            <GlowCard glowColor="gold">
              <div className="text-center space-y-2">
                <div className="text-[10px] text-slate-400 uppercase font-mono">Today&apos;s Grade</div>
                <div className="w-16 h-16 mx-auto rounded-2xl bg-amber-950/60 border-2 border-amber-400/60 flex items-center justify-center">
                  <span className="text-3xl font-black text-amber-300">{dailyReport.day_rank}</span>
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">{dailyReport.message}</p>
              </div>
            </GlowCard>
          )}
        </div>
      </div>
    </div>
  );
};