const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const TOKEN_KEY = "researchmind_token";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

async function request(endpoint, options = {}) {
  const headers = {
    ...options.headers,
  };

  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    if (response.status === 401) {
      clearToken();
      if (window.location.pathname !== "/login" && window.location.pathname !== "/register") {
        window.location.href = "/login";
      }
    }
    const errorData = await response.json().catch(() => ({}));
    const message =
      typeof errorData.detail === "string"
        ? errorData.detail
        : Array.isArray(errorData.detail)
          ? errorData.detail.map((e) => e.msg).join(", ")
          : errorData.message || `API request failed: ${response.status}`;
    throw new Error(message);
  }

  return response.json();
}

export const api = {
  getRoot: () => request("/"),
  getHealth: () => request("/health"),

  registerUser: (data) =>
    request("/auth/register", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  loginUser: (data) =>
    request("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  getCurrentUser: () => request("/auth/me"),

  uploadDocument: (formData) =>
    request("/documents/upload", {
      method: "POST",
      body: formData,
    }),

  getDocuments: () => request("/documents"),

  getDocument: (id) => request(`/documents/${id}`),

  getDocumentChunks: (id) => request(`/documents/${id}/chunks`),

  indexDocument: (id) =>
    request(`/documents/${id}/index`, {
      method: "POST",
    }),

  getIndexStatus: (id) => request(`/documents/${id}/index/status`),

  askDocument: (id, question) =>
    request(`/documents/${id}/ask`, {
      method: "POST",
      body: JSON.stringify({ question }),
    }),

  searchDocument: (id, query) =>
    request(`/documents/${id}/search`, {
      method: "POST",
      body: JSON.stringify({ query }),
    }),

  getChatHistory: (id) => request(`/documents/${id}/chat-history`),

  getDocumentSources: (id) => request(`/documents/${id}/sources`),

  getChunkDetails: (documentId, chunkId) => request(`/documents/${documentId}/chunk/${chunkId}`),

  generateResearchReport: (id) =>
    request(`/documents/${id}/research-report`, {
      method: "POST",
    }),

  generateStudyNotes: (id) =>
    request(`/documents/${id}/study-notes`, {
      method: "POST",
    }),

  generateInterviewQuestions: (id) =>
    request(`/documents/${id}/interview-questions`, {
      method: "POST",
    }),

  getResearchHistory: (id) => request(`/documents/${id}/research-history`),

  multiSearchDocuments: (documentIds, query) =>
    request(`/documents/multi-search`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds, query }),
    }),

  multiAskDocuments: (documentIds, question) =>
    request(`/documents/multi-ask`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds, question }),
    }),

  compareDocuments: (documentIds) =>
    request(`/documents/compare`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds }),
    }),

  multiSummaryDocuments: (documentIds) =>
    request(`/documents/multi-summary`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds }),
    }),

  generatePPT: (documentIds, title, slideCount) =>
    request(`/outputs/generate-ppt`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds, title, slide_count: slideCount }),
    }),

  generateReport: (documentIds, title, format) =>
    request(`/outputs/generate-report`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds, title, format }),
    }),

  getGeneratedOutputs: () => request(`/outputs`),

  downloadOutput: async (outputId, fileName) => {
    const token = localStorage.getItem("researchmind_token");
    const response = await fetch(`${API_BASE_URL}/outputs/${outputId}/download`, {
      headers: {
        Authorization: `Bearer ${token}`
      }
    });
    if (!response.ok) throw new Error("Download failed");
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = fileName;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  },

  runAgentResearch: (documentIds, query) =>
    request(`/agents/research`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds, query }),
    }),

  runAgentReport: (documentIds, query) =>
    request(`/agents/report`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds, query }),
    }),

  runAgentPresentation: (documentIds, query) =>
    request(`/agents/presentation`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds, query }),
    }),

  runAgentNotes: (documentIds, query) =>
    request(`/agents/notes`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds, query }),
    }),

  runAgentQuestions: (documentIds, query) =>
    request(`/agents/questions`, {
      method: "POST",
      body: JSON.stringify({ document_ids: documentIds, query }),
    }),

  getAnalyticsDashboard: () => request(`/analytics/dashboard`),

  getActivityTimeline: () => request(`/analytics/timeline`),

  deleteDocument: (id) =>
    request(`/documents/${id}`, {
      method: "DELETE",
    }),

  renameDocument: (id, fileName) =>
    request(`/documents/${id}/rename`, {
      method: "PATCH",
      body: JSON.stringify({ file_name: fileName }),
    }),

  reindexDocument: (id) =>
    request(`/documents/${id}/reindex`, {
      method: "POST",
    }),

  downloadOriginalPDF: async (id, fileName) => {
    const token = localStorage.getItem("researchmind_token");
    const response = await fetch(`${API_BASE_URL}/documents/${id}/download`, {
      headers: {
        Authorization: `Bearer ${token}`
      }
    });
    if (!response.ok) throw new Error("PDF download failed");
    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = fileName;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  }
};

export default api;
