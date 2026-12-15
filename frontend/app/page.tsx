"use client";

import Link from "next/link";
import { Brain, Sparkles, Target, Activity, ShieldCheck, Zap, ArrowRight, BarChart3, Layers } from "lucide-react";

export default function Home() {
  return (
    <div className="space-y-16 py-8">
      {/* Hero Section */}
      <div className="text-center max-w-3xl mx-auto space-y-6 pt-8">
        <div className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 text-xs font-semibold uppercase tracking-wider">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Full-Stack AI Interview Platform</span>
        </div>

        <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white via-slate-100 to-indigo-200 leading-tight">
          Master Technical Interviews with <span className="text-indigo-400">Explainable AI</span>
        </h1>

        <p className="text-lg text-slate-400 leading-relaxed">
          HireSense AI combines hybrid PyMuPDF resume parsing, Elo adaptive difficulty engines, explainable sub-score evaluators, and SM-2 spaced repetition to maximize your hiring odds.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-4 pt-4">
          <Link
            href="/register"
            className="px-6 py-3.5 rounded-xl bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 hover:from-indigo-500 hover:to-pink-500 text-white font-semibold shadow-lg shadow-indigo-600/30 flex items-center space-x-2 transition-all group"
          >
            <span>Start Free Practice</span>
            <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
          </Link>
          <Link
            href="/login"
            className="px-6 py-3.5 rounded-xl bg-slate-900 border border-slate-800 hover:bg-slate-800 text-slate-200 font-semibold transition-all"
          >
            Sign In to Dashboard
          </Link>
        </div>
      </div>

      {/* Algorithms & Novelty Grid */}
      <div className="grid md:grid-cols-3 gap-6 pt-8">
        <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-sm space-y-4 hover:border-indigo-500/40 transition-colors">
          <div className="w-12 h-12 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
            <Layers className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-white">1. Hybrid Resume Parsing</h3>
          <p className="text-sm text-slate-400">
            Extract text via PyMuPDF, segment headers, run spaCy NER, and fuzzy-match against 500+ skills taxonomy with LLM fallback.
          </p>
        </div>

        <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-sm space-y-4 hover:border-purple-500/40 transition-colors">
          <div className="w-12 h-12 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center text-purple-400">
            <Activity className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-white">2. Adaptive Elo Difficulty</h3>
          <p className="text-sm text-slate-400">
            No fixed question ladders. Real Elo math updates candidate skill ratings per topic dynamically after every response.
          </p>
        </div>

        <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800/80 backdrop-blur-sm space-y-4 hover:border-pink-500/40 transition-colors">
          <div className="w-12 h-12 rounded-xl bg-pink-500/10 border border-pink-500/20 flex items-center justify-center text-pink-400">
            <BarChart3 className="w-6 h-6" />
          </div>
          <h3 className="text-lg font-bold text-white">3. Explainable Sub-Scores</h3>
          <p className="text-sm text-slate-400">
            Never a bare float. Final score blends Semantic Embedding (0.4), KeyBERT Concept Coverage (0.3), and Structured Rubric (0.3).
          </p>
        </div>
      </div>
    </div>
  );
}
