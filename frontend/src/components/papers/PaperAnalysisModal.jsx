import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { useToast } from '../common/Toast';
import LoadingSpinner from '../common/LoadingSpinner';
import {
  X,
  Sparkles,
  BookOpen,
  Layers,
  Table as TableIcon,
  Image as ImageIcon,
  Copy,
  Download,
  Check,
  Code,
  FileText,
} from 'lucide-react';

const PaperAnalysisModal = ({ paper, isOpen, onClose }) => {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [analysisData, setAnalysisData] = useState(null);
  const [copied, setCopied] = useState(false);
  const { addToast } = useToast();

  useEffect(() => {
    if (paper && isOpen) {
      fetchAnalysis();
    }
  }, [paper, isOpen]);

  const fetchAnalysis = async () => {
    setLoading(true);
    try {
      const response = await api.get(`/papers/${paper.id}/parsed`);
      setAnalysisData(response.data.structured_data);
    } catch (err) {
      addToast('Failed to analyze paper section structure.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleCopyJSON = () => {
    if (!analysisData) return;
    navigator.clipboard.writeText(JSON.stringify(analysisData, null, 2));
    setCopied(true);
    addToast('Structured JSON copied to clipboard!', 'success');
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadJSON = () => {
    if (!analysisData) return;
    const blob = new Blob([JSON.stringify(analysisData, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${paper.title.replace(/[^a-z0-9]/gi, '_')}_analysis.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  if (!isOpen || !paper) return null;

  const sections = analysisData?.sections || {};
  const metadata = analysisData?.metadata || {};
  const figures = analysisData?.figures || [];
  const tables = analysisData?.tables || [];

  const tabs = [
    { id: 'overview', name: 'Overview', icon: BookOpen },
    { id: 'sections', name: 'Academic Sections', icon: Layers },
    { id: 'tables', name: `Tables (${tables.length})`, icon: TableIcon },
    { id: 'figures', name: `Figures (${figures.length})`, icon: ImageIcon },
    { id: 'references', name: 'References', icon: FileText },
    { id: 'json', name: 'Raw JSON', icon: Code },
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/70 backdrop-blur-md transition-opacity">
      <div className="w-full max-w-4xl h-[90vh] glass-panel rounded-3xl shadow-2xl border border-white/20 dark:border-slate-800 flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="p-6 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50/50 dark:bg-slate-900/50 shrink-0">
          <div className="flex items-center space-x-3 truncate">
            <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-brand-600 to-indigo-600 text-white flex items-center justify-center shadow-lg shadow-brand-500/25 shrink-0">
              <Sparkles className="w-5 h-5 animate-pulse" />
            </div>
            <div className="truncate">
              <h2 className="text-base sm:text-lg font-extrabold text-slate-900 dark:text-white truncate">
                {paper.title}
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Intelligent PDF Extraction Engine Output
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2 shrink-0">
            <button
              onClick={handleCopyJSON}
              className="p-2 rounded-xl text-slate-500 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-800 transition-colors"
              title="Copy JSON"
            >
              {copied ? <Check className="w-4 h-4 text-emerald-500" /> : <Copy className="w-4 h-4" />}
            </button>
            <button
              onClick={handleDownloadJSON}
              className="p-2 rounded-xl text-slate-500 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-800 transition-colors"
              title="Download JSON"
            >
              <Download className="w-4 h-4" />
            </button>
            <button
              onClick={onClose}
              className="p-2 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-800 transition-colors"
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
                  ? 'border-brand-500 text-brand-600 dark:text-brand-400 bg-white dark:bg-slate-950 shadow-sm'
                  : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              <tab.icon className="w-3.5 h-3.5" />
              <span>{tab.name}</span>
            </button>
          ))}
        </div>

        {/* Modal Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {loading ? (
            <div className="py-20 flex justify-center">
              <LoadingSpinner size="lg" message="Analyzing PDF structure with PyMuPDF & pdfplumber..." />
            </div>
          ) : !analysisData ? (
            <p className="text-center text-xs text-slate-400">Failed to load analysis results.</p>
          ) : (
            <>
              {/* TAB 1: OVERVIEW */}
              {activeTab === 'overview' && (
                <div className="space-y-6">
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div className="p-4 rounded-2xl bg-slate-100/60 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center">
                      <p className="text-[10px] uppercase font-bold text-slate-400">Pages</p>
                      <p className="text-lg font-bold text-slate-900 dark:text-white mt-1">
                        {metadata.total_pages || paper.page_count}
                      </p>
                    </div>
                    <div className="p-4 rounded-2xl bg-slate-100/60 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center">
                      <p className="text-[10px] uppercase font-bold text-slate-400">Figures</p>
                      <p className="text-lg font-bold text-brand-500 mt-1">{figures.length}</p>
                    </div>
                    <div className="p-4 rounded-2xl bg-slate-100/60 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center">
                      <p className="text-[10px] uppercase font-bold text-slate-400">Tables</p>
                      <p className="text-lg font-bold text-indigo-500 mt-1">{tables.length}</p>
                    </div>
                    <div className="p-4 rounded-2xl bg-slate-100/60 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center">
                      <p className="text-[10px] uppercase font-bold text-slate-400">Keywords</p>
                      <p className="text-xs font-bold text-emerald-500 mt-2 truncate">
                        {metadata.keywords || 'Extracted'}
                      </p>
                    </div>
                  </div>

                  <div className="glass-card p-5 rounded-2xl border space-y-2">
                    <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                      Abstract
                    </h3>
                    <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                      {metadata.abstract || paper.abstract || 'No abstract extracted.'}
                    </p>
                  </div>

                  <div className="glass-card p-5 rounded-2xl border space-y-2">
                    <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                      Authors & Metadata
                    </h3>
                    <p className="text-xs text-slate-800 dark:text-slate-200 font-semibold">
                      {metadata.authors || paper.authors}
                    </p>
                  </div>
                </div>
              )}

              {/* TAB 2: ACADEMIC SECTIONS */}
              {activeTab === 'sections' && (
                <div className="space-y-5">
                  {[
                    { key: 'introduction', label: 'Introduction' },
                    { key: 'related_work', label: 'Related Work' },
                    { key: 'methodology', label: 'Methodology & Model Architecture' },
                    { key: 'dataset', label: 'Dataset & Preprocessing' },
                    { key: 'experiments', label: 'Experimental Setup' },
                    { key: 'results', label: 'Results & Findings' },
                    { key: 'discussion', label: 'Discussion' },
                    { key: 'conclusion', label: 'Conclusion' },
                    { key: 'future_work', label: 'Future Directions' },
                  ].map((sec) => {
                    const text = sections[sec.key];
                    if (!text) return null;
                    return (
                      <div
                        key={sec.key}
                        className="glass-card p-5 rounded-2xl border space-y-2"
                      >
                        <h4 className="text-xs font-bold text-brand-600 dark:text-brand-400 uppercase tracking-wider">
                          {sec.label}
                        </h4>
                        <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed whitespace-pre-line">
                          {text}
                        </p>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* TAB 3: TABLES */}
              {activeTab === 'tables' && (
                <div className="space-y-6">
                  {tables.length === 0 ? (
                    <p className="text-center text-xs text-slate-400 py-10">
                      No tabular data matrices detected in this document.
                    </p>
                  ) : (
                    tables.map((tbl) => (
                      <div key={tbl.table_id} className="glass-card p-4 rounded-2xl border space-y-3">
                        <p className="text-xs font-bold text-indigo-500">
                          Table {tbl.table_id} (Page {tbl.page})
                        </p>
                        <div className="overflow-x-auto border border-slate-200 dark:border-slate-800 rounded-xl">
                          <table className="w-full text-xs text-left divide-y divide-slate-200 dark:divide-slate-800">
                            {tbl.headers && tbl.headers.length > 0 && (
                              <thead className="bg-slate-100 dark:bg-slate-900 font-bold">
                                <tr>
                                  {tbl.headers.map((h, i) => (
                                    <th key={i} className="p-2 border-r border-slate-200 dark:border-slate-800 last:border-0">
                                      {h}
                                    </th>
                                  ))}
                                </tr>
                              </thead>
                            )}
                            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                              {tbl.data.map((row, rIdx) => (
                                <tr key={rIdx}>
                                  {row.map((cell, cIdx) => (
                                    <td key={cIdx} className="p-2 border-r border-slate-200 dark:border-slate-800 last:border-0">
                                      {cell}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}

              {/* TAB 4: FIGURES */}
              {activeTab === 'figures' && (
                <div className="space-y-4">
                  {figures.length === 0 ? (
                    <p className="text-center text-xs text-slate-400 py-10">
                      No figure captions extracted.
                    </p>
                  ) : (
                    figures.map((fig) => (
                      <div key={fig.figure_id} className="p-4 rounded-2xl bg-slate-100/60 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 flex items-start space-x-3 text-xs">
                        <ImageIcon className="w-5 h-5 text-brand-500 shrink-0 mt-0.5" />
                        <div>
                          <p className="font-bold text-slate-800 dark:text-slate-200">
                            Page {fig.page} • Figure #{fig.figure_id}
                          </p>
                          <p className="text-slate-600 dark:text-slate-400 mt-1">
                            {fig.caption}
                          </p>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}

              {/* TAB 5: REFERENCES */}
              {activeTab === 'references' && (
                <div className="glass-card p-5 rounded-2xl border">
                  <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">
                    References & Citations
                  </h4>
                  <p className="text-xs text-slate-700 dark:text-slate-300 whitespace-pre-line leading-relaxed">
                    {sections.references || 'No bibliography section parsed.'}
                  </p>
                </div>
              )}

              {/* TAB 6: RAW JSON */}
              {activeTab === 'json' && (
                <pre className="p-4 rounded-2xl bg-slate-950 text-emerald-400 font-mono text-[11px] overflow-x-auto max-h-[60vh]">
                  {JSON.stringify(analysisData, null, 2)}
                </pre>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default PaperAnalysisModal;
