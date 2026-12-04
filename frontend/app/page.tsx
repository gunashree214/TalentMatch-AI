"use client";

import {
  FormEvent,
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import Link from "next/link";
import {
  apiRequest,
  Applicant,
  Application,
  CandidateDashboard,
  Job,
  Match,
  RecruiterDashboard,
  Resume,
  User,
  UserRole,
} from "@/lib/api";

type View =
  | "overview"
  | "discover"
  | "matches"
  | "saved"
  | "applications"
  | "jobs"
  | "applicants";
type Notice = { tone: "success" | "error" | "info"; text: string };

function Icon({
  name,
  size = 20,
}: {
  name: string;
  size?: number;
}) {
  const paths: Record<string, string> = {
    grid: "M3 3h7v7H3z M14 3h7v7h-7z M14 14h7v7h-7z M3 14h7v7H3z",
    search: "m20 20-4.4-4.4 M10.8 18a7.2 7.2 0 1 1 0-14.4 7.2 7.2 0 0 1 0 14.4Z",
    spark: "m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16Z",
    briefcase: "M3 7h18v13H3z M8 7V4h8v3 M3 12h18 M10 12v2h4v-2",
    file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6 M8 13h8 M8 17h8",
    users: "M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z M20 21v-2a4 4 0 0 0-3-3.87 M16 3.13a4 4 0 0 1 0 7.75",
    arrow: "M5 12h14 M13 6l6 6-6 6",
    upload: "M12 16V4 M7 9l5-5 5 5 M4 20h16",
    close: "m18 6-12 12 M6 6l12 12",
    menu: "M4 6h16 M4 12h16 M4 18h16",
    logout: "M10 17l5-5-5-5 M15 12H3 M21 19V5a2 2 0 0 0-2-2h-6",
    pin: "M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z M12 10a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z",
    clock: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z M12 6v6l4 2",
    check: "m5 12 4 4L19 6",
    bookmark: "M6 4h12v17l-6-4-6 4z",
  };

  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[name] ?? paths.spark} />
    </svg>
  );
}

function initials(name: string) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

function formatSalary(min?: number | null, max?: number | null) {
  if (!min && !max) return "Compensation not listed";
  const format = (amount: number) =>
    new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(amount);
  if (min && max) return `${format(min)} – ${format(max)}`;
  return `${min ? format(min) : "Up to"}${max ? format(max) : "+"}`;
}

function statusClass(status: string) {
  return `status-pill status-${status.toLowerCase().replace(/[^a-z]+/g, "-")}`;
}

function AppHeader({
  user,
  onSignIn,
  onGetStarted,
  onSignOut,
}: {
  user: User | null;
  onSignIn: () => void;
  onGetStarted: () => void;
  onSignOut: () => void;
}) {
  return (
    <header className="topbar">
      <Link className="brand" href="/" aria-label="TalentMatch home">
        <span className="brand-mark">t</span>
        <span>talent<span className="brand-highlight">match</span></span>
      </Link>
      <div className="topbar-right">
        <span className="topbar-caption">A better match starts here</span>
        {user ? (
          <>
            <div className="topbar-user">
              <span className="avatar avatar-small">{initials(user.name)}</span>
              <span className="topbar-user-name">{user.name}</span>
            </div>
            <button className="icon-button" onClick={onSignOut} title="Sign out">
              <Icon name="logout" size={18} />
            </button>
          </>
        ) : (
          <>
            <button className="button button-quiet" onClick={onSignIn}>
              Sign in
            </button>
            <button className="button button-primary button-small" onClick={onGetStarted}>
              Get started <Icon name="arrow" size={16} />
            </button>
          </>
        )}
      </div>
    </header>
  );
}

function JobCard({
  job,
  match,
  onApply,
  saved = false,
  onToggleSave,
  saveDisabled = false,
}: {
  job: Job;
  match?: Match;
  onApply: (job: Job) => void;
  saved?: boolean;
  onToggleSave?: (job: Job) => void;
  saveDisabled?: boolean;
}) {
  return (
    <article className="job-card">
      <div className="job-card-top">
        <div className="company-avatar">{initials(job.company_name || "TM")}</div>
        <div className="job-card-heading">
          <div className="job-title-row">
            <h3>{job.title}</h3>
            {match && <span className="match-badge">{match.match_percentage}% match</span>}
          </div>
          <p className="company-name">{job.company_name}</p>
        </div>
        {match && <div className="rank-label">#{match.rank} match</div>}
        {onToggleSave && (
          <button
            className={`save-job-button ${saved ? "save-job-button-active" : ""}`}
            type="button"
            aria-label={saved ? `Remove ${job.title} from saved jobs` : `Save ${job.title}`}
            aria-pressed={saved}
            title={saved ? "Remove saved job" : "Save job"}
            disabled={saveDisabled}
            onClick={() => onToggleSave(job)}
          >
            <Icon name="bookmark" size={18} />
          </button>
        )}
      </div>
      <div className="job-facts">
        <span><Icon name="pin" size={15} />{job.location}</span>
        {job.work_mode && <span>{job.work_mode}</span>}
        {job.employment_type && <span>{job.employment_type}</span>}
        {job.experience_required != null && <span>{job.experience_required}+ yrs</span>}
      </div>
      <p className="job-description">{job.description}</p>
      {!!job.required_skills?.length && (
        <div className="skill-list">
          {job.required_skills.slice(0, 5).map((skill) => (
            <span className="skill-chip" key={skill}>{skill}</span>
          ))}
          {job.required_skills.length > 5 && (
            <span className="skill-chip skill-more">+{job.required_skills.length - 5}</span>
          )}
        </div>
      )}
      {match && (
        <>
          <div className="match-details">
            <div>
              <strong>Skills aligned</strong>
              <span>{match.matched_skills.slice(0, 4).join(", ") || "Relevant experience"}</span>
            </div>
            <div>
              <strong>Skills to grow</strong>
              <span>{match.missing_skills.slice(0, 3).join(", ") || "Core requirements covered"}</span>
            </div>
          </div>
          <div className="score-signals" aria-label="Match score details">
            <ScoreSignal label="Skills" value={match.score_breakdown.skills} />
            <ScoreSignal label="Role relevance" value={match.score_breakdown.content_relevance} />
            {match.score_breakdown.experience_fit != null && (
              <ScoreSignal label="Experience" value={match.score_breakdown.experience_fit} />
            )}
          </div>
        </>
      )}
      <div className="job-card-footer">
        <span className="salary-label">{formatSalary(job.salary_min, job.salary_max)}</span>
        <button
          className="button button-outline button-small"
          onClick={() => onApply(job)}
        >
          Apply now <Icon name="arrow" size={15} />
        </button>
      </div>
    </article>
  );
}

export default function Home() {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [view, setView] = useState<View>("overview");
  const [authOpen, setAuthOpen] = useState(false);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [notice, setNotice] = useState<Notice | null>(null);
  const [loading, setLoading] = useState(false);
  const [dataLoading, setDataLoading] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [savedJobs, setSavedJobs] = useState<Job[]>([]);
  const [savingJobId, setSavingJobId] = useState<number | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [matches, setMatches] = useState<Match[]>([]);
  const [selectedResume, setSelectedResume] = useState("");
  const [selectedJob, setSelectedJob] = useState<number | null>(null);
  const [applicants, setApplicants] = useState<Applicant[]>([]);
  const [candidateDashboard, setCandidateDashboard] = useState<CandidateDashboard | null>(null);
  const [recruiterDashboard, setRecruiterDashboard] = useState<RecruiterDashboard | null>(null);
  const [keyword, setKeyword] = useState("");
  const [location, setLocation] = useState("");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [authForm, setAuthForm] = useState({
    name: "",
    email: "",
    password: "",
    role: "candidate" as UserRole,
  });
  const [jobForm, setJobForm] = useState({
    title: "",
    company_name: "",
    location: "",
    description: "",
    required_skills: "",
    experience_required: "",
    work_mode: "hybrid",
    employment_type: "full-time",
    salary_min: "",
    salary_max: "",
  });

  const showNotice = useCallback((text: string, tone: Notice["tone"] = "info") => {
    setNotice({ text, tone });
    window.setTimeout(() => setNotice(null), 5000);
  }, []);

  const loadPublicJobs = useCallback(async (search = "", place = "") => {
    const params = new URLSearchParams();
    if (search.trim()) params.set("keyword", search.trim());
    if (place.trim()) params.set("location", place.trim());
    const query = params.toString();
    const result = await apiRequest<{ total: number; jobs: Job[] }>(
      `/jobs/public${query ? `?${query}` : ""}`,
    );
    setJobs(result.jobs.map((job) => ({ ...job, id: job.job_id ?? job.id })));
  }, []);

  useEffect(() => {
    const savedToken = window.sessionStorage.getItem("talentmatch-token");
    if (!savedToken) return;

    let active = true;
    apiRequest<User>("/auth/me", { token: savedToken })
      .then((currentUser) => {
        if (!active) return;
        setDataLoading(true);
        setToken(savedToken);
        setUser(currentUser);
      })
      .catch(() => {
        window.sessionStorage.removeItem("talentmatch-token");
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    apiRequest<{ total: number; jobs: Job[] }>("/jobs/public")
      .then((result) => {
        if (active) {
          setJobs(result.jobs.map((job) => ({ ...job, id: job.job_id ?? job.id })));
        }
      })
      .catch((error: Error) => {
        if (active && !user) showNotice(error.message, "error");
      });
    return () => {
      active = false;
    };
  }, [showNotice, user]);

  useEffect(() => {
    if (!user || !token) return;
    let active = true;
    async function loadDashboardData() {
      try {
        if (user?.role === "candidate") {
          const [dashboard, resumeResult, applicationResult, jobResult, savedResult] = await Promise.all([
            apiRequest<CandidateDashboard>("/dashboard/candidate", { token }),
            apiRequest<{ total_resumes: number; resumes: Resume[] }>("/resumes/", { token }),
            apiRequest<Application[]>("/applications/mine", { token }),
            apiRequest<{ total: number; jobs: Job[] }>("/jobs/public"),
            apiRequest<{ total: number; jobs: Job[] }>("/jobs/saved", { token }),
          ]);
          if (!active) return;
          setCandidateDashboard(dashboard);
          setResumes(resumeResult.resumes);
          setApplications(applicationResult);
          setJobs(jobResult.jobs.map((job) => ({ ...job, id: job.job_id ?? job.id })));
          setSavedJobs(savedResult.jobs.map((job) => ({ ...job, id: job.job_id ?? job.id })));
          setSelectedResume((current) => current || String(resumeResult.resumes[0]?.resume_id ?? ""));
        } else {
          const [dashboard, jobResult] = await Promise.all([
            apiRequest<RecruiterDashboard>("/dashboard/recruiter", { token }),
            apiRequest<Job[]>("/jobs/", { token }),
          ]);
          if (!active) return;
          setRecruiterDashboard(dashboard);
          setJobs(jobResult);
        }
      } catch (error) {
        if (active) showNotice((error as Error).message, "error");
      } finally {
        if (active) setDataLoading(false);
      }
    }

    void loadDashboardData();
    return () => {
      active = false;
    };
  }, [user, token, refreshKey, showNotice]);

  useEffect(() => {
    if (view !== "matches" || !token || !selectedResume) return;
    let active = true;
    apiRequest<{ matches: Match[] }>(
      `/matching/resume/${selectedResume}/jobs`,
      { token },
    )
      .then((result) => {
        if (active) setMatches(result.matches);
      })
      .catch((error: Error) => {
        if (active) showNotice(error.message, "error");
      })
      .finally(() => {
        if (active) setDataLoading(false);
      });
    return () => {
      active = false;
    };
  }, [view, token, selectedResume, refreshKey, showNotice]);

  useEffect(() => {
    if (view !== "applicants" || !token || !selectedJob) return;
    let active = true;
    apiRequest<Applicant[]>(`/matching/job/${selectedJob}/applicants`, { token })
      .then((result) => {
        if (active) setApplicants(result);
      })
      .catch((error: Error) => {
        if (active) showNotice(error.message, "error");
      });
    return () => {
      active = false;
    };
  }, [view, token, selectedJob, refreshKey, showNotice]);

  useEffect(() => {
    if (!authOpen) return;

    function closeOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape") setAuthOpen(false);
    }

    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [authOpen]);

  const candidateViews = useMemo(
    () => [
      { id: "overview" as View, label: "Overview", icon: "grid" },
      { id: "discover" as View, label: "Discover jobs", icon: "search" },
      { id: "matches" as View, label: "My matches", icon: "spark" },
      { id: "saved" as View, label: "Saved jobs", icon: "bookmark" },
      { id: "applications" as View, label: "Applications", icon: "file" },
    ],
    [],
  );
  const recruiterViews = useMemo(
    () => [
      { id: "overview" as View, label: "Overview", icon: "grid" },
      { id: "jobs" as View, label: "Manage jobs", icon: "briefcase" },
      { id: "applicants" as View, label: "Applicants", icon: "users" },
    ],
    [],
  );
  const views = user?.role === "recruiter" ? recruiterViews : candidateViews;

  async function handleAuthSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    try {
      if (authMode === "register") {
        await apiRequest("/auth/register", {
          method: "POST",
          body: JSON.stringify({
            name: authForm.name,
            email: authForm.email,
            password: authForm.password,
            role: authForm.role,
          }),
        });
        setAuthMode("login");
        showNotice("Account created. Sign in to continue.", "success");
        return;
      }

      const result = await apiRequest<{
        access_token: string;
        user_id: number;
        name: string;
        role: UserRole;
      }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: authForm.email,
          password: authForm.password,
        }),
      });
      const nextUser: User = {
        user_id: result.user_id,
        name: result.name,
        email: authForm.email,
        role: result.role,
      };
      window.sessionStorage.setItem("talentmatch-token", result.access_token);
      setDataLoading(true);
      setToken(result.access_token);
      setUser(nextUser);
      setAuthOpen(false);
      setView("overview");
      showNotice(`Welcome back, ${result.name.split(" ")[0]}.`, "success");
    } catch (error) {
      showNotice((error as Error).message, "error");
    } finally {
      setLoading(false);
    }
  }

  function signOut() {
    window.sessionStorage.removeItem("talentmatch-token");
    setToken(null);
    setUser(null);
    setCandidateDashboard(null);
    setRecruiterDashboard(null);
    setApplications([]);
    setResumes([]);
    setSavedJobs([]);
    setView("overview");
    showNotice("You have signed out.", "info");
  }

  async function searchJobs(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    try {
      await loadPublicJobs(keyword, location);
      setView("discover");
    } catch (error) {
      showNotice((error as Error).message, "error");
    } finally {
      setLoading(false);
    }
  }

  async function uploadResume(file?: File) {
    if (!file || !token) return;
    if (!/\.(pdf|docx)$/i.test(file.name)) {
      showNotice("Choose a PDF or DOCX resume.", "error");
      return;
    }
    const formData = new FormData();
    formData.append("file", file);
    setLoading(true);
    try {
      const result = await apiRequest<{ resume_id: number; status: string }>(
        "/resumes/upload",
        { method: "POST", body: formData, token },
      );
      showNotice(
        result.status === "parsed"
          ? "Resume uploaded and parsed. Your matches are ready."
          : "Resume uploaded, but automatic parsing needs attention.",
        result.status === "parsed" ? "success" : "info",
      );
      setSelectedResume(String(result.resume_id));
      setRefreshKey((current) => current + 1);
      setView("matches");
    } catch (error) {
      showNotice((error as Error).message, "error");
    } finally {
      setLoading(false);
    }
  }

  async function applyForJob(job: Job) {
    if (!user || !token) {
      setAuthMode("login");
      setAuthOpen(true);
      return;
    }
    if (user.role !== "candidate") {
      showNotice("Only candidate accounts can apply to jobs.", "error");
      return;
    }
    if (!selectedResume) {
      showNotice("Upload a resume before applying.", "info");
      setView("overview");
      return;
    }
    setLoading(true);
    try {
      await apiRequest("/applications/", {
        method: "POST",
        token,
        body: JSON.stringify({
          job_id: job.id,
          resume_id: Number(selectedResume),
        }),
      });
      showNotice(`Application sent to ${job.company_name}.`, "success");
      setRefreshKey((current) => current + 1);
      setView("applications");
    } catch (error) {
      showNotice((error as Error).message, "error");
    } finally {
      setLoading(false);
    }
  }

  async function toggleSavedJob(job: Job) {
    if (!user || !token) {
      setAuthMode("login");
      setAuthOpen(true);
      return;
    }
    if (user.role !== "candidate") return;

    const alreadySaved = savedJobs.some((savedJob) => savedJob.id === job.id);
    setSavingJobId(job.id);
    try {
      await apiRequest(`/jobs/${job.id}/save`, {
        method: alreadySaved ? "DELETE" : "POST",
        token,
      });
      setSavedJobs((current) =>
        alreadySaved
          ? current.filter((savedJob) => savedJob.id !== job.id)
          : [{ ...job }, ...current],
      );
      showNotice(
        alreadySaved ? "Job removed from saved jobs." : "Job added to saved jobs.",
        "success",
      );
    } catch (error) {
      showNotice((error as Error).message, "error");
    } finally {
      setSavingJobId(null);
    }
  }

  async function submitJob(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    setLoading(true);
    try {
      await apiRequest<Job>("/jobs/", {
        method: "POST",
        token,
        body: JSON.stringify({
          title: jobForm.title,
          company_name: jobForm.company_name,
          location: jobForm.location,
          description: jobForm.description,
          required_skills: jobForm.required_skills
            .split(",")
            .map((skill) => skill.trim())
            .filter(Boolean),
          experience_required: jobForm.experience_required
            ? Number(jobForm.experience_required)
            : null,
          work_mode: jobForm.work_mode,
          employment_type: jobForm.employment_type,
          salary_min: jobForm.salary_min ? Number(jobForm.salary_min) : null,
          salary_max: jobForm.salary_max ? Number(jobForm.salary_max) : null,
        }),
      });
      setJobForm({
        title: "",
        company_name: "",
        location: "",
        description: "",
        required_skills: "",
        experience_required: "",
        work_mode: "hybrid",
        employment_type: "full-time",
        salary_min: "",
        salary_max: "",
      });
      showNotice("Job saved as a draft. Publish it when you’re ready.", "success");
      setRefreshKey((current) => current + 1);
    } catch (error) {
      showNotice((error as Error).message, "error");
    } finally {
      setLoading(false);
    }
  }

  async function publishJob(jobId: number) {
    if (!token) return;
    setLoading(true);
    try {
      await apiRequest(`/jobs/${jobId}/publish`, { method: "PATCH", token });
      showNotice("Your job is now published.", "success");
      setRefreshKey((current) => current + 1);
    } catch (error) {
      showNotice((error as Error).message, "error");
    } finally {
      setLoading(false);
    }
  }

  async function updateApplicant(applicationId: number, status: string) {
    if (!token) return;
    try {
      await apiRequest(`/applications/${applicationId}/status`, {
        method: "PATCH",
        token,
        body: JSON.stringify({ status }),
      });
      showNotice(`Application moved to ${status}.`, "success");
      setRefreshKey((current) => current + 1);
    } catch (error) {
      showNotice((error as Error).message, "error");
    }
  }

  function navigate(nextView: View) {
    if (nextView === "matches") setDataLoading(true);
    setView(nextView);
    setMobileNavOpen(false);
  }

  function openAuth(mode: "login" | "register") {
    setAuthMode(mode);
    setAuthOpen(true);
  }

  const displayName = user?.name.split(" ")[0] ?? "there";

  return (
    <div className="site-shell">
      <AppHeader
        user={user}
        onSignIn={() => {
          openAuth("login");
        }}
        onGetStarted={() => openAuth("register")}
        onSignOut={signOut}
      />

      {!user ? (
        <main className="public-page">
          <section className="hero-section">
            <div className="hero-copy">
              <div className="eyebrow"><span className="eyebrow-dot" /> SMARTER HIRING STARTS HERE</div>
              <h1>Find work that fits.<br /><span>Find people who do.</span></h1>
              <p className="hero-description">
                TalentMatch brings ambitious people and thoughtful teams together—with clear, explainable matching at every step.
              </p>
              <form className="search-panel" onSubmit={searchJobs}>
                <label className="search-field">
                  <Icon name="search" size={19} />
                  <input
                    value={keyword}
                    onChange={(event) => setKeyword(event.target.value)}
                    placeholder="Role, skill, or company"
                    aria-label="Search by role, skill, or company"
                  />
                </label>
                <span className="search-divider" />
                <label className="search-field search-location">
                  <Icon name="pin" size={19} />
                  <input
                    value={location}
                    onChange={(event) => setLocation(event.target.value)}
                    placeholder="City or remote"
                    aria-label="Search by location"
                  />
                </label>
                <button className="button button-primary search-submit" type="submit" disabled={loading}>
                  Find a role <Icon name="arrow" size={16} />
                </button>
              </form>
              <div className="hero-footnote">
                <span className="avatar-stack"><i>AM</i><i>RK</i><i>JS</i></span>
                <span>Made for people, not just profiles.</span>
              </div>
            </div>
            <div className="hero-art" aria-hidden="true">
              <div className="hero-orbit orbit-one" />
              <div className="hero-orbit orbit-two" />
              <div className="hero-glow" />
              <div className="hero-match-card">
                <div className="hero-match-top">
                  <span className="hero-card-icon"><Icon name="spark" size={20} /></span>
                  <span className="preview-label">MATCH PREVIEW</span>
                </div>
                <div className="hero-match-score">94<span>%</span></div>
                <p>illustrative match score</p>
                <div className="match-meter"><span /></div>
                <div className="hero-person">
                  <span className="avatar avatar-large">AS</span>
                  <div><strong>Alex Morgan</strong><small>Product Designer</small></div>
                  <span className="hero-check"><Icon name="check" size={15} /></span>
                </div>
              </div>
              <div className="floating-note note-top"><span className="note-icon note-lime"><Icon name="check" size={16} /></span><span><strong>Skills aligned</strong><small>5 shared strengths</small></span></div>
              <div className="floating-note note-bottom"><span className="note-icon note-coral"><Icon name="briefcase" size={16} /></span><span><strong>New opportunity</strong><small>Senior Product Designer</small></span></div>
            </div>
          </section>

          <section className="trust-strip">
            <span>BUILT FOR BETTER WORK</span>
            <div><strong>01</strong> Human-first matching</div>
            <div><strong>02</strong> Clear skill insights</div>
            <div><strong>03</strong> One place to move forward</div>
          </section>

          <section className="public-jobs-section">
            <div className="section-heading">
              <div>
                <div className="eyebrow">YOUR NEXT CHAPTER</div>
                <h2>Opportunities with <span>potential.</span></h2>
                <p>Explore open roles and find the ones that fit the way you work.</p>
              </div>
              <span className="results-count">{jobs.length} open {jobs.length === 1 ? "role" : "roles"}</span>
            </div>
            {jobs.length ? (
              <div className="job-grid">
                {jobs.slice(0, 6).map((job) => (
                  <JobCard
                    key={job.id}
                    job={job}
                    onApply={applyForJob}
                    saved={savedJobs.some((savedJob) => savedJob.id === job.id)}
                    onToggleSave={toggleSavedJob}
                    saveDisabled={savingJobId === job.id}
                  />
                ))}
              </div>
            ) : (
              <div className="empty-state public-empty">
                <span className="empty-icon"><Icon name="briefcase" size={24} /></span>
                <h3>No open roles just yet</h3>
                <p>Try a different search, or check back soon for new opportunities.</p>
                <button className="button button-outline" onClick={() => void loadPublicJobs()}>
                  Refresh roles
                </button>
              </div>
            )}
          </section>
          <section className="cta-band">
            <div><span className="eyebrow">READY WHEN YOU ARE</span><h2>Your next great move is closer than you think.</h2></div>
            <button className="button button-light" onClick={() => openAuth("register")}>
              Create your free account <Icon name="arrow" size={16} />
            </button>
          </section>
        </main>
      ) : (
        <div className="workspace-layout">
          <button
            className="mobile-menu-button"
            aria-label="Toggle navigation"
            aria-expanded={mobileNavOpen}
            aria-controls="workspace-navigation"
            onClick={() => setMobileNavOpen((open) => !open)}
          >
            <Icon name="menu" />
          </button>
          <aside className={`sidebar ${mobileNavOpen ? "sidebar-open" : ""}`}>
            <div className="sidebar-profile">
              <span className="avatar avatar-profile">{initials(user.name)}</span>
              <div><strong>{user.name}</strong><span>{user.role === "candidate" ? "Candidate account" : "Recruiter account"}</span></div>
            </div>
            <div className="sidebar-label">WORKSPACE</div>
            <nav className="side-nav" id="workspace-navigation" aria-label="Workspace navigation">
              {views.map((item) => (
                <button
                  className={`nav-item ${view === item.id ? "nav-item-active" : ""}`}
                  key={item.id}
                  aria-current={view === item.id ? "page" : undefined}
                  onClick={() => navigate(item.id)}
                >
                  <Icon name={item.icon} size={18} />
                  <span>{item.label}</span>
                  {item.id === "applications" && applications.length > 0 && (
                    <span className="nav-count">{applications.length}</span>
                  )}
                </button>
              ))}
            </nav>
            <div className="sidebar-bottom">
              <div className="sidebar-tip">
                <span className="tip-icon"><Icon name="spark" size={17} /></span>
                <strong>{user.role === "candidate" ? "Stand out with a strong profile" : "Great hiring starts with clarity"}</strong>
                <p>{user.role === "candidate" ? "Keep your resume current to get sharper matches." : "Clear job requirements bring stronger applicants."}</p>
              </div>
              <div className="sidebar-user">
                <span className="avatar avatar-small">{initials(user.name)}</span>
                <span className="sidebar-user-email">{user.email}</span>
                <button className="icon-button" onClick={signOut} aria-label="Sign out"><Icon name="logout" size={17} /></button>
              </div>
            </div>
          </aside>

          <main className="workspace-main">
            <div className="workspace-heading">
              <div>
                <div className="eyebrow">{user.role === "candidate" ? "CANDIDATE SPACE" : "RECRUITER SPACE"}</div>
                <h1>{view === "overview" ? `Good to see you, ${displayName}.` : view === "discover" ? "Find your next role." : view === "matches" ? "Your strongest matches." : view === "saved" ? "Your saved jobs." : view === "applications" ? "Your applications." : view === "jobs" ? "Your job listings." : "Meet your applicants."}</h1>
                <p>{view === "overview" ? "Here’s what’s happening with your career today." : view === "discover" ? "Explore opportunities selected for your next chapter." : view === "matches" ? "See where your experience aligns—and what you could build next." : view === "saved" ? "Keep promising opportunities in one place and come back when you’re ready." : view === "applications" ? "Follow each application from submission to decision." : view === "jobs" ? "Create, publish, and manage roles for your team." : "Review candidates and move promising applications forward."}</p>
              </div>
              {view === "overview" && user.role === "candidate" && (
                <button className="button button-primary" onClick={() => navigate("discover")}>Explore roles <Icon name="arrow" size={16} /></button>
              )}
              {view === "overview" && user.role === "recruiter" && (
                <button className="button button-primary" onClick={() => navigate("jobs")}>Post a job <Icon name="arrow" size={16} /></button>
              )}
            </div>

            {dataLoading && <div className="loading-line"><span /> Refreshing your workspace…</div>}

            {view === "overview" && user.role === "candidate" && (
              <CandidateOverview
                dashboard={candidateDashboard}
                resumes={resumes}
                applications={applications}
                jobs={jobs}
                onUpload={uploadResume}
                onView={navigate}
                onApply={applyForJob}
                savedJobs={savedJobs}
                onToggleSave={toggleSavedJob}
                savingJobId={savingJobId}
              />
            )}
            {view === "overview" && user.role === "recruiter" && (
              <RecruiterOverview dashboard={recruiterDashboard} onView={navigate} />
            )}
            {view === "discover" && (
              <section className="content-section">
                <form className="filter-bar" onSubmit={searchJobs}>
                  <label><Icon name="search" size={18} /><input value={keyword} onChange={(event) => setKeyword(event.target.value)} placeholder="Job title, company, or skill" /></label>
                  <label><Icon name="pin" size={18} /><input value={location} onChange={(event) => setLocation(event.target.value)} placeholder="Location" /></label>
                  <button className="button button-primary" type="submit" disabled={loading}>Search roles</button>
                </form>
                <div className="section-heading compact-heading"><div><h2>Open roles for you</h2><p>{jobs.length} opportunities available</p></div></div>
                {jobs.length ? <div className="job-grid">{jobs.map((job) => <JobCard key={job.id} job={job} onApply={applyForJob} saved={savedJobs.some((savedJob) => savedJob.id === job.id)} onToggleSave={toggleSavedJob} saveDisabled={savingJobId === job.id} />)}</div> : <EmptyState title="No roles match this search" text="Try another title or location." action="Clear filters" onAction={() => { setKeyword(""); setLocation(""); void loadPublicJobs(); }} />}
              </section>
            )}
            {view === "matches" && (
              <section className="content-section">
                <div className="resume-select-row">
                  <label htmlFor="match-resume">Matching with resume</label>
                  <select id="match-resume" value={selectedResume} onChange={(event) => { setDataLoading(true); setSelectedResume(event.target.value); }}>
                    <option value="">Choose a resume</option>
                    {resumes.map((resume) => <option key={resume.resume_id} value={resume.resume_id}>{resume.file_name} · {resume.status}</option>)}
                  </select>
                </div>
                {!resumes.length ? <EmptyState title="Add a resume to see your matches" text="Upload a PDF or DOCX and we’ll show how your experience aligns with open roles." action="Upload resume" onAction={() => navigate("overview")} /> : matches.length ? <div className="job-grid">{matches.map((match) => { const job = jobs.find((item) => item.id === match.job_id) ?? { id: match.job_id, title: match.job_title, company_name: match.company_name, location: match.location, description: "", required_skills: [], experience_required: null }; return <JobCard key={match.job_id} job={job} match={match} onApply={applyForJob} saved={savedJobs.some((savedJob) => savedJob.id === job.id)} onToggleSave={toggleSavedJob} saveDisabled={savingJobId === job.id} />; })}</div> : !dataLoading ? <EmptyState title="No matches yet" text="New published jobs will appear here after matching your resume." action="Browse all jobs" onAction={() => navigate("discover")} /> : null}
              </section>
            )}
            {view === "saved" && user.role === "candidate" && (
              <section className="content-section">
                {savedJobs.length ? (
                  <div className="job-grid">
                    {savedJobs.map((job) => (
                      <JobCard
                        key={job.id}
                        job={job}
                        onApply={applyForJob}
                        saved
                        onToggleSave={toggleSavedJob}
                        saveDisabled={savingJobId === job.id}
                      />
                    ))}
                  </div>
                ) : (
                  <EmptyState
                    title="No saved jobs yet"
                    text="Bookmark roles you like and they’ll be waiting here."
                    action="Discover jobs"
                    onAction={() => navigate("discover")}
                  />
                )}
              </section>
            )}
            {view === "applications" && (
              <section className="content-section">
                {applications.length ? <div className="application-list">{applications.map((application) => <ApplicationRow key={application.application_id} application={application} />)}</div> : <EmptyState title="Your next opportunity starts here" text="Apply to a role and track your progress from this page." action="Discover jobs" onAction={() => navigate("discover")} />}
              </section>
            )}
            {view === "jobs" && user.role === "recruiter" && (
              <section className="content-section recruiter-jobs-layout">
                <form className="panel-card job-form" onSubmit={submitJob}>
                  <div className="panel-heading"><div><span className="eyebrow">NEW OPPORTUNITY</span><h2>Create a job listing</h2></div></div>
                  <div className="form-grid">
                    <label className="field-label field-wide">Job title<input required minLength={2} maxLength={200} value={jobForm.title} onChange={(event) => setJobForm({ ...jobForm, title: event.target.value })} placeholder="e.g. Senior Product Designer" /></label>
                    <label className="field-label">Company<input required value={jobForm.company_name} onChange={(event) => setJobForm({ ...jobForm, company_name: event.target.value })} placeholder="Company name" /></label>
                    <label className="field-label">Location<input required value={jobForm.location} onChange={(event) => setJobForm({ ...jobForm, location: event.target.value })} placeholder="City or remote" /></label>
                    <label className="field-label">Work mode<select value={jobForm.work_mode} onChange={(event) => setJobForm({ ...jobForm, work_mode: event.target.value })}><option value="hybrid">Hybrid</option><option value="remote">Remote</option><option value="onsite">On-site</option></select></label>
                    <label className="field-label">Employment type<select value={jobForm.employment_type} onChange={(event) => setJobForm({ ...jobForm, employment_type: event.target.value })}><option value="full-time">Full-time</option><option value="part-time">Part-time</option><option value="contract">Contract</option><option value="internship">Internship</option></select></label>
                    <label className="field-label">Experience required<input type="number" min="0" step="0.5" value={jobForm.experience_required} onChange={(event) => setJobForm({ ...jobForm, experience_required: event.target.value })} placeholder="Years" /></label>
                    <label className="field-label">Minimum salary<input type="number" min="0" value={jobForm.salary_min} onChange={(event) => setJobForm({ ...jobForm, salary_min: event.target.value })} placeholder="e.g. 600000" /></label>
                    <label className="field-label">Maximum salary<input type="number" min="0" value={jobForm.salary_max} onChange={(event) => setJobForm({ ...jobForm, salary_max: event.target.value })} placeholder="e.g. 1200000" /></label>
                    <label className="field-label field-wide">Required skills <span className="field-hint">Separate skills with commas</span><input value={jobForm.required_skills} onChange={(event) => setJobForm({ ...jobForm, required_skills: event.target.value })} placeholder="Python, FastAPI, SQL" /></label>
                    <label className="field-label field-wide">Role overview<textarea required minLength={10} rows={5} value={jobForm.description} onChange={(event) => setJobForm({ ...jobForm, description: event.target.value })} placeholder="Describe the role, responsibilities, and what success looks like." /></label>
                  </div>
                  <div className="form-footer"><span>New listings are saved as drafts.</span><button className="button button-primary" disabled={loading}>Save draft <Icon name="arrow" size={16} /></button></div>
                </form>
                <div className="panel-card listings-panel">
                  <div className="panel-heading"><div><span className="eyebrow">YOUR PIPELINE</span><h2>Current listings</h2></div><span className="count-bubble">{jobs.length}</span></div>
                  {jobs.length ? jobs.map((job) => <div className="listing-row" key={job.id}>
                    <div className="listing-company company-avatar">{initials(job.company_name)}</div>
                    <div className="listing-copy"><strong>{job.title}</strong><span>{job.company_name} · {job.location}</span><span className={statusClass(job.status ?? "draft")}>{job.status ?? "draft"}</span></div>
                    <div className="listing-actions"><button className="text-button" onClick={() => { setSelectedJob(job.id); navigate("applicants"); }}>Applicants</button>{job.status !== "published" && job.status !== "closed" && <button className="button button-outline button-small" disabled={loading} onClick={() => void publishJob(job.id)}>Publish</button>}</div>
                  </div>) : <div className="empty-compact"><Icon name="briefcase" size={22} /><span>Your job listings will appear here.</span></div>}
                </div>
              </section>
            )}
            {view === "applicants" && user.role === "recruiter" && (
              <section className="content-section">
                <div className="resume-select-row">
                  <label htmlFor="applicant-job">Applicants for</label>
                  <select id="applicant-job" value={selectedJob ?? ""} onChange={(event) => setSelectedJob(Number(event.target.value) || null)}>
                    <option value="">Choose a job</option>
                    {jobs.map((job) => <option key={job.id} value={job.id}>{job.title} · {job.company_name}</option>)}
                  </select>
                </div>
                {applicants.length ? <div className="applicant-grid">{applicants.map((applicant) => <ApplicantCard key={applicant.application_id} applicant={applicant} onStatus={updateApplicant} />)}</div> : <EmptyState title={selectedJob ? "No applications for this role yet" : "Select one of your jobs"} text="Applicant profiles and match insights will show here when people apply." />}
              </section>
            )}
          </main>
        </div>
      )}

      <footer className="site-footer">
        <Link className="brand footer-brand" href="/"><span className="brand-mark">t</span><span>talent<span className="brand-highlight">match</span></span></Link>
        <span>Thoughtful matches. Better work.</span>
        <span>© TalentMatch AI</span>
      </footer>

      {notice && <div className={`toast toast-${notice.tone}`} role="status">{notice.tone === "success" ? <Icon name="check" size={17} /> : <span className="toast-dot" />}<span>{notice.text}</span><button onClick={() => setNotice(null)} aria-label="Dismiss notification"><Icon name="close" size={15} /></button></div>}

      {authOpen && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setAuthOpen(false); }}>
          <section className="auth-modal" role="dialog" aria-modal="true" aria-labelledby="auth-title">
            <button className="modal-close icon-button" onClick={() => setAuthOpen(false)} aria-label="Close"><Icon name="close" /></button>
            <span className="modal-mark"><Icon name="spark" size={22} /></span>
            <div className="eyebrow">{authMode === "login" ? "WELCOME BACK" : "START YOUR NEXT CHAPTER"}</div>
            <h2 id="auth-title">{authMode === "login" ? "Sign in to TalentMatch" : "Create your account"}</h2>
            <p className="modal-description">{authMode === "login" ? "Pick up where your next opportunity begins." : "Join a community building better work, together."}</p>
            <form className="auth-form" onSubmit={handleAuthSubmit}>
              {authMode === "register" && <>
                <label className="field-label">Full name<input required minLength={2} maxLength={120} value={authForm.name} onChange={(event) => setAuthForm({ ...authForm, name: event.target.value })} placeholder="Your name" /></label>
                <label className="field-label">I’m joining as<select value={authForm.role} onChange={(event) => setAuthForm({ ...authForm, role: event.target.value as UserRole })}><option value="candidate">Candidate — find my next role</option><option value="recruiter">Recruiter — find great people</option></select></label>
              </>}
              <label className="field-label">Email address<input required type="email" autoComplete="email" value={authForm.email} onChange={(event) => setAuthForm({ ...authForm, email: event.target.value })} placeholder="you@company.com" /></label>
              <label className="field-label">Password<input required type="password" minLength={authMode === "register" ? 8 : 1} maxLength={72} autoComplete={authMode === "login" ? "current-password" : "new-password"} value={authForm.password} onChange={(event) => setAuthForm({ ...authForm, password: event.target.value })} placeholder={authMode === "register" ? "At least 8 characters" : "Your password"} /></label>
              <button className="button button-primary auth-submit" disabled={loading}>{loading ? "Please wait…" : authMode === "login" ? "Sign in" : "Create account"} <Icon name="arrow" size={16} /></button>
            </form>
            <p className="auth-switch">{authMode === "login" ? "New to TalentMatch?" : "Already have an account?"}{" "}<button onClick={() => setAuthMode(authMode === "login" ? "register" : "login")}>{authMode === "login" ? "Create an account" : "Sign in"}</button></p>
          </section>
        </div>
      )}
    </div>
  );
}

function CandidateOverview({
  dashboard,
  resumes,
  applications,
  jobs,
  savedJobs,
  onUpload,
  onView,
  onApply,
  onToggleSave,
  savingJobId,
}: {
  dashboard: CandidateDashboard | null;
  resumes: Resume[];
  applications: Application[];
  jobs: Job[];
  savedJobs: Job[];
  onUpload: (file?: File) => void;
  onView: (view: View) => void;
  onApply: (job: Job) => void;
  onToggleSave: (job: Job) => void;
  savingJobId: number | null;
}) {
  const metrics = dashboard?.metrics ?? { resumes: resumes.length, applications: applications.length, shortlisted: 0 };
  return (
    <div className="overview-content">
      <div className="metrics-grid">
        <MetricCard label="Open roles" value={jobs.length} detail="Ready to explore" icon="briefcase" />
        <MetricCard label="Applications" value={metrics.applications} detail="In your pipeline" icon="file" />
        <MetricCard label="Shortlisted" value={metrics.shortlisted} detail="Moving forward" icon="spark" />
        <MetricCard label="Resumes" value={metrics.resumes} detail="Your profile documents" icon="grid" />
      </div>
      <div className="overview-columns">
        <section className="panel-card">
          <div className="panel-heading"><div><span className="eyebrow">YOUR PROFILE</span><h2>Resume &amp; matches</h2></div><span className="panel-icon"><Icon name="spark" size={19} /></span></div>
          {resumes.length ? (
            <div className="resume-list">
              {resumes.map((resume) => (
                <article className="resume-entry" key={resume.resume_id}>
                  <div className="resume-row">
                    <span className="resume-file-icon"><Icon name="file" size={18} /></span>
                    <div className="resume-copy">
                      <strong>{resume.file_name}</strong>
                      <span>Uploaded resume</span>
                    </div>
                    <span className={statusClass(resume.status)}>{resume.status}</span>
                  </div>
                  <details className="resume-analysis">
                    <summary>View extracted analysis</summary>
                    <div className="resume-analysis-content">
                      <div>
                        <strong>Experience</strong>
                        <span>
                          {resume.experience_years != null
                            ? `${resume.experience_years}+ years`
                            : "Not identified"}
                        </span>
                      </div>
                      <div>
                        <strong>Skills</strong>
                        {resume.skills?.length ? (
                          <div className="resume-analysis-skills">
                            {resume.skills.map((skill) => (
                              <span className="skill-chip" key={skill}>{skill}</span>
                            ))}
                          </div>
                        ) : (
                          <span>No skills detected</span>
                        )}
                      </div>
                      <div>
                        <strong>Education</strong>
                        {resume.education?.length ? (
                          <ul>
                            {resume.education.map((item, index) => (
                              <li key={`${item}-${index}`}>{item}</li>
                            ))}
                          </ul>
                        ) : (
                          <span>No education details detected</span>
                        )}
                      </div>
                      <p className="resume-analysis-note">
                        Automatically extracted from the resume; please verify details.
                      </p>
                    </div>
                  </details>
                </article>
              ))}
            </div>
          ) : (
            <div className="resume-empty">
              <span className="resume-empty-icon"><Icon name="upload" size={22} /></span>
              <div>
                <strong>Give your profile a head start</strong>
                <p>Upload a PDF or DOCX resume to see transparent job matches.</p>
              </div>
            </div>
          )}
          <div className="panel-actions">
            <label className="button button-primary button-small upload-label">
              <Icon name="upload" size={16} /> {resumes.length ? "Upload another" : "Upload a resume"}
              <input type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={(event) => { onUpload(event.target.files?.[0]); event.currentTarget.value = ""; }} />
            </label>
            {!!resumes.length && <button className="button button-outline button-small" onClick={() => onView("matches")}>View matches <Icon name="arrow" size={15} /></button>}
          </div>
        </section>
        <section className="panel-card">
          <div className="panel-heading"><div><span className="eyebrow">IN YOUR PIPELINE</span><h2>Recent applications</h2></div><button className="text-button" onClick={() => onView("applications")}>View all <Icon name="arrow" size={14} /></button></div>
          {applications.length ? <div className="compact-applications">{applications.slice(0, 4).map((application) => <ApplicationRow key={application.application_id} application={application} compact />)}</div> : <div className="empty-compact"><Icon name="file" size={22} /><span>Your applications will appear here.</span><button className="text-button" onClick={() => onView("discover")}>Find a role</button></div>}
        </section>
      </div>
      <div className="section-heading recommended-heading"><div><span className="eyebrow">HANDPICKED FOR YOU</span><h2>Roles worth a closer look</h2></div><button className="text-button" onClick={() => onView("discover")}>Browse all <Icon name="arrow" size={14} /></button></div>
      {jobs.length ? <div className="job-grid">{jobs.slice(0, 2).map((job) => <JobCard key={job.id} job={job} onApply={onApply} saved={savedJobs.some((savedJob) => savedJob.id === job.id)} onToggleSave={onToggleSave} saveDisabled={savingJobId === job.id} />)}</div> : <EmptyState title="No open jobs yet" text="Published opportunities will appear here as soon as they’re available." action="Explore jobs" onAction={() => onView("discover")} />}
    </div>
  );
}

function RecruiterOverview({
  dashboard,
  onView,
}: {
  dashboard: RecruiterDashboard | null;
  onView: (view: View) => void;
}) {
  const metrics = dashboard?.metrics ?? { jobs: 0, published_jobs: 0, applications: 0, shortlisted: 0 };
  return (
    <div className="overview-content">
      <div className="metrics-grid">
        <MetricCard label="Total roles" value={metrics.jobs} detail="Across your workspace" icon="briefcase" />
        <MetricCard label="Published" value={metrics.published_jobs} detail="Visible to candidates" icon="spark" />
        <MetricCard label="Applicants" value={metrics.applications} detail="Across all roles" icon="users" />
        <MetricCard label="Shortlisted" value={metrics.shortlisted} detail="Promising candidates" icon="check" />
      </div>
      <section className="panel-card recruiter-welcome">
        <div className="welcome-copy"><span className="eyebrow">BUILD YOUR TEAM</span><h2>Make room for the right people.</h2><p>Write clear roles, surface relevant applicants, and keep every hiring conversation moving.</p><button className="button button-primary" onClick={() => onView("jobs")}>Create a job listing <Icon name="arrow" size={16} /></button></div>
        <div className="welcome-graphic" aria-hidden="true"><div className="welcome-circle"><Icon name="users" size={38} /></div><span className="graphic-dot dot-a" /><span className="graphic-dot dot-b" /><span className="graphic-dot dot-c" /></div>
      </section>
      <section className="panel-card">
        <div className="panel-heading"><div><span className="eyebrow">LATEST ACTIVITY</span><h2>Recent applicants</h2></div><button className="text-button" onClick={() => onView("applicants")}>Review applicants <Icon name="arrow" size={14} /></button></div>
        {dashboard?.recent_applications.length ? <div className="compact-applications">{dashboard.recent_applications.map((application) => <div className="activity-row" key={application.application_id}><span className="avatar avatar-small">{initials(application.candidate_name)}</span><div><strong>{application.candidate_name}</strong><span>Applied for {application.job_title}</span></div><span className={statusClass(application.status)}>{application.status}</span><span className="activity-score">{application.match_score != null ? `${Math.round(application.match_score)}%` : "—"}</span></div>)}</div> : <div className="empty-compact"><Icon name="users" size={22} /><span>Applicant activity will show here.</span></div>}
      </section>
    </div>
  );
}

function MetricCard({
  label,
  value,
  detail,
  icon,
}: {
  label: string;
  value: number;
  detail: string;
  icon: string;
}) {
  return <article className="metric-card"><span className="metric-icon"><Icon name={icon} size={18} /></span><span className="metric-label">{label}</span><strong className="metric-value">{value}</strong><span className="metric-detail">{detail}</span></article>;
}

function ScoreSignal({ label, value }: { label: string; value: number }) {
  const score = Math.max(0, Math.min(100, value));
  return (
    <div className="score-signal">
      <span>{label}</span>
      <div className="score-track">
        <i style={{ width: `${score}%` }} />
      </div>
      <strong>{Math.round(score)}%</strong>
    </div>
  );
}

function ApplicationRow({
  application,
  compact = false,
}: {
  application: Application;
  compact?: boolean;
}) {
  return <div className={`application-row ${compact ? "application-row-compact" : ""}`}><span className="company-avatar company-avatar-small">{initials(application.company_name)}</span><div className="application-copy"><strong>{application.job_title}</strong><span>{application.company_name}{!compact && application.applied_at ? ` · ${new Date(application.applied_at).toLocaleDateString()}` : ""}</span></div><span className={statusClass(application.status)}>{application.status}</span>{application.match_score != null && <span className="application-match">{Math.round(application.match_score)}% fit</span>}</div>;
}

function ApplicantCard({
  applicant,
  onStatus,
}: {
  applicant: Applicant;
  onStatus: (applicationId: number, status: string) => void;
}) {
  return <article className="applicant-card">
    <div className="applicant-top"><span className="avatar avatar-large">{initials(applicant.candidate_name)}</span><div><h3>{applicant.candidate_name}</h3><span>{applicant.candidate_email}</span></div><strong className="applicant-score">{applicant.match_score != null ? `${Math.round(applicant.match_score)}%` : "—"}<small>match</small></strong></div>
    <div className="applicant-meta"><span><Icon name="clock" size={15} />{applicant.experience_years != null ? `${applicant.experience_years} years experience` : "Experience not listed"}</span><span className="rank-label">Rank #{applicant.rank}</span><span className={statusClass(applicant.status)}>{applicant.status}</span></div>
    <div className="match-details">
      <div><strong>Matched skills</strong><span>{applicant.matched_skills.join(", ") || "No required skills matched"}</span></div>
      <div><strong>Skill gaps</strong><span>{applicant.missing_skills.join(", ") || "All listed skills match"}</span></div>
    </div>
    <div className="score-signals" aria-label="Applicant match score details">
      <ScoreSignal label="Skills" value={applicant.score_breakdown.skills} />
      <ScoreSignal label="Role relevance" value={applicant.score_breakdown.content_relevance} />
      {applicant.score_breakdown.experience_fit != null && <ScoreSignal label="Experience" value={applicant.score_breakdown.experience_fit} />}
    </div>
    <div className="skill-list">{applicant.resume_skills?.length ? applicant.resume_skills.slice(0, 7).map((skill) => <span className="skill-chip" key={skill}>{skill}</span>) : <span className="muted-copy">No extracted skills yet</span>}</div>
    <div className="applicant-action"><label htmlFor={`status-${applicant.application_id}`}>Update stage</label><select id={`status-${applicant.application_id}`} value={applicant.status} onChange={(event) => onStatus(applicant.application_id, event.target.value)}><option value="submitted">Submitted</option><option value="reviewing">Reviewing</option><option value="shortlisted">Shortlisted</option><option value="interview">Interview</option><option value="rejected">Rejected</option><option value="hired">Hired</option></select></div>
  </article>;
}

function EmptyState({
  title,
  text,
  action,
  onAction,
}: {
  title: string;
  text: string;
  action?: string;
  onAction?: () => void;
}) {
  return <div className="empty-state"><span className="empty-icon"><Icon name="spark" size={23} /></span><h3>{title}</h3><p>{text}</p>{action && onAction && <button className="button button-outline button-small" onClick={onAction}>{action} <Icon name="arrow" size={14} /></button>}</div>;
}
