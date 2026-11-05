import React, { useState, useEffect } from 'react';
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine
} from 'recharts';
import { Activity, ShieldAlert, Sparkles, Plus, Loader2 } from 'lucide-react';
import { api } from '../../services/api';

interface FatigueState {
  ctl_fitness: number;
  atl_fatigue: number;
  tsb_readiness: number;
  acwr: number;
  history_ctl: number[];
  history_atl: number[];
  history_tsb: number[];
  prescription?: {
    action: string;
    readiness_state: string;
    reason: string;
    title: string;
    duration: number;
    difficulty: number;
    notes: string;
  };
  safety_disclaimer?: string;
}

export const ReadinessChart: React.FC = () => {
  const [data, setData] = useState<FatigueState | null>(null);
  const [loading, setLoading] = useState(true);
  const [showLogModal, setShowLogModal] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    session_rpe: 6,
    duration_minutes: 30,
    pain_or_illness: false,
    is_cognitive: false,
    notes: '',
  });

  const loadState = async () => {
    try {
      setLoading(true);
      const res = await api.research.getFatigueState();
      setData(res);
    } catch (e) {
      console.error('Failed to load fatigue telemetry', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadState();
  }, []);

  const handleLog = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setSubmitting(true);
      const updated = await api.research.logFatigue(form);
      setData(updated);
      setShowLogModal(false);
      setForm({ session_rpe: 6, duration_minutes: 30, pain_or_illness: false, is_cognitive: false, notes: '' });
    } catch (err) {
      console.error('Failed to log fatigue session', err);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 flex items-center justify-center gap-2 text-slate-400 text-xs font-mono">
        <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
        Synchronizing Banister Fitness-Fatigue telemetry...
      </div>
    );
  }

  // Format 14-day history for Recharts
  const historyDays = data?.history_ctl?.length || 14;
  const chartPoints = (data?.history_ctl || []).map((ctl, idx) => ({
    day: `D-${historyDays - 1 - idx}`,
    CTL: ctl,
    ATL: data?.history_atl?.[idx] || 0,
    TSB: data?.history_tsb?.[idx] || 0,
  }));

  const actionColor =
    data?.prescription?.action === 'PROGRESS'
      ? 'text-emerald-400 border-emerald-500/40 bg-emerald-950/40'
      : data?.prescription?.action === 'DELOAD'
      ? 'text-amber-400 border-amber-500/40 bg-amber-950/40'
      : data?.prescription?.action === 'REST'
      ? 'text-rose-400 border-rose-500/40 bg-rose-950/40'
      : 'text-cyan-400 border-cyan-500/40 bg-cyan-950/40';

  return (
    <div className="p-5 rounded-2xl bg-[#0B0F19]/90 border border-cyan-500/30 space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-cyan-950 border border-cyan-500/40 flex items-center justify-center text-cyan-300">
            <Activity className="w-4 h-4" />
          </div>
          <div>
            <div className="text-sm font-bold text-white font-hud tracking-wide uppercase">
              Adaptive Fitness-Fatigue Readiness (Banister Model)
            </div>
            <div className="text-[11px] font-mono text-slate-400">
              CTL (Fitness 42d) · ATL (Fatigue 7d) · TSB (Readiness)
            </div>
          </div>
        </div>

        <button
          onClick={() => setShowLogModal(true)}
          className="px-3 py-1.5 rounded-lg bg-cyan-950 hover:bg-cyan-900 border border-cyan-500/40 text-cyan-300 text-xs font-semibold flex items-center gap-1.5 transition-colors"
        >
          <Plus className="w-3.5 h-3.5" /> Log Session
        </button>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-center">
        <div className="p-2.5 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-[10px] font-mono text-cyan-400 uppercase">CTL (Fitness)</div>
          <div className="text-lg font-bold text-white">{data?.ctl_fitness?.toFixed(1) || '0.0'}</div>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-[10px] font-mono text-amber-400 uppercase">ATL (Fatigue)</div>
          <div className="text-lg font-bold text-white">{data?.atl_fatigue?.toFixed(1) || '0.0'}</div>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-[10px] font-mono text-emerald-400 uppercase">TSB (Readiness)</div>
          <div className="text-lg font-bold text-emerald-300">{data?.tsb_readiness?.toFixed(1) || '0.0'}</div>
        </div>
        <div className="p-2.5 rounded-xl bg-slate-900/80 border border-slate-800">
          <div className="text-[10px] font-mono text-purple-400 uppercase">ACWR Ratio</div>
          <div className="text-lg font-bold text-white">{data?.acwr?.toFixed(2) || '1.00'}</div>
        </div>
      </div>

      {/* Prescription Badge */}
      {data?.prescription && (
        <div className={`p-3 rounded-xl border text-xs flex items-start gap-2.5 ${actionColor}`}>
          <Sparkles className="w-4 h-4 shrink-0 mt-0.5" />
          <div className="space-y-0.5">
            <span className="font-bold uppercase tracking-wider font-mono">
              Calibrated State: {data.prescription.action}
            </span>
            <p className="text-[11px] opacity-90">{data.prescription.reason}</p>
          </div>
        </div>
      )}

      {/* Chart */}
      <div className="h-44 w-full pt-1">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartPoints} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
            <XAxis dataKey="day" stroke="#64748B" fontSize={10} tickLine={false} />
            <YAxis stroke="#64748B" fontSize={10} tickLine={false} />
            <Tooltip
              contentStyle={{ background: '#0F172A', border: '1px solid #1E293B', borderRadius: 8, fontSize: 11 }}
            />
            <ReferenceLine y={0} stroke="#475569" strokeDasharray="3 3" />
            <ReferenceLine y={-25} stroke="#EF4444" strokeDasharray="2 2" />
            <Line type="monotone" dataKey="CTL" stroke="#00F0FF" strokeWidth={2} dot={false} name="CTL (Fitness)" />
            <Line type="monotone" dataKey="ATL" stroke="#F59E0B" strokeWidth={2} dot={false} name="ATL (Fatigue)" />
            <Line type="monotone" dataKey="TSB" stroke="#10B981" strokeWidth={2} dot={false} name="TSB (Readiness)" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Disclaimer */}
      <div className="text-[10px] text-slate-500 font-mono flex items-center gap-1.5 pt-1 border-t border-slate-800/80">
        <ShieldAlert className="w-3.5 h-3.5 shrink-0 text-slate-500" />
        <span>Research telemetry. ACWR is reported alongside TSB; always prioritize recovery when fatigued.</span>
      </div>

      {/* Log Modal */}
      {showLogModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-sm rounded-2xl bg-[#0B0F19] border border-cyan-500/50 p-5 space-y-4 shadow-2xl">
            <div className="flex justify-between items-center">
              <h3 className="text-sm font-bold font-hud uppercase text-white">Log Training / Study Impulse</h3>
              <button onClick={() => setShowLogModal(false)} className="text-slate-400 hover:text-white text-xs">✕</button>
            </div>

            <form onSubmit={handleLog} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-400 font-mono mb-1">Session RPE (1 = Very Light, 10 = Maximum)</label>
                <input
                  type="number"
                  min={1}
                  max={10}
                  step={0.5}
                  value={form.session_rpe}
                  onChange={(e) => setForm({ ...form, session_rpe: parseFloat(e.target.value) })}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-white"
                  required
                />
              </div>

              <div>
                <label className="block text-slate-400 font-mono mb-1">Duration (minutes)</label>
                <input
                  type="number"
                  min={5}
                  max={300}
                  value={form.duration_minutes}
                  onChange={(e) => setForm({ ...form, duration_minutes: parseFloat(e.target.value) })}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-white"
                  required
                />
              </div>

              <div className="flex items-center gap-2 pt-1">
                <input
                  type="checkbox"
                  id="pain_flag"
                  checked={form.pain_or_illness}
                  onChange={(e) => setForm({ ...form, pain_or_illness: e.target.checked })}
                  className="rounded bg-slate-900 border-slate-700 text-rose-500"
                />
                <label htmlFor="pain_flag" className="text-rose-400 text-[11px] font-semibold">
                  Reporting Pain / Illness (Engages Safety Rest)
                </label>
              </div>

              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="cog_flag"
                  checked={form.is_cognitive}
                  onChange={(e) => setForm({ ...form, is_cognitive: e.target.checked })}
                  className="rounded bg-slate-900 border-slate-700 text-cyan-500"
                />
                <label htmlFor="cog_flag" className="text-cyan-400 text-[11px]">
                  Cognitive / Deep Work Session (Study Load)
                </label>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowLogModal(false)}
                  className="flex-1 py-2 rounded-lg bg-slate-800 text-slate-300 font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="flex-1 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold"
                >
                  {submitting ? 'Saving...' : 'Record Load'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
