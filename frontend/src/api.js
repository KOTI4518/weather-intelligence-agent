export async function createReport(location, question) {
  const response = await fetch("/api/v1/weather/report", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ location, question }),
  });
  const body = await response.json();
  if (!response.ok) {
    throw new Error(body.detail || "Weather report failed");
  }
  return body;
}

export async function recentRuns() {
  const response = await fetch("/api/v1/runs");
  if (!response.ok) {
    return [];
  }
  return response.json();
}
