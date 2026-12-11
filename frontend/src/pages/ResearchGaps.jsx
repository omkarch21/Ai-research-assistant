import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { useToast } from '../components/common/Toast';
import LoadingSpinner from '../components/common/LoadingSpinner';
import {
  Compass,
  Sparkles,
  Download,
  AlertTriangle,
  Lightbulb,
  GraduationCap,
  BookOpen,
  CheckSquare,
  Square,
  Activity,
  Target,
  ArrowUpRight,
  Award,
} from 'lucide-react';

const ResearchGaps = () => {
  const [availablePapers, setAvailablePapers] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [gapData, setGapData] = useState(null);
  const [loadingPapers, setLoadingPapers] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [activeTab, setActiveTab] = useState('thesis'); // 'gaps' | 'thesis' | 'publications'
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
      if (items.length > 0) {
        const initialSelected = items.map((p) => p.id);
        setSelectedIds(initialSelected);
        fetchGapAnalysis(initialSelected);
      }
    } catch (err) {
      addToast('Failed to fetch research papers for gap analysis.', 'error');
    } finally {
      setLoadingPapers(false);
    }
  };

  const togglePaperSelection = (id) => {
    setSelectedIds((prev) => {
      if (prev.includes(id)) {
        if (prev.length <= 1) {
          addToast('At least 1 paper must be selected for gap detection.', 'info');
          return prev;
        }
        return prev.filter((item) => item !== id);
      } else {
        return [...prev, id];
      }
    });
  };

  const fetchGapAnalysis = async (ids = selectedIds) => {
    if (ids.length === 0) {
      addToast('Select at least 1 paper to run gap detection.', 'error');
      return;
    }

    setAnalyzing(true);
    try {
      const response = await api.post('/gaps/analyze', {
        paper_ids: ids,
      });
      setGapData(response.data);
    } catch (err) {
      addToast('Failed to run gap detection engine.', 'error');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleExportJSON = async () => {
    if (selectedIds.length === 0) return;
    try {
      const response = await api.post(
        '/gaps/export',
        { paper_ids: selectedIds },
        { responseType: 'blob' }
      );
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'research_gap_analysis.json');
      document.body.appendChild(link);
      link.click();
      link.remove();
      addToast('JSON Gap Report exported successfully!', 'success');
    } catch (err) {
      addToast('Failed to export JSON report.', 'error');
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-zinc-900 dark:bg-zinc-900 p-6 sm:p-8 text-white shadow-sm border border-zinc-800">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-zinc-800 border border-zinc-700 text-xs font-semibold tracking-wide text-zinc-200">
              <Compass className="w-3.5 h-3.5 text-emerald-400" />
              <span>Phase 9 Active • Research Gap Engine</span>
            </div>
            <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight text-white">
              Intelligent Research Gap Radar
            </h1>
            <p className="text-xs sm:text-sm text-zinc-400 max-w-2xl leading-relaxed">
              Automatically identify missing work, methodological weaknesses, unsolved problems, and candidate Masters/PhD thesis topics and target publication venues.
            </p>
          </div>

          <div className="flex items-center space-x-3 shrink-0">
            <button
              onClick={handleExportJSON}
              disabled={selectedIds.length === 0 || analyzing}
              className="px-4 py-2.5 bg-white text-zinc-900 hover:bg-zinc-100 font-bold text-xs rounded-xl shadow-sm transition-all flex items-center space-x-2 disabled:opacity-50"
            >
              <Download className="w-4 h-4 text-emerald-600" />
              <span>Export JSON Report</span>
            </button>
          </div>
        </div>
      </div>

      {/* Paper Selection Controls */}
      {loadingPapers ? (
        <div className="py-10 flex justify-center">
          <LoadingSpinner size="md" message="Loading paper library..." />
        </div>
      ) : (
        <div className="glass-card p-5 rounded-3xl border space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
              Analyzed Publications ({selectedIds.length} Selected)
            </h3>
            <button
              onClick={() => fetchGapAnalysis()}
              disabled={analyzing || selectedIds.length === 0}
              className="px-4 py-2 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs shadow-md transition-all flex items-center space-x-1.5 disabled:opacity-50"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Detect Gaps & Ideas</span>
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
                      ? 'bg-amber-500/10 border-amber-500/40 text-amber-600 dark:text-amber-400 font-bold'
                      : 'bg-slate-50/50 dark:bg-slate-900/40 border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400'
                  }`}
                >
                  <div className="flex items-center space-x-2.5 truncate pr-2">
                    <BookOpen className="w-4 h-4 shrink-0 text-amber-500" />
                    <span className="truncate">{paper.title}</span>
                  </div>
                  {isChecked ? (
                    <CheckSquare className="w-4 h-4 text-amber-500 shrink-0" />
                  ) : (
                    <Square className="w-4 h-4 text-slate-400 shrink-0" />
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Gap Analysis Results & Visualizers */}
      {analyzing ? (
        <div className="py-20 flex justify-center">
          <LoadingSpinner size="lg" message="Scanning literature for unsolved research gaps and thesis topics..." />
        </div>
      ) : !gapData ? null : (
        <div className="space-y-8">
          {/* Severity Matrix Visualizers */}
          <div className="glass-card p-6 rounded-3xl border space-y-4">
            <div className="flex items-center space-x-2 text-amber-500 font-bold text-sm">
              <Activity className="w-4 h-4" />
              <span>Literature Deficit & Gap Severity Radar</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-4">
              {[
                { name: 'Scalability Gap', val: gapData.severity_scores.scalability_gap, color: 'from-amber-500 to-rose-500' },
                { name: 'Generalizability', val: gapData.severity_scores.generalizability_gap, color: 'from-purple-500 to-indigo-500' },
                { name: 'Dataset Diversity', val: gapData.severity_scores.dataset_diversity_gap, color: 'from-emerald-500 to-emerald-700' },
                { name: 'Algorithmic Complexity', val: gapData.severity_scores.algorithmic_complexity_gap, color: 'from-emerald-500 to-teal-500' },
                { name: 'Theoretical Rigor', val: gapData.severity_scores.theoretical_rigor_gap, color: 'from-rose-500 to-pink-500' },
              ].map((item) => (
                <div
                  key={item.name}
                  className="p-4 rounded-2xl bg-slate-100/60 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 space-y-2"
                >
                  <div className="flex items-center justify-between text-xs font-bold">
                    <span className="text-slate-700 dark:text-slate-300">{item.name}</span>
                    <span className="text-amber-500 font-mono">{item.val}%</span>
                  </div>
                  <div className="w-full h-2 bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className={`h-full bg-gradient-to-r ${item.color} rounded-full`}
                      style={{ width: `${item.val}%` }}
                    />
                  </div>
                  <p className="text-[10px] text-slate-400 font-semibold">
                    {item.val > 75 ? 'HIGH DEFICIT' : 'MODERATE DEFICIT'}
                  </p>
                </div>
              ))}
            </div>
          </div>

          {/* Navigation Tabs for Gap Sections */}
          <div className="glass-card p-2 rounded-2xl border flex items-center space-x-2 max-w-md">
            <button
              onClick={() => setActiveTab('thesis')}
              className={`flex-1 py-2 rounded-xl text-xs font-bold transition-all ${
                activeTab === 'thesis'
                  ? 'bg-amber-600 text-white shadow-md'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              Thesis Topics ({gapData.potential_thesis_topics.length})
            </button>
            <button
              onClick={() => setActiveTab('publications')}
              className={`flex-1 py-2 rounded-xl text-xs font-bold transition-all ${
                activeTab === 'publications'
                  ? 'bg-amber-600 text-white shadow-md'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              Target Publications ({gapData.potential_publications.length})
            </button>
            <button
              onClick={() => setActiveTab('gaps')}
              className={`flex-1 py-2 rounded-xl text-xs font-bold transition-all ${
                activeTab === 'gaps'
                  ? 'bg-amber-600 text-white shadow-md'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              Omissions & Gaps
            </button>
          </div>

          {/* TAB 1: THESIS TOPIC RECOMMENDATIONS */}
          {activeTab === 'thesis' && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {gapData.potential_thesis_topics.map((thesis, idx) => (
                <div
                  key={idx}
                  className="glass-card p-6 rounded-3xl border space-y-4 hover:shadow-xl transition-all flex flex-col justify-between"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="px-2.5 py-1 rounded-full bg-amber-500/10 text-amber-600 dark:text-amber-400 text-[11px] font-extrabold border border-amber-500/20">
                        {thesis.target_degree} Thesis Candidate
                      </span>
                    </div>

                    <h3 className="text-sm font-extrabold text-slate-900 dark:text-white leading-snug">
                      {thesis.title}
                    </h3>

                    <div className="space-y-2 text-xs">
                      <div>
                        <span className="font-bold text-slate-400 uppercase text-[10px] block">
                          Problem Statement:
                        </span>
                        <p className="text-slate-600 dark:text-slate-300 font-medium">
                          {thesis.problem_statement}
                        </p>
                      </div>

                      <div>
                        <span className="font-bold text-slate-400 uppercase text-[10px] block">
                          Proposed Methodology:
                        </span>
                        <p className="text-slate-600 dark:text-slate-300 font-medium">
                          {thesis.proposed_methodology}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="pt-3 border-t border-slate-200 dark:border-slate-800/80">
                    <span className="font-bold text-emerald-500 uppercase text-[10px] block">
                      Expected Scientific Impact:
                    </span>
                    <p className="text-xs font-semibold text-slate-700 dark:text-slate-200">
                      {thesis.expected_impact}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* TAB 2: TARGET PUBLICATION IDEAS */}
          {activeTab === 'publications' && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {gapData.potential_publications.map((pub, idx) => (
                <div
                  key={idx}
                  className="glass-card p-6 rounded-3xl border space-y-4 hover:shadow-xl transition-all flex flex-col justify-between"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="px-2.5 py-1 rounded-full bg-purple-500/10 text-purple-600 dark:text-purple-300 text-[11px] font-extrabold border border-purple-500/20">
                        Target Venue: {pub.target_venue}
                      </span>
                    </div>

                    <h3 className="text-sm font-extrabold text-slate-900 dark:text-white leading-snug">
                      {pub.proposed_title}
                    </h3>

                    <div className="space-y-2 text-xs">
                      <div>
                        <span className="font-bold text-slate-400 uppercase text-[10px] block">
                          Key Novelty Statement:
                        </span>
                        <p className="text-slate-600 dark:text-slate-300 font-medium">
                          {pub.key_novelty}
                        </p>
                      </div>

                      <div>
                        <span className="font-bold text-slate-400 uppercase text-[10px] block">
                          Experimental Setup:
                        </span>
                        <p className="text-slate-600 dark:text-slate-300 font-medium">
                          {pub.experimental_setup}
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* TAB 3: OMISSIONS & GAPS */}
          {activeTab === 'gaps' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="glass-card p-6 rounded-3xl border space-y-3">
                <h3 className="text-sm font-bold text-amber-500 flex items-center space-x-2">
                  <AlertTriangle className="w-4 h-4" />
                  <span>Missing Literature Work & Omissions</span>
                </h3>
                <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                  {gapData.missing_work.map((mw, idx) => (
                    <li key={idx} className="flex items-start space-x-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-amber-500 mt-1.5 shrink-0" />
                      <span>{mw}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="glass-card p-6 rounded-3xl border space-y-3">
                <h3 className="text-sm font-bold text-rose-500 flex items-center space-x-2">
                  <Target className="w-4 h-4" />
                  <span>Methodological Weaknesses & Bottlenecks</span>
                </h3>
                <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                  {gapData.weaknesses.map((w, idx) => (
                    <li key={idx} className="flex items-start space-x-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-rose-500 mt-1.5 shrink-0" />
                      <span>{w}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="glass-card p-6 rounded-3xl border space-y-3">
                <h3 className="text-sm font-bold text-indigo-400 flex items-center space-x-2">
                  <Lightbulb className="w-4 h-4" />
                  <span>Unsolved Scientific Problems</span>
                </h3>
                <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                  {gapData.unsolved_problems.map((up, idx) => (
                    <li key={idx} className="flex items-start space-x-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-indigo-500 mt-1.5 shrink-0" />
                      <span>{up}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="glass-card p-6 rounded-3xl border space-y-3">
                <h3 className="text-sm font-bold text-emerald-500 flex items-center space-x-2">
                  <Award className="w-4 h-4" />
                  <span>High-Impact Research Opportunities</span>
                </h3>
                <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                  {gapData.research_opportunities.map((ro, idx) => (
                    <li key={idx} className="flex items-start space-x-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mt-1.5 shrink-0" />
                      <span>{ro}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default ResearchGaps;
