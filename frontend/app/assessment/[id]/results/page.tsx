"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { getAssessmentResults } from "@/lib/api";
import { Trophy, Award, CheckCircle2, AlertCircle, ArrowRight, BarChart3, RefreshCw } from "lucide-react";

export default function AssessmentResultsPage() {
  const params = useParams();
  const router = useRouter();
  const assessmentId = parseInt(params.id as string, 10);

  const [results, setResults] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const data = await getAssessmentResults(assessmentId);
        setResults(data);
      } catch (err: any) {
        console.error("Assessment results error:", err);
      } finally {
        setLoading(false);
      }
    }
    if (assessmentId) {
      load();
    }
  }, [assessmentId]);

  if (loading) {
    return (
      <div className="py-20 text-center space-y-4">
        <div className="w-10 h-10 rounded-full border-4 border-indigo-500 border-t-transparent animate-spin mx-auto" />
        <p className="text-sm font-mono text-slate-400">Loading Assessment Results & Analytics...</p>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8 py-4">
      {/* Results Banner */}
      <div className="p-8 rounded-3xl bg-gradient-to-r from-slate-900 via-indigo-950/50 to-slate-900 border border-slate-800 flex flex-wrap items-center justify-between gap-6">
        <div className="space-y-2">
          <span className="px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-xs font-mono font-bold">
            Assessment #{assessmentId} Results
          </span>
          <h1 className="text-3xl font-extrabold text-white">Full-Stack Performance Analytics</h1>
          <p className="text-sm text-slate-400">Section-by-section scoring breakdown and topic Elo updates.</p>
        </div>

        <div className="text-center bg-indigo-600/10 border border-indigo-500/30 p-6 rounded-2xl">
          <span className="text-4xl font-black text-indigo-400">{Math.round(results?.total_score || 0)}%</span>
          <span className="block text-xs text-slate-400 font-mono uppercase mt-1">Aggregated Score</span>
        </div>
      </div>

      {/* Section Scores Grid */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {Object.entries(results?.section_scores || {}).map(([sec, score]: any, idx: number) => (
          <div key={idx} className="p-5 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-2">
            <span className="text-xs text-slate-400 font-mono uppercase tracking-wider block">{sec} Section</span>
            <p className="text-2xl font-extrabold text-white">{Math.round(score)}%</p>
            <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
              <div className="bg-indigo-500 h-full rounded-full" style={{ width: `${score}%` }} />
            </div>
          </div>
        ))}
      </div>

      {/* Detailed Section Breakdown */}
      <div className="p-8 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-6">
        <h3 className="text-lg font-bold text-white flex items-center space-x-2">
          <BarChart3 className="w-5 h-5 text-indigo-400" />
          <span>Response Evaluation Breakdown</span>
        </h3>

        <div className="space-y-4">
          {results?.responses_breakdown?.length === 0 ? (
            <p className="text-xs text-slate-500 italic">No responses recorded for this assessment session.</p>
          ) : (
            results?.responses_breakdown?.map((resp: any, i: number) => (
              <div key={i} className="p-5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-3">
                <div className="flex items-center justify-between text-xs font-mono">
                  <span className="text-indigo-400 font-bold uppercase">Section: {resp.section_type}</span>
                  <span className="text-slate-200 font-bold">Score: {Math.round(resp.score * 100)}%</span>
                </div>
                <p className="text-xs text-slate-300 font-mono bg-slate-900 p-3 rounded-lg border border-slate-800">
                  <strong className="text-slate-400 block mb-1">Your Submitted Response:</strong>
                  {resp.user_answer}
                </p>
                {resp.evaluation_details?.explanation && (
                  <p className="text-xs text-emerald-300 font-mono bg-emerald-950/30 p-2.5 rounded-lg border border-emerald-500/20">
                    <strong className="block mb-0.5">Explanation:</strong>
                    {resp.evaluation_details.explanation}
                  </p>
                )}
              </div>
            ))
          )}
        </div>
      </div>

      {/* CTA */}
      <div className="flex justify-between items-center pt-4">
        <Link href="/dashboard" className="px-6 py-3 rounded-xl bg-slate-900 border border-slate-800 hover:bg-slate-800 text-slate-200 font-semibold text-sm transition-all">
          Back to Dashboard
        </Link>
        <Link href="/review-queue" className="px-6 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-sm shadow-lg shadow-indigo-600/20 transition-all flex items-center space-x-2">
          <span>View SM-2 Review Queue</span>
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    </div>
  );
}
