const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export function getAuthToken(): string | null {
  if (typeof window !== "undefined") {
    return localStorage.getItem("hiresense_token");
  }
  return null;
}

export function setAuthToken(token: string) {
  if (typeof window !== "undefined") {
    localStorage.setItem("hiresense_token", token);
  }
}

export function clearAuthToken() {
  if (typeof window !== "undefined") {
    localStorage.removeItem("hiresense_token");
    localStorage.removeItem("hiresense_user");
  }
}

export function getCurrentUser() {
  if (typeof window !== "undefined") {
    const userStr = localStorage.getItem("hiresense_user");
    if (userStr) {
      try { return JSON.parse(userStr); } catch (e) { return null; }
    }
  }
  return null;
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = getAuthToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: "An error occurred" }));
    throw new Error(errorData.detail || `HTTP Error ${res.status}`);
  }

  return res.json();
}

// --- Auth APIs ---
export async function register(data: { email: string; password: string; full_name: string; target_role?: string }) {
  const res = await request<any>("/auth/register", {
    method: "POST",
    body: JSON.stringify(data),
  });
  if (res.access_token) {
    setAuthToken(res.access_token);
    if (typeof window !== "undefined") {
      localStorage.setItem("hiresense_user", JSON.stringify(res.user));
    }
  }
  return res;
}

export async function login(data: { email: string; password: string }) {
  const res = await request<any>("/auth/login", {
    method: "POST",
    body: JSON.stringify(data),
  });
  if (res.access_token) {
    setAuthToken(res.access_token);
    if (typeof window !== "undefined") {
      localStorage.setItem("hiresense_user", JSON.stringify(res.user));
    }
  }
  return res;
}

// --- Resume APIs ---
export async function uploadResume(file: File) {
  const formData = new FormData();
  formData.append("file", file);
  return request<any>("/resume/upload", {
    method: "POST",
    body: formData,
  });
}

export async function matchJobDescription(resumeId: number, jobDescription: string) {
  return request<any>(`/resume/${resumeId}/match`, {
    method: "POST",
    body: JSON.stringify({ job_description: jobDescription }),
  });
}

// --- Interview APIs ---
export async function startInterviewSession(targetRole: string, resumeId?: number) {
  return request<any>("/interview/session/start", {
    method: "POST",
    body: JSON.stringify({ target_role: targetRole, resume_id: resumeId }),
  });
}

export async function getNextQuestion(sessionId: number) {
  return request<any>(`/interview/session/${sessionId}/next-question`, {
    method: "GET",
  });
}

export async function submitAnswer(sessionId: number, questionId: number, answerText: string, audioBlob?: Blob) {
  const formData = new FormData();
  formData.append("session_id", sessionId.toString());
  formData.append("question_id", questionId.toString());
  formData.append("answer_text", answerText);
  if (audioBlob) {
    formData.append("audio_file", audioBlob, "answer_recording.wav");
  }

  return request<any>("/interview/answer", {
    method: "POST",
    body: formData,
  });
}

// --- Analytics APIs ---
export async function getDashboardAnalytics(userId: number) {
  return request<any>(`/analytics/dashboard/${userId}`, {
    method: "GET",
  });
}

export async function getReviewQueue(userId: number) {
  return request<any>(`/analytics/review-queue/${userId}`, {
    method: "GET",
  });
}

// --- Communities APIs (Module 1) ---
export async function getCommunities() {
  return request<any[]>("/questions/communities", {
    method: "GET",
  });
}

export async function getCommunityQuestions(communityId: string, difficulty?: number, resumeId?: number) {
  const params = new URLSearchParams();
  if (difficulty) params.append("difficulty", difficulty.toString());
  if (resumeId) params.append("resume_id", resumeId.toString());
  const query = params.toString() ? `?${params.toString()}` : "";
  return request<any[]>(`/questions/community/${communityId}${query}`, {
    method: "GET",
  });
}

// --- Aptitude APIs (Module 2) ---
export async function getAptitudeQuestions(category?: string, difficulty?: string) {
  const params = new URLSearchParams();
  if (category) params.append("category", category);
  if (difficulty) params.append("difficulty", difficulty);
  const query = params.toString() ? `?${params.toString()}` : "";
  return request<any[]>(`/aptitude/questions${query}`, {
    method: "GET",
  });
}

export async function submitAptitudeAnswer(questionId: number, selectedOption: number) {
  return request<any>("/aptitude/submit", {
    method: "POST",
    body: JSON.stringify({ question_id: questionId, selected_option: selectedOption }),
  });
}

// --- DSA Prep APIs (Module 3) ---
export async function getDSAQuestionsForResume(resumeId: number) {
  return request<any[]>(`/dsa/questions/for-resume/${resumeId}`, {
    method: "GET",
  });
}

// --- Full Assessment APIs (Module 5) ---
export async function startAssessment(resumeId?: number, targetRole?: string) {
  return request<any>("/assessment/start", {
    method: "POST",
    body: JSON.stringify({ resume_id: resumeId, target_role: targetRole }),
  });
}

export async function submitAssessmentResponse(
  assessmentId: number,
  sectionType: string,
  questionId: number,
  userAnswer: string,
  selectedOption?: number
) {
  return request<any>(`/assessment/${assessmentId}/submit-response`, {
    method: "POST",
    body: JSON.stringify({
      assessment_id: assessmentId,
      section_type: sectionType,
      question_id: questionId,
      user_answer: userAnswer,
      selected_option: selectedOption,
    }),
  });
}

export async function getAssessmentResults(assessmentId: number) {
  return request<any>(`/assessment/${assessmentId}/results`, {
    method: "GET",
  });
}

