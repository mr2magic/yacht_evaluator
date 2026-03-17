import { useState } from "react";
import ChatPage from "./chat/ChatPage";
import CollectionsPage from "./collections/CollectionsPage";
import ComparisonPage from "./evaluation/ComparisonPage";
import ProfilesPage from "./profiles/ProfilesPage";
import SearchPage from "./search/SearchPage";
import YachtsPage from "./yachts/YachtsPage";

type NavItem = "collections" | "yachts" | "profiles" | "search" | "chat" | "compare";

const NAV_ITEMS: { id: NavItem; label: string }[] = [
  { id: "collections", label: "Collections" },
  { id: "yachts", label: "Yachts" },
  { id: "profiles", label: "Profiles" },
  { id: "search", label: "Search" },
  { id: "chat", label: "Chat" },
  { id: "compare", label: "Compare" },
];

function PageContent({ active }: { active: NavItem }) {
  if (active === "collections") return <CollectionsPage />;
  if (active === "search") return <SearchPage />;
  if (active === "chat") return <ChatPage />;
  if (active === "yachts") return <YachtsPage />;
  if (active === "profiles") return <ProfilesPage />;
  if (active === "compare") return <ComparisonPage />;
  return null;
}

export default function App() {
  const [active, setActive] = useState<NavItem>("collections");

  return (
    <div style={{ display: "flex", height: "100vh", fontFamily: "sans-serif" }}>
      <nav
        style={{ width: 180, background: "#1a2940", color: "#fff", padding: "1rem", flexShrink: 0 }}
      >
        <h2
          style={{ margin: "0 0 1.5rem", fontSize: "0.9rem", color: "#7eb8d4", letterSpacing: 1 }}
        >
          YACHT ADVISOR
        </h2>
        {NAV_ITEMS.map((item) => (
          <div
            key={item.id}
            onClick={() => setActive(item.id)}
            style={{
              padding: "0.6rem 0.8rem",
              borderRadius: 4,
              cursor: "pointer",
              marginBottom: 4,
              fontSize: 14,
              background: active === item.id ? "#2d4a6b" : "transparent",
              color: active === item.id ? "#fff" : "#aac",
            }}
          >
            {item.label}
          </div>
        ))}
      </nav>
      <main
        style={{
          flex: 1,
          background: "#f5f7fa",
          overflow: "hidden",
          display: "flex",
          flexDirection: "column",
        }}
      >
        <PageContent active={active} />
      </main>
    </div>
  );
}
