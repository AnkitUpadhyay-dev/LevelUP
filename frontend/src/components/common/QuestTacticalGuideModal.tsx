import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Bot, Send, Sparkles, X, ChevronRight, HelpCircle,
  BookOpen, Dumbbell, Music, Lightbulb, CheckCircle2, Loader2
} from 'lucide-react';
import { api } from '../../services/api';
import { Quest } from '../../types';
import { capitalizeFirstLetter } from '../../utils/text';

interface QuestTacticalGuideProps {
  quest: Quest | null;
  isOpen: boolean;
  onClose: () => void;
}

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

export const QuestTacticalGuideModal: React.FC<QuestTacticalGuideProps> = ({
  quest,
  isOpen,
  onClose,
}) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputQuery, setInputQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  // Initialize or reset chat when quest changes
  useEffect(() => {
    if (quest && isOpen) {
      if (messages.length === 0) {
        setMessages([
          {
            role: 'assistant',
            content: `**[ TACTICAL AI GUIDE ACTIVE ]**\n\nGreetings Hunter. I am your in-quest tactical advisor for **"${quest.title}"** (${quest.duration_minutes}m | ${quest.category}).\n\nHave a doubt on a formula, algorithm problem, exercise form, technique, or need the quest broken into micro-steps? Ask me below.`
          }
        ]);
      }
    }
  }, [quest, isOpen]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  if (!isOpen || !quest) return null;

  const handleSendMessage = async (queryText?: string) => {
    const textToSend = queryText || inputQuery;
    if (!textToSend.trim() || loading) return;

    const userMsg: Message = { role: 'user', content: textToSend.trim() };
    setMessages((prev) => [...prev, userMsg]);
    setInputQuery('');
    setLoading(true);

    try {
      const historyFormatted = messages.map((m) => ({
        role: m.role,
        content: m.content,
      }));

      const res = await api.ai.askQuestGuide({
        quest_id: quest.id,
        quest_title: quest.title,
        quest_category: quest.category,
        quest_duration: quest.duration_minutes,
        quest_notes: quest.notes,
        user_query: textToSend.trim(),
        history: historyFormatted,
      });

      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: res.reply }
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: '⚠️ Tactical downlink disrupted. Please retry your inquiry.'
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const getQuickPills = () => {
    const cat = quest.category.toLowerCase();
    if (cat.includes('knowledge') || cat.includes('study') || quest.title.toLowerCase().includes('gate')) {
      return [
        '💡 Break this session into 3 micro-phases',
        '❓ Explain the core formula / algorithm for this',
        '📝 Test me with 2 active recall questions',
        '🧠 How do I memorize this concept permanently?'
      ];
    } else if (cat.includes('fitness') || cat.includes('workout')) {
      return [
        '🛡️ What are the strict form cues for this?',
        '🔄 Give me an easier joint-safe regression',
        '⏱️ What is the optimal rest interval between sets?',
        '💧 Post-workout recovery protocol'
      ];
    } else if (cat.includes('hobby') || quest.title.toLowerCase().includes('guitar')) {
      return [
        '🎸 Technique & fingering drill recommendations',
        '🎯 10-minute speed building exercise',
        '💡 How do I transition faster between chords/notes?'
      ];
    }
    return [
      '💡 Break this quest into 3 micro-steps',
      '⚡ How do I maximize focus and avoid distraction?',
      '🎯 What is the primary benchmark for this quest?'
    ];
  };

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4 bg-black/80 backdrop-blur-md">
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 20 }}
          className="w-full max-w-2xl bg-[#0B0F19] border border-cyan-500/40 rounded-2xl shadow-[0_0_50px_rgba(0,240,255,0.15)] flex flex-col max-h-[85vh] overflow-hidden"
        >
          {/* Header */}
          <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between bg-slate-900/60">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-cyan-950 border border-cyan-400 flex items-center justify-center shadow-[0_0_15px_rgba(0,240,255,0.3)]">
                <Bot className="w-5 h-5 text-cyan-300" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-sm font-bold font-hud uppercase tracking-wider text-white">
                    Quest Tactical AI Guide
                  </h2>
                  <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-500/30">
                    GEMINI 2.5 FLASH
                  </span>
                </div>
                <p className="text-[11px] text-slate-400 font-mono truncate max-w-md">
                  Active Mission: {quest.title} ({quest.duration_minutes}m)
                </p>
              </div>
            </div>

            <button
              onClick={onClose}
              className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-white transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Chat Messages */}
          <div className="flex-1 p-4 sm:p-5 overflow-y-auto space-y-4 font-sans text-xs">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {m.role === 'assistant' && (
                  <div className="w-7 h-7 rounded-lg bg-cyan-950 border border-cyan-500/40 flex-shrink-0 flex items-center justify-center text-cyan-300">
                    <Sparkles className="w-3.5 h-3.5" />
                  </div>
                )}
                <div
                  className={`p-3.5 rounded-2xl max-w-[85%] leading-relaxed ${
                    m.role === 'user'
                      ? 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white rounded-br-none shadow-md font-medium'
                      : 'bg-slate-900/90 border border-slate-800 text-slate-200 rounded-bl-none shadow-inner'
                  }`}
                >
                  <div className="whitespace-pre-line">{m.content}</div>
                </div>
              </div>
            ))}

            {loading && (
              <div className="flex gap-3 items-center text-cyan-400 text-xs font-mono">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>TACTICAL AGENT SYNTHESIZING RESPONSE...</span>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Quick Prompt Pills */}
          <div className="px-4 py-2 border-t border-slate-800/80 bg-slate-950/40 flex items-center gap-1.5 overflow-x-auto">
            <span className="text-[10px] font-mono text-slate-500 uppercase flex-shrink-0 flex items-center gap-1">
              <Lightbulb className="w-3 h-3 text-amber-400" /> Prompts:
            </span>
            {getQuickPills().map((pill, i) => (
              <button
                key={i}
                onClick={() => handleSendMessage(pill)}
                disabled={loading}
                className="text-[11px] font-mono px-2.5 py-1 rounded-lg bg-slate-900 hover:bg-cyan-950/80 border border-slate-800 hover:border-cyan-500/40 text-slate-300 hover:text-cyan-300 transition-colors whitespace-nowrap flex-shrink-0"
              >
                {pill}
              </button>
            ))}
          </div>

          {/* Input Box */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSendMessage();
            }}
            className="p-3 sm:p-4 border-t border-slate-800 bg-[#0B0F19] flex items-center gap-2"
          >
            <input
              type="text"
              autoCapitalize="sentences"
              placeholder="Ask any doubt regarding this quest (e.g. explain formula, form correction, debugging)..."
              value={inputQuery}
              onChange={(e) => setInputQuery(capitalizeFirstLetter(e.target.value))}
              className="flex-1 bg-slate-900 border border-slate-700 focus:border-cyan-400 rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={loading || !inputQuery.trim()}
              className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 disabled:opacity-50 text-slate-950 font-bold text-xs uppercase font-hud tracking-wider transition-all flex items-center gap-1.5 shadow-[0_0_15px_rgba(0,240,255,0.25)]"
            >
              <Send className="w-3.5 h-3.5" /> Ask AI
            </button>
          </form>
        </motion.div>
      </div>
    </AnimatePresence>
  );
};
