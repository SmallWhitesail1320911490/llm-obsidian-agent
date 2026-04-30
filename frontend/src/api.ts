export type SettingsStatus = {
  ark_configured: boolean;
  obsidian_configured: boolean;
  obsidian_vault_path: string;
  ark_model: string;
  ark_base_url: string;
  managed_folder: string;
  chat_history_limit: number;
};

export type SettingsUpdate = {
  ark_api_key?: string;
  ark_base_url: string;
  ark_model: string;
  obsidian_vault_path: string;
  managed_folder: string;
  chat_history_limit: number;
};

export type SessionSummary = {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
};

export type Message = {
  id: number;
  session_id: number;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: string;
};

export type SessionDetail = SessionSummary & {
  messages: Message[];
};

export type ChatResponse = {
  session_id: number;
  answer: string;
  organize_job_id: number;
  distillation: DistillationDecision;
};

export type ChatStreamMeta = {
  session_id: number;
  organize_job_id: number;
  distillation: DistillationDecision;
};

export type DistillationDecision = {
  decision: 'skip' | 'save' | 'candidate';
  reason: string;
  confidence: number;
};

export type OrganizeJob = {
  id: number;
  session_id: number;
  user_message_id: number;
  assistant_message_id: number;
  status: 'pending' | 'running' | 'success' | 'failed' | 'skipped' | 'candidate';
  article_path: string | null;
  error: string | null;
  decision: 'skip' | 'save' | 'candidate';
  decision_reason: string;
  decision_confidence: number;
  created_at: string;
  updated_at: string;
};

export type OrganizeJobSummary = OrganizeJob & {
  session_title: string;
  user_preview: string;
};

export type KnowledgeArticle = {
  id: number;
  topic: string;
  path: string;
  exists: boolean;
  size: number;
  created_at: string;
  updated_at: string;
};

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed with ${response.status}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  getSettings: () => request<SettingsStatus>('/api/settings'),
  updateSettings: (payload: SettingsUpdate) =>
    request<SettingsStatus>('/api/settings', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  listSessions: () => request<SessionSummary[]>('/api/sessions'),
  getSession: (id: number) => request<SessionDetail>(`/api/sessions/${id}`),
  deleteSession: (id: number) => request<void>(`/api/sessions/${id}`, { method: 'DELETE' }),
  listJobs: () => request<OrganizeJobSummary[]>('/api/organize/jobs'),
  getJob: (id: number) => request<OrganizeJob>(`/api/organize/jobs/${id}`),
  saveJob: (id: number) => request<OrganizeJob>(`/api/organize/jobs/${id}/save`, { method: 'POST' }),
  skipJob: (id: number) => request<OrganizeJob>(`/api/organize/jobs/${id}/skip`, { method: 'POST' }),
  listKnowledgeArticles: () => request<KnowledgeArticle[]>('/api/knowledge/articles'),
  chat: (message: string, sessionId: number | null) =>
    request<ChatResponse>('/api/chat', {
      method: 'POST',
      body: JSON.stringify({ message, session_id: sessionId }),
    }),
  streamChat: (
    message: string,
    sessionId: number | null,
    handlers: {
      onDelta: (content: string) => void;
      onMeta: (meta: ChatStreamMeta) => void;
    },
  ) =>
    streamChat(message, sessionId, handlers),
};

async function streamChat(
  message: string,
  sessionId: number | null,
  handlers: {
    onDelta: (content: string) => void;
    onMeta: (meta: ChatStreamMeta) => void;
  },
): Promise<void> {
  const response = await fetch(`${API_BASE}/api/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!response.ok || !response.body) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed with ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split('\n\n');
    buffer = events.pop() ?? '';
    for (const event of events) {
      handleStreamEvent(event, handlers);
    }
  }
  if (buffer.trim()) {
    handleStreamEvent(buffer, handlers);
  }
}

function handleStreamEvent(
  raw: string,
  handlers: {
    onDelta: (content: string) => void;
    onMeta: (meta: ChatStreamMeta) => void;
  },
) {
  const lines = raw.split('\n');
  const event = lines.find((line) => line.startsWith('event: '))?.slice(7);
  const data = lines.find((line) => line.startsWith('data: '))?.slice(6);
  if (!event || data === undefined) return;
  const payload = JSON.parse(data);
  if (event === 'delta') {
    handlers.onDelta(String(payload.content ?? ''));
  } else if (event === 'meta') {
    handlers.onMeta(payload as ChatStreamMeta);
  } else if (event === 'error') {
    throw new Error(String(payload.message ?? '流式请求失败'));
  }
}
