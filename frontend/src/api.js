const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api";

export class ApiError extends Error {}

function messageForStatus(status) {
  if (status === 404 || status === 502 || status === 503 || status === 504) {
    return "The search server is waking up. Try again in a few seconds.";
  }
  if (status === 422) {
    return "That search couldn’t be processed. Try different words.";
  }
  return "The search server ran into a problem. Try again in a moment.";
}

async function post(path, body, signal) {
  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError("Couldn’t reach the search server. Check your connection and try again.");
  }
  if (!response.ok) {
    throw new ApiError(messageForStatus(response.status));
  }
  return response.json();
}

export function searchWeb(query, signal) {
  return post("/search/", { query, top_k: 10, mode: "web" }, signal);
}

export function searchEvidence(query, signal) {
  return post("/search/", { query, top_k: 10, mode: "evidence" }, signal);
}

export function synthesize(query, signal) {
  return post("/research/", { question: query, max_sources: 3 }, signal);
}
