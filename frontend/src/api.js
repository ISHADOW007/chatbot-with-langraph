const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8010/api";

async function parseResponse(response) {
  if (!response.ok) {
    let message = "Request failed.";
    try {
      const payload = await response.json();
      message = payload.detail ?? payload.message ?? message;
    } catch {
      message = await response.text();
    }
    throw new Error(message || "Request failed.");
  }

  return response.json();
}

export async function getThreads() {
  const response = await fetch(`${API_BASE_URL}/threads`);
  return parseResponse(response);
}

export async function createThread() {
  const response = await fetch(`${API_BASE_URL}/threads`, {
    method: "POST",
  });
  return parseResponse(response);
}

export async function getThread(threadId) {
  const response = await fetch(`${API_BASE_URL}/threads/${threadId}`);
  return parseResponse(response);
}

export async function sendMessage(threadId, message, userId) {
  const response = await fetch(`${API_BASE_URL}/threads/${threadId}/messages`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ message, user_id: userId }),
  });
  return parseResponse(response);
}

export async function uploadDocument(threadId, file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/threads/${threadId}/documents`, {
    method: "POST",
    body: formData,
  });
  return parseResponse(response);
}

export async function getUserMemories(userId) {
  const response = await fetch(`${API_BASE_URL}/users/${userId}/memories`);
  return parseResponse(response);
}
