import React, { useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import confetti from 'canvas-confetti';
import { Sparkles, Trophy, Flame, ArrowRight, Shield } from 'lucide-react';
import { useQuestStore } from '../../store/questStore';
import { sounds } from '../../utils/sound';

export const RewardAcquiredModal: React.FC = () => {
  const { latestReward, isRewardModalOpen, closeRewardModal, soundEnabled } = useQuestStore();

  useEffect(() => {
    if (isRewardModalOpen && latestReward) {
      if (soundEnabled) {
        if (latestReward.leveled_up) {
          sounds.playLevelUp();
        } else {
          sounds.playQuestComplete();
        }
      }

      // Trigger Confetti
      confetti({
        particleCount: latestReward.leveled_up ? 120 : 60,
        spread: 70,
        origin: { y: 0.6 },
        colors: ['#00F0FF', '#A855F7', '#F59E0B', '#10B981'],
      });
    }
  }, [isRewardModalOpen, latestReward, soundEnabled]);

  if (!isRewardModalOpen || !latestReward) return null;

  const { quest, xp_awarded, new_level, leveled_up, current_xp, xp_to_next_level, rank, attributes_gained, streak_update } = latestReward;
  const xpPercent = Math.min(Math.round((current_xp / Math.max(xp_to_next_level, 1)) * 100), 100);

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md">
        <motion.div
          initial={{ scale: 0.8, opacity: 0, y: 20 }}
          animate={{ scale: 1, opacity: 1, y: 0 }}
          exit={{ scale: 0.8, opacity: 0, y: 20 }}
          transition={{ type: 'spring', damping: 20, stiffness: 300 }}
          className="relative w-full max-w-lg overflow-hidden border border-cyan-500/50 bg-[#0B0F19] rounded-2xl p-6 sm:p-8 shadow-[0_0_50px_rgba(0,240,255,0.25)] text-center"
        >
          {/* Top glowing banner */}
          <div className="absolute top-0 left-0 right-0 h-1.5 bg-gradient-to-r from-cyan-400 via-purple-500 to-amber-400 animate-shimmer" />

          {/* Level up banner */}
          {leveled_up && (
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: [0, 1.2, 1] }}
              className="mb-4 inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-gradient-to-r from-amber-500 to-purple-600 text-white font-bold text-sm shadow-[0_0_20px_rgba(245,158,11,0.5)] uppercase tracking-wider"
            >
              <Trophy className="w-4 h-4" /> System Awakening: Level {new_level} Reached!
            </motion.div>
          )}

          {/* Header Title */}
          <div className="flex justify-center mb-3">
            <div className="w-16 h-16 rounded-2xl bg-cyan-950/80 border border-cyan-400 flex items-center justify-center shadow-[0_0_25px_rgba(0,240,255,0.4)]">
              <Sparkles className="w-8 h-8 text-cyan-300 animate-pulse" />
            </div>
          </div>

          <h2 className="text-2xl sm:text-3xl font-extrabold font-hud tracking-wider text-transparent bg-clip-text bg-gradient-to-r from-cyan-300 via-blue-200 to-purple-300 uppercase">
            Quest Complete
          </h2>
          <p className="text-slate-400 text-sm font-medium mt-1 mb-6">
            "{quest.title}" has been registered in the Hunter Database.
          </p>

          {/* Reward Badges Grid */}
          <div className="grid grid-cols-2 gap-3 mb-6">
            {/* XP Gained */}
            <div className="bg-[#131C31] border border-cyan-500/30 rounded-xl p-3 flex flex-col items-center">
              <span className="text-xs text-slate-400 uppercase font-mono tracking-wider">XP Acquired</span>
              <span className="text-2xl font-bold text-cyan-300 mt-1">+{xp_awarded} XP</span>
            </div>

            {/* Rank Status */}
            <div className="bg-[#131C31] border border-purple-500/30 rounded-xl p-3 flex flex-col items-center">
              <span className="text-xs text-slate-400 uppercase font-mono tracking-wider">Hunter Rank</span>
              <span className="text-2xl font-bold text-purple-300 mt-1">Rank {rank}</span>
            </div>
          </div>

          {/* Attributes Gain List */}
          {Object.keys(attributes_gained).length > 0 && (
            <div className="mb-6 bg-[#0E1626] border border-slate-800 rounded-xl p-3">
              <div className="text-xs text-slate-400 font-mono uppercase tracking-wider mb-2">Attributes Growth</div>
              <div className="flex flex-wrap justify-center gap-2">
                {Object.entries(attributes_gained).map(([attr, pts]) => (
                  <span
                    key={attr}
                    className="inline-flex items-center px-2.5 py-1 rounded-md text-xs font-semibold bg-cyan-950/60 border border-cyan-500/40 text-cyan-300"
                  >
                    +{pts} {attr}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Streak Update Notification */}
          {streak_update && streak_update.current > 0 && (
            <div className="mb-6 inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-orange-950/40 border border-orange-500/40 text-orange-300 text-xs font-semibold">
              <Flame className="w-4 h-4 text-orange-400 fill-orange-400" />
              Streak Active: {streak_update.current} Days Consecutive!
            </div>
          )}

          {/* Level Progress Bar */}
          <div className="mb-6 text-left">
            <div className="flex justify-between text-xs text-slate-400 font-mono mb-1.5">
              <span>LEVEL {new_level} PROGRESS</span>
              <span>{current_xp} / {xp_to_next_level} XP ({xpPercent}%)</span>
            </div>
            <div className="w-full h-3 bg-slate-900 rounded-full overflow-hidden border border-slate-700">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${xpPercent}%` }}
                transition={{ duration: 1, ease: 'easeOut' }}
                className="h-full bg-gradient-to-r from-cyan-400 via-blue-500 to-purple-500"
              />
            </div>
          </div>

          {/* Confirm Button */}
          <button
            onClick={closeRewardModal}
            className="w-full py-3.5 px-6 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold tracking-wider font-hud uppercase text-lg shadow-[0_0_25px_rgba(0,240,255,0.4)] transition-all flex items-center justify-center gap-2 group"
          >
            Claim & Return to System <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </button>
        </motion.div>
      </div>
    </AnimatePresence>
  );
};
