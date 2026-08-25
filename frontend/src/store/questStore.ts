import { create } from 'zustand';
import { Quest, QuestCompletionResult } from '../types';

interface QuestStoreState {
  activeQuest: Quest | null;
  isTimerRunning: boolean;
  timerSecondsLeft: number;
  timerTotalSeconds: number;
  latestReward: QuestCompletionResult | null;
  isRewardModalOpen: boolean;
  soundEnabled: boolean;

  setActiveQuest: (quest: Quest | null) => void;
  startTimer: (durationMinutes: number) => void;
  pauseTimer: () => void;
  resumeTimer: () => void;
  tickTimer: () => void;
  stopTimer: () => void;
  openRewardModal: (reward: QuestCompletionResult) => void;
  closeRewardModal: () => void;
  toggleSound: () => void;
}

export const useQuestStore = create<QuestStoreState>((set) => ({
  activeQuest: null,
  isTimerRunning: false,
  timerSecondsLeft: 0,
  timerTotalSeconds: 0,
  latestReward: null,
  isRewardModalOpen: false,
  soundEnabled: true,

  setActiveQuest: (quest) => {
    if (quest) {
      const totalSec = quest.duration_minutes * 60;
      set({
        activeQuest: quest,
        timerSecondsLeft: totalSec,
        timerTotalSeconds: totalSec,
        isTimerRunning: false,
      });
    } else {
      set({ activeQuest: null, isTimerRunning: false, timerSecondsLeft: 0 });
    }
  },

  startTimer: (durationMinutes) => {
    const totalSec = durationMinutes * 60;
    set({
      timerSecondsLeft: totalSec,
      timerTotalSeconds: totalSec,
      isTimerRunning: true,
    });
  },

  pauseTimer: () => set({ isTimerRunning: false }),
  resumeTimer: () => set({ isTimerRunning: true }),
  
  tickTimer: () =>
    set((state) => ({
      timerSecondsLeft: Math.max(state.timerSecondsLeft - 1, 0),
      isTimerRunning: state.timerSecondsLeft > 1,
    })),

  stopTimer: () => set({ isTimerRunning: false, timerSecondsLeft: 0 }),

  openRewardModal: (reward) => set({ latestReward: reward, isRewardModalOpen: true }),
  closeRewardModal: () => set({ isRewardModalOpen: false }),
  toggleSound: () => set((state) => ({ soundEnabled: !state.soundEnabled })),
}));
