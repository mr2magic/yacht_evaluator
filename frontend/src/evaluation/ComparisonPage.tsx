import { useEffect, useState } from "react";
import { api, type CompareEntry, type Profile } from "../api";

export default function ComparisonPage() {
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [profileId, setProfileId] = useState<number | null>(null);
  const [results, setResults] = useState<CompareEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.profiles
      .list()
      .then((ps) => {
        setProfiles(ps);
        if (ps.length > 0) {
          setProfileId(ps[0].id);
        }
      })
      .catch(console.error);
  }, []);

  async function loadComparison(id: number) {
    setLoading(true);
    setError(null);
    try {
      const data = await api.evaluation.compare(id);
      setResults(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (!profileId) return;
    void loadComparison(profileId);
  }, [profileId]);

  // Gather all unique criteria names for column headers
  const criteriaNames = Array.from(
    new Set(results.flatMap((r) => r.criteria_scores.map((cs) => cs.name)))
  );

  return (
    <div style={{ padding: "1.5rem", height: "100%", overflowY: "auto" }}>
      <div style={{ display: "flex", alignItems: "center", gap: "1rem", marginBottom: "1.5rem" }}>
        <h1 style={{ margin: 0, fontSize: "1.4rem" }}>Comparison</h1>
        <select
          value={profileId ?? ""}
          onChange={(e) => setProfileId(Number(e.target.value))}
          style={{
            padding: "0.4rem 0.6rem",
            borderRadius: 4,
            border: "1px solid #ccc",
            fontSize: 13,
          }}
        >
          {profiles.length === 0 && <option value="">No profiles</option>}
          {profiles.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
      </div>

      {error && <div style={{ color: "#c0392b", fontSize: 13 }}>{error}</div>}
      {loading && <div style={{ color: "#888", fontSize: 13 }}>Loading…</div>}

      {!loading && results.length === 0 && (
        <div style={{ color: "#888", fontSize: 13 }}>
          No evaluations yet for this profile. Go to a yacht's Evaluate tab to run one.
        </div>
      )}

      {!loading && results.length > 0 && (
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
            <thead>
              <tr style={{ background: "#1a2940", color: "#fff" }}>
                <th style={th}>Rank</th>
                <th style={th}>Yacht</th>
                <th style={{ ...th, textAlign: "center" }}>Score</th>
                {criteriaNames.map((n) => (
                  <th key={n} style={{ ...th, textAlign: "center", textTransform: "capitalize" }}>
                    {n}
                  </th>
                ))}
                <th style={th}>Summary</th>
              </tr>
            </thead>
            <tbody>
              {results.map((r, i) => {
                const scoreColor = r.score >= 7 ? "#27ae60" : r.score >= 5 ? "#e67e22" : "#c0392b";
                const scoreMap: Record<string, number> = {};
                for (const cs of r.criteria_scores) scoreMap[cs.name] = cs.score;

                return (
                  <tr key={r.yacht_id} style={{ background: i % 2 === 0 ? "#fff" : "#f8fafc" }}>
                    <td
                      style={{
                        ...td,
                        textAlign: "center",
                        fontWeight: 700,
                        color: i === 0 ? "#f39c12" : "#888",
                      }}
                    >
                      {i === 0 ? "🥇" : i === 1 ? "🥈" : i === 2 ? "🥉" : `#${i + 1}`}
                    </td>
                    <td style={{ ...td, fontWeight: 600 }}>{r.yacht_name}</td>
                    <td style={{ ...td, textAlign: "center" }}>
                      <span style={{ fontWeight: 700, fontSize: 16, color: scoreColor }}>
                        {r.score.toFixed(1)}
                      </span>
                      <div
                        style={{ height: 4, background: "#e8eef4", borderRadius: 2, marginTop: 3 }}
                      >
                        <div
                          style={{
                            height: "100%",
                            width: `${r.score * 10}%`,
                            background: scoreColor,
                            borderRadius: 2,
                          }}
                        />
                      </div>
                    </td>
                    {criteriaNames.map((n) => {
                      const s = scoreMap[n];
                      const c =
                        s !== undefined
                          ? s >= 7
                            ? "#27ae60"
                            : s >= 5
                              ? "#e67e22"
                              : "#c0392b"
                          : "#ccc";
                      return (
                        <td key={n} style={{ ...td, textAlign: "center" }}>
                          {s !== undefined ? (
                            <span style={{ color: c, fontWeight: 600 }}>{s.toFixed(1)}</span>
                          ) : (
                            <span style={{ color: "#ccc" }}>—</span>
                          )}
                        </td>
                      );
                    })}
                    <td style={{ ...td, maxWidth: 280, color: "#555", fontSize: 12 }}>
                      {r.summary ?? "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

const th: React.CSSProperties = {
  padding: "0.6rem 0.8rem",
  textAlign: "left",
  fontWeight: 600,
  fontSize: 12,
  whiteSpace: "nowrap",
};

const td: React.CSSProperties = {
  padding: "0.6rem 0.8rem",
  borderBottom: "1px solid #eee",
  verticalAlign: "top",
};
