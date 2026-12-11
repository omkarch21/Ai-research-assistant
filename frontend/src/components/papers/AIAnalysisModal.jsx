import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { useToast } from '../common/Toast';
import LoadingSpinner from '../common/LoadingSpinner';
import {
  X,
  BrainCircuit,
  Target,
  Cpu,
  TrendingUp,
  AlertTriangle,
  Sparkles,
  Copy,
  Download,
  Check,
  Code,
  ShieldCheck,
  Zap,
} from 'lucide-react';

const AIAnalysisModal = ({ paper, isOpen, onClose }) => {
  const [activeTab, setActiveTab] = useState('summary');
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState(null);
  const [copied, setCopied] = useState(false);
  const { addToast } = useToast();

  useEffect(() => {
    if (paper && isOpen) {
      fetchAIAnalysis();
    }
  }, [paper, isOpen]);

  const fetchAIAnalysis = async () => {
    setLoading(true);
    try {
      const response = await api.get(`/papers/${paper.id}/ai-analysis`);
      setReport(response.data.analysis);
    } catch (err) {
      addToast('Failed to fetch AI analysis report.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleCopyJSON = () => {
    if (!report) return;
    navigator.clipboard.writeText(JSON.stringify(report, null, 2));
    setCopied(true);
    addToast('17-field AI analysis JSON copied to clipboard!', 'success');
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadJSON = () => {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${paper.title.replace(/[^a-z0-9]/gi, '_')}_ai_analysis.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  if (!isOpen || !paper) return null;

  const tabs = [
    { id: 'summary', name: 'Executive Summary & Problem', icon: BrainCircuit },
    { id: 'methodology', name: 'Methodology & Algorithms', icon: Cpu },
    { id: 'results', name: 'Results & Metrics', icon: TrendingUp },
    { id: 'insights', name: 'Gap & Contributions', icon: Sparkles },
    { id: 'future', name: 'Future & Applications', icon: Zap },
    { id: 'json', name: 'Raw JSON (17 Fields)', icon: Code },
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/75 backdrop-blur-md transition-opacity">
      <div className="w-full max-w-4xl h-[90vh] glass-panel rounded-3xl shadow-2xl border border-white/20 dark:border-slate-800 flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="p-6 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50/50 dark:bg-slate-900/50 shrink-0">
          <div className="flex items-center space-x-3 truncate">
            <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-purple-600 via-indigo-600 to-brand-600 text-white flex items-center justify-center shadow-lg shadow-purple-500/25 shrink-0">
              <BrainCircuit className="w-5 h-5 animate-pulse" />
            </div>
            <div className="truncate">
              <div className="flex items-center space-x-2">
                <h2 className="text-base sm:text-lg font-extrabold text-slate-900 dark:text-white truncate">
                  AI Scientific Literature Analysis
                </h2>
                {report?.difficulty_level && (
                  <span className="px-2 py-0.5 rounded-full bg-purple-500/10 text-purple-600 dark:text-purple-300 font-bold text-[10px] border border-purple-500/20">
                    {report.difficulty_level}
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                {paper.title}
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2 shrink-0">
            {typeof report?.confidence_score === 'number' && !isNaN(report.confidence_score) && (
              <div className="hidden sm:flex items-center space-x-1.5 px-3 py-1 rounded-xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-bold text-xs border border-emerald-500/20 mr-2">
                <ShieldCheck className="w-4 h-4" />
                <span>Confidence: {(report.confidence_score * 100).toFixed(0)}%</span>
              </div>
            )}
            <button
              onClick={handleCopyJSON}
              className="p-2 rounded-xl text-slate-500 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-800"
              title="Copy 17-field JSON"
            >
              {copied ? <Check className="w-4 h-4 text-emerald-500" /> : <Copy className="w-4 h-4" />}
            </button>
            <button
              onClick={handleDownloadJSON}
              className="p-2 rounded-xl text-slate-500 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-800"
              title="Download JSON file"
            >
              <Download className="w-4 h-4" />
            </button>
            <button
              onClick={onClose}
              className="p-2 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-800"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="flex items-center space-x-1 px-6 pt-3 border-b border-slate-200 dark:border-slate-800 overflow-x-auto shrink-0 bg-slate-100/40 dark:bg-slate-900/40">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 px-4 py-2.5 rounded-t-xl text-xs font-bold transition-all border-b-2 whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-purple-500 text-purple-600 dark:text-purple-400 bg-white dark:bg-slate-950 shadow-sm'
                  : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              <tab.icon className="w-3.5 h-3.5" />
              <span>{tab.name}</span>
            </button>
          ))}
        </div>

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {loading ? (
            <div className="py-20 flex justify-center">
              <LoadingSpinner size="lg" message="Running Async OpenAI AI Analysis Engine..." />
            </div>
          ) : !report ? (
            <p className="text-center text-xs text-slate-400">Failed to load AI analysis report.</p>
          ) : (
            <>
              {/* Fallback Transparency Banner */}
              {report.is_fallback && (
                <div className="p-3.5 rounded-2xl bg-amber-500/10 border border-amber-500/30 text-amber-800 dark:text-amber-200 text-xs flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0" />
                    <span className="font-semibold">
                      {report.fallback_notice || 'Offline Heuristic Extraction: Generated from paper metadata and abstract.'}
                    </span>
                  </div>
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/20 font-bold uppercase tracking-wider">
                    Heuristic Mode
                  </span>
                </div>
              )}

              {/* TAB 1: EXECUTIVE SUMMARY & PROBLEM */}
              {activeTab === 'summary' && (
                <div className="space-y-6">
                  <div className="glass-card p-5 rounded-2xl border space-y-2">
                    <h3 className="text-xs font-bold text-purple-600 dark:text-purple-400 uppercase tracking-wider">
                      Executive Summary
                    </h3>
                    <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed font-medium">
                      {report.executive_summary}
                    </p>
                  </div>

                  <div className="glass-card p-5 rounded-2xl border space-y-2">
                    <h3 className="text-xs font-bold text-rose-500 uppercase tracking-wider flex items-center">
                      <Target className="w-3.5 h-3.5 mr-1.5" />
                      Research Problem Statement
                    </h3>
                    <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                      {report.research_problem}
                    </p>
                  </div>

                  {report.objectives && report.objectives.length > 0 && (
                    <div className="glass-card p-5 rounded-2xl border space-y-3">
                      <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                        Key Research Objectives
                      </h3>
                      <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                        {report.objectives.map((obj, i) => (
                          <li key={i} className="flex items-start space-x-2">
                            <span className="w-1.5 h-1.5 rounded-full bg-purple-500 mt-1.5 shrink-0" />
                            <span>{obj}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* TAB 2: METHODOLOGY & ALGORITHMS */}
              {activeTab === 'methodology' && (
                <div className="space-y-6">
                  <div className="glass-card p-5 rounded-2xl border space-y-2">
                    <h3 className="text-xs font-bold text-indigo-500 uppercase tracking-wider">
                      Methodology & Architecture
                    </h3>
                    <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                      {report.methodology}
                    </p>
                  </div>

                  <div className="glass-card p-5 rounded-2xl border space-y-2">
                    <h3 className="text-xs font-bold text-emerald-600 dark:text-emerald-400 uppercase tracking-wider">
                      Dataset Analysis
                    </h3>
                    <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                      {report.dataset_analysis}
                    </p>
                  </div>

                  {report.algorithms_used && (
                    <div className="glass-card p-5 rounded-2xl border space-y-3">
                      <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                        Algorithms & Frameworks Used
                      </h3>
                      <div className="flex flex-wrap gap-2">
                        {report.algorithms_used.map((alg, i) => (
                          <span
                            key={i}
                            className="px-3 py-1 rounded-xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 font-semibold text-xs border border-indigo-500/20"
                          >
                            {alg}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* TAB 3: RESULTS & METRICS */}
              {activeTab === 'results' && (
                <div className="space-y-6">
                  <div className="glass-card p-5 rounded-2xl border space-y-2">
                    <h3 className="text-xs font-bold text-emerald-500 uppercase tracking-wider">
                      Empirical Results
                    </h3>
                    <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                      {report.results}
                    </p>
                  </div>

                  {report.evaluation_metrics && (
                    <div className="glass-card p-5 rounded-2xl border space-y-3">
                      <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                        Evaluation Metrics
                      </h3>
                      <div className="flex flex-wrap gap-2">
                        {report.evaluation_metrics.map((m, i) => (
                          <span
                            key={i}
                            className="px-3 py-1 rounded-xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-semibold text-xs border border-emerald-500/20"
                          >
                            {m}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {report.advantages && (
                      <div className="p-4 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 space-y-2">
                        <h4 className="text-xs font-bold text-emerald-600 dark:text-emerald-400 uppercase">
                          Advantages
                        </h4>
                        <ul className="space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                          {report.advantages.map((adv, i) => (
                            <li key={i} className="flex items-start space-x-2">
                              <Check className="w-3.5 h-3.5 text-emerald-500 shrink-0 mt-0.5" />
                              <span>{adv}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {report.limitations && (
                      <div className="p-4 rounded-2xl bg-amber-500/10 border border-amber-500/20 space-y-2">
                        <h4 className="text-xs font-bold text-amber-600 dark:text-amber-400 uppercase">
                          Limitations
                        </h4>
                        <ul className="space-y-1.5 text-xs text-slate-700 dark:text-slate-300">
                          {report.limitations.map((lim, i) => (
                            <li key={i} className="flex items-start space-x-2">
                              <AlertTriangle className="w-3.5 h-3.5 text-amber-500 shrink-0 mt-0.5" />
                              <span>{lim}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* TAB 4: GAP & CONTRIBUTIONS */}
              {activeTab === 'insights' && (
                <div className="space-y-6">
                  <div className="glass-card p-5 rounded-2xl border space-y-2">
                    <h3 className="text-xs font-bold text-purple-500 uppercase tracking-wider">
                      Identified Research Gap
                    </h3>
                    <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                      {report.research_gap}
                    </p>
                  </div>

                  {report.novel_contributions && (
                    <div className="glass-card p-5 rounded-2xl border space-y-3">
                      <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                        Novel Contributions
                      </h3>
                      <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                        {report.novel_contributions.map((c, i) => (
                          <li key={i} className="flex items-start space-x-2">
                            <Sparkles className="w-3.5 h-3.5 text-purple-500 shrink-0 mt-0.5" />
                            <span>{c}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* TAB 5: FUTURE & APPLICATIONS */}
              {activeTab === 'future' && (
                <div className="space-y-6">
                  <div className="glass-card p-5 rounded-2xl border space-y-2">
                    <h3 className="text-xs font-bold text-brand-500 uppercase tracking-wider">
                      Future Research Scope
                    </h3>
                    <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                      {report.future_scope}
                    </p>
                  </div>

                  {report.applications && (
                    <div className="glass-card p-5 rounded-2xl border space-y-3">
                      <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                        Real-world Applications
                      </h3>
                      <div className="flex flex-wrap gap-2">
                        {report.applications.map((app, i) => (
                          <span
                            key={i}
                            className="px-3 py-1 rounded-xl bg-brand-500/10 text-brand-600 dark:text-brand-400 font-semibold text-xs border border-brand-500/20"
                          >
                            {app}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* TAB 6: RAW JSON */}
              {activeTab === 'json' && (
                <pre className="p-4 rounded-2xl bg-slate-950 text-emerald-400 font-mono text-[11px] overflow-x-auto max-h-[60vh]">
                  {JSON.stringify(report, null, 2)}
                </pre>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default AIAnalysisModal;
