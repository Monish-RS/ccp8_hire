"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { uploadResume, matchJobDescription, startInterviewSession } from "@/lib/api";
import { FileUp, FileText, CheckCircle2, AlertTriangle, XCircle, ArrowRight, Sparkles, Layers, Cpu } from "lucide-react";

export default function ResumeUploadPage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [parsedData, setParsedData] = useState<any>(null);
  const [resumeId, setResumeId] = useState<number | null>(null);

  const [jobDescription, setJobDescription] = useState("");
  const [matching, setMatching] = useState(false);
  const [matchResult, setMatchResult] = useState<any>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setUploading(true);
    try {
      const res = await uploadResume(file);
      setResumeId(res.id);
      setParsedData(res.parsed_data);
    } catch (err: any) {
      alert(err.message || "Failed to upload and parse resume PDF.");
    } finally {
      setUploading(false);
    }
  };

  const handleMatch = async () => {
    if (!resumeId || !jobDescription.trim()) return;

    setMatching(true);
    try {
      const res = await matchJobDescription(resumeId, jobDescription);
      setMatchResult(res);
    } catch (err: any) {
      alert(err.message || "Skill matching failed.");
    } finally {
      setMatching(false);
    }
  };

  const handleStartTargetedSession = async () => {
    try {
      const session = await startInterviewSession("Software Engineer", resumeId || undefined);
      router.push(`/interview/${session.session_id}`);
    } catch (err: any) {
      alert(err.message || "Failed to start interview session.");
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto py-4">
      {/* Title */}
      <div className="space-y-2">
        <h1 className="text-3xl font-extrabold text-white flex items-center space-x-3">
          <FileText className="w-8 h-8 text-indigo-400" />
          <span>Algorithm 1 & 2: Resume Parser & Gap Matcher</span>
        </h1>
        <p className="text-slate-400">
          Upload your PDF resume for hybrid PyMuPDF text extraction & spaCy fuzzy skill matching, then paste a target Job Description to generate cluster gap analysis.
        </p>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        {/* Step 1: Upload PDF */}
        <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-6">
          <div className="flex items-center space-x-2 text-indigo-400 font-semibold text-sm">
            <span className="w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-300 flex items-center justify-center text-xs">1</span>
            <span>Upload PDF Resume</span>
          </div>

          <form onSubmit={handleUpload} className="space-y-4">
            <div className="border-2 border-dashed border-slate-700 hover:border-indigo-500 rounded-2xl p-8 text-center bg-slate-950/40 transition-colors cursor-pointer relative">
              <input
                type="file"
                accept=".pdf"
                onChange={handleFileChange}
                className="absolute inset-0 opacity-0 cursor-pointer"
              />
              <FileUp className="w-10 h-10 text-indigo-400 mx-auto mb-3" />
              <p className="text-sm font-medium text-slate-200">
                {file ? file.name : "Click or Drag & Drop PDF Resume"}
              </p>
              <p className="text-xs text-slate-500 mt-1">PyMuPDF Text & Layout Block Extraction</p>
            </div>

            <button
              type="submit"
              disabled={!file || uploading}
              className="w-full py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-sm transition-all disabled:opacity-50 flex items-center justify-center space-x-2 shadow-lg shadow-indigo-600/20"
            >
              {uploading ? (
                <span>Running Algorithm 1 Pipeline...</span>
              ) : (
                <>
                  <Cpu className="w-4 h-4" />
                  <span>Parse Resume (PyMuPDF + spaCy)</span>
                </>
              )}
            </button>
          </form>

          {/* Extracted Data View */}
          {parsedData && (
            <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-3">
              <h3 className="text-sm font-bold text-slate-200 flex items-center justify-between">
                <span>Extracted Candidate Profile</span>
                <span className="text-xs font-mono text-emerald-400">✓ Parsed</span>
              </h3>
              <div className="text-xs space-y-2">
                <p><span className="text-slate-400 font-semibold">Name:</span> {parsedData.name}</p>
                <div>
                  <span className="text-slate-400 font-semibold block mb-1.5">Detected Taxonomy Skills:</span>
                  <div className="flex flex-wrap gap-1.5">
                    {parsedData.skills?.map((s: string, idx: number) => (
                      <span key={idx} className="px-2 py-0.5 rounded-md bg-indigo-500/10 text-indigo-300 border border-indigo-500/20 font-mono text-[11px]">
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Step 2: Role Match & Gap Analysis */}
        <div className="p-6 rounded-2xl bg-slate-900/80 border border-slate-800 space-y-6">
          <div className="flex items-center space-x-2 text-purple-400 font-semibold text-sm">
            <span className="w-6 h-6 rounded-full bg-purple-500/20 text-purple-300 flex items-center justify-center text-xs">2</span>
            <span>Target Job Description Match</span>
          </div>

          <div className="space-y-3">
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider">Paste Job Description (JD)</label>
            <textarea
              rows={5}
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="e.g. Seeking a Senior Backend Engineer proficient in Python, FastAPI, PostgreSQL, Docker, Redis, and System Design..."
              className="w-full p-3 rounded-xl bg-slate-950/80 border border-slate-800 text-white placeholder-slate-500 text-xs focus:border-purple-500 focus:outline-none transition-all font-mono"
            />
            <button
              onClick={handleMatch}
              disabled={!resumeId || !jobDescription.trim() || matching}
              className="w-full py-3 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-semibold text-sm transition-all disabled:opacity-50 flex items-center justify-center space-x-2 shadow-lg shadow-purple-600/20"
            >
              {matching ? (
                <span>Computing Cosine Embeddings...</span>
              ) : (
                <>
                  <Layers className="w-4 h-4" />
                  <span>Run Algorithm 2 Match & Gap Analysis</span>
                </>
              )}
            </button>
          </div>

          {/* Match Output */}
          {matchResult && (
            <div className="p-5 rounded-xl bg-slate-950/80 border border-slate-800 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-bold text-white">Overall Match Score</h4>
                  <p className="text-[10px] text-slate-400 font-mono">Embedding Model: {matchResult.fallback_used}</p>
                </div>
                <div className="text-2xl font-extrabold text-indigo-400 bg-indigo-500/10 border border-indigo-500/20 px-3 py-1 rounded-xl">
                  {matchResult.match_score}%
                </div>
              </div>

              {/* Matched Skills */}
              <div className="space-y-1.5">
                <span className="text-xs text-emerald-400 font-semibold flex items-center space-x-1">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Matched Skills ({matchResult.matched_skills.length})</span>
                </span>
                <div className="flex flex-wrap gap-1">
                  {matchResult.matched_skills.map((s: string, i: number) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 text-[11px]">
                      {s}
                    </span>
                  ))}
                </div>
              </div>

              {/* Partial Matches */}
              {matchResult.partial_matches.length > 0 && (
                <div className="space-y-1.5">
                  <span className="text-xs text-amber-400 font-semibold flex items-center space-x-1">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    <span>Partial Matches</span>
                  </span>
                  <div className="space-y-1">
                    {matchResult.partial_matches.map((pm: any, i: number) => (
                      <div key={i} className="text-[11px] p-1.5 rounded bg-amber-500/10 border border-amber-500/20 text-amber-200 flex justify-between">
                        <span>{pm.candidate_skill} → {pm.required_skill}</span>
                        <span className="font-mono text-amber-400">{Math.round(pm.similarity * 100)}% sim</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Missing Skills */}
              <div className="space-y-1.5">
                <span className="text-xs text-rose-400 font-semibold flex items-center space-x-1">
                  <XCircle className="w-3.5 h-3.5" />
                  <span>Missing Skill Gaps ({matchResult.missing_skills.length})</span>
                </span>
                <div className="flex flex-wrap gap-1">
                  {matchResult.missing_skills.map((s: string, i: number) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-rose-500/10 text-rose-300 border border-rose-500/20 text-[11px]">
                      {s}
                    </span>
                  ))}
                </div>
              </div>

              {/* CTAs */}
              <div className="space-y-2 pt-2">
                <button
                  onClick={handleStartTargetedSession}
                  className="w-full py-3 rounded-xl bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 text-white font-bold text-xs uppercase tracking-wider flex items-center justify-center space-x-2 shadow-lg shadow-indigo-600/30 hover:opacity-95 transition-opacity"
                >
                  <span>Launch Adaptive Interview on Weak Topics</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
                <button
                  onClick={() => router.push(`/community?resume_id=${resumeId}`)}
                  className="w-full py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-indigo-300 font-semibold text-xs border border-indigo-500/30 flex items-center justify-center space-x-2 transition-all"
                >
                  <Sparkles className="w-4 h-4 text-indigo-400" />
                  <span>Generate Forum Questions for Resume Gaps (Gemini + LeetCode + GFG)</span>
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
