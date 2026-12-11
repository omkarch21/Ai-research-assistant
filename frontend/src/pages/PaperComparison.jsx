import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { useToast } from '../components/common/Toast';
import LoadingSpinner from '../components/common/LoadingSpinner';
import {
  Layers,
  Download,
  FileSpreadsheet,
  CheckSquare,
  Square,
  BarChart2,
  Sparkles,
  Check,
  AlertCircle,
  FileText,
} from 'lucide-react';

const PaperComparison = () => {
  const [availablePapers, setAvailablePapers] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [matrixData, setMatrixData] = useState(null);
  const [loadingPapers, setLoadingPapers] = useState(true);
  const [generating, setGenerating] = useState(false);
  const { addToast } = useToast();

  useEffect(() => {
    fetchAvailablePapers();
  }, []);

  const fetchAvailablePapers = async () => {
    setLoadingPapers(true);
    try {
      const response = await api.get('/papers?limit=50');
      const items = response.data.items;
      setAvailablePapers(items);
      if (items.length >= 2) {
        const initialSelected = [items[0].id, items[1].id];
        setSelectedIds(initialSelected);
        fetchComparison(initialSelected);
      }
    } catch (err) {
      addToast('Failed to fetch research papers for comparison.', 'error');
    } finally {
      setLoadingPapers(false);
    }
  };

  const togglePaperSelection = (id) => {
    setSelectedIds((prev) => {
      if (prev.includes(id)) {
        if (prev.length <= 2) {
          addToast('At least 2 papers must be selected for comparison.', 'info');
          return prev;
        }
        return prev.filter((item) => item !== id);
      } else {
        if (prev.length >= 6) {
          addToast('Maximum 6 papers can be compared side-by-side.', 'info');
          return prev;
        }
        return [...prev, id];
      }
    });
  };

  const fetchComparison = async (ids = selectedIds) => {
    if (ids.length < 2) {
      addToast('Select at least 2 papers to compare.', 'error');
      return;
    }

    setGenerating(true);
    try {
      const response = await api.post('/comparison/matrix', {
        paper_ids: ids,
      });
      setMatrixData(response.data);
    } catch (err) {
      addToast('Failed to generate comparison matrix.', 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleExportCSV = async () => {
    if (selectedIds.length < 2) return;
    try {
      const response = await api.post(
        '/comparison/export/csv',
        { paper_ids: selectedIds },
        { responseType: 'blob' }
      );
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'literature_comparison_matrix.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      addToast('CSV export downloaded successfully!', 'success');
    } catch (err) {
      addToast('Failed to export CSV matrix.', 'error');
    }
  };

  const handleExportJSON = () => {
    if (!matrixData) return;
    const blob = new Blob([JSON.stringify(matrixData, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `literature_comparison_report.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    addToast('Report JSON downloaded!', 'success');
  };

  const dimensions = [
    { key: 'research_problem', name: 'Research Problem' },
    { key: 'objectives', name: 'Objectives', isList: true },
    { key: 'dataset', name: 'Dataset Analysis' },
    { key: 'algorithm', name: 'Algorithms & Approach' },
    { key: 'model', name: 'Model Category' },
    { key: 'accuracy', name: 'Accuracy Metric' },
    { key: 'precision', name: 'Precision Metric' },
    { key: 'recall', name: 'Recall Metric' },
    { key: 'f1_score', name: 'F1 Score Metric' },
    { key: 'advantages', name: 'Key Advantages', isList: true },
    { key: 'limitations', name: 'Limitations', isList: true },
    { key: 'future_work', name: 'Future Directions' },
    { key: 'research_gap', name: 'Identified Research Gap' },
    { key: 'novel_contributions', name: 'Novel Contributions', isList: true },
  ];

  return (
    <div className="space-y-8 pb-12">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-zinc-900 dark:bg-zinc-900 p-6 sm:p-8 text-white shadow-sm border border-zinc-800">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-zinc-800 border border-zinc-700 text-xs font-semibold tracking-wide text-zinc-200">
              <Layers className="w-3.5 h-3.5 text-emerald-400" />
              <span>Phase 7 Active • Multi-Paper Comparison Engine</span>
            </div>
            <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight text-white">
              Literature Comparative Matrix
            </h1>
            <p className="text-xs sm:text-sm text-zinc-400 max-w-2xl leading-relaxed">
              Compare 2 to 6 scientific papers side-by-side across 14 key literature dimensions with CSV export and quantitative performance visualizers.
            </p>
          </div>

          <div className="flex items-center space-x-3 shrink-0">
            <button
              onClick={handleExportCSV}
              disabled={selectedIds.length < 2 || generating}
              className="px-4 py-2.5 bg-white text-zinc-900 hover:bg-zinc-100 font-bold text-xs rounded-xl shadow-sm transition-all flex items-center space-x-2 disabled:opacity-50"
            >
              <FileSpreadsheet className="w-4 h-4 text-emerald-600" />
              <span>Export CSV</span>
            </button>
            <button
              onClick={handleExportJSON}
              disabled={!matrixData || generating}
              className="px-4 py-2.5 bg-zinc-800 hover:bg-zinc-700 text-white border border-zinc-700 font-bold text-xs rounded-xl transition-all flex items-center space-x-2 disabled:opacity-50"
            >
              <Download className="w-4 h-4" />
              <span>Report JSON</span>
            </button>
          </div>
        </div>
      </div>

      {/* Paper Multi-Select Bar */}
      {loadingPapers ? (
        <div className="py-10 flex justify-center">
          <LoadingSpinner size="md" message="Loading paper repository..." />
        </div>
      ) : availablePapers.length < 2 ? (
        <div className="glass-card p-8 rounded-3xl text-center space-y-3">
          <AlertCircle className="w-8 h-8 text-amber-400 mx-auto" />
          <h3 className="text-base font-bold text-slate-900 dark:text-white">
            Upload At Least 2 Papers
          </h3>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            You need at least 2 research papers in your library to generate a comparative analysis matrix.
          </p>
        </div>
      ) : (
        <div className="glass-card p-5 rounded-3xl border space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
              Select Papers to Compare ({selectedIds.length} Selected)
            </h3>
            <button
              onClick={() => fetchComparison()}
              disabled={generating || selectedIds.length < 2}
              className="px-4 py-2 rounded-xl bg-brand-500 hover:bg-brand-600 text-white font-bold text-xs shadow-md transition-all flex items-center space-x-1.5 disabled:opacity-50"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Update Matrix</span>
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
            {availablePapers.map((paper) => {
              const isChecked = selectedIds.includes(paper.id);
              return (
                <div
                  key={paper.id}
                  onClick={() => togglePaperSelection(paper.id)}
                  className={`p-3 rounded-2xl border cursor-pointer flex items-center justify-between text-xs transition-all ${
                    isChecked
                      ? 'bg-brand-500/10 border-brand-500/40 text-brand-600 dark:text-brand-300 font-bold'
                      : 'bg-slate-50/50 dark:bg-slate-900/40 border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400'
                  }`}
                >
                  <div className="flex items-center space-x-2.5 truncate pr-2">
                    <FileText className="w-4 h-4 shrink-0 text-brand-500" />
                    <span className="truncate">{paper.title}</span>
                  </div>
                  {isChecked ? (
                    <CheckSquare className="w-4 h-4 text-brand-500 shrink-0" />
                  ) : (
                    <Square className="w-4 h-4 text-slate-400 shrink-0" />
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Comparative Matrix & Metric Charts */}
      {generating ? (
        <div className="py-20 flex justify-center">
          <LoadingSpinner size="lg" message="Synthesizing multi-paper comparative matrix..." />
        </div>
      ) : !matrixData ? null : (
        <div className="space-y-8">
          {/* Quantitative Metrics Bar Charts */}
          <div className="glass-card p-6 rounded-3xl border space-y-4">
            <div className="flex items-center space-x-2 text-indigo-500 font-bold text-sm">
              <BarChart2 className="w-4 h-4" />
              <span>Quantitative Performance Benchmark Comparison</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
              {['Accuracy', 'Precision', 'Recall', 'F1 Score'].map((metricName) => {
                const attrKey = metricName.toLowerCase().replace(' ', '_');
                return (
                  <div
                    key={metricName}
                    className="p-4 rounded-2xl bg-slate-100/60 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 space-y-3"
                  >
                    <p className="text-xs font-bold text-slate-400 uppercase tracking-wider">
                      {metricName}
                    </p>
                    <div className="space-y-2">
                      {matrixData.papers.map((p) => {
                        const val = p.metrics_numeric?.[attrKey];
                        const hasVal = typeof val === 'number' && !isNaN(val);
                        return (
                          <div key={p.paper_id} className="space-y-1">
                            <div className="flex justify-between text-[11px] font-semibold">
                              <span className="text-slate-700 dark:text-slate-300 truncate max-w-[120px]">
                                {p.title}
                              </span>
                              <span className="text-brand-500 font-mono">
                                {hasVal ? `${val}%` : 'N/A'}
                              </span>
                            </div>
                            <div className="w-full h-1.5 bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
                              {hasVal ? (
                                <div
                                  className="h-full bg-gradient-to-r from-brand-500 to-indigo-600 rounded-full"
                                  style={{ width: `${Math.min(100, val)}%` }}
                                />
                              ) : (
                                <div className="h-full bg-slate-300 dark:bg-slate-700 rounded-full w-full opacity-30" />
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Side-by-Side 14-Dimension Table Matrix */}
          <div className="glass-card rounded-3xl border overflow-hidden">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 bg-slate-100/50 dark:bg-slate-900/50 font-bold text-sm text-slate-900 dark:text-white flex items-center justify-between">
              <span>14-Dimension Scientific Comparative Matrix</span>
              <span className="text-xs text-slate-400 font-normal">
                {matrixData.total_papers} Papers Compared
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse min-w-[700px]">
                <thead>
                  <tr className="bg-slate-100/80 dark:bg-slate-900/80 text-slate-500 dark:text-slate-400 text-xs font-bold uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
                    <th className="py-4 px-4 sticky left-0 z-20 bg-slate-100 dark:bg-slate-900 w-48 shadow-sm">
                      Dimension / Metric
                    </th>
                    {matrixData.papers.map((p) => (
                      <th key={p.paper_id} className="py-4 px-4 min-w-[240px]">
                        <div className="space-y-1">
                          <p className="font-extrabold text-brand-600 dark:text-brand-400 text-sm line-clamp-2">
                            {p.title}
                          </p>
                          <p className="text-[11px] font-medium text-slate-400 normal-case line-clamp-1">
                            {p.authors} ({p.year || 'N/A'})
                          </p>
                        </div>
                      </th>
                    ))}
                  </tr>
                </thead>

                <tbody className="divide-y divide-slate-200 dark:divide-slate-800 text-xs">
                  {dimensions.map((dim) => (
                    <tr
                      key={dim.key}
                      className="hover:bg-slate-50/60 dark:hover:bg-slate-900/30 transition-colors"
                    >
                      {/* Dimension Name Column */}
                      <td className="py-4 px-4 font-bold text-slate-800 dark:text-slate-200 sticky left-0 z-10 bg-white dark:bg-slate-950 border-r border-slate-200 dark:border-slate-800 shadow-sm">
                        {dim.name}
                      </td>

                      {/* Paper Columns */}
                      {matrixData.papers.map((p) => {
                        const val = p[dim.key];
                        return (
                          <td
                            key={p.paper_id}
                            className="py-4 px-4 align-top text-slate-600 dark:text-slate-300 leading-relaxed border-r border-slate-200/50 dark:border-slate-800/50 last:border-0"
                          >
                            {dim.isList && Array.isArray(val) ? (
                              <ul className="space-y-1.5">
                                {val.map((item, idx) => (
                                  <li key={idx} className="flex items-start space-x-1.5">
                                    <span className="w-1.5 h-1.5 rounded-full bg-brand-500 mt-1.5 shrink-0" />
                                    <span>{item}</span>
                                  </li>
                                ))}
                              </ul>
                            ) : (
                              <span>{val || 'N/A'}</span>
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default PaperComparison;
