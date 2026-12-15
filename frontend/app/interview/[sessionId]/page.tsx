"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { getNextQuestion, submitAnswer } from "@/lib/api";
import { Brain, Mic, MicOff, Send, Sparkles, AlertCircle, CheckCircle2, ArrowRight, Activity, Clock, Volume2, Award, Zap } from "lucide-react";

export default function InterviewSessionPage() {
  const params = useParams();
  const router = useRouter();
  const sessionId = parseInt(params.sessionId as string, 10);

  const [question, setQuestion] = useState<any>(null);
  const [loadingQuestion, setLoadingQuestion] = useState(true);
  const [answerText, setAnswerText] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [evaluation, setEvaluation] = useState<any>(null);

  // Audio recording state
  const [isRecording, setIsRecording] = useState(false);
  const [mediaRecorder, setMediaRecorder] = useState<MediaRecorder | null>(null);
  const [audioBlob, setAudioBlob] = useState<Blob | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);

  const fetchQuestion = async () => {
    setLoadingQuestion(true);
    setEvaluation(null);
    setAnswerText("");
    setAudioBlob(null);
    setAudioUrl(null);

    try {
      const q = await getNextQuestion(sessionId);
      setQuestion(q);
    } catch (err: any) {
      alert(err.message || "Failed to load next question.");
    } finally {
      setLoadingQuestion(false);
    }
  };

  useEffect(() => {
    if (sessionId) {
      fetchQuestion();
    }
  }, [sessionId]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks: Blob[] = [];

      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: "audio/wav" });
        setAudioBlob(blob);
        setAudioUrl(URL.createObjectURL(blob));
      };

      recorder.start();
      setMediaRecorder(recorder);
      setIsRecording(true);
    } catch (err) {
      alert("Microphone access denied or unsupported.");
    }
  };

  const stopRecording = () => {
    if (mediaRecorder && isRecording) {
      mediaRecorder.stop();
      setIsRecording(false);
    }
  };

  const handleSubmitAnswer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!answerText.trim()) return;

    setIsSubmitting(true);
    try {
      const res = await submitAnswer(sessionId, question.id, answerText, audioBlob || undefined);
      setEvaluation(res);
    } catch (err: any) {
      alert(err.message || "Failed to evaluate answer.");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (loadingQuestion) {
    return (
      <div className="py-20 text-center space-y-4">
        <div className="w-12 h-12 rounded-full border-4 border-indigo-500 border-t-transparent animate-spin mx-auto" />
        <p className="text-sm font-mono text-indigo-400">Algorithm 3 & 6 Engine Selecting Next Question...</p>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8 py-4">
      {/* Session Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-2xl bg-slate-900/80 border border-slate-800">
        <div className="flex items-center space-x-3">
          <span className="px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 text-xs font-mono font-bold">
            Topic: {question?.topic}
          </span>
          <span className="px-3 py-1 rounded-full bg-purple-500/10 text-purple-400 border border-purple-500/20 text-xs font-mono">
            Role: {question?.role || "Software Engineer"}
          </span>
        </div>
        <div className="flex items-center space-x-2 text-xs font-mono text-slate-400">
          <Activity className="w-4 h-4 text-emerald-400" />
          <span>Elo Difficulty: <strong className="text-white">{Math.round(question?.difficulty_rating || 1200)}</strong></span>
        </div>
      </div>

      {/* Question Card */}
      <div className="p-8 rounded-2xl bg-slate-900/90 border border-slate-800 space-y-4 shadow-xl relative overflow-hidden">
        <div className="absolute top-0 right-0 w-32 h-32 bg-indigo-600/10 rounded-full blur-3xl" />
        <div className="flex items-center space-x-2 text-indigo-400 text-xs font-mono uppercase tracking-wider font-semibold">
          <Brain className="w-4 h-4" />
          <span>Interview Question #{question?.id}</span>
        </div>
        <h2 className="text-xl sm:text-2xl font-extrabold text-white leading-relaxed">
          {question?.question_text}
        </h2>
      </div>

      {/* Answer Form (if not evaluated yet) */}
      {!evaluation ? (
        <form onSubmit={handleSubmitAnswer} className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-4">
          <div className="flex items-center justify-between">
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider">Your Technical Answer</label>
            <div className="flex items-center space-x-2">
              {isRecording ? (
                <button
                  type="button"
                  onClick={stopRecording}
                  className="px-3 py-1 rounded-full bg-rose-500/20 text-rose-400 border border-rose-500/30 text-xs font-semibold flex items-center space-x-1.5 animate-pulse"
                >
                  <MicOff className="w-3.5 h-3.5" />
                  <span>Stop Recording</span>
                </button>
              ) : (
                <button
                  type="button"
                  onClick={startRecording}
                  className="px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 text-xs font-semibold flex items-center space-x-1.5 hover:bg-indigo-500/20 transition-colors"
                >
                  <Mic className="w-3.5 h-3.5" />
                  <span>Voice Input (Optional)</span>
                </button>
              )}
            </div>
          </div>

          {audioUrl && (
            <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 flex items-center justify-between">
              <span className="text-xs text-indigo-300 font-mono flex items-center space-x-2">
                <Volume2 className="w-4 h-4 text-indigo-400" />
                <span>Recorded Speech Audio</span>
              </span>
              <audio src={audioUrl} controls className="h-8 w-60" />
            </div>
          )}

          <textarea
            rows={6}
            required
            value={answerText}
            onChange={(e) => setAnswerText(e.target.value)}
            placeholder="Structure your answer clearly. Discuss time/space complexity, trade-offs, architecture, or code logic..."
            className="w-full p-4 rounded-xl bg-slate-950/80 border border-slate-800 text-white placeholder-slate-500 text-sm focus:border-indigo-500 focus:outline-none transition-all font-mono leading-relaxed"
          />

          <button
            type="submit"
            disabled={isSubmitting || !answerText.trim()}
            className="w-full py-4 rounded-xl bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 hover:from-indigo-500 hover:to-pink-500 text-white font-bold text-sm uppercase tracking-wider flex items-center justify-center space-x-2 shadow-xl shadow-indigo-600/30 transition-all disabled:opacity-50"
          >
            {isSubmitting ? (
              <span>Running Algorithm 4 Hybrid Evaluator...</span>
            ) : (
              <>
                <span>Submit Answer for Evaluation</span>
                <Send className="w-4 h-4" />
              </>
            )}
          </button>
        </form>
      ) : (
        /* Evaluation Results Card (Algorithm 4 Output) */
        <div className="space-y-6 animate-fadeIn">
          <div className="p-8 rounded-2xl bg-slate-900/90 border border-slate-800 space-y-6 shadow-2xl">
            {/* Header score gauge */}
            <div className="flex flex-wrap items-center justify-between gap-4 pb-6 border-b border-slate-800">
              <div>
                <span className="text-xs text-slate-400 uppercase tracking-wider font-semibold font-mono">Algorithm 4 Evaluation Result</span>
                <h3 className="text-xl font-extrabold text-white mt-1">Explainable Score Breakdown</h3>
              </div>
              <div className="text-center bg-gradient-to-r from-indigo-500/10 to-purple-500/10 border border-indigo-500/30 p-4 rounded-2xl">
                <span className="text-3xl font-black text-indigo-400">{Math.round(evaluation.final_score * 100)}%</span>
                <span className="block text-[10px] text-slate-400 font-mono uppercase mt-0.5">Final Score</span>
              </div>
            </div>

            {/* Sub-Scores Grid */}
            <div className="grid sm:grid-cols-3 gap-4">
              <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800/80 space-y-1">
                <div className="flex justify-between text-xs font-mono">
                  <span className="text-slate-400">Semantic Sim (40%)</span>
                  <span className="text-indigo-400 font-bold">{Math.round(evaluation.semantic_score * 100)}%</span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div className="bg-indigo-500 h-full rounded-full" style={{ width: `${evaluation.semantic_score * 100}%` }} />
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800/80 space-y-1">
                <div className="flex justify-between text-xs font-mono">
                  <span className="text-slate-400">KeyBERT Keyword (30%)</span>
                  <span className="text-purple-400 font-bold">{Math.round(evaluation.keyword_score * 100)}%</span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div className="bg-purple-500 h-full rounded-full" style={{ width: `${evaluation.keyword_score * 100}%` }} />
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-950/80 border border-slate-800/80 space-y-1">
                <div className="flex justify-between text-xs font-mono">
                  <span className="text-slate-400">LLM Rubric (30%)</span>
                  <span className="text-pink-400 font-bold">{evaluation.rubric_score}/10</span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                  <div className="bg-pink-500 h-full rounded-full" style={{ width: `${(evaluation.rubric_score / 10) * 100}%` }} />
                </div>
              </div>
            </div>

            {/* Rubric Details */}
            <div className="grid sm:grid-cols-3 gap-3 p-4 rounded-xl bg-slate-950/50 border border-slate-800 text-center text-xs">
              <div>
                <span className="text-slate-400 block">Clarity</span>
                <strong className="text-white text-sm">{evaluation.feedback?.rubric_breakdown?.clarity}/10</strong>
              </div>
              <div>
                <span className="text-slate-400 block">Correctness</span>
                <strong className="text-white text-sm">{evaluation.feedback?.rubric_breakdown?.correctness}/10</strong>
              </div>
              <div>
                <span className="text-slate-400 block">Completeness</span>
                <strong className="text-white text-sm">{evaluation.feedback?.rubric_breakdown?.completeness}/10</strong>
              </div>
            </div>

            {/* Concepts Coverage Chips */}
            <div className="space-y-2">
              <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Concept Coverage</span>
              <div className="flex flex-wrap gap-1.5">
                {evaluation.feedback?.concepts_identified?.map((c: string, idx: number) => (
                  <span key={idx} className="px-2.5 py-1 rounded-lg bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 text-xs font-mono flex items-center space-x-1">
                    <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                    <span>{c}</span>
                  </span>
                ))}
                {evaluation.feedback?.missing_concepts?.map((c: string, idx: number) => (
                  <span key={idx} className="px-2.5 py-1 rounded-lg bg-rose-500/10 text-rose-300 border border-rose-500/20 text-xs font-mono flex items-center space-x-1">
                    <AlertCircle className="w-3 h-3 text-rose-400" />
                    <span>{c}</span>
                  </span>
                ))}
              </div>
            </div>

            {/* Detailed Natural Language Feedback */}
            <div className="p-5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-3">
              <h4 className="text-sm font-bold text-indigo-300 flex items-center space-x-2">
                <Sparkles className="w-4 h-4 text-indigo-400" />
                <span>AI Interviewer Feedback</span>
              </h4>
              <div className="text-xs space-y-2 text-slate-300 leading-relaxed">
                <div>
                  <strong className="text-emerald-400">Strengths:</strong>
                  <ul className="list-disc list-inside mt-1 space-y-0.5 text-slate-400">
                    {evaluation.feedback?.strengths?.map((s: string, i: number) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <strong className="text-amber-400">Areas for Improvement:</strong>
                  <ul className="list-disc list-inside mt-1 space-y-0.5 text-slate-400">
                    {evaluation.feedback?.gaps?.map((g: string, i: number) => (
                      <li key={i}>{g}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <strong className="text-indigo-400">Suggested Next Step:</strong>
                  <p className="mt-0.5 text-slate-300 font-medium">{evaluation.feedback?.suggested_next_step}</p>
                </div>
              </div>
            </div>

            {/* Speech Metrics (Algorithm 7) if present */}
            {evaluation.communication_metrics && (
              <div className="p-4 rounded-xl bg-indigo-950/30 border border-indigo-500/20 space-y-2">
                <h4 className="text-xs font-bold text-indigo-300 uppercase tracking-wider">Algorithm 7 Speech Communication Metrics</h4>
                <div className="grid grid-cols-3 gap-3 text-center text-xs">
                  <div>
                    <span className="text-slate-400 block">Pace (WPM)</span>
                    <strong className="text-white">{evaluation.communication_metrics.speaking_pace_wpm}</strong>
                  </div>
                  <div>
                    <span className="text-slate-400 block">Filler Rate</span>
                    <strong className="text-amber-400">{evaluation.communication_metrics.filler_word_rate}%</strong>
                  </div>
                  <div>
                    <span className="text-slate-400 block">Long Pauses</span>
                    <strong className="text-white">{evaluation.communication_metrics.long_pauses_count}</strong>
                  </div>
                </div>
              </div>
            )}

            {/* Algorithm 3 & 5 Updates Banner */}
            <div className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-xl bg-slate-950 border border-slate-800 text-xs font-mono">
              <div>
                <span className="text-slate-400">Updated {question?.topic} Elo: </span>
                <strong className="text-emerald-400 text-sm">{Math.round(evaluation.updated_topic_elo)} Elo</strong>
              </div>
              <div>
                <span className="text-slate-400">SM-2 Next Review: </span>
                <strong className="text-purple-400 text-sm">in {evaluation.next_review_days} day(s)</strong>
              </div>
            </div>

            {/* Next Question CTA */}
            <button
              onClick={fetchQuestion}
              className="w-full py-4 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-sm uppercase tracking-wider flex items-center justify-center space-x-2 shadow-xl shadow-indigo-600/30 transition-all"
            >
              <span>Continue to Next Adaptive Question</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
