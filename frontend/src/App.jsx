import React, { useMemo, useState } from 'react';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

const initialFormState = {
  request: '',
  answer: '',
};

const samplePrompts = [
  'Write a blog on remote work trends',
  'Create a press release about a new AI product',
  'Draft a newsletter about cybersecurity for small businesses',
  'Write an essay on renewable energy and the future of work',
];

function splitQuestionOptions(question) {
  const match = question.match(/\(([^)]+)\)/);
  if (!match) {
    return [];
  }

  return match[1]
    .split(/[\/|,]/)
    .map((option) => option.trim())
    .filter(Boolean);
}

function createMessage(role, text) {
  return {
    id: crypto.randomUUID(),
    role,
    text,
  };
}

function App() {
  const [form, setForm] = useState(initialFormState);
  const [messages, setMessages] = useState([]);
  const [sessionId, setSessionId] = useState('');
  const [currentQuestion, setCurrentQuestion] = useState('');
  const [finalOutput, setFinalOutput] = useState('');
  const [loading, setLoading] = useState(false);
  const [taskStarted, setTaskStarted] = useState(false);
  const [conversationComplete, setConversationComplete] = useState(false);
  const [error, setError] = useState('');

  const quickAnswers = useMemo(() => splitQuestionOptions(currentQuestion), [currentQuestion]);

  const pushMessage = (role, text) => {
    setMessages((previous) => [...previous, createMessage(role, text)]);
  };

  const resetTask = () => {
    setForm(initialFormState);
    setMessages([]);
    setSessionId('');
    setCurrentQuestion('');
    setFinalOutput('');
    setLoading(false);
    setTaskStarted(false);
    setConversationComplete(false);
    setError('');
  };

  const startTask = async (event) => {
    event.preventDefault();
    const request = form.request.trim();

    if (!request) {
      setError('Please enter a user request to begin the assessment.');
      return;
    }

    setError('');
    setLoading(true);

    try {
      pushMessage('user', request);
      const response = await fetch(`${API_BASE_URL}/start-task`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: request }),
      });

      if (!response.ok) {
        throw new Error('Unable to start the task with the backend agent.');
      }

      const data = await response.json();
      setSessionId(data.session_id);
      setTaskStarted(true);
      pushMessage('frontend', data.frontend_message);
      pushMessage('backend', data.backend_message);
      pushMessage('backend', data.question);
      setCurrentQuestion(data.question);
      setConversationComplete(false);
    } catch (requestError) {
      setError(requestError.message || 'Something went wrong while starting the task.');
    } finally {
      setLoading(false);
    }
  };

  const submitAnswer = async (answerValue) => {
    const answer = (answerValue ?? form.answer).trim();

    if (!answer || !sessionId) {
      return;
    }

    setError('');
    setLoading(true);
    setForm((previous) => ({ ...previous, answer: '' }));

    try {
      pushMessage('user', answer);
      const response = await fetch(`${API_BASE_URL}/reply`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ session_id: sessionId, answer }),
      });

      if (!response.ok) {
        throw new Error('Unable to send the answer to the backend agent.');
      }

      const data = await response.json();
      pushMessage('frontend', data.frontend_message);

      if (data.backend_message) {
        pushMessage('backend', data.backend_message);
      }

      if (data.question) {
        pushMessage('backend', data.question);
        setCurrentQuestion(data.question);
        setConversationComplete(false);
      } else {
        setCurrentQuestion('');
        setConversationComplete(true);
      }

      if (data.final_output) {
        setFinalOutput(data.final_output);
      }
    } catch (requestError) {
      setError(requestError.message || 'Something went wrong while sending the answer.');
    } finally {
      setLoading(false);
    }
  };

  const handleAnswerSubmit = async (event) => {
    event.preventDefault();
    await submitAnswer();
  };

  return (
    <div className="app-shell">
      <div className="background-glow background-glow-a" />
      <div className="background-glow background-glow-b" />

      <main className="layout">
        <section className="hero-card">
          <div className="hero-copy">
            <span className="eyebrow">Cocolevio LLC Assessment</span>
            <h1>Multi-Agent AI Conversation Demo</h1>
            <p>
              Frontend Agent receives the request, Backend Agent asks clarifying questions,
              and the final result appears in a polished chat flow.
            </p>
          </div>

          <div className="status-grid">
            <div className="status-pill">Frontend Agent</div>
            <div className="status-pill">Backend Agent</div>
            <div className="status-pill">User</div>
          </div>
        </section>

        <section className="workspace-grid">
          <div className="chat-panel">
            <div className="panel-header">
              <div>
                <h2>Conversation</h2>
                <p>Ask a task, answer the clarifications, and review the full exchange.</p>
              </div>

              <button className="ghost-button" type="button" onClick={resetTask}>
                Reset
              </button>
            </div>

            <div className="message-stream">
              {messages.length === 0 ? (
                <div className="empty-state">
                  <div className="empty-icon">AI</div>
                  <h3>Start a task to begin the demo</h3>
                  <p>
                    Try any topic you want. The backend can generate blogs, articles, press releases, newsletters, essays, and reports.
                  </p>
                  <div className="sample-prompts">
                    {samplePrompts.map((prompt) => (
                      <button
                        key={prompt}
                        type="button"
                        onClick={() => setForm((previous) => ({ ...previous, request: prompt }))}
                      >
                        {prompt}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map((message) => (
                  <article key={message.id} className={`message-row ${message.role}`}>
                    <div className="avatar">{message.role === 'user' ? 'U' : message.role === 'frontend' ? 'F' : 'B'}</div>
                    <div className="message-card">
                      <div className="message-meta">
                        <span>
                          {message.role === 'user'
                            ? 'User'
                            : message.role === 'frontend'
                              ? 'Frontend Agent'
                              : 'Backend Agent'}
                        </span>
                      </div>
                      <p>{message.text}</p>
                    </div>
                  </article>
                ))
              )}

              {loading ? (
                <article className="message-row backend loading-row">
                  <div className="avatar">B</div>
                  <div className="message-card loading-card">
                    <div className="loading-dots">
                      <span />
                      <span />
                      <span />
                    </div>
                  </div>
                </article>
              ) : null}
            </div>

            {!taskStarted ? (
              <form className="composer" onSubmit={startTask}>
                <label htmlFor="request">User request</label>
                <div className="composer-row">
                  <input
                    id="request"
                    type="text"
                    placeholder="Create a short blog on remote work trends"
                    value={form.request}
                    onChange={(event) => setForm((previous) => ({ ...previous, request: event.target.value }))}
                  />
                  <button type="submit" disabled={loading}>
                    {loading ? 'Starting...' : 'Start Task'}
                  </button>
                </div>
              </form>
            ) : (
              <form className="composer" onSubmit={handleAnswerSubmit}>
                <label htmlFor="answer">Clarification answer</label>
                <div className="composer-row">
                  <input
                    id="answer"
                    type="text"
                    placeholder={currentQuestion ? 'Type your answer here' : 'Conversation complete'}
                    value={form.answer}
                    disabled={conversationComplete}
                    onChange={(event) => setForm((previous) => ({ ...previous, answer: event.target.value }))}
                  />
                  <button type="submit" disabled={loading || conversationComplete}>
                    {loading ? 'Sending...' : 'Send Answer'}
                  </button>
                </div>

                {quickAnswers.length > 0 && !conversationComplete ? (
                  <div className="quick-answers">
                    {quickAnswers.map((option) => (
                      <button key={option} type="button" onClick={() => submitAnswer(option)}>
                        {option}
                      </button>
                    ))}
                  </div>
                ) : null}
              </form>
            )}

            {error ? <div className="error-banner">{error}</div> : null}
          </div>

          <aside className="sidebar">
            <div className="info-card">
              <h3>Conversation State</h3>
              <div className="info-item">
                <span>Session</span>
                <strong>{sessionId || 'Not started'}</strong>
              </div>
              <div className="info-item">
                <span>Current question</span>
                <strong>{currentQuestion || 'Waiting for a request'}</strong>
              </div>
              <div className="info-item">
                <span>Status</span>
                <strong>{conversationComplete ? 'Complete' : taskStarted ? 'In progress' : 'Idle'}</strong>
              </div>
            </div>

            <div className="final-card">
              <div className="panel-header compact">
                <div>
                  <h2>Final Output</h2>
                  <p>The backend-generated response appears here after the last clarification.</p>
                </div>
              </div>

              {finalOutput ? (
                <pre>{finalOutput}</pre>
              ) : (
                <div className="final-placeholder">
                  <p>Once the backend agent finishes, the completed blog, summary, or response will appear here.</p>
                </div>
              )}
            </div>
          </aside>
        </section>
      </main>
    </div>
  );
}

export default App;
