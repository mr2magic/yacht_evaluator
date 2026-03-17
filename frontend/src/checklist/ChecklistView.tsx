import { useEffect, useState } from "react";
import { api, type ChecklistGroup } from "../api";

type ResponseValue = "pass" | "fail" | "na" | "note" | null;

interface ItemState {
  response: ResponseValue;
  notes: string;
  saving: boolean;
}

const RESPONSE_LABELS: Record<string, { label: string; color: string }> = {
  pass: { label: "Pass", color: "#27ae60" },
  fail: { label: "Fail", color: "#c0392b" },
  na: { label: "N/A", color: "#7f8c8d" },
  note: { label: "Note", color: "#e67e22" },
};

export default function ChecklistView({ yachtId }: { yachtId: number }) {
  const [groups, setGroups] = useState<ChecklistGroup[]>([]);
  const [itemStates, setItemStates] = useState<Record<number, ItemState>>({});
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    setLoading(true);
    Promise.all([api.checklist.groups(), api.checklist.responses(yachtId)])
      .then(([grps, responses]) => {
        setGroups(grps);
        const states: Record<number, ItemState> = {};
        for (const r of responses) {
          states[r.item_id] = {
            response: r.response as ResponseValue,
            notes: r.notes ?? "",
            saving: false,
          };
        }
        setItemStates(states);
        // Expand groups that have responses
        const respondedGroups = new Set<number>();
        for (const g of grps) {
          if (g.items.some((i) => states[i.id])) respondedGroups.add(g.id);
        }
        setExpanded(
          respondedGroups.size > 0 ? respondedGroups : new Set([grps[0]?.id].filter(Boolean))
        );
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [yachtId]);

  const totalItems = groups.reduce((s, g) => s + g.items.length, 0);
  const respondedItems = Object.keys(itemStates).length;
  const pct = totalItems > 0 ? Math.round((respondedItems / totalItems) * 100) : 0;

  async function setResponse(itemId: number, response: ResponseValue) {
    const prev = itemStates[itemId];
    setItemStates((s) => ({
      ...s,
      [itemId]: { ...(s[itemId] ?? { notes: "", saving: false }), response, saving: true },
    }));
    try {
      await api.checklist.putResponse(yachtId, itemId, response!, prev?.notes ?? null);
    } catch (e) {
      console.error(e);
    } finally {
      setItemStates((s) => ({ ...s, [itemId]: { ...s[itemId], saving: false } }));
    }
  }

  async function setNotes(itemId: number, notes: string) {
    setItemStates((s) => ({
      ...s,
      [itemId]: { ...(s[itemId] ?? { response: null, saving: false }), notes },
    }));
  }

  async function saveNotes(itemId: number) {
    const state = itemStates[itemId];
    if (!state?.response) return;
    setItemStates((s) => ({ ...s, [itemId]: { ...s[itemId], saving: true } }));
    try {
      await api.checklist.putResponse(yachtId, itemId, state.response!, state.notes || null);
    } catch (e) {
      console.error(e);
    } finally {
      setItemStates((s) => ({ ...s, [itemId]: { ...s[itemId], saving: false } }));
    }
  }

  function toggleGroup(id: number) {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  async function exportChecklist() {
    setExporting(true);
    try {
      const data = await api.checklist.export(yachtId);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `checklist-yacht-${yachtId}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } finally {
      setExporting(false);
    }
  }

  if (loading)
    return <div style={{ padding: "1rem", color: "#888", fontSize: 13 }}>Loading checklist…</div>;

  return (
    <div>
      {/* Progress bar */}
      <div style={{ marginBottom: "1.5rem" }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "0.4rem",
          }}
        >
          <span style={{ fontSize: 13, color: "#555" }}>
            {respondedItems} / {totalItems} items responded ({pct}%)
          </span>
          <button
            onClick={exportChecklist}
            disabled={exporting}
            style={{
              padding: "0.3rem 0.7rem",
              borderRadius: 4,
              border: "1px solid #ccc",
              background: "#fff",
              cursor: exporting ? "not-allowed" : "pointer",
              fontSize: 12,
              opacity: exporting ? 0.6 : 1,
            }}
          >
            {exporting ? "Exporting…" : "Export JSON"}
          </button>
        </div>
        <div style={{ height: 8, background: "#e8eef4", borderRadius: 4 }}>
          <div
            style={{
              height: "100%",
              width: `${pct}%`,
              background: pct === 100 ? "#27ae60" : "#2d6a9f",
              borderRadius: 4,
              transition: "width 0.3s",
            }}
          />
        </div>
      </div>

      {/* Groups accordion */}
      {groups.map((g) => {
        const groupResponded = g.items.filter((i) => itemStates[i.id]?.response).length;
        const isOpen = expanded.has(g.id);
        return (
          <div
            key={g.id}
            style={{
              marginBottom: "0.6rem",
              border: "1px solid #e0e4ea",
              borderRadius: 6,
              overflow: "hidden",
            }}
          >
            <div
              onClick={() => toggleGroup(g.id)}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                padding: "0.7rem 1rem",
                background: "#f8fafc",
                cursor: "pointer",
                userSelect: "none",
              }}
            >
              <strong style={{ fontSize: 13 }}>{g.name}</strong>
              <span style={{ fontSize: 12, color: "#888" }}>
                {groupResponded}/{g.items.length} {isOpen ? "▲" : "▼"}
              </span>
            </div>
            {isOpen && (
              <div>
                {g.items.map((item) => {
                  const state = itemStates[item.id];
                  return (
                    <div
                      key={item.id}
                      style={{
                        padding: "0.6rem 1rem",
                        borderTop: "1px solid #f0f0f0",
                        background: "#fff",
                      }}
                    >
                      <div style={{ display: "flex", gap: "0.5rem", alignItems: "flex-start" }}>
                        <span style={{ fontSize: 11, color: "#aaa", minWidth: 36, paddingTop: 2 }}>
                          #{item.item_number}
                        </span>
                        <div style={{ flex: 1 }}>
                          <div style={{ fontSize: 13, marginBottom: "0.4rem" }}>
                            {item.item_text}
                          </div>
                          <div
                            style={{
                              display: "flex",
                              gap: "0.3rem",
                              flexWrap: "wrap",
                              alignItems: "center",
                            }}
                          >
                            {(["pass", "fail", "na", "note"] as ResponseValue[]).map((val) => {
                              const meta = RESPONSE_LABELS[val!];
                              const selected = state?.response === val;
                              return (
                                <button
                                  key={val}
                                  onClick={() => setResponse(item.id, selected ? null : val)}
                                  disabled={state?.saving}
                                  style={{
                                    padding: "0.2rem 0.5rem",
                                    borderRadius: 3,
                                    border: `1px solid ${selected ? meta.color : "#ddd"}`,
                                    background: selected ? meta.color : "#fff",
                                    color: selected ? "#fff" : "#555",
                                    cursor: "pointer",
                                    fontSize: 11,
                                    fontWeight: selected ? 600 : 400,
                                  }}
                                >
                                  {meta.label}
                                </button>
                              );
                            })}
                            {state?.response === "note" && (
                              <input
                                value={state.notes}
                                onChange={(e) => setNotes(item.id, e.target.value)}
                                onBlur={() => saveNotes(item.id)}
                                placeholder="Add note…"
                                style={{
                                  fontSize: 12,
                                  padding: "0.2rem 0.4rem",
                                  border: "1px solid #ddd",
                                  borderRadius: 3,
                                  flex: 1,
                                  minWidth: 120,
                                }}
                              />
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
