import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  CalendarDays, Plus, Clock, Trash2, Shield,
  CheckCircle2, Sparkles, AlertCircle
} from 'lucide-react';
import { api } from '../services/api';
import { useAuthStore } from '../store/authStore';
import { ScheduleBlock, Quest, FreeTimeSlot } from '../types';
import { GlowCard } from '../components/common/GlowCard';
import { capitalizeFirstLetter } from '../utils/text';

export const SchedulePage: React.FC = () => {
  const { user } = useAuthStore();
  const [schedules, setSchedules] = useState<ScheduleBlock[]>([]);
  const [quests, setQuests] = useState<Quest[]>([]);
  const [freeSlots, setFreeSlots] = useState<FreeTimeSlot[]>([]);
  const [loading, setLoading] = useState(true);

  // New Block Form
  const [showAddModal, setShowAddModal] = useState(false);
  const [newBlock, setNewBlock] = useState({
    day_of_week: -1,
    start_time: '09:00',
    end_time: '17:00',
    label: 'College Lectures',
    is_fixed: true,
  });

  const loadData = async () => {
    try {
      setLoading(true);
      const [schedData, questsData, freeData] = await Promise.all([
        api.schedules.getAll(),
        api.quests.getQuests(),
        api.schedules.getFreeSlots(),
      ]);
      setSchedules(schedData);
      setQuests(questsData);
      setFreeSlots(freeData);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateBlock = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.schedules.create(newBlock);
      setShowAddModal(false);
      setNewBlock({
        day_of_week: -1,
        start_time: '09:00',
        end_time: '17:00',
        label: '',
        is_fixed: true,
      });
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleDeleteBlock = async (id: number) => {
    try {
      await api.schedules.delete(id);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  // 24 Hour timeline hours (06:00 to 24:00)
  const hours = Array.from({ length: 19 }, (_, i) => i + 6); // 6 AM to 24 (Midnight)

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <CalendarDays className="w-6 h-6 text-cyan-400" />
            <h1 className="text-2xl font-bold font-hud uppercase tracking-wider text-white">
              24-Hour Schedule Matrix
            </h1>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Visual alignment of your fixed real-world commitments and dynamic RPG quest allocations.
          </p>
        </div>

        <button
          onClick={() => setShowAddModal(true)}
          className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider shadow-[0_0_20px_rgba(0,240,255,0.3)] transition-all flex items-center gap-1.5"
        >
          <Plus className="w-4 h-4" /> Add Fixed Block
        </button>
      </div>

      {/* Grid: 24h Timeline Visualizer & Free Slots Summary */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Visual Timeline (8 Cols) */}
        <GlowCard glowColor="cyan" className="lg:col-span-8 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white">
              Today's Unified Time Ribbon
            </h2>
            <div className="flex items-center gap-3 text-[10px] font-mono">
              <span className="flex items-center gap-1 text-rose-400">
                <span className="w-2 h-2 rounded-full bg-rose-500" /> Fixed Block
              </span>
              <span className="flex items-center gap-1 text-cyan-400">
                <span className="w-2 h-2 rounded-full bg-cyan-400" /> Quest Slot
              </span>
              <span className="flex items-center gap-1 text-emerald-400">
                <span className="w-2 h-2 rounded-full bg-emerald-400" /> Free Window
              </span>
            </div>
          </div>

          {/* Timeline visualization bars */}
          <div className="space-y-2 pt-2">
            {hours.map((hour) => {
              const timeLabel = `${hour.toString().padStart(2, '0')}:00`;
              
              // Check if any fixed block matches this hour
              const matchingBlock = schedules.find((b) => {
                const bStart = parseInt(b.start_time.split(':')[0]);
                const bEnd = parseInt(b.end_time.split(':')[0]);
                return hour >= bStart && hour < bEnd;
              });

              // Check if any quest matches this hour
              const matchingQuest = quests.find((q) => {
                if (!q.scheduled_start) return false;
                const qStart = parseInt(q.scheduled_start.split(':')[0]);
                const qEnd = parseInt((q.scheduled_end || q.scheduled_start).split(':')[0]);
                return hour >= qStart && hour <= qEnd;
              });

              return (
                <div key={hour} className="flex items-center gap-3 text-xs">
                  <span className="w-12 text-slate-500 font-mono text-[11px] shrink-0 text-right">
                    {timeLabel}
                  </span>

                  <div className="flex-1 h-9 rounded-lg overflow-hidden border border-slate-800 bg-[#0B0F19] flex items-center px-3 relative">
                    {matchingBlock ? (
                      <div className="absolute inset-0 bg-rose-950/40 border-l-4 border-rose-500 flex items-center px-3 justify-between">
                        <span className="text-xs font-bold text-rose-200 truncate">
                          🛡️ {matchingBlock.label}
                        </span>
                        <span className="text-[10px] font-mono text-rose-400">
                          {matchingBlock.start_time} – {matchingBlock.end_time}
                        </span>
                      </div>
                    ) : matchingQuest ? (
                      <div className="absolute inset-0 bg-cyan-950/60 border-l-4 border-cyan-400 flex items-center px-3 justify-between">
                        <span className="text-xs font-bold text-cyan-200 truncate">
                          ⚔️ {matchingQuest.title}
                        </span>
                        <span className="text-[10px] font-mono text-cyan-400">
                          +{matchingQuest.xp_reward} XP
                        </span>
                      </div>
                    ) : (
                      <div className="text-[10px] text-slate-600 font-mono">Available Free Time Window</div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </GlowCard>

        {/* Right Column: Free Slots & Commitments List (4 Cols) */}
        <div className="lg:col-span-4 space-y-6">
          {/* Calculated Free Slots */}
          <GlowCard glowColor="emerald">
            <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white mb-3">
              Free Time Windows
            </h2>

            <div className="space-y-2">
              {freeSlots.length === 0 ? (
                <p className="text-xs text-slate-500">No free slots remaining.</p>
              ) : (
                freeSlots.map((slot, idx) => (
                  <div
                    key={idx}
                    className="p-3 rounded-xl bg-emerald-950/30 border border-emerald-500/30 flex items-center justify-between text-xs"
                  >
                    <div>
                      <span className="font-bold text-emerald-300 font-mono">
                        {slot.start_time} – {slot.end_time}
                      </span>
                      <div className="text-[10px] text-slate-400 font-mono mt-0.5">
                        Free Slot Duration: {slot.duration_minutes} min
                      </div>
                    </div>
                    <span className="px-2 py-0.5 rounded bg-emerald-900/60 text-emerald-300 text-[10px] font-mono font-bold">
                      AVAILABLE
                    </span>
                  </div>
                ))
              )}
            </div>
          </GlowCard>

          {/* Manage Fixed Schedule Blocks */}
          <GlowCard glowColor="none">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-base font-bold font-hud uppercase tracking-wider text-white">
                Fixed Commitments
              </h2>
              <span className="text-xs font-mono text-slate-400">{schedules.length} Blocks</span>
            </div>

            <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
              {schedules.length === 0 ? (
                <p className="text-xs text-slate-500">No commitments added yet.</p>
              ) : (
                schedules.map((block) => (
                  <div
                    key={block.id}
                    className="p-2.5 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-between text-xs"
                  >
                    <div>
                      <div className="font-bold text-slate-200">{block.label}</div>
                      <div className="text-[10px] text-slate-400 font-mono">
                        {block.start_time} – {block.end_time} ({block.day_of_week === -1 ? 'Daily' : `Day ${block.day_of_week}`})
                      </div>
                    </div>
                    <button
                      onClick={() => handleDeleteBlock(block.id)}
                      className="p-1.5 rounded-lg text-slate-500 hover:text-rose-400 transition-colors"
                      title="Remove Commitment"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))
              )}
            </div>
          </GlowCard>
        </div>
      </div>

      {/* ADD FIXED BLOCK MODAL */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="w-full max-w-md bg-[#0B0F19] border border-cyan-500/40 rounded-2xl p-6 shadow-2xl space-y-4">
            <h2 className="text-xl font-bold font-hud uppercase text-cyan-300 tracking-wider">
              Add Fixed Commitment
            </h2>

            <form onSubmit={handleCreateBlock} className="space-y-3">
              <div>
                <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Label</label>
                <input
                  type="text"
                  required
                  autoCapitalize="sentences"
                  placeholder="e.g. University Lecture, Office Work, Commute"
                  value={newBlock.label}
                  onChange={(e) => setNewBlock({ ...newBlock, label: capitalizeFirstLetter(e.target.value) })}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Start Time</label>
                  <input
                    type="time"
                    required
                    value={newBlock.start_time}
                    onChange={(e) => setNewBlock({ ...newBlock, start_time: e.target.value })}
                    className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2 py-1.5 text-xs text-white"
                  />
                </div>

                <div>
                  <label className="block text-xs font-mono text-slate-400 uppercase mb-1">End Time</label>
                  <input
                    type="time"
                    required
                    value={newBlock.end_time}
                    onChange={(e) => setNewBlock({ ...newBlock, end_time: e.target.value })}
                    className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2 py-1.5 text-xs text-white"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-mono text-slate-400 uppercase mb-1">Day of Week</label>
                <select
                  value={newBlock.day_of_week}
                  onChange={(e) => setNewBlock({ ...newBlock, day_of_week: parseInt(e.target.value) })}
                  className="w-full bg-slate-900 border border-slate-700 rounded-xl px-2 py-1.5 text-xs text-white"
                >
                  <option value={-1}>All Days (Daily Recurring)</option>
                  <option value={0}>Monday</option>
                  <option value={1}>Tuesday</option>
                  <option value={2}>Wednesday</option>
                  <option value={3}>Thursday</option>
                  <option value={4}>Friday</option>
                  <option value={5}>Saturday</option>
                  <option value={6}>Sunday</option>
                </select>
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="flex-1 py-2.5 rounded-xl bg-slate-800 text-slate-300 text-xs font-semibold hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="flex-1 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider"
                >
                  Save Block
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
