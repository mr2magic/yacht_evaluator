const BASE = "/api";

export interface Collection {
  id: number;
  name: string;
  description: string | null;
  created_at: string;
  document_count: number;
}

export interface Document {
  id: number;
  title: string;
  format: string;
  source_type: string;
  source_path: string;
  chunk_count: number;
  ingested_at: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || res.statusText);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export interface Citation {
  doc_id: number | null;
  chunk_index: number;
  text: string;
  score: number;
}

export interface ChatResponse {
  text: string;
  citations: Citation[];
  conversation_id: string;
}

export interface HistoryMessage {
  role: string;
  content: string;
}

export interface Yacht {
  id: number;
  name: string;
  make: string | null;
  model: string | null;
  year: number | null;
  asking_price: number | null;
  location: string | null;
  notes: string | null;
  created_at: string;
}

export interface YachtIn {
  name: string;
  make?: string | null;
  model?: string | null;
  year?: number | null;
  asking_price?: number | null;
  location?: string | null;
  notes?: string | null;
}

export interface Criterion {
  name: string;
  description?: string | null;
  weight: number;
}

export interface Profile {
  id: number;
  name: string;
  description: string | null;
  criteria: Criterion[];
  created_at: string;
}

export interface CriterionScore {
  name: string;
  score: number;
  reasoning: string;
  weight: number;
  citations: Array<{ doc_id: number | null; chunk_index: number; text: string }>;
}

export interface EvaluationResult {
  id: number;
  yacht_id: number;
  profile_id: number;
  overall_score: number;
  summary: string;
  criteria_scores: CriterionScore[];
  sources: Array<{ doc_id: number | null; chunk_index: number; text: string; score: number }>;
  created_at: string;
}

export interface CompareEntry {
  yacht_id: number;
  yacht_name: string;
  score: number;
  summary: string | null;
  criteria_scores: CriterionScore[];
  evaluated_at: string;
}

export interface ChecklistItem {
  id: number;
  item_number: number;
  item_text: string;
  active: boolean;
}

export interface ChecklistGroup {
  id: number;
  name: string;
  sort_order: number;
  description: string | null;
  items: ChecklistItem[];
}

export interface ChecklistResponse {
  id: number;
  yacht_id: number;
  item_id: number;
  response: string;
  notes: string | null;
  updated_at: string;
}

export interface ExportGroup {
  id: number;
  name: string;
  items: Array<{
    id: number;
    item_number: number;
    item_text: string;
    response: string | null;
    notes: string | null;
  }>;
}

export interface ChecklistExport {
  yacht_id: number;
  yacht_name: string;
  total_items: number;
  responded_items: number;
  groups: ExportGroup[];
}

export interface ProfileIn {
  name: string;
  description?: string | null;
  criteria: Criterion[];
}

export const api = {
  collections: {
    list: () => request<Collection[]>("/collections"),
    get: (id: number) => request<Collection>(`/collections/${id}`),
    create: (name: string, description?: string) =>
      request<Collection>("/collections", {
        method: "POST",
        body: JSON.stringify({ name, description }),
      }),
    update: (id: number, name: string, description?: string) =>
      request<Collection>(`/collections/${id}`, {
        method: "PUT",
        body: JSON.stringify({ name, description }),
      }),
    delete: (id: number) => request<void>(`/collections/${id}`, { method: "DELETE" }),
    documents: (id: number) => request<Document[]>(`/collections/${id}/documents`),
    removeDocument: (colId: number, docId: number) =>
      request<void>(`/collections/${colId}/documents/${docId}`, {
        method: "DELETE",
      }),
  },

  chat: {
    send: (message: string, collectionId?: number | null, conversationId?: string | null) =>
      request<ChatResponse>("/chat", {
        method: "POST",
        body: JSON.stringify({
          message,
          collection_id: collectionId ?? null,
          conversation_id: conversationId ?? null,
        }),
      }),
    history: (conversationId: string) =>
      request<HistoryMessage[]>(`/chat/${conversationId}/history`),
    clear: (conversationId: string) =>
      request<void>(`/chat/${conversationId}`, { method: "DELETE" }),
    summarize: (docId: number) =>
      request<{ document_id: number; summary: string }>(`/documents/${docId}/summarize`, {
        method: "POST",
      }),
  },

  yachts: {
    list: () => request<Yacht[]>("/yachts"),
    get: (id: number) => request<Yacht>(`/yachts/${id}`),
    create: (data: YachtIn) =>
      request<Yacht>("/yachts", { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: YachtIn) =>
      request<Yacht>(`/yachts/${id}`, { method: "PUT", body: JSON.stringify(data) }),
    delete: (id: number) => request<void>(`/yachts/${id}`, { method: "DELETE" }),
    documents: (id: number) => request<Document[]>(`/yachts/${id}/documents`),
    linkDocument: (yachtId: number, documentId: number) =>
      request(`/yachts/${yachtId}/documents`, {
        method: "POST",
        body: JSON.stringify({ document_id: documentId }),
      }),
  },

  evaluation: {
    getLatest: (yachtId: number, profileId: number) =>
      request<EvaluationResult>(`/evaluate/${yachtId}/profile/${profileId}`),
    run: (yachtId: number, profileId: number) =>
      request<EvaluationResult>(`/evaluate/${yachtId}/profile/${profileId}`, { method: "POST" }),
    compare: (profileId: number) =>
      request<CompareEntry[]>(`/evaluate/compare?profile_id=${profileId}`),
  },

  checklist: {
    groups: () => request<ChecklistGroup[]>("/checklist/groups"),
    responses: (yachtId: number) => request<ChecklistResponse[]>(`/checklists/${yachtId}`),
    putResponse: (yachtId: number, itemId: number, response: string, notes?: string | null) =>
      request<ChecklistResponse>(`/checklists/${yachtId}/items/${itemId}`, {
        method: "PUT",
        body: JSON.stringify({ response, notes: notes ?? null }),
      }),
    export: (yachtId: number) => request<ChecklistExport>(`/checklists/${yachtId}/export`),
  },

  profiles: {
    list: () => request<Profile[]>("/profiles"),
    get: (id: number) => request<Profile>(`/profiles/${id}`),
    create: (data: ProfileIn) =>
      request<Profile>("/profiles", { method: "POST", body: JSON.stringify(data) }),
    update: (id: number, data: ProfileIn) =>
      request<Profile>(`/profiles/${id}`, { method: "PUT", body: JSON.stringify(data) }),
    delete: (id: number) => request<void>(`/profiles/${id}`, { method: "DELETE" }),
  },

  ingest: {
    file: (file: File, collectionId: number): Promise<{ doc_id: number; status: string; chunk_count: number }> => {
      const form = new FormData();
      form.append("file", file);
      form.append("collection_id", String(collectionId));
      return fetch(`${BASE}/ingest/file`, { method: "POST", body: form }).then((r) => r.json());
    },
    url: (url: string, collectionId: number, title?: string) =>
      request("/ingest/url", {
        method: "POST",
        body: JSON.stringify({ url, collection_id: collectionId, title }),
      }),
  },
};
