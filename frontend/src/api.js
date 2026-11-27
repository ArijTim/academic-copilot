// Toutes les communications avec le backend passent par ce fichier.
// Si l'adresse de l'API change, on ne modifie que VITE_API_URL dans .env.

const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
const TOKEN_KEY = "ac-admin-token";

// Code administrateur (si le backend en exige un pour importer/supprimer).
// Gardé dans le navigateur pour ne pas le retaper à chaque fois.
export const adminToken = {
  get: () => localStorage.getItem(TOKEN_KEY) || "",
  set: (value) => (value ? localStorage.setItem(TOKEN_KEY, value) : localStorage.removeItem(TOKEN_KEY)),
};

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, { admin = false, ...options } = {}) {
  const headers = { ...(options.headers || {}) };
  if (admin && adminToken.get()) headers["X-Admin-Token"] = adminToken.get();

  let res;
  try {
    res = await fetch(`${API_URL}${path}`, { ...options, headers });
  } catch {
    throw new ApiError("Impossible de joindre l'API. Le backend est-il lancé ?", 0);
  }
  if (res.status === 204) return null;
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    // FastAPI renvoie les erreurs dans « detail » (texte ou liste d'erreurs de validation).
    const detail = Array.isArray(body.detail) ? body.detail.map((d) => d.msg).join(" · ") : body.detail;
    throw new ApiError(detail || `Erreur ${res.status}`, res.status);
  }
  return body;
}

export const api = {
  health: () => request("/api/health"),
  prompts: () => request("/api/prompts"),
  documents: () => request("/api/documents"),
  deleteDocument: (id) => request(`/api/documents/${id}`, { method: "DELETE", admin: true }),
  uploadDocument: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/documents", { method: "POST", body: form, admin: true });
  },
  chat: ({ question, templateId, documentIds }) =>
    request("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        template_id: templateId,
        document_ids: documentIds?.length ? documentIds : null,
      }),
    }),
};
