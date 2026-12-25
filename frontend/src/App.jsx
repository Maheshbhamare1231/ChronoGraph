import { useState, useEffect } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [question, setQuestion] = useState("");

  // Load saved conversations and migrate Day 9 data
  const [chats, setChats] = useState(() => {
    try {
      const savedChats = localStorage.getItem("chronograph_chats");

      if (savedChats) {
        const parsedChats = JSON.parse(savedChats);
        return Array.isArray(parsedChats) ? parsedChats : [];
      }

      const oldMessages = localStorage.getItem("chronograph_messages");
      const parsedMessages = oldMessages ? JSON.parse(oldMessages) : [];

      if (Array.isArray(parsedMessages) && parsedMessages.length > 0) {
        const firstQuestion = parsedMessages.find(
          (message) => message.type === "user"
        )?.text;

        return [
          {
            id: `chat-${Date.now()}`,
            title: firstQuestion?.slice(0, 40) || "Previous conversation",
            messages: parsedMessages,
            updatedAt: Date.now(),
          },
        ];
      }

      return [];
    } catch (error) {
      console.error("Unable to load saved conversations:", error);
      return [];
    }
  });

  const [activeChatId, setActiveChatId] = useState(() => {
    try {
      return localStorage.getItem("chronograph_active_chat");
    } catch (error) {
      console.error("Unable to load active conversation:", error);
      return null;
    }
  });

  // Day 11: search and rename
  const [chatSearch, setChatSearch] = useState("");
  const [editingChatId, setEditingChatId] = useState(null);
  const [editingTitle, setEditingTitle] = useState("");

  const activeChat = chats.find((chat) => chat.id === activeChatId);
  const messages = activeChat?.messages || [];

  const filteredChats = chats.filter((chat) =>
    (chat.title || "New Chat")
      .toLowerCase()
      .includes(chatSearch.trim().toLowerCase())
  );

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [backendStatus, setBackendStatus] = useState("Checking...");

  const [commits, setCommits] = useState([]);
  const [commitsLoading, setCommitsLoading] = useState(true);
  const [commitsError, setCommitsError] = useState("");

  const [sidebarOpen, setSidebarOpen] = useState(false);

  // Save conversations
  useEffect(() => {
    try {
      localStorage.setItem("chronograph_chats", JSON.stringify(chats));
      localStorage.removeItem("chronograph_messages");
    } catch (error) {
      console.error("Unable to save conversations:", error);
    }
  }, [chats]);

  // Save active conversation
  useEffect(() => {
    try {
      if (activeChatId && chats.some((chat) => chat.id === activeChatId)) {
        localStorage.setItem("chronograph_active_chat", activeChatId);
      } else if (chats.length > 0) {
        setActiveChatId(chats[0].id);
      } else {
        localStorage.removeItem("chronograph_active_chat");
      }
    } catch (error) {
      console.error("Unable to save active conversation:", error);
    }
  }, [activeChatId, chats]);

  // Check backend
  useEffect(() => {
    const checkBackend = async () => {
      try {
        const response = await fetch(`${API_URL}/health`);

        if (!response.ok) {
          throw new Error("Backend unavailable");
        }

        setBackendStatus("Connected");
      } catch {
        setBackendStatus("Disconnected");
      }
    };

    checkBackend();
  }, []);

  // Fetch GitHub commits
  useEffect(() => {
    const fetchCommits = async () => {
      try {
        setCommitsLoading(true);
        setCommitsError("");

        const response = await fetch(`${API_URL}/api/github/commits`);

        if (!response.ok) {
          throw new Error(`GitHub API Error: ${response.status}`);
        }

        const data = await response.json();

        setCommits(Array.isArray(data.commits) ? data.commits : []);
      } catch (err) {
        console.error("GitHub commits error:", err);
        setCommitsError("Unable to load GitHub commit history.");
      } finally {
        setCommitsLoading(false);
      }
    };

    fetchCommits();
  }, []);

  // Format date
  const formatDate = (date) => {
    const parsedDate = new Date(date);

    if (Number.isNaN(parsedDate.getTime())) {
      return date || "Unknown date";
    }

    return parsedDate.toLocaleString();
  };

  // Update conversation messages
  const updateChatMessages = (chatId, update) => {
    setChats((previousChats) =>
      previousChats.map((chat) => {
        if (chat.id !== chatId) return chat;

        const nextMessages =
          typeof update === "function" ? update(chat.messages) : update;

        const firstQuestion = nextMessages.find(
          (message) => message.type === "user"
        )?.text;

        return {
          ...chat,
          messages: nextMessages,
          title:
            chat.title === "New Chat" && firstQuestion
              ? firstQuestion.slice(0, 40)
              : chat.title,
          updatedAt: Date.now(),
        };
      })
    );
  };

  // Ask question
  const askQuestion = async (e) => {
    e.preventDefault();

    if (!question.trim() || loading) return;

    const currentQuestion = question.trim();
    let currentChatId = activeChat?.id;

    if (!currentChatId) {
      currentChatId = `chat-${Date.now()}-${Math.random()
        .toString(36)
        .slice(2, 8)}`;

      setChats((previousChats) => [
        {
          id: currentChatId,
          title: currentQuestion.slice(0, 40),
          messages: [],
          updatedAt: Date.now(),
        },
        ...previousChats,
      ]);

      setActiveChatId(currentChatId);
    }

    setQuestion("");
    setError("");
    setLoading(true);

    updateChatMessages(currentChatId, (previous) => [
      ...previous,
      {
        type: "user",
        text: currentQuestion,
      },
    ]);

    try {
      const response = await fetch(`${API_URL}/api/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          question: currentQuestion,
        }),
      });

      if (!response.ok) {
        throw new Error(`API Error: ${response.status}`);
      }

      const data = await response.json();

      updateChatMessages(currentChatId, (previous) => [
        ...previous,
        {
          type: "assistant",
          text: data.answer || "No answer received.",
          sources: Array.isArray(data.sources) ? data.sources : [],
        },
      ]);

      setBackendStatus("Connected");
    } catch (err) {
      console.error("Chat error:", err);

      setError(
        "Unable to connect to the backend. Check your FastAPI server and CORS settings."
      );

      setBackendStatus("Disconnected");
    } finally {
      setLoading(false);
    }
  };

  // New conversation
  const createNewChat = () => {
    if (loading) return;

    const newChat = {
      id: `chat-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      title: "New Chat",
      messages: [],
      updatedAt: Date.now(),
    };

    setChats((previousChats) => [newChat, ...previousChats]);
    setActiveChatId(newChat.id);
    setQuestion("");
    setError("");
    setSidebarOpen(false);
  };

  // Switch conversations
  const selectChat = (chatId) => {
    if (loading) return;

    setActiveChatId(chatId);
    setQuestion("");
    setError("");
    setSidebarOpen(false);
  };

  // Delete conversation
  const deleteChat = (event, chatId) => {
    event.stopPropagation();

    const confirmed = window.confirm(
      "Are you sure you want to delete this conversation?"
    );

    if (!confirmed) return;

    const remainingChats = chats.filter((chat) => chat.id !== chatId);
    setChats(remainingChats);

    if (activeChatId === chatId) {
      setActiveChatId(remainingChats[0]?.id || null);
    }
  };

  // Start renaming
  const startRenameChat = (event, chat) => {
    event.stopPropagation();
    setEditingChatId(chat.id);
    setEditingTitle(chat.title || "New Chat");
  };

  // Save renamed title
  const saveChatTitle = (event, chatId) => {
    event.preventDefault();
    event.stopPropagation();

    const nextTitle = editingTitle.trim();

    if (!nextTitle) return;

    setChats((previousChats) =>
      previousChats.map((chat) =>
        chat.id === chatId
          ? {
              ...chat,
              title: nextTitle,
              updatedAt: Date.now(),
            }
          : chat
      )
    );

    setEditingChatId(null);
    setEditingTitle("");
  };

  // Cancel renaming
  const cancelRenameChat = (event) => {
    event.preventDefault();
    event.stopPropagation();

    setEditingChatId(null);
    setEditingTitle("");
  };

  // Source icon
  const getSourceIcon = (platform) => {
    switch (platform?.toLowerCase()) {
      case "github":
        return "⌘";
      case "slack":
        return "#";
      case "jira":
        return "✓";
      default:
        return "◈";
    }
  };

  return (
    <div className="app">
      {/* MOBILE MENU */}
      <button
        className="menu-toggle"
        onClick={() => setSidebarOpen(!sidebarOpen)}
        aria-label="Toggle sidebar"
      >
        ☰
      </button>

      {/* SIDEBAR */}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <h2>◈ ChronoGraph</h2>

        <button className="new-chat" onClick={createNewChat}>
          + New Chat
        </button>

        <p className="side-heading">CHAT HISTORY</p>

        {/* DAY 11: SEARCH CONVERSATIONS */}
        <input
          type="search"
          className="chat-search"
          placeholder="Search conversations..."
          value={chatSearch}
          onChange={(event) => setChatSearch(event.target.value)}
          aria-label="Search conversations"
        />

        <div className="chat-history-list">
          {chats.length === 0 ? (
            <p className="chat-history-empty">
              No saved conversations yet.
            </p>
          ) : filteredChats.length === 0 ? (
            <p className="chat-history-empty">
              No matching conversations.
            </p>
          ) : (
            filteredChats.map((chat) => (
              <div
                className={`chat-item saved-chat-item ${
                  chat.id === activeChatId ? "active-chat" : ""
                }`}
                key={chat.id}
                onClick={() => selectChat(chat.id)}
                title={chat.title}
                role="button"
                tabIndex={0}
                onKeyDown={(event) => {
                  if (
                    (event.key === "Enter" || event.key === " ") &&
                    editingChatId !== chat.id
                  ) {
                    event.preventDefault();
                    selectChat(chat.id);
                  }
                }}
              >
                {editingChatId === chat.id ? (
                  <form
                    className="rename-chat-form"
                    onSubmit={(event) => saveChatTitle(event, chat.id)}
                    onClick={(event) => event.stopPropagation()}
                  >
                    <input
                      type="text"
                      className="rename-chat-input"
                      value={editingTitle}
                      onChange={(event) => setEditingTitle(event.target.value)}
                      maxLength={60}
                      autoFocus
                      aria-label="Conversation title"
                    />

                    <button
                      type="submit"
                      className="rename-chat-action"
                      disabled={!editingTitle.trim()}
                      title="Save title"
                    >
                      Save
                    </button>

                    <button
                      type="button"
                      className="rename-chat-action"
                      onClick={cancelRenameChat}
                      title="Cancel renaming"
                    >
                      Cancel
                    </button>
                  </form>
                ) : (
                  <>
                    <span className="saved-chat-title">
                      {chat.title || "New Chat"}
                    </span>

                    <button
                      type="button"
                      className="rename-chat"
                      aria-label={`Rename ${chat.title || "conversation"}`}
                      title="Rename conversation"
                      onClick={(event) => startRenameChat(event, chat)}
                      disabled={loading}
                    >
                      ✎
                    </button>

                    <button
                      type="button"
                      className="delete-chat"
                      aria-label={`Delete ${chat.title || "conversation"}`}
                      title="Delete conversation"
                      onClick={(event) => deleteChat(event, chat.id)}
                      disabled={loading}
                    >
                      ×
                    </button>
                  </>
                )}
              </div>
            ))
          )}
        </div>

        <p className="side-heading">WORKSPACE</p>

        <div
          className="chat-item active-chat"
          onClick={() => setSidebarOpen(false)}
        >
          Organizational History
        </div>

        <p className="side-heading">DATA SOURCES</p>

        <div className="chat-item">⌘ GitHub</div>
        <div className="chat-item"># Slack</div>
        <div className="chat-item">✓ Jira</div>

        <p className="side-heading">SYSTEM STATUS</p>

        <div className="chat-item">
          {backendStatus === "Connected"
            ? "🟢 Backend Connected"
            : backendStatus === "Checking..."
            ? "🟡 Checking Backend"
            : "🔴 Backend Disconnected"}
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <main className="main">
        {/* TOP BAR */}
        <header className="topbar">
          <h3>Organizational History Assistant</h3>
          <span>● {backendStatus}</span>
        </header>

        {/* WELCOME SECTION */}
        <section className="welcome">
          <h1>Welcome to ChronoGraph</h1>

          <p>
            Your organizational history assistant. Explore your organization's
            knowledge across GitHub, Slack and Jira.
          </p>
        </section>

        {/* GITHUB COMMIT HISTORY */}
        <section className="github-dashboard">
          <div className="github-header">
            <div>
              <span className="github-label">DEVELOPMENT ACTIVITY</span>
              <h2>GitHub Commit History</h2>
              <p>Track your project's development journey.</p>
            </div>

            <span className="github-connected">● Connected</span>
          </div>

          <div className="github-stats">
            <div className="github-stat">
              <span>Total Commits</span>
              <h2>{commits.length}</h2>
            </div>

            <div className="github-stat">
              <span>Repository</span>
              <h2>ChronoGraph</h2>
            </div>

            <div className="github-stat">
              <span>Data Source</span>
              <h2>GitHub API</h2>
            </div>
          </div>

          <div className="activity-heading">
            <h3>Recent Development Activity</h3>
            <span>Latest 20 commits</span>
          </div>

          {commitsLoading && <p>Loading commits...</p>}
          {commitsError && <p>{commitsError}</p>}

          {!commitsLoading && !commitsError && (
            <div className="github-commit-list">
              {commits.map((commit) => (
                <div className="github-commit-item" key={commit.sha}>
                  <div className="commit-indicator">✓</div>

                  <div className="commit-details">
                    <h4>{commit.message}</h4>
                    <p>Author: {commit.author}</p>
                    <small>{formatDate(commit.date)}</small>

                    <p>
                      Commit ID:{" "}
                      <code>{commit.sha.substring(0, 7)}</code>
                    </p>

                    <a
                      href={commit.url}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      View Commit on GitHub ↗
                    </a>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* CHAT AREA */}
        <section className="chat-area">
          {messages.length === 0 && !loading && (
            <div className="message assistant welcome-chat">
              <strong>◈ ChronoGraph AI</strong>

              <p>
                Hello! Welcome to ChronoGraph. Ask me anything about your
                organization, projects, discussions and development history.
              </p>

              <div className="suggested-questions">
                <span>Try asking:</span>

                <button
                  type="button"
                  onClick={() => setQuestion("What did we build on Day 7?")}
                >
                  What did we build on Day 7?
                </button>

                <button
                  type="button"
                  onClick={() =>
                    setQuestion("Show me the latest GitHub commits")
                  }
                >
                  Show latest GitHub commits
                </button>

                <button
                  type="button"
                  onClick={() =>
                    setQuestion("Explain the ChronoGraph project")
                  }
                >
                  Explain the ChronoGraph project
                </button>
              </div>
            </div>
          )}

          {/* CHAT MESSAGES */}
          {messages.map((message, index) => (
            <div
              className={`message ${
                message.type === "user" ? "user" : "assistant"
              }`}
              key={index}
            >
              <strong>
                {message.type === "user" ? "You" : "◈ ChronoGraph AI"}
              </strong>

              <p>{message.text}</p>

              {/* SOURCES */}
              {message.type === "assistant" &&
                message.sources?.length > 0 && (
                  <div className="sources">
                    <strong>Information Sources</strong>

                    {message.sources.map((source, index) => (
                      <a
                        className="source-item"
                        key={`${source.url || source.title}-${index}`}
                        href={source.url || undefined}
                        target={source.url ? "_blank" : undefined}
                        rel={
                          source.url ? "noopener noreferrer" : undefined
                        }
                        style={{
                          textDecoration: "none",
                          color: "inherit",
                          cursor: source.url ? "pointer" : "default",
                        }}
                      >
                        <span>
                          {getSourceIcon(source.platform)} {source.platform}
                        </span>

                        <small>
                          {source.title} · {formatDate(source.date)}
                        </small>
                      </a>
                    ))}
                  </div>
                )}
            </div>
          ))}

          {/* LOADING */}
          {loading && (
            <div className="message assistant">
              <strong>◈ ChronoGraph AI</strong>
              <p>Searching organizational history...</p>
              <div className="spinner"></div>
            </div>
          )}

          {/* ERROR */}
          {error && <div className="error">{error}</div>}
        </section>

        {/* INPUT AREA */}
        <form className="input-area" onSubmit={askQuestion}>
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask anything about your organization..."
            disabled={loading}
          />

          <button
            type="submit"
            disabled={loading || !question.trim()}
          >
            {loading ? "..." : "Ask →"}
          </button>
        </form>

        {/* VISUALIZATION SECTION */}
        <section className="visuals">
          {/* TIMELINE */}
          <div className="visual-card">
            <h3>Organizational Timeline</h3>
            <p>Actual project development history from GitHub.</p>

            {commitsLoading ? (
              <p>Loading project timeline...</p>
            ) : commitsError ? (
              <p>{commitsError}</p>
            ) : commits.length > 0 ? (
              <div className="timeline">
                {commits.map((commit) => (
                  <div className="timeline-item" key={commit.sha}>
                    <div className="timeline-dot"></div>

                    <div>
                      <small>{formatDate(commit.date)}</small>
                      <h4>{commit.message}</h4>
                      <p>Author: {commit.author}</p>

                      <a
                        href={commit.url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        View Commit ↗
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p>No project history available.</p>
            )}
          </div>

          {/* KNOWLEDGE GRAPH */}
          <div className="visual-card graph-card">
            <h3>Knowledge Graph</h3>
            <p>Real relationships from your GitHub project.</p>

            {commitsLoading ? (
              <p>Loading project relationships...</p>
            ) : commitsError ? (
              <p>{commitsError}</p>
            ) : (
              <div className="graph">
                <div className="graph-node central">ChronoGraph</div>

                <div className="graph-branches">
                  <div className="graph-node github">
                    GitHub Repository
                  </div>
                </div>

                <div className="graph-branches">
                  {commits.map((commit) => (
                    <a
                      className="graph-node"
                      href={commit.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      key={commit.sha}
                      title={commit.message}
                    >
                      {commit.message.length > 25
                        ? commit.message.substring(0, 25) + "..."
                        : commit.message}
                    </a>
                  ))}
                </div>

                <div className="graph-legend">
                  <span>◈ Project</span>
                  <span>⌘ GitHub Repository</span>
                  <span>✓ Actual Commits: {commits.length}</span>
                </div>
              </div>
            )}
          </div>
        </section>

        {/* FOOTER */}
        <footer>
          ChronoGraph © 2026 | Organizational History Assistant
        </footer>
      </main>
    </div>
  );
}

export default App;