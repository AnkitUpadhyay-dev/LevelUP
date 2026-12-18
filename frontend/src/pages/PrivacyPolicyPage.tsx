import React from 'react';
import { Link } from 'react-router-dom';
import { Shield, ArrowLeft } from 'lucide-react';

export const PrivacyPolicyPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-[#070B14] text-slate-200 p-4 sm:p-8">
      <div className="max-w-3xl mx-auto bg-[#0B0F19] border border-slate-800 rounded-2xl p-6 sm:p-8 space-y-6">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div className="flex items-center gap-2.5">
            <Shield className="w-6 h-6 text-cyan-400" />
            <h1 className="text-xl font-bold font-hud uppercase tracking-wider text-white">
              LevelUP Privacy Policy
            </h1>
          </div>
          <Link
            to="/"
            className="text-xs font-mono text-cyan-400 hover:text-cyan-300 flex items-center gap-1"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back
          </Link>
        </div>

        <section className="space-y-2 text-sm text-slate-300 leading-relaxed">
          <h2 className="text-base font-bold text-cyan-300">1. Data We Collect</h2>
          <p>
            LevelUP stores only the account and personal progression information you provide: email address,
            securely hashed password (BCrypt), display name, optional wellness fields (age, fitness level,
            sleep/wake schedule), goals, habits, quests, and workout logs.
          </p>
        </section>

        <section className="space-y-2 text-sm text-slate-300 leading-relaxed">
          <h2 className="text-base font-bold text-cyan-300">2. How We Use Your Data</h2>
          <p>
            Your data powers personalized daily quest scheduling, fatigue readiness scoring, streak protection,
            and optional AI Coach advice. Research telemetry uses salted HMAC-SHA256 pseudonymized identifiers.
          </p>
        </section>

        <section className="space-y-2 text-sm text-slate-300 leading-relaxed">
          <h2 className="text-base font-bold text-cyan-300">3. Security & Transport</h2>
          <p>
            All API traffic uses HTTPS/TLS encryption. Authentication uses short-lived JWT access tokens with
            revocable refresh tokens. We never sell personal data to third parties.
          </p>
        </section>

        <section className="space-y-2 text-sm text-slate-300 leading-relaxed">
          <h2 className="text-base font-bold text-cyan-300">4. Export & Permanent Account Deletion</h2>
          <p>
            You may export all your records as JSON or permanently delete your account and all associated data
            at any time from <strong>Settings &rarr; Delete Account &amp; All Data</strong>.
          </p>
        </section>
      </div>
    </div>
  );
};
