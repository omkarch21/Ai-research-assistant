import { useState, useEffect, useRef } from 'react';
import api from '../services/api';
import { useToast } from '../components/common/Toast';
import DepthSelector from '../components/papers/DepthSelector';
import VerificationBadgePanel from '../components/papers/VerificationBadgePanel';
import AttributionModeSelector from '../components/papers/AttributionModeSelector';
import AttributionEvidencePanel from '../components/papers/AttributionEvidencePanel';
import DocumentEvidenceDrawer from '../components/papers/DocumentEvidenceDrawer';
import {
  MessageSquare,
  Send,
  Plus,
  Trash2,
  Sparkles,
  BookOpen,
  Bot,
  User as UserIcon,
  ExternalLink,
  Zap,
  Bookmark,
} from 'lucide-react';

const ResearchChat = () => {
  const [sessions, setSessions] = useState([]);
  const [papers, setPapers] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [selectedMode, setSelectedMode] = useState('quality');
  const [selectedDepth, setSelectedDepth] = useState('standard');
  const [contextBudget, setContextBudget] = useState(null);
  const [docDrawerEvidence, setDocDrawerEvidence] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  // New Chat Modal state
  const [selectedPaperId, setSelectedPaperId] = useState('');
  const [isCreating, setIsCreating] = useState(false);

  const messagesEndRef = useRef(null);
  const { addToast } = useToast();

  const quickPills = [
    'Explain this paper',
    'Explain section 4',
    'What dataset was used?',
    'What model was proposed?',
    'What are the limitations?',
    'Suggest improvements',
    'Generate future work',
  ];

  useEffect(() => {
    fetchInitialData();
  }, []);

  useEffect(() => {
    if (activeSession) {
      fetchMessages(activeSession.id);
      fetchContextBudget(activeSession.paper_id);
    } else {
      setContextBudget(null);
    }
  }, [activeSession]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, sending]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const fetchInitialData = async () => {
    setLoading(true);
    try {
      const [sessionsRes, papersRes] = await Promise.all([
        api.get('/chat/sessions'),
        api.get('/papers?limit=50'),
      ]);
      setSessions(sessionsRes.data);
      setPapers(papersRes.data.items);

      if (sessionsRes.data.length > 0) {
        setActiveSession(sessionsRes.data[0]);
      } else if (papersRes.data.items.length > 0) {
        setSelectedPaperId(String(papersRes.data.items[0].id));
      }
    } catch (err) {
      addToast('Failed to load chat history.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const fetchMessages = async (sessionId) => {
    try {
      const response = await api.get(`/chat/sessions/${sessionId}/messages`);
      setMessages(response.data);
    } catch (err) {
      addToast('Failed to load message thread.', 'error');
    }
  };

  const fetchContextBudget = async (paperId) => {
    if (!paperId) return;
    try {
      const response = await api.get(`/chat/papers/${paperId}/context-budget`);
      setContextBudget(response.data);
    } catch {
      setContextBudget(null);
    }
  };

  const createNewSession = async (paperId) => {
    const targetPaperId = paperId || selectedPaperId;
    if (!targetPaperId) {
      addToast('Please select a research paper to start chat.', 'error');
      return;
    }

    setIsCreating(true);
    try {
      const paperObj = papers.find((p) => p.id === parseInt(targetPaperId, 10));
      const response = await api.post('/chat/sessions', {
        paper_id: parseInt(targetPaperId, 10),
        title: paperObj ? `Copilot: ${paperObj.title.slice(0, 40)}` : 'Paper Copilot Chat',
      });

      const newSession = response.data;
      setSessions((prev) => [newSession, ...prev]);
      setActiveSession(newSession);
      addToast('Chat session initialized!', 'success');
    } catch (err) {
      addToast('Failed to create chat session.', 'error');
    } finally {
      setIsCreating(false);
    }
  };

  const handleDeleteSession = async (sessionId, e) => {
    e.stopPropagation();
    try {
      await api.delete(`/chat/sessions/${sessionId}`);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (activeSession?.id === sessionId) {
        const remaining = sessions.filter((s) => s.id !== sessionId);
        setActiveSession(remaining[0] || null);
        setMessages([]);
      }
      addToast('Chat session deleted.', 'success');
    } catch (err) {
      addToast('Failed to delete chat session.', 'error');
    }
  };

  const handleSendMessage = async (textToSend) => {
    const content = textToSend || inputMessage;
    if (!content.trim() || !activeSession) return;

    setInputMessage('');
    setSending(true);

    // Optimistic UI user message
    const tempUserMsg = {
      id: Date.now(),
      session_id: activeSession.id,
      role: 'user',
      content,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const payload = {
        content,
        mode: selectedMode,
      };
      if (selectedMode === 'legacy') {
        payload.depth = selectedDepth;
      }
      const response = await api.post(`/chat/sessions/${activeSession.id}/send`, payload);

      // Replace optimistic message and append assistant response
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== tempUserMsg.id),
        { ...tempUserMsg, id: response.data.id - 1 },
        response.data,
      ]);
    } catch (err) {
      addToast('Failed to send message to Copilot.', 'error');
    } finally {
      setSending(false);
    }
  };

  const activePaper = activeSession
    ? papers.find((p) => p.id === activeSession.paper_id)
    : null;

  return (
    <div className="h-[calc(100vh-6rem)] flex rounded-3xl glass-card border overflow-hidden">
      {/* Left Sidebar: Sessions & Paper Switcher */}
      <div className="w-80 border-r border-slate-200 dark:border-slate-800 flex flex-col bg-slate-100/40 dark:bg-slate-900/40 shrink-0 hidden md:flex">
        {/* Header */}
        <div className="p-4 border-b border-slate-200 dark:border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2 text-brand-600 dark:text-brand-400 font-bold text-sm">
              <Bot className="w-4 h-4" />
              <span>Research Copilot</span>
            </div>
          </div>

          {/* Quick Start Chat from Select */}
          <div className="space-y-2">
            <select
              value={selectedPaperId}
              onChange={(e) => setSelectedPaperId(e.target.value)}
              className="w-full px-3 py-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl text-xs font-medium text-slate-800 dark:text-slate-200"
            >
              {papers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
            </select>
            <button
              onClick={() => createNewSession()}
              disabled={isCreating || papers.length === 0}
              className="w-full py-2 px-3 bg-gradient-to-r from-brand-600 to-indigo-600 hover:from-brand-500 hover:to-indigo-500 text-white font-bold text-xs rounded-xl shadow-sm flex items-center justify-center space-x-1.5 transition-all disabled:opacity-50"
            >
              <Plus className="w-4 h-4" />
              <span>New Copilot Chat</span>
            </button>
          </div>
        </div>

        {/* Sessions List */}
        <div className="flex-1 overflow-y-auto p-3 space-y-1">
          <p className="px-2 text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2">
            Active Chat Sessions ({sessions.length})
          </p>
          {sessions.map((s) => (
            <div
              key={s.id}
              onClick={() => setActiveSession(s)}
              className={`flex items-center justify-between p-3 rounded-2xl cursor-pointer text-xs transition-all ${
                activeSession?.id === s.id
                  ? 'bg-brand-500 text-white font-bold shadow-md shadow-brand-500/20'
                  : 'text-slate-700 dark:text-slate-300 hover:bg-slate-200/60 dark:hover:bg-slate-800/60'
              }`}
            >
              <div className="flex items-center space-x-2.5 truncate">
                <MessageSquare className="w-4 h-4 shrink-0" />
                <span className="truncate">{s.title}</span>
              </div>
              <button
                onClick={(e) => handleDeleteSession(s.id, e)}
                className={`p-1 rounded-lg transition-colors ${
                  activeSession?.id === s.id
                    ? 'hover:bg-brand-600 text-white/80'
                    : 'hover:bg-rose-500/10 hover:text-rose-500 text-slate-400'
                }`}
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Main Chat Interface */}
      <div className="flex-1 flex flex-col min-w-0 bg-slate-50/50 dark:bg-slate-950/50">
        {/* Active Session Header */}
        <div className="h-16 px-6 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-100/30 dark:bg-slate-900/30 shrink-0">
          {activeSession ? (
            <div className="flex items-center space-x-3 truncate">
              <div className="w-8 h-8 rounded-xl bg-brand-500/10 text-brand-500 flex items-center justify-center font-bold">
                <BookOpen className="w-4 h-4" />
              </div>
              <div className="truncate">
                <h2 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white truncate">
                  {activePaper ? activePaper.title : activeSession.title}
                </h2>
                <p className="text-[10px] text-slate-500">
                  {activePaper ? `${activePaper.page_count} Pages • Context Linked` : 'Conversational Session'}
                </p>
              </div>
            </div>
          ) : (
            <span className="text-xs font-semibold text-slate-400">
              Select or start a chat session
            </span>
          )}

          {activePaper && activePaper.doi && (
            <a
              href={`https://doi.org/${activePaper.doi}`}
              target="_blank"
              rel="noopener noreferrer"
              className="text-[11px] font-bold text-indigo-500 hover:underline flex items-center space-x-1"
            >
              <span>DOI Source</span>
              <ExternalLink className="w-3 h-3" />
            </a>
          )}
        </div>

        {/* Mobile Session Switcher */}
        <div className="md:hidden px-4 py-2 border-b border-slate-200 dark:border-slate-800 bg-slate-100/50 dark:bg-slate-900/50 flex items-center gap-2 shrink-0">
          <select
            aria-label="Mobile chat session selector"
            value={activeSession?.id || ''}
            onChange={(e) => {
              const found = sessions.find((s) => String(s.id) === e.target.value);
              if (found) setActiveSession(found);
            }}
            className="flex-1 px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-[11px] text-slate-800 dark:text-slate-200"
          >
            {sessions.length === 0 ? (
              <option value="">Select paper to start chat</option>
            ) : (
              sessions.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))
            )}
          </select>
          <button
            type="button"
            onClick={() => createNewSession()}
            disabled={isCreating || papers.length === 0}
            className="px-2.5 py-1.5 rounded-lg bg-brand-600 text-white text-[11px] font-bold shrink-0 disabled:opacity-50"
          >
            + Chat
          </button>
        </div>

        {/* Message Feed Area */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-6">
          {loading ? (
            <div className="py-20 text-center text-xs text-slate-500">
              Loading research sessions...
            </div>
          ) : !activeSession ? (
            <div className="py-20 text-center space-y-4">
              <div className="w-16 h-16 mx-auto rounded-3xl bg-brand-500/10 text-brand-500 flex items-center justify-center">
                <Bot className="w-8 h-8" />
              </div>
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                Start Conversational Copilot
              </h3>
              <p className="text-xs text-slate-500 max-w-sm mx-auto">
                Select a paper from your library to start asking natural questions with paper section citations.
              </p>
            </div>
          ) : messages.length === 0 ? (
            <div className="py-12 text-center space-y-6">
              <div className="w-14 h-14 mx-auto rounded-2xl bg-gradient-to-tr from-brand-600 to-indigo-600 text-white flex items-center justify-center shadow-lg shadow-brand-500/25">
                <Sparkles className="w-7 h-7" />
              </div>
              <div className="space-y-1">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                  Ask Questions About This Paper
                </h3>
                <p className="text-xs text-slate-500">
                  Click a pre-set query pill below to start:
                </p>
              </div>

              {/* Quick Query Pills */}
              <div className="flex flex-wrap justify-center gap-2 max-w-xl mx-auto">
                {quickPills.map((pill, idx) => (
                  <button
                    key={idx}
                    onClick={() => handleSendMessage(pill)}
                    className="px-3 py-2 rounded-xl glass-card hover:bg-brand-500 hover:text-white border text-xs font-semibold text-slate-700 dark:text-slate-300 transition-all flex items-center space-x-1.5"
                  >
                    <Zap className="w-3 h-3 text-amber-400" />
                    <span>{pill}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex items-start space-x-3 ${
                  msg.role === 'user' ? 'flex-row-reverse space-x-reverse' : ''
                }`}
              >
                {/* Avatar */}
                <div
                  className={`w-8 h-8 rounded-xl flex items-center justify-center text-white text-xs font-bold shrink-0 shadow-md ${
                    msg.role === 'user'
                      ? 'bg-gradient-to-tr from-brand-600 to-indigo-600'
                      : 'bg-gradient-to-tr from-purple-600 to-indigo-600'
                  }`}
                >
                  {msg.role === 'user' ? <UserIcon className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                </div>

                {/* Bubble Content */}
                <div className="space-y-3 max-w-2xl">
                  <div
                    className={`p-4 rounded-2xl text-xs leading-relaxed shadow-sm ${
                      msg.role === 'user'
                        ? 'bg-brand-600 text-white font-medium rounded-tr-none'
                        : 'glass-card border text-slate-800 dark:text-slate-200 rounded-tl-none whitespace-pre-line'
                    }`}
                  >
                    {msg.content}
                  </div>

                  {/* Attribution (Quality C3 / Efficient C2) vs Legacy Verification */}
                  {msg.role === 'assistant' && msg.attribution ? (
                    <AttributionEvidencePanel
                      attribution={msg.attribution}
                      onViewInDocument={(item) => setDocDrawerEvidence(item)}
                      onSwitchMode={(nextMode) => setSelectedMode(nextMode)}
                    />
                  ) : (
                    <>
                      {msg.role === 'assistant' && msg.verification && (
                        <VerificationBadgePanel verification={msg.verification} />
                      )}

                      {msg.citations && msg.citations.length > 0 && (
                        <div className="space-y-1.5">
                          <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider flex items-center">
                            <Bookmark className="w-3 h-3 mr-1 text-brand-500" />
                            Paper Source Citations:
                          </p>
                          {msg.citations.map((cit, cIdx) => (
                            <div
                              key={cIdx}
                              className="p-2.5 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-[11px] space-y-1"
                            >
                              <div className="flex items-center justify-between font-bold text-brand-600 dark:text-brand-400">
                                <span>{cit.section}</span>
                                {cit.page ? (
                                  <span className="text-slate-400 text-[10px]">Page {cit.page}</span>
                                ) : (
                                  <span className="text-slate-400 text-[10px]">Document Section</span>
                                )}
                              </div>
                              <p className="text-slate-600 dark:text-slate-400 italic">
                                &ldquo;{cit.excerpt}&rdquo;
                              </p>
                            </div>
                          ))}
                        </div>
                      )}
                    </>
                  )}
                </div>
              </div>
            ))
          )}

          {/* Typing Indicator */}
          {sending && (
            <div className="flex items-start space-x-3">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-purple-600 to-indigo-600 text-white flex items-center justify-center text-xs font-bold shrink-0">
                <Bot className="w-4 h-4" />
              </div>
              <div className="p-4 rounded-2xl glass-card border text-xs text-slate-500 flex items-center space-x-2">
                <div className="w-2 h-2 rounded-full bg-brand-500 animate-ping" />
                <span className="font-semibold animate-pulse">Research Copilot analyzing paper text...</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Query Input Bar */}
        {activeSession && (
          <div className="p-4 border-t border-slate-200 dark:border-slate-800 bg-slate-100/40 dark:bg-slate-900/40 shrink-0 space-y-3">
            <AttributionModeSelector
              selectedMode={selectedMode}
              onSelectMode={setSelectedMode}
              contextBudget={contextBudget}
              disabled={sending}
            />

            {selectedMode === 'legacy' && (
              <DepthSelector
                selectedDepth={selectedDepth}
                onSelectDepth={setSelectedDepth}
                disabled={sending}
              />
            )}

            {/* Quick Pills Bar above input */}
            <div className="flex items-center space-x-2 overflow-x-auto pb-1 text-[11px]">
              {quickPills.slice(0, 4).map((pill, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSendMessage(pill)}
                  className="px-2.5 py-1 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 font-semibold text-slate-600 dark:text-slate-300 hover:text-brand-500 whitespace-nowrap transition-colors"
                >
                  {pill}
                </button>
              ))}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSendMessage();
              }}
              className="flex items-center space-x-3"
            >
              <input
                type="text"
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                placeholder="Ask Copilot about methodology, experiments, equations..."
                className="flex-1 px-4 py-3 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl text-xs font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-brand-500 placeholder:text-slate-400"
              />
              <button
                type="submit"
                disabled={sending || !inputMessage.trim()}
                className="p-3 rounded-2xl bg-gradient-to-r from-brand-600 to-indigo-600 hover:from-brand-500 hover:to-indigo-500 text-white font-bold shadow-md shadow-brand-500/20 disabled:opacity-50 transition-all shrink-0"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
        )}
      </div>

      <DocumentEvidenceDrawer
        isOpen={Boolean(docDrawerEvidence)}
        onClose={() => setDocDrawerEvidence(null)}
        paper={activePaper}
        selectedEvidence={docDrawerEvidence}
      />
    </div>
  );
};

export default ResearchChat;
