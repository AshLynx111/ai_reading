import React, { useEffect, useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

async function apiGet(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

async function apiPost(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

function TabButton({ active, onClick, children }) {
  return (
    <button className={active ? "tab active" : "tab"} onClick={onClick} type="button">
      {children}
    </button>
  );
}

function CitationList({ citations }) {
  if (!citations || citations.length === 0) return null;
  return (
    <div className="citations">
      <div className="citationsTitle">引用原文</div>
      {citations.map((c, idx) => (
        <div key={idx} className="citation">
          <div className="citationMeta">章节: {c.chapterId}</div>
          <div className="citationText">{c.text}</div>
        </div>
      ))}
    </div>
  );
}

export default function App() {
  const [chapters, setChapters] = useState([]);
  const [currentId, setCurrentId] = useState(null);
  const [current, setCurrent] = useState(null);
  const [bookSummary, setBookSummary] = useState(null);
  const [tab, setTab] = useState("summary");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState("");

  const [quizScope, setQuizScope] = useState("chapter");
  const [quiz, setQuiz] = useState(null);
  const [showAnswers, setShowAnswers] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError("");
      try {
        const list = await apiGet("/api/chapters");
        if (cancelled) return;
        setChapters(list);
        const firstId = list.length ? list[0].id : null;
        setCurrentId(firstId);
      } catch (e) {
        if (cancelled) return;
        setError(String(e.message || e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (currentId == null) return;
    let cancelled = false;
    (async () => {
      setLoading(true);
      setError("");
      try {
        const detail = await apiGet(`/api/chapters/${currentId}`);
        if (cancelled) return;
        setCurrent(detail);
      } catch (e) {
        if (cancelled) return;
        setError(String(e.message || e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [currentId]);

  const currentSummary = useMemo(() => {
    if (!current) return "";
    const item = chapters.find((c) => c.id === current.id);
    return (item && item.summary) || current.summary || "";
  }, [chapters, current]);

  async function loadBookSummary() {
    if (bookSummary) return;
    setLoading(true);
    setError("");
    try {
      const res = await apiGet("/api/book/summary");
      setBookSummary(res);
    } catch (e) {
      setError(String(e.message || e));
    } finally {
      setLoading(false);
    }
  }

  async function sendChat() {
    const q = chatInput.trim();
    if (!q) return;
    setChatInput("");
    const next = [...chatMessages, { role: "user", content: q }];
    setChatMessages(next);
    setLoading(true);
    setError("");
    try {
      const history = next
        .filter((m) => m.role === "user" || m.role === "assistant")
        .map((m) => ({ role: m.role, content: m.content }));
      const res = await apiPost("/api/chat", { question: q, history, chapterId: currentId });
      setChatMessages((prev) => [...prev, { role: "assistant", content: res.answer, citations: res.citations }]);
    } catch (e) {
      setError(String(e.message || e));
    } finally {
      setLoading(false);
    }
  }

  async function loadQuiz() {
    if (!currentId) return;
    setLoading(true);
    setError("");
    setQuiz(null);
    setShowAnswers(false);
    try {
      const qs =
        quizScope === "book"
          ? "/api/quiz?scope=book"
          : `/api/quiz?scope=chapter&chapterId=${encodeURIComponent(currentId)}`;
      const res = await apiGet(qs);
      setQuiz(res);
    } catch (e) {
      setError(String(e.message || e));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (tab === "summary") loadBookSummary();
  }, [tab]);

  return (
    <div className="page">
      <header className="header">
        <div className="title">微信读书 AI 书伴</div>
        <div className="meta">
          {loading ? "AI 思考中..." : "WeRead AI Companion Demo"} {error && `｜错误：${error}`}
        </div>
      </header>

      <main className="main">
        {/* Left: Sidebar (Chapters) */}
        <aside className="left">
          <div className="panelTitle">书籍目录</div>
          <div className="chapterList">
            {chapters.map((c) => (
              <button
                key={c.id}
                type="button"
                className={c.id === currentId ? "chapterItem active" : "chapterItem"}
                onClick={() => setCurrentId(c.id)}
              >
                <div className="chapterTitle">{c.title}</div>
                <div className="chapterSummary">{c.summary || "暂无章节摘要"}</div>
              </button>
            ))}
          </div>
        </aside>

        {/* Middle: Reader Area */}
        <section className="readerArea">
          <article className="readerContent">
            <h1 className="contentTitle">{current ? current.title : "选择章节开始阅读"}</h1>
            <div className="bookText">{current ? current.content : "请在左侧目录选择一个章节以查看正文。"}</div>
          </article>
        </section>

        {/* Right: AI Panel */}
        <aside className="right">
          <nav className="tabs">
            <TabButton active={tab === "summary"} onClick={() => setTab("summary")}>
              摘要
            </TabButton>
            <TabButton active={tab === "chat"} onClick={() => setTab("chat")}>
              问答
            </TabButton>
            <TabButton active={tab === "quiz"} onClick={() => setTab("quiz")}>
              测验
            </TabButton>
          </nav>

          <div className="tabContent">
            {tab === "summary" && (
              <div className="summaryArea">
                <div className="panelTitle">整本书摘要</div>
                <div className="summaryBox">
                  <div className="summaryMeta">
                    {bookSummary ? `${bookSummary.title} · ${bookSummary.author}` : "正在加载书籍信息..."}
                  </div>
                  <div className="summaryText">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {bookSummary ? bookSummary.summary : "正在生成全书摘要..."}
                    </ReactMarkdown>
                  </div>
                </div>
                <div className="panelTitle" style={{ marginTop: 24 }}>
                  当前章节摘要
                </div>
                <div className="summaryBox">
                  <div className="summaryMeta">{current ? current.title : "未选择章节"}</div>
                  <div className="summaryText">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {currentSummary || "正在生成章节摘要..."}
                    </ReactMarkdown>
                  </div>
                </div>
              </div>
            )}

            {tab === "chat" && (
              <div className="chatPanel">
                <div className="chatList">
                  {chatMessages.length === 0 && (
                    <div className="hint">
                      <p>你可以问我关于这本书的任何问题。</p>
                      <p style={{ marginTop: 8, opacity: 0.6 }}>例如：这本书的核心观点是什么？</p>
                    </div>
                  )}
                  {chatMessages.map((m, idx) => (
                    <div key={idx} className={m.role === "user" ? "chatMsg user" : "chatMsg assistant"}>
                      <div className="chatRole">{m.role === "user" ? "YOU" : "AI ASSISTANT"}</div>
                      <div className="chatBubble">
                      <div className="chatText">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
                      </div>
                      {m.role === "assistant" && <CitationList citations={m.citations} />}
                    </div>
                    </div>
                  ))}
                </div>
                <div className="chatInputRow">
                  <input
                    className="chatInput"
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    placeholder="问问 AI 助手..."
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) sendChat();
                    }}
                  />
                  <button className="primaryBtn" onClick={sendChat} type="button">
                    发送
                  </button>
                </div>
              </div>
            )}

            {tab === "quiz" && (
              <div className="quizArea">
                <div className="row">
                  <label className="radio">
                    <input
                      type="radio"
                      name="scope"
                      checked={quizScope === "chapter"}
                      onChange={() => setQuizScope("chapter")}
                    />
                    当前章节
                  </label>
                  <label className="radio">
                    <input
                      type="radio"
                      name="scope"
                      checked={quizScope === "book"}
                      onChange={() => setQuizScope("book")}
                    />
                    全书范围
                  </label>
                  <button className="primaryBtn" onClick={loadQuiz} type="button">
                    生成题目
                  </button>
                </div>

                {!quiz && <div className="hint">选择范围并点击“生成题目”来开始测验。</div>}

                {quiz && (
                  <div className="quiz">
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                      <div className="panelTitle" style={{ marginBottom: 0 }}>单选题</div>
                      <button className="ghostBtn" onClick={() => setShowAnswers((v) => !v)} type="button">
                        {showAnswers ? "隐藏答案" : "显示答案"}
                      </button>
                    </div>
                    
                    {(quiz.choiceQuestions || []).map((q, idx) => (
                      <div key={idx} className="quizItem">
                        <div className="quizQ">
                          {idx + 1}. {q.question}
                        </div>
                        <div className="quizOptions">
                          {(q.options || []).map((op, j) => (
                            <div key={j} className="quizOption">
                              {String.fromCharCode(65 + j)}. {op}
                            </div>
                          ))}
                        </div>
                        {showAnswers && (
                          <div className="quizAns">
                            <span style={{ fontWeight: 700 }}>正确答案：{q.answer}</span>
                            <p style={{ marginTop: 8, opacity: 0.8 }}>{q.explanation}</p>
                          </div>
                        )}
                      </div>
                    ))}

                    <div className="panelTitle" style={{ marginTop: 32, marginBottom: 16 }}>简答题</div>
                    {(quiz.openQuestions || []).map((q, idx) => (
                      <div key={idx} className="quizItem">
                        <div className="quizQ">
                          {idx + 1}. {q.question}
                        </div>
                        {showAnswers && (
                          <div className="quizAns">
                            <p style={{ fontWeight: 700, marginBottom: 8 }}>参考要点：</p>
                            <ul style={{ paddingLeft: 16, margin: 0 }}>
                              {(q.answerPoints || []).map((p, i) => (
                                <li key={i} style={{ marginBottom: 4 }}>{p}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </aside>
      </main>
    </div>
  );
}
