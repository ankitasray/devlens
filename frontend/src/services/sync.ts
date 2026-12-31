
const API_BASE_URL =
  `${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}/api`;
export interface SyncResult {
  status: "completed" | "completed_with_errors";
  repositories_synced: number;
  repositories_skipped: number;
  commits_synced: number;
  pull_requests_synced: number;
  reviews_synced: number;
  reviews_failed?: number;
  repository_health_updated: number;
  failed_items: {
    repository: string;
    stage: string;
    error: string;
  }[];
}

export interface SyncJobStatus {
  job_id: string;
  status:
    | "queued"
    | "running"
    | "completed"
    | "completed_with_errors"
    | "failed";
  current_stage: string;
  progress: number;
  message: string;
  result: SyncResult | Record<string, never>;
  error_message: string;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface SyncProgress {
  jobId: string;
  status: SyncJobStatus["status"];
  stage: string;
  progress: number;
  message: string;
}

async function getCsrfToken(): Promise<string> {
  const response = await fetch(
    `${API_BASE_URL}/auth/csrf/`,
    { credentials: "include" }
  );

  if (!response.ok) {
    throw new Error("Unable to initialize CSRF protection.");
  }

  const data: { csrfToken: string } = await response.json();
  return data.csrfToken;
}

async function refreshAccessToken(): Promise<boolean> {
  try {
    const csrfToken = await getCsrfToken();

    const response = await fetch(
      `${API_BASE_URL}/auth/refresh/`,
      {
        method: "POST",
        credentials: "include",
        headers: {
          "X-CSRFToken": csrfToken,
        },
      }
    );

    return response.ok;
  } catch {
    return false;
  }
}

async function authenticatedFetch(
  url: string,
  options: RequestInit = {}
): Promise<Response> {
  let response = await fetch(url, {
    ...options,
    credentials: "include",
  });

  if (response.status === 401) {
    const refreshed = await refreshAccessToken();

    if (!refreshed) {
      throw new Error("Your session has expired. Please log in again.");
    }

    response = await fetch(url, {
      ...options,
      credentials: "include",
    });
  }

  return response;
}

async function createSyncJob(): Promise<{
  job_id: string;
  status: string;
  message: string;
}> {
  const csrfToken = await getCsrfToken();

  const response = await authenticatedFetch(
    `${API_BASE_URL}/repositories/sync/`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify({}),
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.error || data.detail || "Unable to create synchronization job."
    );
  }

  return data;
}

async function getSyncJobStatus(
  jobId: string
): Promise<SyncJobStatus> {
  const response = await authenticatedFetch(
    `${API_BASE_URL}/repositories/sync-jobs/${jobId}/`,
    {
      method: "GET",
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.error || data.detail || "Unable to retrieve synchronization status."
    );
  }

  return data;
}


function wait(milliseconds: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

export async function syncGitHubData(
  onProgress?: (progress: SyncProgress) => void
): Promise<SyncResult> {
  const job = await createSyncJob();

  if (!job.job_id) {
    throw new Error("The server did not return a synchronization job ID.");
  }

  const startedAt = Date.now();
  const timeoutMs = 15 * 60 * 1000;

  while (true) {
    const jobStatus = await getSyncJobStatus(job.job_id);

    onProgress?.({
      jobId: jobStatus.job_id,
      status: jobStatus.status,
      stage: jobStatus.current_stage,
      progress: jobStatus.progress,
      message: jobStatus.message,
    });

    if (jobStatus.status === "completed") {
      return jobStatus.result as SyncResult;
    }

    if (jobStatus.status === "completed_with_errors") {
      return jobStatus.result as SyncResult;
    }

    if (jobStatus.status === "failed") {
      throw new Error(
        jobStatus.error_message ||
          jobStatus.message ||
          "GitHub synchronization failed."
      );
    }

    if (Date.now() - startedAt > timeoutMs) {
      throw new Error(
        `Synchronization is taking longer than expected. Your job ID is ${job.job_id}. You can check its status again later.`
      );
    }

    await wait(2000);
  }
}
