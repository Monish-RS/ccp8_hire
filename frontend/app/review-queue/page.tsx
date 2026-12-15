"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getReviewQueue, getCurrentUser, startInterviewSession } from "@/lib/api";
import { RefreshCw, Clock, Calendar, CheckCircle2, AlertTriangle, Play, Sparkles } from "lucide-react";

export default function ReviewQueuePage() {
  const router = useRouter();
  const [queue, setQueue] = useState<any[]>([]);
  const [filter, setFilter] = useState<string>("all");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const user = getCurrentUser();
    if (!user) {
      router.push("/login");
      return;
    }

    async function loadQueue() {
      try {
        const data = await getReviewQueue(user.id);
        setQueue(data);
      } catch (err: any) {
        console.error("Review queue error:", err);
      } finally {
        setLoading(false);
      }

    }
    loadQueue();
  }, [router]);

  const handleStartReview = async (topic: string) => {
    try {
      const user = getCurrentUser();
      const session = await startInterviewSession(user?.target_role || "Software Engineer");
      router.push(`/interview/${session.session_id}`);
    } catch (err: any) {
      alert(err.message || "Failed to start review session.");
    }
  };

  const filteredQueue = queue.filter((item) => {
    if (filter === "due_today") return item.due_status === "due_today" || item.due_status === "overdue";
    if (filter === "upcoming") return item.due_status === "upcoming";
    return true;
  });

  if (loading) {
    return (
      <div className="py-20 text-center space-y-4">
        <div className="w-10 h-10 rounded-full border-4 border-indigo-500 border-t-transparent animate-spin mx-auto" />
        <p className="text-sm font-mono text-slate-400">Loading SM-2 Spaced Repetition Queue...</p>
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto py-4">
      {/* Title */}
      <div className="space-y-2">
        <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-purple-500/10 border border-purple-500/20 text-purple-300 text-xs font-mono">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Algorithm 5: Anki SM-2 Spaced Repetition Engine</span>
        </div>
        <h1 className="text-3xl font-extrabold text-white flex items-center space-x-3">
          <RefreshCw className="w-8 h-8 text-purple-400" />
          <span>Spaced Repetition Review Queue</span>
        </h1>
        <p className="text-slate-400">
          Topics scheduled for review based on memory retention intervals calculated after each answer evaluation.
        </p>
      </div>

      {/* Filter Tabs */}
      <div className="flex items-center space-x-2 border-b border-slate-800 pb-4">
        <button
          onClick={() => setFilter("all")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold font-mono transition-all ${
            filter === "all"
              ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/20"
              : "bg-slate-900 text-slate-400 hover:text-white"
          }`}
        >
          All Topics ({queue.length})
        </button>
        <button
          onClick={() => setFilter("due_today")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold font-mono transition-all ${
            filter === "due_today"
              ? "bg-rose-600 text-white shadow-md shadow-rose-600/20"
              : "bg-slate-900 text-slate-400 hover:text-white"
          }`}
        >
          Due Today / Overdue ({queue.filter((i) => i.due_status !== "upcoming").length})
        </button>
        <button
          onClick={() => setFilter("upcoming")}
          className={`px-4 py-2 rounded-xl text-xs font-semibold font-mono transition-all ${
            filter === "upcoming"
              ? "bg-purple-600 text-white shadow-md shadow-purple-600/20"
              : "bg-slate-900 text-slate-400 hover:text-white"
          }`}
        >
          Upcoming ({queue.filter((i) => i.due_status === "upcoming").length})
        </button>
      </div>

      {/* Queue Items List */}
      <div className="space-y-4">
        {filteredQueue.length === 0 ? (
          <div className="p-12 text-center rounded-2xl bg-slate-900/60 border border-slate-800 space-y-3">
            <CheckCircle2 className="w-10 h-10 text-emerald-400 mx-auto" />
            <h3 className="text-lg font-bold text-white">Review Queue Clear!</h3>
            <p className="text-xs text-slate-400">You are up to date on all topic spaced repetition schedules.</p>
          </div>
        ) : (
          filteredQueue.map((item, idx) => (
            <div key={idx} className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 flex flex-wrap items-center justify-between gap-4 hover:border-indigo-500/40 transition-colors">
              <div className="space-y-1">
                <div className="flex items-center space-x-3">
                  <h3 className="text-lg font-bold text-white">{item.topic}</h3>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-mono uppercase tracking-wider font-bold ${
                      item.due_status === "overdue"
                        ? "bg-rose-500/20 text-rose-300 border border-rose-500/30"
                        : item.due_status === "due_today"
                        ? "bg-amber-500/20 text-amber-300 border border-amber-500/30"
                        : "bg-indigo-500/20 text-indigo-300 border border-indigo-500/30"
                    }`}
                  >
                    {item.due_status.replace("_", " ")}
                  </span>
                </div>
                <div className="flex items-center space-x-4 text-xs font-mono text-slate-400 pt-1">
                  <span>Rating: <strong className="text-indigo-400">{Math.round(item.elo_rating)} Elo</strong></span>
                  <span>Interval: <strong className="text-white">{item.interval} days</strong></span>
                  <span>Reps: <strong className="text-white">{item.repetitions}</strong></span>
                </div>
              </div>

              <div className="flex items-center space-x-3">
                <div className="text-right hidden sm:block">
                  <span className="text-[10px] text-slate-500 block font-mono">Next Scheduled Review</span>
                  <span className="text-xs text-slate-300 font-mono">
                    {new Date(item.next_review_at).toLocaleDateString()}
                  </span>
                </div>
                <button
                  onClick={() => handleStartReview(item.topic)}
                  className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-bold text-xs shadow-lg shadow-purple-600/20 flex items-center space-x-2 transition-all"
                >
                  <Play className="w-3.5 h-3.5 fill-white" />
                  <span>Practice Topic</span>
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
