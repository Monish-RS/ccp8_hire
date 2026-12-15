"use client";

import { useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { getCommunities, getCommunityQuestions, getCurrentUser, startInterviewSession } from "@/lib/api";
import { MessageSquare, Sparkles, Code, Cpu, BookOpen, ExternalLink, Play, CheckCircle2, Filter, FileText } from "lucide-react";

export default function CommunityForumPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialResumeId = searchParams.get("resume_id");

  const [communities, setCommunities] = useState<any[]>([]);
  const [selectedCommunity, setSelectedCommunity] = useState<string>("backend-arch");
  const [questions, setQuestions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [resumeId, setResumeId] = useState<string>(initialResumeId || "");

  useEffect(() => {
    async function loadCommunitiesData() {
      try {
        const comms = await getCommunities();
        setCommunities(comms);
        if (comms.length > 0 && !selectedCommunity) {
          setSelectedCommunity(comms[0].id);
        }
      } catch (err) {
        console.error("Failed to load communities:", err);
      }
    }
    loadCommunitiesData();
  }, []);

  useEffect(() => {
    async function loadQuestions() {
      if (!selectedCommunity) return;
      setLoading(true);
      try {
        const rId = resumeId ? parseInt(resumeId) : undefined;
        const qList = await getCommunityQuestions(selectedCommunity, undefined, rId);
        setQuestions(qList);
      } catch (err) {
        console.error("Failed to load community questions:", err);
      } finally {
        setLoading(false);
      }
    }
    loadQuestions();
  }, [selectedCommunity, resumeId]);

  const handleGeneratePersonalizedQuestions = async () => {
    if (!selectedCommunity) return;
    setGenerating(true);
    try {
      const rId = resumeId ? parseInt(resumeId) : undefined;
      const qList = await getCommunityQuestions(selectedCommunity, 1250, rId);
      setQuestions(qList);
    } catch (err: any) {
      alert(err.message || "Failed to generate personalized questions.");
    } finally {
      setGenerating(false);
    }
  };

  const handleStartPractice = async (topic: string) => {
    try {
      const user = getCurrentUser();
      const rId = resumeId ? parseInt(resumeId) : undefined;
      const session = await startInterviewSession(user?.target_role || "Software Engineer", rId);
      router.push(`/interview/${session.session_id}`);
    } catch (err: any) {
      alert(err.message || "Failed to start interview session.");
    }
  };

  const getSourceBadge = (id: number, text: string) => {
    if (text.includes("LeetCode")) {
      return (
        <span className="px-2.5 py-0.5 rounded-full bg-amber-500/10 text-amber-400 border border-amber-500/20 text-[10px] font-mono flex items-center space-x-1">
          <Code className="w-3 h-3" />
          <span>LeetCode API</span>
        </span>
      );
    }
    if (text.includes("GeeksforGeeks") || id >= 800 && id < 900) {
      return (
        <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-[10px] font-mono flex items-center space-x-1">
          <BookOpen className="w-3 h-3" />
          <span>GeeksforGeeks</span>
        </span>
      );
    }
    return (
      <span className="px-2.5 py-0.5 rounded-full bg-purple-500/10 text-purple-300 border border-purple-500/20 text-[10px] font-mono flex items-center space-x-1">
        <Sparkles className="w-3 h-3" />
        <span>Gemini AI Generator</span>
      </span>
    );
  };

  return (
    <div className="space-y-8 max-w-6xl mx-auto py-4">
      {/* Title Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-2">
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-300 text-xs font-mono">
            <MessageSquare className="w-3.5 h-3.5" />
            <span>Module 1: Community Forum & Live Problem Fetcher</span>
          </div>
          <h1 className="text-3xl font-extrabold text-white flex items-center space-x-3">
            <span>Community Question Forum</span>
          </h1>
          <p className="text-slate-400 text-sm">
            Explore topic communities, apply your uploaded resume, and solve questions dynamically fetched from Google Gemini AI, LeetCode GraphQL, and GeeksforGeeks.
          </p>
        </div>

        {/* Resume ID Filter Box */}
        <div className="p-4 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-2 min-w-[280px]">
          <label className="text-xs font-semibold text-slate-300 flex items-center space-x-1.5">
            <FileText className="w-3.5 h-3.5 text-indigo-400" />
            <span>Applied Resume ID:</span>
          </label>
          <div className="flex items-center space-x-2">
            <input
              type="text"
              placeholder="e.g. 1"
              value={resumeId}
              onChange={(e) => setResumeId(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-white text-xs font-mono focus:border-indigo-500 focus:outline-none"
            />
            <button
              onClick={handleGeneratePersonalizedQuestions}
              disabled={generating}
              className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs transition-all flex items-center space-x-1 shrink-0 disabled:opacity-50"
            >
              {generating ? (
                <span>Generating...</span>
              ) : (
                <>
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>Apply Resume</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Community Selector Tabs */}
      <div className="flex items-center space-x-3 overflow-x-auto pb-2 border-b border-slate-800">
        {communities.map((comm) => (
          <button
            key={comm.id}
            onClick={() => setSelectedCommunity(comm.id)}
            className={`px-4 py-2.5 rounded-xl font-semibold text-xs whitespace-nowrap transition-all flex items-center space-x-2 ${
              selectedCommunity === comm.id
                ? "bg-indigo-600 text-white shadow-lg shadow-indigo-600/20"
                : "bg-slate-900 text-slate-400 hover:text-white hover:bg-slate-800"
            }`}
          >
            <span>{comm.name}</span>
            <span className="px-1.5 py-0.5 rounded-full bg-slate-950/60 text-[10px] font-mono text-slate-300">
              {comm.member_count}
            </span>
          </button>
        ))}
      </div>

      {/* Questions Feed */}
      {loading ? (
        <div className="py-16 text-center space-y-4">
          <div className="w-10 h-10 rounded-full border-4 border-indigo-500 border-t-transparent animate-spin mx-auto" />
          <p className="text-sm font-mono text-slate-400">Fetching Gemini AI, LeetCode & GFG Questions...</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {questions.map((q, idx) => (
            <div
              key={q.id || idx}
              className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-4 hover:border-indigo-500/40 transition-colors flex flex-col justify-between"
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between gap-2 flex-wrap">
                  {getSourceBadge(q.id, q.question_text)}
                  <span className="text-[11px] font-mono text-slate-400 bg-slate-950 px-2.5 py-0.5 rounded-md border border-slate-800">
                    Difficulty: <strong className="text-indigo-400">{Math.round(q.difficulty_rating)} Elo</strong>
                  </span>
                </div>

                <h3 className="text-base font-bold text-white leading-snug">
                  {q.question_text}
                </h3>
              </div>

              <div className="pt-2 flex items-center justify-between border-t border-slate-800/80">
                <span className="text-xs font-mono text-slate-400">
                  Topic: <strong className="text-slate-200">{q.topic}</strong>
                </span>
                <button
                  onClick={() => handleStartPractice(q.topic)}
                  className="px-3 py-1.5 rounded-lg bg-indigo-600/20 hover:bg-indigo-600 text-indigo-300 hover:text-white font-semibold text-xs transition-all flex items-center space-x-1.5 border border-indigo-500/30"
                >
                  <Play className="w-3 h-3 fill-current" />
                  <span>Practice in AI Session</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
