import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart3, Calendar, TrendingUp, Sparkles,
  Award, Flame, CheckCircle, Clock, Zap
} from 'lucide-react';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, BarChart, Bar
} from 'recharts';
import { api } from '../services/api';
import { DailyReport, WeeklyReport } from '../types';
import { GlowCard } from '../components/common/GlowCard';

export const AnalyticsPage: React.FC = () => {
  const [dailyReport, setDailyReport] = useState<DailyReport | null>(null);
  const [weeklyReport, setWeeklyReport] = useState<WeeklyReport | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadReports = async () => {
      try {
        setLoading(true);
        const [daily, weekly] = await Promise.all([
          api.analytics.getDaily(),
          api.analytics.getWeekly(),
        ]);
        setDailyReport(daily);
        setWeeklyReport(weekly);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    loadReports();
  }, []);

  if (loading || !dailyReport || !weeklyReport) {
    return (
      <div className="p-12 text-center text-slate-500 font-mono text-xs">
        AGGREGATING ANALYTICS MATRIX...
      </div>
    );
  }

  // Format category breakdown for bar chart
  const categoryData = Object.entries(weeklyReport.category_breakdown).map(([category, count]) => ({
    category,
    completed: count,
  }));

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <BarChart3 className="w-6 h-6 text-cyan-400" />
            <h1 className="text-2xl font-bold font-hud uppercase tracking-wider text-white">
              System Analytics & Reports
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Review your daily completion grading and 7-day progression momentum.
          </p>
        </div>

        <div className="flex items-center gap-2 px-3.5 py-1.5 rounded-xl bg-slate-900 border border-slate-800 text-xs font-mono text-slate-300">
          <Calendar className="w-3.5 h-3.5 text-cyan-400" />
          <span>CYCLE: {weeklyReport.start_date} TO {weeklyReport.end_date}</span>
        </div>
      </div>

      {/* SECTION 1: DAILY REPORT CARD */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <GlowCard glowColor="gold" className="lg:col-span-4 flex flex-col justify-between text-center p-6">
          <div className="space-y-2">
            <span className="text-xs font-mono text-slate-400 uppercase tracking-widest">
              Today's Performance Grade
            </span>
            <div className="w-24 h-24 mx-auto rounded-3xl bg-amber-950/60 border-2 border-amber-400 flex items-center justify-center shadow-[0_0_30px_rgba(245,158,11,0.3)]">
              <span className="text-5xl font-black font-hud text-amber-300">
                {dailyReport.day_rank}
              </span>
            </div>
            <div className="text-sm font-bold text-white font-hud tracking-wider uppercase mt-2">
              Grade {dailyReport.day_rank} Achievement
            </div>
            <p className="text-xs text-slate-400 leading-relaxed max-w-xs mx-auto">
              {dailyReport.message}
            </p>
          </div>

          <div className="grid grid-cols-2 gap-2 pt-4 border-t border-slate-800 text-xs mt-4">
            <div className="p-2 rounded-xl bg-slate-900">
              <div className="text-[10px] text-slate-500 font-mono">Today's XP</div>
              <div className="text-base font-bold text-cyan-300 font-mono mt-0.5">
                +{dailyReport.total_xp_earned} XP
              </div>
            </div>
            <div className="p-2 rounded-xl bg-slate-900">
              <div className="text-[10px] text-slate-500 font-mono">Quests Cleared</div>
              <div className="text-base font-bold text-purple-300 font-mono mt-0.5">
                {dailyReport.quests_completed} / {dailyReport.quests_total}
              </div>
            </div>
          </div>
        </GlowCard>

        {/* 7-Day XP Trend Chart (8 Cols) */}
        <GlowCard glowColor="cyan" className="lg:col-span-8 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white">
              7-Day XP Acquisition Velocity
            </h2>
            <span className="text-xs font-mono text-cyan-300 font-bold">
              Total: +{weeklyReport.total_xp} XP
            </span>
          </div>

          <div className="w-full h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={weeklyReport.daily_xp_trend}>
                <defs>
                  <linearGradient id="xpGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#00F0FF" stopOpacity={0.5} />
                    <stop offset="95%" stopColor="#00F0FF" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="date" stroke="#64748B" tick={{ fontSize: 11, fill: '#94A3B8' }} />
                <YAxis stroke="#64748B" tick={{ fontSize: 11, fill: '#94A3B8' }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0F172A', borderColor: '#1F293D', borderRadius: '8px' }}
                  labelStyle={{ color: '#00F0FF', fontWeight: 'bold' }}
                />
                <Area
                  type="monotone"
                  dataKey="xp"
                  stroke="#00F0FF"
                  strokeWidth={2}
                  fillOpacity={1}
                  fill="url(#xpGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </GlowCard>
      </div>

      {/* SECTION 2: CATEGORY BREAKDOWN & AI INSIGHTS */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Category Breakdown Bar Chart */}
        <GlowCard glowColor="purple" className="lg:col-span-6 space-y-4">
          <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white">
            Quest Completion by Domain
          </h2>

          <div className="w-full h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={categoryData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="category" stroke="#64748B" tick={{ fontSize: 11, fill: '#94A3B8' }} />
                <YAxis stroke="#64748B" tick={{ fontSize: 11, fill: '#94A3B8' }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0F172A', borderColor: '#1F293D', borderRadius: '8px' }}
                />
                <Bar dataKey="completed" fill="#A855F7" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlowCard>

        {/* AI Weekly Insights Box */}
        <GlowCard glowColor="emerald" className="lg:col-span-6 flex flex-col justify-between space-y-4">
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Sparkles className="w-5 h-5 text-emerald-400" />
              <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white">
                Weekly AI System Insights
              </h2>
            </div>
            <div className="p-4 rounded-xl bg-slate-900/80 border border-emerald-500/30 text-xs text-slate-200 leading-relaxed font-mono whitespace-pre-line">
              {weeklyReport.ai_insights}
            </div>
          </div>

          {/* Streaks Summary */}
          <div className="pt-4 border-t border-slate-800">
            <div className="text-xs font-mono text-slate-400 uppercase mb-2">Streaks Overview</div>
            <div className="grid grid-cols-2 gap-2">
              {weeklyReport.streaks_summary.map((s, idx) => (
                <div key={idx} className="p-2 rounded-lg bg-slate-900 text-xs flex justify-between">
                  <span className="text-slate-300 capitalize">{s.activity}</span>
                  <span className="font-bold text-amber-400 font-mono">{s.streak}d (Best: {s.best}d)</span>
                </div>
              ))}
            </div>
          </div>
        </GlowCard>
      </div>
    </div>
  );
};
