"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { startAssessment, submitAssessmentResponse } from "@/lib/api";
import { Brain, Layers, CheckCircle2, Award, Clock, ArrowRight, Sparkles, Send, CheckSquare, ListFilter } from "lucide-react";

export default function AssessmentSessionPage() {
  const params = useParams();
  const router = useRouter();
  const assessmentId = parseInt(params.id as string, 10);

  const [assessmentData, setAssessmentData] = useState<any>(null);
  const [activeSection, setActiveSection] = useState<string>("community");
  const [loading, setLoading] = useState(true);

  // Input states
  const [textAnswer, setTextAnswer] = useState("");
  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [lastResponse, setLastResponse] = useState<any>(null);

  useEffect(() => {
    async function init() {
      try {
        const data = await startAssessment(undefined, "Software Engineer");
        setAssessmentData(data);
      } catch (err: any) {
        alert(err.message || "Failed to initialize assessment.");
      } finally {
        setLoading(false);
      }
    }
    init();
  }, [assessmentId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setLastResponse(null);

    const questionId = activeSection === "aptitude"
      ? assessmentData.sections.aptitude.id
      : activeSection === "community"
      ? assessmentData.sections.community.id
      : activeSection === "dsa"
      ? (Array.isArray(assessmentData.sections.dsa) ? assessmentData.sections.dsa[0].id : 1)
      : assessmentData.sections.technical.id;

    try {
      const res = await submitAssessmentResponse(
        assessmentId || assessmentData.assessment_id,
        activeSection,
        questionId,
        textAnswer || `Selected option ${selectedOption}`,
        selectedOption !== null ? selectedOption : undefined
      );

      setLastResponse(res);
      setTextAnswer("");
      setSelectedOption(null);
    } catch (err: any) {
      alert(err.message || "Failed to submit response.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleFinishAssessment = () => {
    const id = assessmentId || assessmentData?.assessment_id;
    router.push(`/assessment/${id}/results`);
  };

  if (loading) {
    return (
      <div className="py-20 text-center space-y-4">
        <div className="w-10 h-10 rounded-full border-4 border-indigo-500 border-t-transparent animate-spin mx-auto" />
        <p className="text-sm font-mono text-slate-400">Initializing 4-Section Assessment Backend...</p>
      </div>
    );
  }

  const sections = ["community", "aptitude", "dsa", "technical"];

  return (
    <div className="max-w-4xl mx-auto space-y-8 py-4">
      {/* Assessment Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-6 rounded-2xl bg-slate-900/80 border border-slate-800">
        <div>
          <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 text-xs font-mono">
            <Sparkles className="w-3.5 h-3.5" />
            <span>Assessment Session #{assessmentId || assessmentData?.assessment_id}</span>
          </div>
          <h1 className="text-2xl font-extrabold text-white mt-1">End-to-End Skill Assessment</h1>
        </div>
        <button
          onClick={handleFinishAssessment}
          className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold text-xs shadow-lg shadow-emerald-600/20 flex items-center space-x-2 transition-all"
        >
          <span>View Detailed Results</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Section Navigation Tabs */}
      <div className="grid grid-cols-4 gap-2 p-1.5 rounded-xl bg-slate-900/80 border border-slate-800">
        {sections.map((sec) => (
          <button
            key={sec}
            onClick={() => { setActiveSection(sec); setLastResponse(null); }}
            className={`py-3 rounded-lg text-xs font-bold uppercase tracking-wider transition-all ${
              activeSection === sec
                ? "bg-indigo-600 text-white shadow-md shadow-indigo-600/20"
                : "text-slate-400 hover:text-white hover:bg-slate-800/50"
            }`}
          >
            {sec}
          </button>
        ))}
      </div>

      {/* Question Card for Active Section */}
      <div className="p-8 rounded-2xl bg-slate-900/90 border border-slate-800 space-y-6 shadow-xl">
        <div className="flex items-center justify-between">
          <span className="text-xs font-mono text-indigo-400 font-bold uppercase tracking-wider">
            Section: {activeSection}
          </span>
          <span className="text-xs font-mono text-slate-400">
            {activeSection === "aptitude" ? "MCQ Auto-Graded" : "Algorithm 4 Hybrid Evaluated"}
          </span>
        </div>

        {/* Question Text */}
        <h2 className="text-xl font-extrabold text-white leading-relaxed">
          {activeSection === "aptitude"
            ? assessmentData?.sections.aptitude.question_text
            : activeSection === "community"
            ? assessmentData?.sections.community.question_text
            : activeSection === "dsa"
            ? (Array.isArray(assessmentData?.sections.dsa) ? assessmentData?.sections.dsa[0]?.question_text : "Explain DSA Array & Tree Algorithms.")
            : assessmentData?.sections.technical.question_text}
        </h2>

        {/* Aptitude MCQ UI */}
        {activeSection === "aptitude" ? (
          <div className="space-y-3 pt-2">
            {assessmentData?.sections.aptitude.options?.map((opt: string, i: number) => (
              <button
                key={i}
                type="button"
                onClick={() => setSelectedOption(i)}
                className={`w-full p-4 rounded-xl border text-left text-sm font-medium transition-all flex items-center justify-between ${
                  selectedOption === i
                    ? "bg-indigo-600/20 border-indigo-500 text-white shadow-md shadow-indigo-600/20"
                    : "bg-slate-950/60 border-slate-800 text-slate-300 hover:border-slate-700"
                }`}
              >
                <span>{opt}</span>
                {selectedOption === i && <CheckSquare className="w-5 h-5 text-indigo-400" />}
              </button>
            ))}
          </div>
        ) : (
          /* Technical / DSA Text Answer Area */
          <textarea
            rows={6}
            value={textAnswer}
            onChange={(e) => setTextAnswer(e.target.value)}
            placeholder={`Type your comprehensive ${activeSection} solution. Detail architecture, complexity, or logic...`}
            className="w-full p-4 rounded-xl bg-slate-950/80 border border-slate-800 text-white placeholder-slate-500 text-sm focus:border-indigo-500 focus:outline-none transition-all font-mono leading-relaxed"
          />
        )}

        <button
          onClick={handleSubmit}
          disabled={isSubmitting || (activeSection === "aptitude" ? selectedOption === null : !textAnswer.trim())}
          className="w-full py-4 rounded-xl bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 hover:from-indigo-500 hover:to-pink-500 text-white font-bold text-xs uppercase tracking-wider flex items-center justify-center space-x-2 shadow-xl shadow-indigo-600/30 transition-all disabled:opacity-50"
        >
          {isSubmitting ? (
            <span>Evaluating Response...</span>
          ) : (
            <>
              <span>Submit Section Response</span>
              <Send className="w-4 h-4" />
            </>
          )}
        </button>
      </div>

      {/* Submission Feedback Banner */}
      {lastResponse && (
        <div className="p-6 rounded-2xl bg-slate-900/90 border border-slate-800 space-y-3 animate-fadeIn">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono text-emerald-400 font-bold uppercase tracking-wider">Response Submitted</span>
            <span className="text-lg font-black text-indigo-400">Score: {Math.round(lastResponse.score * 100)}%</span>
          </div>
          {lastResponse.is_correct !== null && (
            <p className="text-xs font-mono">
              Result: <strong className={lastResponse.is_correct ? "text-emerald-400" : "text-rose-400"}>
                {lastResponse.is_correct ? "Correct!" : "Incorrect"}
              </strong>
            </p>
          )}
          <p className="text-xs text-slate-400 font-mono">Assessment Overall Score: {lastResponse.total_score}%</p>
        </div>
      )}
    </div>
  );
}
