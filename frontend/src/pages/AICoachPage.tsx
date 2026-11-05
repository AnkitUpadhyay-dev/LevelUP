import React, { useState, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  Bot, Send, Sparkles, Loader2, ChevronRight
} from 'lucide-react';
import { useAuthStore } from '../store/authStore';
import { api } from '../services/api';
import { sounds } from '../utils/sound';
import { MarkdownMessage } from '../components/common/MarkdownMessage';
import { capitalizeFirstLetter } from '../utils/text';

interface Message {
  role: 'user' | 'assistant' | 'system';
  content: string;
}

export const AICoachPage: React.FC = () => {
  const { user } = useAuthStore();
  const profile = user?.profile;

  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: `Hey ${user?.name || 'there'} 👋 I'm your **AI Coach**, powered by Gemini 2.5 Flash.\n\nI know your schedule, goals, and progress. Ask me anything — how to make the most of your free time, how to balance studies and fitness, or whether to rest or push through today.`
    }
  ]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async (textToSend?: string) => {
    const text = textToSend || inputMessage;
    if (!text.trim() || loading) return;

    sounds.playStartQuest();
    const userMsg: Message = { role: 'user', content: text };
    setMessages((prev) => [...prev, userMsg]);
    setInputMessage('');
    setLoading(true);

    try {
      const historyPayload = messages.map((m) => ({ role: m.role, content: m.content }));
      const response = await api.ai.chat(text, historyPayload);
      setMessages((prev) => [...prev, { role: 'assistant', content: response.reply }]);
    } catch (err) {
      console.error(err);
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: '⚠️ Something went wrong. Please try again.' }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const quickPrompts = [
    "I only have 90 minutes today, what should I do?",
    "How do I balance studying and staying fit?",
    "Feeling tired — what should I do today?",
    "Help me create a study plan for GATE",
  ];

  return (
    <div className="max-w-5xl mx-auto space-y-5 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Bot className="w-5 h-5 text-purple-400" />
            <h1 className="text-xl font-bold text-white">AI Coach</h1>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Powered by Gemini 2.5 Flash · your personal study & life coach
          </p>
        </div>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-purple-950/40 border border-purple-500/30 text-purple-300 text-xs font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
          <span>Online</span>
        </div>
      </div>

      {/* Chat Container */}
      <div className="rounded-2xl bg-[#0A0E1A] border border-cyan-500/20 overflow-hidden shadow-[0_0_40px_rgba(0,240,255,0.08)] flex flex-col h-[640px]">
        {/* Titlebar */}
        <div className="px-4 py-2.5 bg-[#0F172A] border-b border-slate-800 flex items-center justify-between text-xs">
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500" />
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
            <span className="text-slate-400 ml-2 font-mono">AI Coach — Gemini 2.5 Flash</span>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4">
          {messages.map((msg, idx) => {
            const isAssistant = msg.role === 'assistant';
            return (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex gap-3 ${isAssistant ? 'justify-start' : 'justify-end'}`}
              >
                {isAssistant && (
                  <div className="w-8 h-8 rounded-lg bg-cyan-950 border border-cyan-500/40 flex items-center justify-center text-cyan-400 shrink-0">
                    <Sparkles className="w-4 h-4" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] rounded-2xl p-4 ${
                    isAssistant
                      ? 'bg-[#0F1929] border border-slate-800 shadow-md rounded-bl-none'
                      : 'bg-gradient-to-r from-cyan-600 to-blue-600 text-white font-sans font-medium shadow-lg rounded-br-none'
                  }`}
                >
                  {isAssistant ? (
                    <MarkdownMessage content={msg.content} />
                  ) : (
                    <p className="text-sm leading-relaxed">{msg.content}</p>
                  )}
                </div>

                {!isAssistant && (
                  <div className="w-8 h-8 rounded-lg bg-blue-950 border border-blue-500/40 flex items-center justify-center text-blue-300 shrink-0 font-bold text-sm">
                    {user?.name?.charAt(0) || 'Y'}
                  </div>
                )}
              </motion.div>
            );
          })}

          {loading && (
            <div className="flex items-center gap-2 text-slate-400 text-sm">
              <Loader2 className="w-4 h-4 animate-spin text-cyan-400" />
              <span>Thinking...</span>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Quick Prompt Pills */}
        <div className="px-3 py-2 bg-[#0D1322] border-t border-slate-800/80 flex items-center gap-2 overflow-x-auto">
          <span className="text-[10px] font-mono text-slate-500 uppercase shrink-0">Try:</span>
          {quickPrompts.map((prompt, i) => (
            <button
              key={i}
              onClick={() => handleSendMessage(prompt)}
              className="shrink-0 px-3 py-1.5 rounded-full bg-slate-900 hover:bg-cyan-950 border border-slate-800 hover:border-cyan-500/30 text-xs text-slate-300 hover:text-cyan-300 transition-colors whitespace-nowrap"
            >
              {prompt}
            </button>
          ))}
        </div>

        {/* Input */}
        <div className="p-3 sm:p-4 bg-[#0F172A] border-t border-slate-800 flex items-center gap-2">
          <input
            type="text"
            autoCapitalize="sentences"
            placeholder="Ask me anything — study plan, workout advice, schedule help..."
            value={inputMessage}
            onChange={(e) => setInputMessage(capitalizeFirstLetter(e.target.value))}
            onKeyDown={(e) => e.key === 'Enter' && handleSendMessage()}
            className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-cyan-400 font-sans"
          />
          <button
            onClick={() => handleSendMessage()}
            disabled={loading || !inputMessage.trim()}
            className="p-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 text-slate-950 hover:from-cyan-400 disabled:opacity-50 transition-all font-bold"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
