import React, { useEffect, useMemo, useState } from "react";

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
          <div className="citationMeta">chapterId: {c.chapterId}</div>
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
      <div className="header">
        <div className="title">微信读书 AI 书伴 Demo</div>
        <div className="meta">
          {loading ? "加载中…" : "本地运行"} {error ? `｜错误：${error}` : ""}
        </div>
      </div>

      <div className="main">
        <div className="left">
          <div className="panel">
            <div className="panelTitle">目录</div>
            <div className="chapterList">
              {chapters.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  className={c.id === currentId ? "chapterItem active" : "chapterItem"}
                  onClick={() => setCurrentId(c.id)}
                >
                  <div className="chapterTitle">{c.title}</div>
                  <div className="chapterSummary">{c.summary || "（暂无摘要）"}</div>
                </button>
              ))}
            </div>
          </div>

          <div className="panel">
            <div className="panelTitle">正文</div>
            <div className="content">
              <div className="contentTitle">{current ? current.title : "—"}</div>
              <div className="contentText">{current ? current.content : "—"}</div>
            </div>
          </div>
        </div>

        <div className="right">
          <div className="tabs">
            <TabButton active={tab === "summary"} onClick={() => setTab("summary")}>
              概要
            </TabButton>
            <TabButton active={tab === "chat"} onClick={() => setTab("chat")}>
              问答
            </TabButton>
            <TabButton active={tab === "quiz"} onClick={() => setTab("quiz")}>
              测验
            </TabButton>
          </div>

          {tab === "summary" && (
            <div className="panel">
              <div className="panelTitle">整本书摘要</div>
              <div className="summaryBox">
                <div className="summaryMeta">
                  {bookSummary ? `${bookSummary.title}｜${bookSummary.author}` : "—"}
                </div>
                <div className="summaryText">{bookSummary ? bookSummary.summary : "加载中…"}</div>
              </div>
              <div className="panelTitle" style={{ marginTop: 14 }}>
                当前章节摘要
              </div>
              <div className="summaryBox">
                <div className="summaryMeta">{current ? current.title : "—"}</div>
                <div className="summaryText">{currentSummary || "加载中…"}</div>
              </div>
            </div>
          )}

          {tab === "chat" && (
            <div className="panel chatPanel">
              <div className="panelTitle">基于书本内容的问答（RAG）</div>
              <div className="chatList">
                {chatMessages.length === 0 && (
                  <div className="hint">
                    试试问：这本书对“拖延”的解释是什么？或者：如何建立可持续的行动系统？
                  </div>
                )}
                {chatMessages.map((m, idx) => (
                  <div key={idx} className={m.role === "user" ? "chatMsg user" : "chatMsg assistant"}>
                    <div className="chatRole">{m.role === "user" ? "我" : "AI"}</div>
                    <div className="chatBubble">
                      <div className="chatText">{m.content}</div>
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
                  placeholder="输入你的问题，回车发送…"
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
            <div className="panel">
              <div className="panelTitle">自动生成测验题</div>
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
                  整本书
                </label>
                <button className="primaryBtn" onClick={loadQuiz} type="button">
                  生成
                </button>
                {quiz && (
                  <button className="ghostBtn" onClick={() => setShowAnswers((v) => !v)} type="button">
                    {showAnswers ? "隐藏答案" : "显示答案"}
                  </button>
                )}
              </div>

              {!quiz && <div className="hint">点击“生成”获取题目。</div>}

              {quiz && (
                <div className="quiz">
                  <div className="quizSectionTitle">单选题</div>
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
                          答案：{q.answer}｜解析：{q.explanation}
                        </div>
                      )}
                    </div>
                  ))}

                  <div className="quizSectionTitle">简答题</div>
                  {(quiz.openQuestions || []).map((q, idx) => (
                    <div key={idx} className="quizItem">
                      <div className="quizQ">
                        {idx + 1}. {q.question}
                      </div>
                      {showAnswers && (
                        <div className="quizAns">
                          参考要点：
                          <ul className="points">
                            {(q.answerPoints || []).map((p, i) => (
                              <li key={i}>{p}</li>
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
      </div>
    </div>
  );
}

