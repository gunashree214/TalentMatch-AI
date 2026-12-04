const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

export type UserRole = "candidate" | "recruiter";

export interface User {
  user_id: number;
  name: string;
  email: string;
  role: UserRole;
}

export interface Job {
  id: number;
  job_id?: number;
  recruiter_id?: number;
  title: string;
  company_name: string;
  location: string;
  description: string;
  required_skills: string[];
  experience_required: number | null;
  status?: "draft" | "published" | "closed";
  employment_type?: string | null;
  work_mode?: string | null;
  salary_min?: number | null;
  salary_max?: number | null;
  created_at?: string;
  saved_at?: string | null;
}

export interface Resume {
  resume_id: number;
  file_name: string;
  status: string;
  skills?: string[];
  experience_years?: number | null;
  education?: string[];
}

export interface Match {
  job_id: number;
  job_title: string;
  company_name: string;
  location: string;
  match_percentage: number;
  rank: number;
  matched_skills: string[];
  missing_skills: string[];
  score_breakdown: {
    skills: number;
    content_relevance: number;
    experience_fit?: number;
  };
  message: string;
}

export interface Application {
  application_id: number;
  job_id: number;
  job_title: string;
  company_name: string;
  status: string;
  match_score: number | null;
  applied_at: string;
}

export interface CandidateDashboard {
  profile: { name: string; email: string };
  metrics: { resumes: number; applications: number; shortlisted: number };
  recent_applications: Array<Omit<Application, "job_id">>;
}

export interface RecruiterDashboard {
  profile: { name: string; email: string };
  metrics: {
    jobs: number;
    published_jobs: number;
    applications: number;
    shortlisted: number;
  };
  recent_applications: Array<{
    application_id: number;
    candidate_name: string;
    job_title: string;
    status: string;
    match_score: number | null;
    applied_at: string;
  }>;
}

export interface Applicant {
  application_id: number;
  candidate_id: number;
  candidate_name: string;
  candidate_email: string;
  resume_id: number;
  resume_skills: string[];
  experience_years: number | null;
  status: string;
  match_score: number | null;
  match_percentage: number;
  rank: number;
  matched_skills: string[];
  missing_skills: string[];
  score_breakdown: {
    skills: number;
    content_relevance: number;
    experience_fit?: number;
  };
  message: string;
  applied_at: string;
}

interface ApiOptions extends RequestInit {
  token?: string | null;
}

export async function apiRequest<T>(
  path: string,
  options: ApiOptions = {},
): Promise<T> {
  const { token, headers: requestHeaders, ...requestOptions } = options;
  const headers = new Headers(requestHeaders);

  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (
    requestOptions.body &&
    !(requestOptions.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...requestOptions,
      headers,
      cache: "no-store",
    });
  } catch {
    throw new Error(
      `Could not connect to TalentMatch API at ${API_BASE_URL}. Start the backend and check NEXT_PUBLIC_API_URL.`,
    );
  }

  const responseBody = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = responseBody?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((issue: { msg?: string }) => issue.msg).filter(Boolean).join(" ")
          : `Request failed (${response.status})`;
    throw new Error(message);
  }

  return responseBody as T;
}
