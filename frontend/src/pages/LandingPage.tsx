import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Logo } from '../components/Logo';
import { ThemeToggle } from '../components/ThemeToggle';
import {
  ArrowRight,
  Activity,
  Cpu,
  ShieldAlert,
  Clock,
  Sparkles,
  TrendingUp,
  Wrench,
  CheckCircle2,
  ChevronRight,
} from 'lucide-react';

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen w-full bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 flex flex-col selection:bg-blue-500 selection:text-white transition-colors">
      {/* Top Launch Navbar */}
      <header className="sticky top-0 z-50 h-20 bg-white/85 dark:bg-slate-950/85 backdrop-blur-md border-b border-slate-200 dark:border-slate-800/80 px-6 md:px-12 flex items-center justify-between transition-colors">
        <Logo size="md" showTagline={false} />

        <nav className="hidden md:flex items-center gap-8 text-sm font-semibold text-slate-600 dark:text-slate-400">
          <a href="#capabilities" className="hover:text-blue-600 dark:hover:text-white transition-colors">Capabilities</a>
          <a href="#how-it-works" className="hover:text-blue-600 dark:hover:text-white transition-colors">How It Works</a>
          <a href="#preview" className="hover:text-blue-600 dark:hover:text-white transition-colors">Platform Preview</a>
        </nav>

        <div className="flex items-center gap-4">
          <ThemeToggle />
          <button
            onClick={() => navigate('/login')}
            className="px-5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 hover:border-blue-500 dark:hover:border-slate-500 text-sm font-semibold text-slate-800 dark:text-white hover:bg-slate-100 dark:hover:bg-slate-900 transition-all shadow-sm cursor-pointer"
          >
            Sign In
          </button>
        </div>
      </header>

      {/* HERO SECTION matching Reference Panel 1 */}
      <section className="relative px-6 md:px-12 pt-16 pb-20 max-w-7xl mx-auto w-full flex flex-col items-center text-center">
        {/* Subtle Ambient Glow */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[600px] h-[300px] bg-blue-500/10 blur-[130px] rounded-full pointer-events-none" />

        {/* Hero Badge */}
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-blue-500/10 border border-blue-500/25 text-blue-600 dark:text-blue-400 text-xs font-bold uppercase tracking-wider mb-6">
          <Sparkles className="w-3.5 h-3.5 text-cyan-500" />
          Enterprise Industrial Intelligence Platform
        </div>

        {/* Hero Title & Tagline */}
        <h1 className="text-4xl md:text-7xl font-black tracking-tight text-slate-900 dark:text-white max-w-4xl font-mono leading-tight">
          YANTRAASTRA
        </h1>
        <p className="mt-3 text-2xl md:text-4xl font-extrabold bg-gradient-to-r from-blue-600 via-cyan-500 to-indigo-600 dark:from-blue-400 dark:via-cyan-300 dark:to-white bg-clip-text text-transparent">
          Predict. Explain. Act in Time.
        </p>

        <p className="mt-6 text-base md:text-lg text-slate-600 dark:text-slate-300 max-w-2xl leading-relaxed">
          Time-aware predictive maintenance that turns machine risk into actionable maintenance decisions with calibrated failure probability and adaptive deadlines.
        </p>

        {/* Primary and Secondary CTAs */}
        <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <button
            onClick={() => navigate('/login')}
            className="px-8 py-3.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-sm font-bold shadow-lg shadow-blue-600/25 hover:shadow-blue-600/40 transition-all flex items-center gap-2 cursor-pointer group"
          >
            Get Started
            <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
          </button>

          <a
            href="#preview"
            className="px-8 py-3.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 hover:border-slate-400 dark:hover:border-slate-700 text-slate-800 dark:text-white text-sm font-semibold hover:bg-slate-50 dark:hover:bg-slate-800 transition-all shadow-sm"
          >
            Explore Platform
          </a>
        </div>

        {/* 4 Capability Cards matching Reference Panel 1 */}
        <div id="capabilities" className="mt-16 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 w-full text-left">
          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800/80 hover:border-blue-500/40 shadow-sm transition-all">
            <div className="w-10 h-10 rounded-xl bg-blue-500/10 text-blue-600 dark:text-blue-400 flex items-center justify-center mb-3">
              <Activity className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-slate-900 dark:text-white text-sm">Failure Prediction</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Accurate calibrated failure probability estimation without data leakage</p>
          </div>

          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800/80 hover:border-blue-500/40 shadow-sm transition-all">
            <div className="w-10 h-10 rounded-xl bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 flex items-center justify-center mb-3">
              <Cpu className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-slate-900 dark:text-white text-sm">Explainable AI</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Understand why with local TreeSHAP feature attributions and disclaimers</p>
          </div>

          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800/80 hover:border-blue-500/40 shadow-sm transition-all">
            <div className="w-10 h-10 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center mb-3">
              <Clock className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-slate-900 dark:text-white text-sm">Adaptive Maintenance</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Know when to act with time-aware Latest Safe Start (LSS) deadlines</p>
          </div>

          <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800/80 hover:border-blue-500/40 shadow-sm transition-all">
            <div className="w-10 h-10 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 flex items-center justify-center mb-3">
              <ShieldAlert className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-slate-900 dark:text-white text-sm">Actionable Alerts</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Stay ahead of failures with auditable state escalation and work orders</p>
          </div>
        </div>

        {/* Dashboard Preview Graphic matching Reference Panel 1 Hero Graphic */}
        <div id="preview" className="mt-16 w-full rounded-2xl p-2 bg-gradient-to-b from-slate-200 to-slate-100 dark:from-slate-800/80 dark:to-slate-900/40 border border-slate-200 dark:border-slate-800 shadow-2xl">
          <div className="rounded-xl bg-slate-900 dark:bg-[#0b1329] border border-slate-800 p-6 md:p-8 text-left space-y-6 text-white">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div className="flex items-center gap-3">
                <span className="w-3 h-3 rounded-full bg-emerald-500 animate-pulse" />
                <span className="text-sm font-bold text-white font-mono">Live Industrial Fleet Monitor &bull; Main Facility</span>
              </div>
              <button
                onClick={() => navigate('/login')}
                className="text-xs font-semibold text-blue-400 hover:text-blue-300 flex items-center gap-1"
              >
                Launch Live View <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 font-mono">
              <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800">
                <p className="text-xs text-slate-400 font-sans">Healthy Assets</p>
                <p className="text-2xl font-bold text-emerald-400 mt-1">16 (66.7%)</p>
              </div>
              <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800">
                <p className="text-xs text-slate-400 font-sans">Warning Window</p>
                <p className="text-2xl font-bold text-amber-400 mt-1">5 (20.8%)</p>
              </div>
              <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800">
                <p className="text-xs text-slate-400 font-sans">Critical Action</p>
                <p className="text-2xl font-bold text-rose-400 mt-1">3 (12.5%)</p>
              </div>
              <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800">
                <p className="text-xs text-slate-400 font-sans">Work Orders</p>
                <p className="text-2xl font-bold text-blue-400 mt-1">13 Active</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* HOW IT WORKS SECTION */}
      <section id="how-it-works" className="py-20 border-t border-slate-200 dark:border-slate-800 bg-white/50 dark:bg-slate-900/30 px-6 md:px-12 transition-colors">
        <div className="max-w-6xl mx-auto text-center space-y-12">
          <div>
            <h2 className="text-xs font-bold uppercase tracking-widest text-blue-600 dark:text-blue-400">Operational Workflow</h2>
            <p className="text-3xl font-extrabold text-slate-900 dark:text-white mt-2 font-mono">End-to-End Decision Pipeline</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-5 gap-4 text-left">
            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
              <span className="text-xs font-bold text-blue-600 dark:text-blue-400 font-mono">01. INGEST</span>
              <h4 className="font-bold text-slate-900 dark:text-white text-base mt-2">Telemetry</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 leading-relaxed">
                Stream sensor observations (speed, torque, temps) without data leakage.
              </p>
            </div>

            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
              <span className="text-xs font-bold text-cyan-600 dark:text-cyan-400 font-mono">02. PREDICT</span>
              <h4 className="font-bold text-slate-900 dark:text-white text-base mt-2">Calibrated Risk</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 leading-relaxed">
                Physics-aware features & Platt calibration give reliable failure risk.
              </p>
            </div>

            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
              <span className="text-xs font-bold text-indigo-600 dark:text-indigo-400 font-mono">03. EXPLAIN</span>
              <h4 className="font-bold text-slate-900 dark:text-white text-base mt-2">TreeSHAP</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 leading-relaxed">
                Ranked statistical feature contributions show what shifted predictions.
              </p>
            </div>

            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
              <span className="text-xs font-bold text-amber-600 dark:text-amber-400 font-mono">04. TIMING</span>
              <h4 className="font-bold text-slate-900 dark:text-white text-base mt-2">Adaptive LSS</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 leading-relaxed">
                Latest Safe Start: Horizon minus repair duration and safety buffer.
              </p>
            </div>

            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
              <span className="text-xs font-bold text-emerald-600 dark:text-emerald-400 font-mono">05. ACT</span>
              <h4 className="font-bold text-slate-900 dark:text-white text-base mt-2">Work Orders</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 leading-relaxed">
                Escalate alerts and dispatch maintenance interventions before failure.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* FINAL CTA */}
      <section className="py-20 px-6 md:px-12 text-center max-w-4xl mx-auto">
        <h2 className="text-3xl md:text-5xl font-black text-slate-900 dark:text-white font-mono">
          Start Monitoring Your Fleet Today
        </h2>
        <p className="text-slate-600 dark:text-slate-400 mt-4 max-w-xl mx-auto text-sm md:text-base">
          Eliminate unplanned downtime with unit-safe deadlines and production ML explainability.
        </p>
        <button
          onClick={() => navigate('/login')}
          className="mt-8 px-10 py-4 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold text-base shadow-xl shadow-blue-600/25 transition-all inline-flex items-center gap-2 cursor-pointer"
        >
          Enter Platform <ArrowRight className="w-5 h-5" />
        </button>
      </section>

      {/* Footer */}
      <footer className="mt-auto border-t border-slate-200 dark:border-slate-900 py-8 px-6 md:px-12 text-center text-xs text-slate-500 dark:text-slate-600 transition-colors">
        <p>&copy; {new Date().getFullYear()} YANTRAASTRA. Time-Aware Adaptive Predictive Maintenance System.</p>
      </footer>
    </div>
  );
};
