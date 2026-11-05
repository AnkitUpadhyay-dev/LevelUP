import React, { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { TrendingUp, Trophy, CheckCircle, Lock, Sparkles, Flame, Loader2 } from "lucide-react";
import {
  Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from "recharts";
import { api } from "../services/api";
import { ProgressionOverview, Achievement, WeeklyReport } from "../types";
import { GlowCard } from "../components/common/GlowCard";
import { ReadinessChart } from "../components/research/ReadinessChart";
import { CurveVisualizer } from "../components/research/CurveVisualizer";

type Tab = "stats" | "history";

const ATTR_META: Record<string, { label: string; icon: string; color: string }> = {
  STR: { label: "Strength", icon: "⚔️", color: "from-red-500 to-orange-500" },
  END: { label: "Endurance", icon: "🏃", color: "from-orange-500 to-amber-500" },
  INT: { label: "Knowledge", icon: "🧠", color: "from-blue-500 to-cyan-500" },
  FOC: { label: "Focus", icon: "🎯", color: "from-cyan-500 to-teal-500" },
  DEX: { label: "Dexterity", icon: "🎸", color: "from-teal-500 to-emerald-500" },
  DISC: { label: "Discipline", icon: "⚡", color: "from-yellow-500 to-amber-500" },
  SOC: { label: "Social", icon: "👥", color: "from-purple-500 to-pink-500" },
  CRE: { label: "Creativity", icon: "🎨", color: "from-pink-500 to-rose-500" },
};

export const ProgressionPage: React.FC = () => {
  const [tab, setTab] = useState<Tab>("stats");
  const [progression, setProgression] = useState<ProgressionOverview | null>(null);
  const [achievements, setAchievements] = useState<Achievement[]>([]);
  const [weeklyReport, setWeeklyReport] = useState<WeeklyReport | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        setLoading(true);
        const [progData, achData, weekData] = await Promise.all([
          api.progression.getOverview(),
          api.achievements.getAll(),
          api.analytics.getWeekly(),
        ]);
        setProgression(progData);
        setAchievements(achData);
        setWeeklyReport(weekData);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading || !progression) {
    return (
      <div className="flex items-center justify-center p-16">
        <Loader2 className="w-6 h-6 animate-spin text-cyan-400 mr-3" />
        <span className="text-slate-400 text-sm">Loading your progress...</span>
      </div>
    );
  }

  const { profile, attributes_radar, rank_info, recent_xp_transactions, active_streaks } = progression;
  const currentRank = rank_info.current_rank;
  const xpPct = Math.min(Math.round((profile.current_xp / Math.max(profile.xp_to_next_level, 1)) * 100), 100);

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Your Progress</h1>
          <p className="text-sm text-slate-400 mt-0.5">
            Level {profile.level} · Rank {currentRank} · {profile.total_xp.toLocaleString()} XP total
          </p>
        </div>

        {/* Tab Switcher */}
        <div className="flex bg-slate-900 border border-slate-800 rounded-xl p-1 gap-1 shrink-0">
          {(["stats", "history"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-1.5 rounded-lg text-sm font-medium capitalize transition-all ${
                tab === t
                  ? "bg-cyan-950 text-cyan-300 border border-cyan-500/40"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              {t === "stats" ? "📊 Stats" : "📈 History"}
            </button>
          ))}
        </div>
      </div>

      {/* === STATS TAB === */}
      {tab === "stats" && (
        <div className="space-y-6">
          {/* XP Progress Bar */}
          <div className="p-4 rounded-2xl bg-[#0B0F19] border border-slate-800 space-y-2">
            <div className="flex justify-between text-sm">
              <span className="text-white font-semibold">Level {profile.level} — Rank <span className="text-amber-400">{currentRank}</span></span>
              <span className="text-cyan-300 font-mono font-bold">{profile.current_xp} / {profile.xp_to_next_level} XP</span>
            </div>
            <div className="w-full h-3 bg-slate-900 rounded-full overflow-hidden border border-slate-800">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${xpPct}%` }}
                transition={{ duration: 0.8 }}
                className="h-full bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-500 rounded-full"
              />
            </div>
            <p className="text-xs text-slate-500">{xpPct}% to Level {profile.level + 1}</p>
          </div>

          {/* Rank Ladder */}
          <GlowCard>
            <h2 className="text-sm font-semibold text-white mb-3">Rank Ladder</h2>
            <div className="grid grid-cols-8 gap-1">
              {rank_info.rank_ladder.map((r) => {
                const isCurrent = r === currentRank;
                const currentIdx = rank_info.rank_ladder.indexOf(currentRank);
                const rIdx = rank_info.rank_ladder.indexOf(r);
                const isPassed = rIdx < currentIdx;
                return (
                  <div
                    key={r}
                    className={`py-2 rounded-lg text-center font-bold text-xs transition-all ${
                      isCurrent
                        ? "bg-gradient-to-t from-purple-600 to-cyan-400 text-slate-950 shadow-[0_0_12px_rgba(168,85,247,0.4)] scale-105"
                        : isPassed
                        ? "bg-purple-950/40 text-purple-300 border border-purple-500/20"
                        : "text-slate-600 bg-slate-900/40"
                    }`}
                  >
                    {r}
                  </div>
                );
              })}
            </div>
            <p className="text-xs text-slate-500 mt-2 text-center">
              {rank_info.next_rank ? `Keep going to reach Rank ${rank_info.next_rank}!` : "You are at the highest rank!"}
            </p>
          </GlowCard>

          {/* Radar Chart + Attribute Bars side by side */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <GlowCard glowColor="cyan">
              <h2 className="text-sm font-semibold text-white mb-3">Attribute Radar</h2>
              <div className="w-full h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={attributes_radar}>
                    <PolarGrid stroke="#1E293B" />
                    <PolarAngleAxis
                      dataKey="attribute"
                      stroke="#94A3B8"
                      tick={{ fill: "#94A3B8", fontSize: 10, fontFamily: "JetBrains Mono" }}
                    />
                    <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="#334155" />
                    <Radar
                      name="Attributes"
                      dataKey="value"
                      stroke="#00F0FF"
                      fill="#00F0FF"
                      fillOpacity={0.35}
                      dot={{ r: 3, fill: "#00F0FF" }}
                    />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </GlowCard>

            <GlowCard>
              <h2 className="text-sm font-semibold text-white mb-4">Attributes</h2>
              <div className="space-y-3">
                {attributes_radar.map((item) => {
                  const code = item.attribute.split(" ")[0];
                  const meta = ATTR_META[code] || { label: code, icon: "⚡", color: "from-cyan-500 to-blue-500" };
                  const pct = Math.min(Math.round((item.value / 150) * 100), 100);
                  return (
                    <div key={code}>
                      <div className="flex items-center justify-between text-xs mb-1">
                        <span className="flex items-center gap-1.5 text-slate-300">
                          <span>{meta.icon}</span>
                          <span className="font-medium">{meta.label}</span>
                        </span>
                        <span className="text-slate-400 font-mono">{item.value} pts</span>
                      </div>
                      <div className="w-full h-2 bg-slate-900 rounded-full overflow-hidden">
                        <div
                          className={`h-full bg-gradient-to-r ${meta.color} rounded-full transition-all duration-500`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </GlowCard>
          </div>

          {/* Active Streaks */}
          {active_streaks && active_streaks.length > 0 && (
            <GlowCard glowColor="gold">
              <div className="flex items-center gap-2 mb-3">
                <Flame className="w-4 h-4 text-amber-400" />
                <h2 className="text-sm font-semibold text-white">Active Streaks</h2>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {active_streaks.map((s) => (
                  <div key={s.id} className="p-2.5 rounded-xl bg-slate-900 border border-slate-800 text-center">
                    <div className="text-xs text-slate-400 capitalize mb-1">{s.activity_type}</div>
                    <div className="text-xl font-bold text-amber-400">{s.current_length}d</div>
                    <div className="text-[10px] text-slate-500">Best: {s.longest_length}d</div>
                  </div>
                ))}
              </div>
            </GlowCard>
          )}

          {/* Adaptive Fitness-Fatigue Readiness (Research Module) */}
          <ReadinessChart />

          {/* Progression Curve Dynamics & ABM Comparison (Research Module) */}
          <CurveVisualizer />
        </div>
      )}

      {/* === HISTORY TAB === */}
      {tab === "history" && weeklyReport && (
        <div className="space-y-6">
          {/* 7-Day XP Chart */}
          <GlowCard glowColor="cyan">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-semibold text-white">7-Day XP Trend</h2>
              <span className="text-xs font-mono text-cyan-300 font-bold">+{weeklyReport.total_xp} XP this week</span>
            </div>
            <div className="w-full h-56">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={weeklyReport.daily_xp_trend}>
                  <defs>
                    <linearGradient id="xpGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#00F0FF" stopOpacity={0.5} />
                      <stop offset="95%" stopColor="#00F0FF" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="date" stroke="#64748B" tick={{ fontSize: 11, fill: "#94A3B8" }} />
                  <YAxis stroke="#64748B" tick={{ fontSize: 11, fill: "#94A3B8" }} />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#0F172A", borderColor: "#1F293D", borderRadius: "8px" }}
                    labelStyle={{ color: "#00F0FF" }}
                  />
                  <Area type="monotone" dataKey="xp" stroke="#00F0FF" strokeWidth={2} fill="url(#xpGrad)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </GlowCard>

          {/* Achievements */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Trophy className="w-4 h-4 text-amber-400" />
                <h2 className="text-sm font-semibold text-white">Achievements</h2>
              </div>
              <span className="text-xs font-mono text-amber-400">
                {achievements.filter((a) => a.unlocked).length} / {achievements.length} unlocked
              </span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {achievements.map((ach) => (
                <div
                  key={ach.id}
                  className={`p-3.5 rounded-xl border flex items-start gap-3 transition-all ${
                    ach.unlocked
                      ? "bg-[#121A2F] border-amber-500/30 shadow-[0_0_15px_rgba(245,158,11,0.08)]"
                      : "bg-slate-900/30 border-slate-800 opacity-50"
                  }`}
                >
                  <div className={`w-9 h-9 rounded-xl flex items-center justify-center text-lg shrink-0 ${
                    ach.unlocked ? "bg-amber-950/80 border border-amber-400/50" : "bg-slate-800"
                  }`}>
                    {ach.unlocked ? ach.icon_url : <Lock className="w-4 h-4 text-slate-500" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-1">
                      <h3 className="text-xs font-semibold text-slate-100 truncate">{ach.name}</h3>
                      <span className="text-[10px] font-mono text-amber-400 shrink-0">+{ach.xp_reward} XP</span>
                    </div>
                    <p className="text-[11px] text-slate-400 leading-tight mt-0.5">{ach.description}</p>
                    {ach.unlocked && (
                      <div className="text-[9px] font-mono text-emerald-400 mt-1 flex items-center gap-1">
                        <CheckCircle className="w-3 h-3" /> Unlocked
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Recent XP Log */}
          <GlowCard>
            <div className="flex items-center gap-2 mb-3">
              <Sparkles className="w-4 h-4 text-cyan-400" />
              <h2 className="text-sm font-semibold text-white">Recent XP Gains</h2>
            </div>
            <div className="divide-y divide-slate-800/80">
              {recent_xp_transactions.length === 0 ? (
                <p className="text-xs text-slate-500 py-2">No XP earned yet. Complete your first quest!</p>
              ) : (
                recent_xp_transactions.slice(0, 5).map((tx) => (
                  <div key={tx.id} className="py-2.5 flex items-center justify-between text-sm">
                    <span className="text-slate-300 capitalize">{tx.source.replace("_", " ")}</span>
                    <div className="flex items-center gap-3">
                      <span className="text-slate-500 text-xs font-mono">
                        {new Date(tx.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                      </span>
                      <span className="font-bold text-cyan-300 font-mono">+{tx.amount} XP</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </GlowCard>
        </div>
      )}
    </div>
  );
};