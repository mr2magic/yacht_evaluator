import { useEffect, useState } from "react";
import { api, type Collection } from "../api";

interface DocumentRef {
  id: number;
  title: string;
  format: string;
  source_type: string;
  source_path: string;
}

interface SearchResult {
  text: string;
  score: number;
  chunk_index: number;
  document: DocumentRef;
}

const FMT_COLORS: Record<string, string> = {
  pdf: "#e04c3a",
  epub: "#9b59b6",
  docx: "#2980b9",
  txt: "#7f8c8d",
  md: "#27ae60",
  html: "#e67e22",
};

const S = {
  page: { padding: "1.5rem", maxWidth: 860, margin: "0 auto" } as React.CSSProperties,
  bar: { display: "flex", gap: 8, marginBottom: "1.5rem" } as React.CSSProperties,
  input: {
    flex: 1,
    padding: "0.55rem 0.8rem",
    borderRadius: 6,
    border: "1px solid #ccc",
    fontSize: 14,
  } as React.CSSProperties,
  select: {
    padding: "0.5rem",
    borderRadius: 6,
    border: "1px solid #ccc",
    fontSize: 13,
  } as React.CSSProperties,
  btn: {
    padding: "0.5rem 1.2rem",
    borderRadius: 6,
    border: "none",
    background: "#2d6ee8",
    color: "#fff",
    cursor: "pointer",
    fontSize: 14,
  } as React.CSSProperties,
  card: {
    background: "#fff",
    border: "1px solid #e0e6f0",
    borderRadius: 8,
    padding: "1rem 1.2rem",
    marginBottom: 10,
  } as React.CSSProperties,
  tag: (fmt: string): React.CSSProperties => ({
    background: FMT_COLORS[fmt] ?? "#95a5a6",
    color: "#fff",
    borderRadius: 4,
    padding: "1px 7px",
    fontSize: 11,
    marginRight: 8,
  }),
  score: (s: number): React.CSSProperties => ({
    color: s > 0.8 ? "#27ae60" : s > 0.5 ? "#e67e22" : "#95a5a6",
    fontWeight: 600,
    fontSize: 12,
  }),
};

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [collectionId, setCollectionId] = useState<number | "">("");
  const [collections, setCollections] = useState<Collection[]>([]);
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  useEffect(() => {
    api.collections.list().then(setCollections).catch(console.error);
  }, []);

  const handleSearch = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setSearched(true);
    try {
      const res = await fetch("/api/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: query.trim(),
          collection_id: collectionId || undefined,
          n_results: 20,
        }),
      });
      const data = await res.json();
      setResults(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={S.page}>
      <h2 style={{ marginTop: 0 }}>Semantic Search</h2>

      <div style={S.bar}>
        <input
          style={S.input}
          placeholder="Search across your documents… (e.g. 'fuel tank capacity' or 'Great Loop range')"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSearch()}
        />
        <select
          style={S.select}
          value={collectionId}
          onChange={(e) => setCollectionId(e.target.value ? Number(e.target.value) : "")}
        >
          <option value="">All collections</option>
          {collections.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <button style={S.btn} onClick={handleSearch} disabled={loading || !query.trim()}>
          {loading ? "Searching…" : "Search"}
        </button>
      </div>

      {searched && !loading && results.length === 0 && (
        <p style={{ color: "#999", textAlign: "center", marginTop: "3rem" }}>
          No results found. Try a different query or expand the collection scope.
        </p>
      )}

      {results.map((r, i) => (
        <div key={i} style={S.card}>
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8 }}>
            <div style={{ display: "flex", alignItems: "center" }}>
              <span style={S.tag(r.document.format)}>{r.document.format.toUpperCase()}</span>
              <strong style={{ fontSize: 13 }}>{r.document.title}</strong>
              <span style={{ fontSize: 11, color: "#aaa", marginLeft: 8 }}>
                chunk {r.chunk_index + 1}
              </span>
            </div>
            <span style={S.score(r.score)}>{(r.score * 100).toFixed(0)}% match</span>
          </div>
          <p style={{ margin: 0, fontSize: 13, color: "#444", lineHeight: 1.6 }}>
            {r.text.length > 400 ? r.text.slice(0, 400) + "…" : r.text}
          </p>
          {r.document.source_type === "url" && (
            <a
              href={r.document.source_path}
              target="_blank"
              rel="noreferrer"
              style={{ fontSize: 11, color: "#2d6ee8", marginTop: 6, display: "block" }}
            >
              {r.document.source_path}
            </a>
          )}
        </div>
      ))}
    </div>
  );
}
