import { useEffect, useState } from "react";
import {
  ActionLog,
  AgeGroup,
  api,
  AuditResponse,
  AuthStatus,
  DiscoveredChannel,
  Pillar,
  Rule,
  VideoItem,
} from "./api";

type Tab = "audit" | "discover" | "rules" | "logs";

function formatDuration(sec: number): string {
  if (!sec) return "";
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

export default function App() {
  const [tab, setTab] = useState<Tab>("audit");
  const [auth, setAuth] = useState<AuthStatus | null>(null);
  const [audit, setAudit] = useState<AuditResponse | null>(null);
  const [pillars, setPillars] = useState<Pillar[]>([]);
  const [rules, setRules] = useState<Rule[]>([]);
  const [logs, setLogs] = useState<ActionLog[]>([]);
  const [discovered, setDiscovered] = useState<VideoItem[]>([]);
  const [freshCreators, setFreshCreators] = useState<DiscoveredChannel[]>([]);
  const [loadingCreators, setLoadingCreators] = useState(false);

  const [query, setQuery] = useState("divulgacion cientifica experimentos");
  const [format, setFormat] = useState<"all" | "shorts" | "long">("all");
  const [language, setLanguage] = useState("es");
  const [playlistTitle, setPlaylistTitle] = useState("🌱 Crecimiento y Curiosidad");

  const [newPillarName, setNewPillarName] = useState("");
  const [newPillarQuery, setNewPillarQuery] = useState("");
  const [newRuleType, setNewRuleType] = useState<"keyword" | "channel">("keyword");
  const [newRulePattern, setNewRulePattern] = useState("");
  const [newRuleCategory, setNewRuleCategory] = useState<"toxic" | "growth">("toxic");
  const [newRuleReason, setNewRuleReason] = useState("");

  const [loading, setLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [selectedPack, setSelectedPack] = useState<string | null>(null);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [likedIds, setLikedIds] = useState<Set<string>>(new Set());
  const [subscribedIds, setSubscribedIds] = useState<Set<string>>(new Set());
  const [playlistedIds, setPlaylistedIds] = useState<Set<string>>(new Set());
  const [editingProfile, setEditingProfile] = useState(false);
  const [editName, setEditName] = useState("");
  const [editBirthDate, setEditBirthDate] = useState("");
  const [editAgeGroup, setEditAgeGroup] = useState<AgeGroup>("13-15");
  const [editApplyPreset, setEditApplyPreset] = useState(true);

  const notify = (type: "success" | "error", text: string) => {
    setMessage({ type, text });
  };

  useEffect(() => {
    if (!message) return;
    const timer = window.setTimeout(() => setMessage(null), 4500);
    return () => window.clearTimeout(timer);
  }, [message]);

  const loadAll = async () => {
    try {
      const [authData, pillarsData, rulesData, logsData] = await Promise.all([
        api.authStatus(),
        api.listPillars(),
        api.listRules(),
        api.listActions(),
      ]);
      setAuth(authData);
      setPillars(pillarsData);
      setRules(rulesData);
      setLogs(logsData);
      if (pillarsData.length > 0) {
        setQuery(pillarsData[0].query);
      }
      if (authData.authenticated) {
        if (authData.channel) {
          setEditName(authData.channel.display_name || "");
          setEditBirthDate(authData.channel.birth_date || "");
          setEditAgeGroup(authData.channel.age_group);
        }
        const auditData = await api.audit();
        setAudit(auditData);
        setSubscribedIds(new Set(auditData.subscriptions.map((s) => s.channel_id)));
        setLikedIds(new Set(auditData.liked_videos.map((v) => v.video_id)));
      } else {
        setAudit(null);
      }
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error cargando datos");
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleConnect = async () => {
    try {
      const { url } = await api.loginUrl();
      window.location.href = url;
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "No se pudo iniciar OAuth");
    }
  };

  const handleSwitchProfile = async (profileId: string) => {
    try {
      await api.activateProfile(profileId);
      setDiscovered([]);
      setFreshCreators([]);
      await loadAll();
      notify("success", "Perfil activo cambiado.");
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error cambiando de perfil");
    }
  };

  const handleAgeChange = async (ageGroup: AgeGroup, applyPreset: boolean) => {
    if (!auth?.channel) return;
    try {
      await api.updateProfileAge(auth.channel.id, ageGroup, applyPreset);
      await loadAll();
      notify(
        "success",
        applyPreset
          ? `Edad ajustada a ${ageGroup} y pilares/reglas actualizados al preset.`
          : `Edad del perfil ajustada a ${ageGroup}.`
      );
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error actualizando edad");
    }
  };

  const deriveAgeGroup = (birthDateStr: string): AgeGroup | null => {
    if (!birthDateStr) return null;
    const parts = birthDateStr.split("-").map(Number);
    if (parts.length !== 3 || parts.some(Number.isNaN)) return null;
    const [y, m, d] = parts;
    const now = new Date();
    let years = now.getFullYear() - y;
    if (now.getMonth() + 1 < m || (now.getMonth() + 1 === m && now.getDate() < d)) {
      years -= 1;
    }
    if (years <= 9) return "6-9";
    if (years <= 12) return "10-12";
    if (years <= 15) return "13-15";
    return "16+";
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!auth?.channel) return;
    try {
      const updated = await api.updateProfile(auth.channel.id, {
        display_name: editName,
        birth_date: editBirthDate,
        age_group: editAgeGroup,
        apply_preset: editApplyPreset,
      });
      setEditingProfile(false);
      await loadAll();
      notify(
        "success",
        `Perfil actualizado: ${updated.effective_name || updated.title}` +
          (updated.age_years != null
            ? ` (${updated.age_years} años · franja ${updated.age_group})`
            : ` (franja ${updated.age_group})`)
      );
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error guardando perfil");
    }
  };

  const handleLogout = async () => {
    await api.logout();
    setAudit(null);
    setDiscovered([]);
    await loadAll();
    notify("success", "Perfil desconectado.");
  };

  const handleDiscover = async (overrideQuery?: string) => {
    const q = (overrideQuery ?? query).trim();
    if (!q) return;
    setLoading(true);
    setHasSearched(true);
    setMessage(null);
    try {
      const res = await api.discover(q, format, language);
      setDiscovered(res.items);
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error buscando vídeos");
    } finally {
      setLoading(false);
    }
  };

  const handleDiscoverIdeas = async () => {
    setLoading(true);
    setHasSearched(true);
    setMessage(null);
    try {
      const res = await api.discoverIdeas(format, language);
      setDiscovered(res.items);
      notify("success", `Cargadas ${res.items.length} ideas curadas para la franja ${res.age_group}.`);
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error cargando ideas");
    } finally {
      setLoading(false);
    }
  };

  const handleDiscoverCreators = async () => {
    setLoadingCreators(true);
    setMessage(null);
    try {
      const res = await api.discoverCreators(language, selectedPack || "", query.trim());
      setFreshCreators(res.items);
      notify(
        "success",
        `Encontrados ${res.items.length} canales nuevos (${res.queries.join(", ")}).`
      );
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error buscando creadores nuevos");
    } finally {
      setLoadingCreators(false);
    }
  };

  const handleRate = async (videoId: string, title: string, rating: "like" | "dislike" | "none") => {
    const key = `rate:${videoId}`;
    setBusyAction(key);
    try {
      await api.rateVideo(videoId, title, rating);
      setLikedIds((prev) => {
        const next = new Set(prev);
        if (rating === "like") next.add(videoId);
        else next.delete(videoId);
        return next;
      });
      notify("success", rating === "like" ? `👍 Like sembrado en "${title}"` : `Like quitado de "${title}"`);
      setLogs(await api.listActions());
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error al valorar vídeo");
    } finally {
      setBusyAction(null);
    }
  };

  const handleSubscribe = async (channelId: string, channelTitle: string) => {
    const key = `sub:${channelId}`;
    setBusyAction(key);
    try {
      await api.subscribe(channelId, channelTitle);
      setSubscribedIds((prev) => new Set(prev).add(channelId));
      notify("success", `✅ Suscrito a "${channelTitle}"`);
      setLogs(await api.listActions());
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error al suscribir");
    } finally {
      setBusyAction(null);
    }
  };

  const handleUnsubscribe = async (subId: string, title: string) => {
    setBusyAction(`unsub:${subId}`);
    try {
      await api.unsubscribe(subId, title);
      notify("success", `Desuscrito de "${title}"`);
      const auditData = await api.audit();
      setAudit(auditData);
      setSubscribedIds(new Set(auditData.subscriptions.map((s) => s.channel_id)));
      setLogs(await api.listActions());
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error al desuscribir");
    } finally {
      setBusyAction(null);
    }
  };

  const handleAddToPlaylist = async (videoId: string, title: string) => {
    const key = `pl:${videoId}`;
    setBusyAction(key);
    try {
      const res = await api.addToPlaylist(playlistTitle, videoId, title);
      setPlaylistedIds((prev) => new Set(prev).add(videoId));
      notify("success", `📋 Añadido a "${res.playlist.title}"`);
      setLogs(await api.listActions());
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error al añadir a playlist");
    } finally {
      setBusyAction(null);
    }
  };

  const handleAddPillar = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPillarName.trim() || !newPillarQuery.trim()) return;
    try {
      await api.createPillar({ name: newPillarName, query: newPillarQuery, description: "" });
      setNewPillarName("");
      setNewPillarQuery("");
      setPillars(await api.listPillars());
      notify("success", "Pilar añadido a este perfil");
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error añadiendo pilar");
    }
  };

  const handleAddRule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newRulePattern.trim()) return;
    try {
      await api.createRule({
        rule_type: newRuleType,
        pattern: newRulePattern,
        category: newRuleCategory,
        reason: newRuleReason,
      });
      setNewRulePattern("");
      setNewRuleReason("");
      setRules(await api.listRules());
      notify("success", "Regla añadida a este perfil");
    } catch (err) {
      notify("error", err instanceof Error ? err.message : "Error añadiendo regla");
    }
  };

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>YouTube Curator</h1>
          <p className="subtitle">
            Audita y orienta cada perfil de YouTube según su edad hacia contenido con propósito
          </p>
        </div>

        <div className="profile-pill">
          {auth?.authenticated && auth.channel ? (
            <>
              {auth.channel.thumbnail && <img src={auth.channel.thumbnail} alt={auth.channel.title} />}
              {auth.profiles.length > 1 ? (
                <select
                  aria-label="Perfil activo"
                  value={auth.channel.id}
                  onChange={(e) => handleSwitchProfile(e.target.value)}
                >
                  {auth.profiles.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.effective_name || p.title} (
                      {p.age_years != null ? `${p.age_years} años` : p.age_group})
                    </option>
                  ))}
                </select>
              ) : (
                <span>
                  <strong>{auth.channel.effective_name || auth.channel.title}</strong>{" "}
                  <span className="badge growth">
                    {auth.channel.age_years != null
                      ? `${auth.channel.age_years} años · ${auth.channel.age_group}`
                      : auth.channel.age_group}
                  </span>
                </span>
              )}

              <button
                className="btn secondary small"
                onClick={() => setEditingProfile((prev) => !prev)}
              >
                ✏️ Editar perfil
              </button>

              <button className="btn small" onClick={handleConnect}>
                + Otro perfil
              </button>

              <button className="btn danger small" onClick={handleLogout}>
                Salir
              </button>
            </>
          ) : (
            <button className="btn" onClick={handleConnect} disabled={!auth?.configured}>
              Conectar perfil de YouTube
            </button>
          )}
        </div>
      </header>

      {editingProfile && auth?.channel && (
        <form className="card" onSubmit={handleSaveProfile}>
          <h3>
            Configurar perfil ({auth.channel.title})
          </h3>
          <div className="form-row">
            <input
              aria-label="Nombre del hijo"
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              placeholder="Nombre (ej. Lucas, Mateo...)"
            />
            <input
              aria-label="Fecha de nacimiento"
              type="date"
              value={editBirthDate}
              onChange={(e) => {
                const val = e.target.value;
                setEditBirthDate(val);
                const suggested = deriveAgeGroup(val);
                if (suggested) setEditAgeGroup(suggested);
              }}
            />
            <select
              aria-label="Rango de edad del perfil"
              value={editAgeGroup}
              onChange={(e) => setEditAgeGroup(e.target.value as AgeGroup)}
              title="Franja de contenido (se sugiere por la fecha, pero puedes ajustarla manualmente)"
            >
              {auth.age_groups.map((ag) => (
                <option key={ag.id} value={ag.id}>
                  {ag.label}
                </option>
              ))}
            </select>
          </div>
          <div className="form-row" style={{ alignItems: "center", marginBottom: 0 }}>
            <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: "0.9rem" }}>
              <input
                type="checkbox"
                style={{ flex: "none", minWidth: "auto" }}
                checked={editApplyPreset}
                onChange={(e) => setEditApplyPreset(e.target.checked)}
              />
              Aplicar pilares y reglas recomendados para su edad al guardar
            </label>
            <button className="btn" type="submit">
              Guardar perfil
            </button>
            <button
              className="btn secondary"
              type="button"
              onClick={() => setEditingProfile(false)}
            >
              Cancelar
            </button>
          </div>
        </form>
      )}

      {message && <div className={`banner ${message.type}`}>{message.text}</div>}

      {auth && !auth.configured && (
        <div className="banner">
          <strong>Falta configurar Google OAuth:</strong> coloca tu archivo{" "}
          <code>client_secret.json</code> en <code>{auth.client_secret_path}</code> y recarga esta
          página. Consulta el <code>README.md</code> para los pasos exactos.
        </div>
      )}

      <nav className="tabs">
        <button className={`tab ${tab === "audit" ? "active" : ""}`} onClick={() => setTab("audit")}>
          1. Auditoría del perfil
        </button>
        <button
          className={`tab ${tab === "discover" ? "active" : ""}`}
          onClick={() => setTab("discover")}
        >
          2. Descubrir y sembrar
        </button>
        <button className={`tab ${tab === "rules" ? "active" : ""}`} onClick={() => setTab("rules")}>
          3. Pilares y reglas
        </button>
        <button className={`tab ${tab === "logs" ? "active" : ""}`} onClick={() => setTab("logs")}>
          4. Historial ({logs.length})
        </button>
      </nav>

      {tab === "audit" && (
        <section>
          {!auth?.authenticated ? (
            <div className="card">
              <h3>Conecta un perfil de Chromecast TV</h3>
              <p className="subtitle">
                Al pulsar "Conectar perfil de YouTube", inicia sesión con tu cuenta de Google y
                selecciona el canal/perfil concreto que usan tus hijos en la tele. Puedes conectar
                varios y ajustar la edad de cada uno.
              </p>
            </div>
          ) : audit ? (
            <>
              <div className="kpi-grid">
                <div className="kpi">
                  <div className="kpi-label">Suscripciones totales</div>
                  <div className="kpi-value">{audit.summary.subscriptions.total}</div>
                </div>
                <div className="kpi">
                  <div className="kpi-label">Canales con propósito</div>
                  <div className="kpi-value" style={{ color: "var(--growth)" }}>
                    {audit.summary.subscriptions.growth}
                  </div>
                </div>
                <div className="kpi">
                  <div className="kpi-label">Alertas tóxicas (canales)</div>
                  <div className="kpi-value" style={{ color: "var(--toxic)" }}>
                    {audit.summary.subscriptions.toxic}
                  </div>
                </div>
                <div className="kpi">
                  <div className="kpi-label">Alertas en últimos Likes</div>
                  <div className="kpi-value" style={{ color: "var(--toxic)" }}>
                    {audit.summary.liked_videos.toxic}
                  </div>
                </div>
              </div>

              <div className="card">
                <h3>Suscripciones actuales</h3>
                {audit.subscriptions.length === 0 && <p className="subtitle">Sin suscripciones todavía.</p>}
                {audit.subscriptions.map((sub) => (
                  <div className="list-item" key={sub.subscription_id}>
                    <div className="list-left">
                      {sub.thumbnail && <img className="thumb" src={sub.thumbnail} alt={sub.title} />}
                      <div>
                        <strong>{sub.title}</strong>{" "}
                        <span className={`badge ${sub.classification.label}`}>
                          {sub.classification.label}
                        </span>
                        {sub.classification.reasons.length > 0 && (
                          <p className="reasons">{sub.classification.reasons.join(" · ")}</p>
                        )}
                      </div>
                    </div>
                    <button
                      className="btn danger small"
                      onClick={() => handleUnsubscribe(sub.subscription_id, sub.title)}
                    >
                      Desuscribir
                    </button>
                  </div>
                ))}
              </div>

              <div className="card">
                <h3>Últimos vídeos con Me gusta</h3>
                {audit.liked_videos.length === 0 && <p className="subtitle">Sin likes recientes.</p>}
                {audit.liked_videos.map((vid) => (
                  <div className="list-item" key={vid.video_id}>
                    <div className="list-left">
                      {vid.thumbnail && <img className="thumb" src={vid.thumbnail} alt={vid.title} />}
                      <div>
                        <a
                          className="video-title"
                          href={`https://www.youtube.com/watch?v=${vid.video_id}`}
                          target="_blank"
                          rel="noreferrer"
                        >
                          {vid.title}
                        </a>
                        <div className="video-meta">
                          <span>{vid.channel_title}</span>
                          <span className={`badge ${vid.classification.label}`}>
                            {vid.classification.label}
                          </span>
                          {vid.is_short && <span className="badge short">Short</span>}
                        </div>
                      </div>
                    </div>
                    <button
                      className="btn secondary small"
                      onClick={() => handleRate(vid.video_id, vid.title, "none")}
                    >
                      Quitar Like
                    </button>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="card">Cargando auditoría del perfil...</div>
          )}
        </section>
      )}

      {tab === "discover" && (
        <section>
          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 12 }}>
              <h3 style={{ margin: 0 }}>
                Descubrir vídeos y Shorts con propósito{" "}
                {auth?.channel && <span className="badge growth">Edad: {auth.channel.age_group}</span>}
              </h3>
              <button
                className="btn"
                onClick={handleDiscoverIdeas}
                disabled={loading || !auth?.authenticated}
              >
                ✨ Dame ideas para su edad
              </button>
            </div>

            <div className="discover-block">
              <p className="block-label">🎯 Pilares de este perfil</p>
              <div className="chip-row" style={{ marginBottom: 0 }}>
                {pillars.map((p) => (
                  <button
                    key={p.id}
                    className="chip pillar"
                    onClick={() => {
                      setSelectedPack(null);
                      setQuery(p.query);
                      handleDiscover(p.query);
                    }}
                  >
                    {p.name}
                  </button>
                ))}
              </div>
            </div>

            {auth?.category_packs && auth.category_packs.length > 0 && (
              <div className="discover-block">
                <p className="block-label">📂 Categorías por edad (pulsa una para desplegar búsquedas)</p>
                <div className="chip-row" style={{ marginBottom: selectedPack ? 8 : 0 }}>
                  {auth.category_packs.map((pack) => (
                    <button
                      key={pack.name}
                      className={`pack-btn ${selectedPack === pack.name ? "active" : ""}`}
                      onClick={() =>
                        setSelectedPack((prev) => (prev === pack.name ? null : pack.name))
                      }
                    >
                      <span>{pack.icon}</span>
                      <span>{pack.name}</span>
                      <span style={{ opacity: 0.75, fontSize: "0.75rem" }}>
                        {selectedPack === pack.name ? "▴" : "▾"}
                      </span>
                    </button>
                  ))}
                </div>
                {selectedPack && (
                  <div className="subqueries-box">
                    <p className="block-label" style={{ marginBottom: 8, color: "var(--accent)" }}>
                      🔎 Búsquedas rápidas de “{selectedPack}”
                    </p>
                    <div className="chip-row" style={{ marginBottom: 0 }}>
                      {auth.category_packs
                        .find((p) => p.name === selectedPack)
                        ?.queries.map((q) => (
                          <button
                            key={q}
                            className="chip prompt"
                            onClick={() => {
                              setQuery(q);
                              handleDiscover(q);
                            }}
                          >
                            🔎 {q}
                          </button>
                        ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {auth?.recommended_creators && auth.recommended_creators.length > 0 && (
              <div className="discover-block">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
                  <p className="block-label" style={{ margin: 0 }}>
                    {freshCreators.length > 0
                      ? "🆕 Nuevos creadores descubiertos (aún no suscritos)"
                      : "🎬 Creadores recomendados para esta edad"}
                  </p>
                  <button
                    className="btn secondary small"
                    onClick={handleDiscoverCreators}
                    disabled={loadingCreators || !auth?.authenticated}
                  >
                    {loadingCreators
                      ? "Buscando canales..."
                      : selectedPack
                      ? `🔄 Buscar creadores de "${selectedPack}"`
                      : "🔄 Buscar creadores sobre este tema"}
                  </button>
                </div>
                <div className="chip-row" style={{ marginBottom: 0 }}>
                  {freshCreators.length > 0
                    ? freshCreators.map((ch) => (
                        <button
                          key={ch.channel_id}
                          className="chip creator"
                          title={ch.description || ch.title}
                          onClick={() => {
                            setQuery(ch.title);
                            handleDiscover(ch.title);
                          }}
                        >
                          🆕 {ch.title}
                        </button>
                      ))
                    : auth.recommended_creators.map((creator) => (
                        <button
                          key={creator}
                          className="chip creator"
                          onClick={() => {
                            setQuery(creator);
                            handleDiscover(creator);
                          }}
                        >
                          🎬 {creator}
                        </button>
                      ))}
                </div>
              </div>
            )}

            <div className="form-row">
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Tema o creador (ej. experimentos fisica, tactica futbol, QuantumFracture...)"
              />
              <select
                value={format}
                onChange={(e) => setFormat(e.target.value as "all" | "shorts" | "long")}
              >
                <option value="all">Todos los formatos</option>
                <option value="shorts">Solo Shorts (≤ 90s)</option>
                <option value="long">Vídeos largos (≥ 3 min)</option>
              </select>
              <select
                aria-label="Idioma de búsqueda"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
              >
                <option value="es">🇪🇸 Español</option>
                <option value="en">🇬🇧 Inglés (inmersión)</option>
                <option value="fr">🇫🇷 Francés</option>
                <option value="de">🇩🇪 Alemán</option>
                <option value="it">🇮🇹 Italiano</option>
                <option value="ja">🇯🇵 Japonés</option>
              </select>
              <input
                value={playlistTitle}
                onChange={(e) => setPlaylistTitle(e.target.value)}
                placeholder="Playlist destino"
                aria-label="Playlist destino"
              />
              <button
                className="btn"
                onClick={() => handleDiscover()}
                disabled={loading || !auth?.authenticated}
              >
                {loading ? "Buscando..." : "Buscar"}
              </button>
            </div>
          </div>

          {hasSearched && !loading && discovered.length === 0 && (
            <div className="card">
              <p className="subtitle">
                No han salido resultados con esa búsqueda. Prueba con 2–3 palabras más cortas, cambia
                el formato a <strong>Todos los formatos</strong> o pulsa{" "}
                <strong>✨ Dame ideas para su edad</strong>.
              </p>
            </div>
          )}

          <div className="video-grid">
            {discovered.map((vid) => (
              <article className="video-card" key={vid.video_id}>
                {vid.thumbnail && <img src={vid.thumbnail} alt={vid.title} />}
                <div className="video-body">
                  <a
                    className="video-title"
                    href={`https://www.youtube.com/watch?v=${vid.video_id}`}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {vid.title}
                  </a>
                  <div className="video-meta">
                    <span>{vid.channel_title}</span>
                    {vid.duration_seconds > 0 && <span>· {formatDuration(vid.duration_seconds)}</span>}
                    {vid.is_short && <span className="badge short">Short</span>}
                    <span className={`badge ${vid.classification.label}`}>
                      {vid.classification.label}
                    </span>
                  </div>
                  {vid.classification.reasons.length > 0 && (
                    <p className="reasons">{vid.classification.reasons.join(" · ")}</p>
                  )}
                  <div className="actions-row">
                    <button
                      className={`btn small ${likedIds.has(vid.video_id) ? "done" : ""}`}
                      disabled={busyAction === `rate:${vid.video_id}`}
                      onClick={() =>
                        handleRate(
                          vid.video_id,
                          vid.title,
                          likedIds.has(vid.video_id) ? "none" : "like"
                        )
                      }
                    >
                      {busyAction === `rate:${vid.video_id}`
                        ? "Guardando..."
                        : likedIds.has(vid.video_id)
                        ? "✅ Like sembrado"
                        : "👍 Sembrar Like"}
                    </button>
                    <button
                      className={`btn secondary small ${subscribedIds.has(vid.channel_id) ? "done" : ""}`}
                      disabled={busyAction === `sub:${vid.channel_id}` || subscribedIds.has(vid.channel_id)}
                      onClick={() => handleSubscribe(vid.channel_id, vid.channel_title)}
                    >
                      {busyAction === `sub:${vid.channel_id}`
                        ? "Suscribiendo..."
                        : subscribedIds.has(vid.channel_id)
                        ? "✅ Suscrito"
                        : "➕ Suscribir"}
                    </button>
                    <button
                      className={`btn secondary small ${playlistedIds.has(vid.video_id) ? "done" : ""}`}
                      disabled={busyAction === `pl:${vid.video_id}`}
                      onClick={() => handleAddToPlaylist(vid.video_id, vid.title)}
                    >
                      {busyAction === `pl:${vid.video_id}`
                        ? "Añadiendo..."
                        : playlistedIds.has(vid.video_id)
                        ? "✅ En playlist"
                        : "📋 A playlist"}
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {tab === "rules" && (
        <section>
          <div className="card">
            <h3>Pilares de crecimiento personal (de este perfil)</h3>
            <form className="form-row" onSubmit={handleAddPillar}>
              <input
                value={newPillarName}
                onChange={(e) => setNewPillarName(e.target.value)}
                placeholder="Nombre del pilar (ej. Ajedrez)"
              />
              <input
                value={newPillarQuery}
                onChange={(e) => setNewPillarQuery(e.target.value)}
                placeholder="Palabras de búsqueda (ej. ajedrez estrategia táctica)"
              />
              <button className="btn" type="submit">
                Añadir pilar
              </button>
            </form>
            {pillars.map((p) => (
              <div className="list-item" key={p.id}>
                <div>
                  <strong>{p.name}</strong>
                  <p className="reasons">{p.query}</p>
                </div>
                <button
                  className="btn danger small"
                  onClick={async () => {
                    await api.deletePillar(p.id);
                    setPillars(await api.listPillars());
                  }}
                >
                  Eliminar
                </button>
              </div>
            ))}
          </div>

          <div className="card">
            <h3>Reglas de filtrado (tóxico vs crecimiento)</h3>
            <form className="form-row" onSubmit={handleAddRule}>
              <select
                value={newRuleType}
                onChange={(e) => setNewRuleType(e.target.value as "keyword" | "channel")}
              >
                <option value="keyword">Palabra clave</option>
                <option value="channel">Nombre de canal</option>
              </select>
              <input
                value={newRulePattern}
                onChange={(e) => setNewRulePattern(e.target.value)}
                placeholder="Patrón (ej. brainrot, salseo...)"
              />
              <select
                value={newRuleCategory}
                onChange={(e) => setNewRuleCategory(e.target.value as "toxic" | "growth")}
              >
                <option value="toxic">Tóxico / evitar</option>
                <option value="growth">Crecimiento / potenciar</option>
              </select>
              <input
                value={newRuleReason}
                onChange={(e) => setNewRuleReason(e.target.value)}
                placeholder="Motivo (opcional)"
              />
              <button className="btn" type="submit">
                Añadir regla
              </button>
            </form>
            {rules.map((r) => (
              <div className="list-item" key={r.id}>
                <div>
                  <span className={`badge ${r.category}`}>{r.category}</span>{" "}
                  <strong>{r.pattern}</strong> <code>{r.rule_type}</code>
                  {r.reason && <span className="reasons"> — {r.reason}</span>}
                </div>
                <button
                  className="btn danger small"
                  onClick={async () => {
                    await api.deleteRule(r.id);
                    setRules(await api.listRules());
                  }}
                >
                  Eliminar
                </button>
              </div>
            ))}
          </div>
        </section>
      )}

      {tab === "logs" && (
        <section className="card">
          <h3>Historial de acciones aplicadas</h3>
          {logs.length === 0 && <p className="subtitle">Todavía no has ejecutado acciones.</p>}
          {logs.map((log) => (
            <div className="list-item" key={log.id}>
              <div>
                <code>{log.action_type}</code> <strong>{log.target_title}</strong>
                <p className="reasons">
                  {log.details} · {new Date(log.created_at).toLocaleString()}
                </p>
              </div>
            </div>
          ))}
        </section>
      )}

      {message && (
        <div className={`toast ${message.type}`} role="status" aria-live="polite">
          {message.text}
        </div>
      )}
    </div>
  );
}
