
import { useState, useEffect } from "react";
import "./App.css";

const initialMessage = {
  role: "assistant",
  text: "Hello! I'm ChronoGraph. Ask me anything about your organization's history."
};

function App() {
  const [chats, setChats] = useState(() => {
  const savedChats = localStorage.getItem("chronograph-chats");

  return savedChats
    ? JSON.parse(savedChats)
    : [
        {
          id: 1,
          title: "Organizational History",
          messages: [initialMessage]
        },
        {
          id: 2,
          title: "Project Updates",
          messages: [initialMessage]
        },
        {
          id: 3,
          title: "Team Decisions",
          messages: [initialMessage]
        }
      ];
});

  const [activeChat, setActiveChat] = useState(1);
  useEffect(() => {
  localStorage.setItem(
    "chronograph-chats",
    JSON.stringify(chats)
  );
}, [chats]);
  const [question, setQuestion] = useState("");

  const currentChat = chats.find(chat => chat.id === activeChat);

  const newChat = () => {
    const newConversation = {
      id: Date.now(),
      title: "New Conversation",
      messages: [initialMessage]
    };

    setChats(prev => [newConversation, ...prev]);
    setActiveChat(newConversation.id);
    setQuestion("");
  };

  const openChat = (id) => {
    setActiveChat(id);
    setQuestion("");
  };

  const sendMessage = () => {
    if (!question.trim()) return;

    const userQuestion = question.trim();

    const answer = {
      role: "assistant",
      text: "The team started the ChronoGraph project to build an organizational history assistant.",
      sources: [
        {
          platform: "GitHub",
          title: "Project Initialization",
          date: "Dec 10, 2026"
        },
        {
          platform: "Slack",
          title: "ChronoGraph Discussion",
          date: "Dec 12, 2026"
        },
        {
          platform: "Jira",
          title: "Frontend Development Task",
          date: "Dec 14, 2026"
        }
      ]
    };

    setChats(prev =>
      prev.map(chat =>
        chat.id === activeChat
          ? {
              ...chat,
              title:
                chat.messages.length === 1
                  ? userQuestion.slice(0, 28)
                  : chat.title,
              messages: [
                ...chat.messages,
                { role: "user", text: userQuestion },
                answer
              ]
            }
          : chat
      )
    );

    setQuestion("");
  };

  return (
    <div className="app">
      <aside className="sidebar">
        <h2>◈ ChronoGraph</h2>

        <button className="new-chat" onClick={newChat}>
          + New Chat
        </button>

        <p className="side-heading">RECENT CHATS</p>

        {chats.map(chat => (
          <p
            key={chat.id}
            className={`chat-item ${
              activeChat === chat.id ? "active-chat" : ""
            }`}
            onClick={() => openChat(chat.id)}
          >
            {chat.title}
          </p>
        ))}
      </aside>

      <main className="main">
        <header className="topbar">
          <h3>ChronoGraph Assistant</h3>
          <span>● Demo Mode</span>
        </header>

        <section className="chat-area">
          <div className="welcome">
            <h1>Explore Your Organization's History</h1>
            <p>Ask questions across Slack, GitHub and Jira.</p>
          </div>

          {currentChat?.messages.map((message, index) => (
            <div
              key={index}
              className={`message ${message.role}`}
            >
              <strong>
                {message.role === "user" ? "You" : "ChronoGraph"}
              </strong>

              <p>{message.text}</p>

              {message.sources && (
                <div className="sources">
                  <strong>Sources</strong>

                  {message.sources.map((source, i) => (
                    <div className="source-item" key={i}>
                      <span>{source.platform}</span>
                      <span>{source.title}</span>
                      <small>{source.date}</small>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </section>

        <div className="input-area">
          <input
            value={question}
            onChange={e => setQuestion(e.target.value)}
            onKeyDown={e =>
              e.key === "Enter" && sendMessage()
            }
            placeholder="Ask about your organization's history..."
          />

          <button onClick={sendMessage}>Send ↑</button>
        </div>

        <section className="visuals">
          <div className="visual-card">
            <h3>◷ Organizational Timeline</h3>
            <p>Important events in project history</p>
            <p>December 10, 2026 — Project Initiated</p>
            <p>December 12, 2026 — Architecture Discussion</p>
            <p>December 14, 2026 — Frontend Development</p>
          </div>

          <div className="visual-card">
            <h3>◎ Knowledge Graph</h3>
            <p>Explore project relationships</p>
            <p>ChronoGraph → GitHub → Slack → Jira</p>
            <p>Developers → Frontend</p>
          </div>
        </section>
      </main>
    </div>
  );
}

export default App;
