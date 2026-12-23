export type AgeGroup = "6-9" | "10-12" | "13-15" | "16+";

export interface ProfileInfo {
  id: string;
  title: string;
  display_name?: string;
  effective_name?: string;
  birth_date?: string;
  age_years?: number | null;
  thumbnail?: string;
  age_group: AgeGroup;
  is_active: number;
  created_at?: string;
}

export interface AgeGroupOption {
  id: AgeGroup;
  label: string;
}

export interface CategoryPack {
  name: string;
  icon: string;
  queries: string[];
}

export interface AuthStatus {
  configured: boolean;
  authenticated: boolean;
  client_secret_path: string;
  channel: ProfileInfo | null;
  profiles: ProfileInfo[];
  recommended_creators: string[];
  category_packs: CategoryPack[];
  age_groups: AgeGroupOption[];
}

export interface Pillar {
  id: number;
  name: string;
  query: string;
  description: string;
}

export interface Rule {
  id: number;
  rule_type: "keyword" | "channel";
  pattern: string;
  category: "toxic" | "growth";
  reason: string;
}

export interface Classification {
  label: "growth" | "neutral" | "toxic";
  score: number;
  reasons: string[];
}

export interface SubscriptionItem {
  subscription_id: string;
  channel_id: string;
  title: string;
  description: string;
  thumbnail: string;
  classification: Classification;
}

export interface VideoItem {
  video_id: string;
  title: string;
  description: string;
  channel_id: string;
  channel_title: string;
  published_at: string;
  thumbnail: string;
  duration_seconds: number;
  is_short: boolean;
  view_count: number;
  like_count: number;
  classification: Classification;
}

export interface DiscoveredChannel {
  channel_id: string;
  title: string;
  description: string;
  thumbnail: string;
  classification: Classification;
}

export interface AuditResponse {
  profile: ProfileInfo;
  summary: {
    subscriptions: { total: number; growth: number; neutral: number; toxic: number };
    liked_videos: { total: number; growth: number; neutral: number; toxic: number };
  };
  subscriptions: SubscriptionItem[];
  liked_videos: VideoItem[];
}

export interface ActionLog {
  id: number;
  created_at: string;
  action_type: string;
  target_id: string;
  target_title: string;
  details: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || "Error de conexión con la API");
  }
  return res.json();
}

export const api = {
  authStatus: () => request<AuthStatus>("/api/auth/status"),
  loginUrl: () => request<{ url: string }>("/api/auth/login-url"),
  logout: () => request<{ ok: boolean }>("/api/auth/logout", { method: "POST" }),

  activateProfile: (profileId: string) =>
    request<ProfileInfo>(`/api/profiles/${encodeURIComponent(profileId)}/activate`, {
      method: "POST",
    }),
  updateProfile: (
    profileId: string,
    data: { display_name?: string; birth_date?: string; age_group?: AgeGroup; apply_preset?: boolean }
  ) =>
    request<ProfileInfo>(`/api/profiles/${encodeURIComponent(profileId)}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  updateProfileAge: (profileId: string, age_group: AgeGroup, apply_preset: boolean) =>
    request<ProfileInfo>(`/api/profiles/${encodeURIComponent(profileId)}/age`, {
      method: "PATCH",
      body: JSON.stringify({ age_group, apply_preset }),
    }),

  listPillars: () => request<Pillar[]>("/api/pillars"),
  createPillar: (data: Omit<Pillar, "id">) =>
    request<Pillar>("/api/pillars", { method: "POST", body: JSON.stringify(data) }),
  deletePillar: (id: number) =>
    request<{ ok: boolean }>(`/api/pillars/${id}`, { method: "DELETE" }),

  listRules: () => request<Rule[]>("/api/rules"),
  createRule: (data: Omit<Rule, "id">) =>
    request<Rule>("/api/rules", { method: "POST", body: JSON.stringify(data) }),
  deleteRule: (id: number) =>
    request<{ ok: boolean }>(`/api/rules/${id}`, { method: "DELETE" }),

  audit: () => request<AuditResponse>("/api/audit"),
  discover: (query: string, format: "all" | "shorts" | "long", language = "es") =>
    request<{ items: VideoItem[]; effective_query: string; age_group: AgeGroup }>("/api/discover", {
      method: "POST",
      body: JSON.stringify({ query, format, language, max_results: 12 }),
    }),
  discoverIdeas: (format: "all" | "shorts" | "long", language = "es") =>
    request<{ items: VideoItem[]; age_group: AgeGroup }>(
      `/api/discover/ideas?fmt=${encodeURIComponent(format)}&language=${encodeURIComponent(language)}`,
      { method: "POST" }
    ),
  discoverCreators: (language = "es", packName = "", topic = "") => {
    const params = new URLSearchParams({ language });
    if (packName) params.set("pack_name", packName);
    if (topic) params.set("topic", topic);
    return request<{ items: DiscoveredChannel[]; queries: string[] }>(
      `/api/discover/creators?${params.toString()}`,
      { method: "POST" }
    );
  },

  rateVideo: (video_id: string, video_title: string, rating: "like" | "dislike" | "none") =>
    request<{ ok: boolean }>("/api/youtube/rate", {
      method: "POST",
      body: JSON.stringify({ video_id, video_title, rating }),
    }),

  subscribe: (channel_id: string, channel_title: string) =>
    request<{ ok: boolean }>("/api/youtube/subscribe", {
      method: "POST",
      body: JSON.stringify({ channel_id, channel_title }),
    }),

  unsubscribe: (subscription_id: string, title: string) =>
    request<{ ok: boolean }>(
      `/api/youtube/subscriptions/${encodeURIComponent(subscription_id)}?title=${encodeURIComponent(title)}`,
      { method: "DELETE" }
    ),

  addToPlaylist: (playlist_title: string, video_id: string, video_title: string) =>
    request<{ ok: boolean; playlist: { id: string; title: string } }>("/api/youtube/playlists/add", {
      method: "POST",
      body: JSON.stringify({ playlist_title, video_id, video_title, privacy_status: "unlisted" }),
    }),

  listActions: () => request<ActionLog[]>("/api/actions"),
};
