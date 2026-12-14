const BASE_URL = import.meta.env.VITE_API_URL || "";

/**
 * Send an HTTP request and throw the server's `detail` message on error.
 */
export async function request(path, options = {}) {
  const { headers, ...settings } = options;
  const response = await fetch(`${BASE_URL}${path}`, {
    credentials: "include",
    headers: {
      ...(settings.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...headers,
    },
    ...settings,
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    if (data && data.detail) {
      if (Array.isArray(data.detail)) {
        message = data.detail.map((item) => item.msg || String(item)).join("; ");
      } else {
        message = data.detail.message || String(data.detail);
      }
    }
    if (response.status === 401 && !path.startsWith("/api/auth/")) location.replace("/login");
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }

  return data;
}

export function createPlan(payload) {
  return request("/api/plans", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listPlans() {
  return request("/api/plans");
}

export function getPlan(planId) {
  return request(`/api/plans/${planId}`);
}

export function submitQuiz(planId, week, answers) {
  return request(`/api/plans/${planId}/weeks/${week}/quiz`, {
    method: "POST",
    body: JSON.stringify({ answers }),
  });
}

export function adaptPlan(planId, payload) {
  return request(`/api/plans/${planId}/adapt`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getProgress(planId) {
  return request(`/api/plans/${planId}/progress`);
}

export function deletePlan(planId) {
  return request(`/api/plans/${planId}`, {
    method: "DELETE",
  });
}
