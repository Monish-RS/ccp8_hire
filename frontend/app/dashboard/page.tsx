"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { getDashboardAnalytics, getCurrentUser, startInterviewSession } from "@/lib/api";
import { LayoutDashboard, Brain, Activity, RefreshCw, Trophy, ArrowRight, Play, AlertCircle, FileText, Sparkles } from "lucide-react";

export default function DashboardPage() {
  const router = useRouter();
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState<any>(null);

  useEffect(() => {
    const currentUser = getCurrentUser();
    if (!currentUser) {
      router.push("/login");
      return;
    }
    setUser(currentUser);

    async function loadData() {
      try {
        const data = await getDashboardAnalytics(currentUser.id);
        setAnalytics(data);
      } catch (err: any) {
        console.error("Dashboard analytics error:", err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, [router]);

  const handleNewSession = async () => {
    try {
      const session = await startInterviewSession(user?.target_role || "Software Engineer");
      router.push(`/interview/${session.session_id}`);
    } catch (err: any) {
      alert(err.message || "Failed to start interview session.");
    }
  };

  if (loading) {
    return (
      <div className="py-20 text-center space-y-4">
        <div className="w-10 h-10 rounded-full border-4 border-indigo-500 border-t-transparent animate-spin mx-auto" />
        <p className="text-sm font-mono text-slate-400">Loading Dashboard Analytics...</p>
      </div>
    );
  }

  return (
    <div className="space-y-8 py-4">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-8 rounded-3xl bg-gradient-to-r from-slate-900 via-indigo-950/40 to-slate-900 border border-slate-800 relative overflow-hidden">
        <div className="space-y-2 relative z-10">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-xs font-mono">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Target Role: {user?.target_role || "Software Engineer"}</span>
          </div>
          <h1 className="text-3xl font-extrabold text-white">
            Welcome back, <span className="bg-clip-text text-transparent bg-gradient-to-r from-indigo-400 to-purple-400">{user?.full_name}</span>
          </h1>
          <p className="text-sm text-slate-400">
            Track your adaptive topic Elo ratings, explainable evaluation trends, and SM-2 spaced repetition queue.
          </p>
        </div>

        <div className="flex items-center space-x-3 relative z-10">
          <button
            onClick={handleNewSession}
            className="px-6 py-3.5 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white font-bold text-sm shadow-xl shadow-indigo-600/30 flex items-center space-x-2 transition-all"
          >
            <Play className="w-4 h-4 fill-white" />
            <span>Start Practice Session</span>
          </button>
          <Link
            href="/resume-upload"
            className="px-4 py-3.5 rounded-xl bg-slate-900 border border-slate-800 hover:bg-slate-800 text-slate-200 text-sm font-semibold transition-all flex items-center space-x-2"
          >
            <FileText className="w-4 h-4 text-indigo-400" />
            <span>Upload Resume</span>
          </Link>
        </div>
      </div>

      {/* KPI Metrics Grid */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400 text-xs font-mono">
            <span>TOTAL SESSIONS</span>
            <Brain className="w-4 h-4 text-indigo-400" />
          </div>
          <p className="text-3xl font-extrabold text-white">{analytics?.total_sessions || 0}</p>
          <p className="text-[11px] text-slate-500">Completed interview sessions</p>
        </div>

        <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400 text-xs font-mono">
            <span>TOTAL ANSWERS</span>
            <Activity className="w-4 h-4 text-purple-400" />
          </div>
          <p className="text-3xl font-extrabold text-white">{analytics?.total_answers || 0}</p>
          <p className="text-[11px] text-slate-500">Evaluated with Algorithm 4</p>
        </div>

        <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400 text-xs font-mono">
            <span>OVERALL AVERAGE SCORE</span>
            <Trophy className="w-4 h-4 text-amber-400" />
          </div>
          <p className="text-3xl font-extrabold text-indigo-400">
            {Math.round((analytics?.overall_average_score || 0) * 100)}%
          </p>
          <p className="text-[11px] text-slate-500">Weighted sub-score average</p>
        </div>

        <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400 text-xs font-mono">
            <span>WEAKEST TOPICS</span>
            <AlertCircle className="w-4 h-4 text-rose-400" />
          </div>
          <div className="flex flex-wrap gap-1 pt-1">
            {analytics?.weakest_topics?.map((topic: string, i: number) => (
              <span key={i} className="px-2 py-0.5 rounded bg-rose-500/10 text-rose-300 border border-rose-500/20 text-[11px] font-mono">
                {topic}
              </span>
            ))}
          </div>
          <p className="text-[11px] text-slate-500">Targeted by Algorithm 3</p>
        </div>
      </div>

      {/* Main Content Split */}
      <div className="grid lg:grid-cols-3 gap-8">
        {/* Left 2 Cols: Topic Ratings (Elo Engine) */}
        <div className="lg:col-span-2 space-y-6">
          <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-bold text-white flex items-center space-x-2">
                  <Activity className="w-5 h-5 text-indigo-400" />
                  <span>Topic Elo Ratings (Algorithm 3)</span>
                </h3>
                <p className="text-xs text-slate-400">Dynamically adjusted after every answer</p>
              </div>
            </div>

            <div className="space-y-4 pt-2">
              {analytics?.topic_ratings?.length === 0 ? (
                <p className="text-xs text-slate-500 italic py-4">No topic ratings recorded yet. Complete an interview session!</p>
              ) : (
                analytics?.topic_ratings?.map((tp: any, i: number) => {
                  const ratingPercent = Math.min(100, Math.max(10, ((tp.elo_rating - 800) / 1000) * 100));
                  return (
                    <div key={i} className="space-y-1.5 p-3 rounded-xl bg-slate-950/60 border border-slate-800/60">
                      <div className="flex justify-between text-xs font-mono">
                        <span className="text-white font-semibold">{tp.topic}</span>
                        <span className="text-indigo-400 font-bold">{Math.round(tp.elo_rating)} Elo</span>
                      </div>
                      <div className="w-full bg-slate-800 h-2.5 rounded-full overflow-hidden">
                        <div
                          className="bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 h-full rounded-full transition-all duration-500"
                          style={{ width: `${ratingPercent}%` }}
                        />
                      </div>
                      <div className="flex justify-between text-[10px] text-slate-500 font-mono">
                        <span>Repetitions: {tp.repetitions}</span>
                        <span>SM-2 Interval: {tp.interval}d</span>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>

        {/* Right 1 Col: Quick Spaced Repetition Review Queue */}
        <div className="space-y-6">
          <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-white flex items-center space-x-2">
                <RefreshCw className="w-5 h-5 text-purple-400" />
                <span>SM-2 Review Queue</span>
              </h3>
              <Link href="/review-queue" className="text-xs text-indigo-400 hover:text-indigo-300 font-mono">
                View All →
              </Link>
            </div>
            <p className="text-xs text-slate-400">Topics scheduled for review based on Anki SM-2 algorithm</p>

            <div className="space-y-3 pt-2">
              {analytics?.topic_ratings?.slice(0, 3).map((tp: any, i: number) => (
                <div key={i} className="p-4 rounded-xl bg-slate-950/80 border border-slate-800 flex items-center justify-between">
                  <div>
                    <h4 className="text-sm font-bold text-white">{tp.topic}</h4>
                    <p className="text-[11px] text-slate-400 font-mono">Next review in {tp.interval} day(s)</p>
                  </div>
                  <button
                    onClick={handleNewSession}
                    className="p-2 rounded-lg bg-indigo-600/20 text-indigo-300 hover:bg-indigo-600 hover:text-white transition-colors"
                  >
                    <Play className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
