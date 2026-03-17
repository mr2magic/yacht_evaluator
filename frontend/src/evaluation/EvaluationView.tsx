import { useEffect, useState } from "react";
import { api, type CriterionScore, type EvaluationResult, type Profile } from "../api";

export default function EvaluationView({ yachtId }: { yachtId: number }) {
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [profileId, setProfileId] = useState<number | null>(null);
  const [result, setResult] = useState<EvaluationResult | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.profiles
      .list()
      .then((ps) => {
        setProfiles(ps);
        if (ps.length > 0) setProfileId(ps[0].id);
      })
      .catch(console.error);
  }, []);

  // Load latest existing evaluation whenever yacht or profile changes
  useEffect(() => {
    if (!profileId) return;
    setResult(null);
    setError(null);
    api.evaluation.getLatest(yachtId, profileId).then(setResult).catch(() => {
      // 404 is expected when no evaluation exists yet — ignore
    });
  }, [yachtId, profileId]);

  async function runEvaluation() {
    if (!profileId) return;
    setRunning(true);
    setError(null);
    try {
      const res = await api.evaluation.run(yachtId, profileId);
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Evaluation failed");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div>
      {/* Controls */}
      <div style={{ display: "flex", gap: "0.8rem", alignItems: "center", marginBottom: "1.5rem" }}>
        <select
          value={profileId ?? ""}
          onChange={(e) => setProfileId(Number(e.target.value))}
          style={{
            padding: "0.5rem 0.7rem",
            borderRadius: 4,
            border: "1px solid #ccc",
            fontSize: 13,
          }}
        >
          {profiles.length === 0 && <option value="">No profiles yet</option>}
          {profiles.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <button
          onClick={runEvaluation}
          disabled={!profileId || running}
          style={{
            padding: "0.5rem 1.2rem",
            borderRadius: 4,
            border: "none",
            background: "#1a2940",
            color: "#fff",
            cursor: profileId && !running ? "pointer" : "not-allowed",
            opacity: profileId && !running ? 1 : 0.5,
            fontSize: 13,
          }}
        >
          {running ? "Evaluating…" : result ? "Re-run Evaluation" : "Run Evaluation"}
        </button>
      </div>

      {error && <div style={{ color: "#c0392b", fontSize: 13, marginBottom: "1rem" }}>{error}</div>}

      {running && (
        <div style={{ color: "#888", fontSize: 13 }}>
          Querying knowledge base and scoring each criterion with Claude… this may take a moment.
        </div>
      )}

      {result && !running && <EvaluationResults result={result} />}
    </div>
  );
}

function EvaluationResults({ result }: { result: EvaluationResult }) {
  const scoreColor =
    result.overall_score >= 7 ? "#27ae60" : result.overall_score >= 5 ? "#e67e22" : "#c0392b";

  return (
    <div>
      {/* Overall score */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "1.5rem",
          marginBottom: "1.5rem",
          padding: "1rem",
          background: "#fff",
          borderRadius: 8,
          border: "1px solid #e0e4ea",
        }}
      >
        <div style={{ textAlign: "center" }}>
          <div style={{ fontSize: 42, fontWeight: 800, color: scoreColor, lineHeight: 1 }}>
            {result.overall_score.toFixed(1)}
          </div>
          <div style={{ fontSize: 11, color: "#888", marginTop: 2 }}>out of 10</div>
        </div>
        <div style={{ flex: 1 }}>
          <div
            style={{ height: 10, background: "#e8eef4", borderRadius: 5, marginBottom: "0.7rem" }}
          >
            <div
              style={{
                height: "100%",
                width: `${result.overall_score * 10}%`,
                background: scoreColor,
                borderRadius: 5,
                transition: "width 0.5s",
              }}
            />
          </div>
          <p style={{ margin: 0, fontSize: 13, lineHeight: 1.55, color: "#333" }}>
            {result.summary}
          </p>
        </div>
      </div>

      {/* Criteria breakdown */}
      <h4 style={{ margin: "0 0 0.8rem", fontSize: 13, color: "#555" }}>Criteria Breakdown</h4>
      {result.criteria_scores.map((cs, i) => (
        <CriterionCard key={i} cs={cs} />
      ))}

      <div style={{ fontSize: 11, color: "#aaa", marginTop: "1rem" }}>
        Evaluated {new Date(result.created_at).toLocaleString()}
      </div>
    </div>
  );
}

function CriterionCard({ cs }: { cs: CriterionScore }) {
  const [open, setOpen] = useState(false);
  const color = cs.score >= 7 ? "#27ae60" : cs.score >= 5 ? "#e67e22" : "#c0392b";

  return (
    <div
      style={{
        marginBottom: "0.6rem",
        background: "#fff",
        border: "1px solid #e0e4ea",
        borderRadius: 6,
        overflow: "hidden",
      }}
    >
      <div
        onClick={() => setOpen((v) => !v)}
        style={{
          display: "flex",
          alignItems: "center",
          gap: "1rem",
          padding: "0.7rem 1rem",
          cursor: "pointer",
        }}
      >
        <span style={{ fontWeight: 700, fontSize: 18, color, minWidth: 36 }}>
          {cs.score.toFixed(1)}
        </span>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 13, fontWeight: 600, textTransform: "capitalize" }}>
            {cs.name}
          </div>
          <div style={{ height: 4, background: "#e8eef4", borderRadius: 2, marginTop: 4 }}>
            <div
              style={{
                height: "100%",
                width: `${cs.score * 10}%`,
                background: color,
                borderRadius: 2,
              }}
            />
          </div>
        </div>
        <span style={{ fontSize: 11, color: "#aaa" }}>
          weight {cs.weight.toFixed(2)} {open ? "▲" : "▼"}
        </span>
      </div>
      {open && (
        <div style={{ padding: "0 1rem 0.8rem", borderTop: "1px solid #f0f0f0" }}>
          <p style={{ margin: "0.5rem 0", fontSize: 13, color: "#444", lineHeight: 1.55 }}>
            {cs.reasoning}
          </p>
          {cs.citations.length > 0 && (
            <div style={{ marginTop: "0.5rem" }}>
              {cs.citations.map((c, i) => (
                <div
                  key={i}
                  style={{
                    fontSize: 11,
                    color: "#666",
                    padding: "0.3rem 0.5rem",
                    background: "#f8fafc",
                    borderRadius: 3,
                    marginBottom: 3,
                    borderLeft: "2px solid #2d6a9f",
                  }}
                >
                  doc #{c.doc_id ?? "?"} · chunk {c.chunk_index}: {c.text}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
