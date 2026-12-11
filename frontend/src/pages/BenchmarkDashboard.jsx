import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { useToast } from '../components/common/Toast';
import {
  BarChart3,
  CheckCircle2,
  Cpu,
  FileCode,
  FileSpreadsheet,
  FileText,
  FlaskConical,
  Layers,
  Play,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Zap,
} from 'lucide-react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

const BenchmarkDashboard = () => {
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [running7Way, setRunning7Way] = useState(false);
  const [numPapers, setNumPapers] = useState(20);
  const [activeTab, setActiveTab] = useState('overview');
  const [benchmarkData, setBenchmarkData] = useState(null);
  const [hallucinationData, setHallucinationData] = useState(null);
  const [claimAnalysisData, setClaimAnalysisData] = useState(null);
  const [runningClaimEval, setRunningClaimEval] = useState(false);
  const [ieeePaper, setIeeePaper] = useState(null);
  const { addToast } = useToast();

  const token = localStorage.getItem('token');
  const authHeaders = { headers: { Authorization: `Bearer ${token}` } };

  useEffect(() => {
    fetchBenchmarkResults();
    fetchIeeePaper();
  }, []);

  const fetchBenchmarkResults = async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API_BASE_URL}/benchmarks/results`, authHeaders);
      setBenchmarkData(res.data);
    } catch (err) {
      addToast('Failed to load benchmark results.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const fetchIeeePaper = async () => {
    try {
      const res = await axios.get(`${API_BASE_URL}/benchmarks/ieee-paper`, authHeaders);
      setIeeePaper(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleRunBenchmark = async () => {
    const clampedN = Math.max(1, Math.min(100, Number(numPapers) || 20));
    setRunning(true);
    addToast(`Executing 5-Baseline Benchmark Pipeline on ${clampedN} papers...`, 'info');
    try {
      const res = await axios.post(`${API_BASE_URL}/benchmarks/run`, { num_papers: clampedN }, authHeaders);
      setBenchmarkData(res.data);
      addToast(`Benchmark Pipeline complete (${clampedN} papers)! Scores updated.`, 'success');
      fetchIeeePaper();
    } catch (err) {
      addToast('Failed to run benchmark pipeline.', 'error');
    } finally {
      setRunning(false);
    }
  };

  const handleExport = async (format) => {
    try {
      const response = await axios.post(
        `${API_BASE_URL}/benchmarks/export?format_type=${format}`,
        {},
        { ...authHeaders, responseType: 'blob' }
      );
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `benchmark_results.${format}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      addToast(`Downloaded benchmark results as ${format.toUpperCase()}`, 'success');
    } catch (err) {
      addToast('Export failed.', 'error');
    }
  };

  const handleCopyLatex = () => {
    if (ieeePaper?.latex_code) {
      navigator.clipboard.writeText(ieeePaper.latex_code);
      addToast('Copied IEEE LaTeX source code to clipboard!', 'success');
    }
  };

  const handleRun7WayEvaluation = async () => {
    const clampedN = Math.max(1, Math.min(100, Number(numPapers) || 10));
    setRunning7Way(true);
    addToast(`Running 7-Way Hallucination Reduction Evaluation (N=${clampedN})...`, 'info');
    try {
      const res = await axios.post(
        `${API_BASE_URL}/benchmarks/hallucination-eval?num_papers=${clampedN}`,
        {},
        authHeaders
      );
      setHallucinationData(res.data);
      addToast(`7-Way Hallucination Evaluation complete (N=${clampedN})!`, 'success');
    } catch (err) {
      addToast('Failed to run 7-Way Hallucination Evaluation.', 'error');
    } finally {
      setRunning7Way(false);
    }
  };

  const handleRunClaimAnalysis = async (offlineMode = false) => {
    const clampedN = Math.max(1, Math.min(100, Number(numPapers) || 20));
    setRunningClaimEval(true);
    addToast(`Running Claim-Level Hallucination Analysis (N=${clampedN})...`, 'info');
    try {
      const res = await axios.post(
        `${API_BASE_URL}/benchmarks/claim-hallucination-eval?num_papers=${clampedN}&offline_deterministic=${offlineMode}`,
        {},
        authHeaders
      );
      setClaimAnalysisData(res.data);
      addToast(`Claim-Level Analysis complete (N=${clampedN})!`, 'success');
    } catch (err) {
      addToast('Failed to run Claim-Level Analysis.', 'error');
    } finally {
      setRunningClaimEval(false);
    }
  };

  const handleExport7WayCSV = async () => {
    const clampedN = Math.max(1, Math.min(100, Number(numPapers) || 10));
    try {
      const response = await axios.post(
        `${API_BASE_URL}/benchmarks/hallucination-eval?num_papers=${clampedN}&format_type=csv`,
        {},
        { ...authHeaders, responseType: 'blob' }
      );
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'hallucination_7way_results.csv');
      document.body.appendChild(link);
      link.click();
      link.remove();
      addToast('Downloaded 7-way hallucination results CSV!', 'success');
    } catch (err) {
      addToast('Failed to export 7-way CSV.', 'error');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen p-8 flex flex-col items-center justify-center space-y-4">
        <div className="w-12 h-12 border-4 border-brand-500 border-t-transparent rounded-full animate-spin"></div>
        <p className="text-sm font-semibold text-slate-400">Loading Benchmark Evaluation Suite...</p>
      </div>
    );
  }

  const baselines = benchmarkData?.baseline_performances || [];
  const stats = benchmarkData?.statistical_analysis || [];

  return (
    <div className="p-6 sm:p-10 max-w-7xl mx-auto space-y-8">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 glass-panel p-6 sm:p-8 rounded-3xl border border-white/10 relative overflow-hidden">
        <div className="space-y-2 relative z-10">
          <div className="inline-flex items-center space-x-2 px-3 py-1 bg-brand-500/10 border border-brand-500/30 rounded-full text-brand-400 text-xs font-bold uppercase tracking-wider">
            <FlaskConical className="w-3.5 h-3.5" />
            <span>Phase 13: Empirical Evaluation Framework</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            Scientific Benchmark & Baseline Evaluation
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 max-w-2xl">
            Empirically comparing 5 Prompting Strategies across 100 Real Research Papers with Ground-Truth Annotations.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 relative z-10">
          <div className="flex items-center space-x-2 px-3 py-2 bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 rounded-xl">
            <label htmlFor="benchmark-n-select" className="text-xs font-bold text-zinc-600 dark:text-zinc-400">
              N =
            </label>
            <select
              id="benchmark-n-select"
              value={numPapers}
              onChange={(e) => setNumPapers(Number(e.target.value))}
              disabled={running}
              className="bg-transparent text-xs font-bold text-zinc-900 dark:text-white focus:outline-none cursor-pointer"
            >
              <option value={5} className="bg-white dark:bg-zinc-900">5 Papers (Quick Test)</option>
              <option value={10} className="bg-white dark:bg-zinc-900">10 Papers</option>
              <option value={20} className="bg-white dark:bg-zinc-900">20 Papers</option>
              <option value={50} className="bg-white dark:bg-zinc-900">50 Papers</option>
              <option value={100} className="bg-white dark:bg-zinc-900">100 Papers (Full Corpus)</option>
            </select>
          </div>
          <button
            onClick={handleRunBenchmark}
            disabled={running}
            className="px-5 py-3 bg-zinc-900 dark:bg-emerald-600 hover:bg-zinc-800 dark:hover:bg-emerald-500 text-white font-bold text-xs rounded-xl shadow-sm flex items-center space-x-2 transition-all disabled:opacity-50"
          >
            {running ? (
              <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
            ) : (
              <Play className="w-4 h-4 fill-white" />
            )}
            <span>{running ? `Running ${numPapers} Papers...` : `Run Benchmark (N=${numPapers})`}</span>
          </button>
          <button
            onClick={() => handleExport('csv')}
            className="px-4 py-3 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30 font-bold text-xs rounded-xl flex items-center space-x-1.5 transition-all"
          >
            <FileSpreadsheet className="w-4 h-4" />
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      {/* Top 4 Key Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="glass-panel p-5 rounded-2xl border border-white/10 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-brand-500/10 text-brand-400 flex items-center justify-center">
            <Sparkles className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase">Framework Win Rate</p>
            <h3 className="text-2xl font-black text-white">
              {typeof benchmarkData?.overall_win_rate_percentage === 'number'
                ? `${benchmarkData.overall_win_rate_percentage.toFixed(1)}%`
                : 'N/A'}
            </h3>
          </div>
        </div>

        <div className="glass-panel p-5 rounded-2xl border border-white/10 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-500/10 text-emerald-400 flex items-center justify-center">
            <CheckCircle2 className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase">Schema Adherence</p>
            <h3 className="text-2xl font-black text-emerald-400">
              {baselines.find((b) => b.method_name.includes('Proposed'))
                ? `${baselines.find((b) => b.method_name.includes('Proposed')).schema_adherence_score.toFixed(1)}%`
                : 'N/A'}
            </h3>
          </div>
        </div>

        <div className="glass-panel p-5 rounded-2xl border border-white/10 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-indigo-500/10 text-indigo-400 flex items-center justify-center">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase">Structural Reliability</p>
            <h3 className="text-2xl font-black text-indigo-400">
              {baselines.find((b) => b.method_name.includes('Proposed'))
                ? `${baselines.find((b) => b.method_name.includes('Proposed')).structural_reliability_score.toFixed(1)}%`
                : 'N/A'}
            </h3>
          </div>
        </div>

        <div className="glass-panel p-5 rounded-2xl border border-white/10 flex items-center space-x-4">
          <div className="w-12 h-12 rounded-xl bg-amber-500/10 text-amber-400 flex items-center justify-center">
            <TrendingUp className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-400 uppercase">Statistical Significance</p>
            <h3 className="text-xl font-black text-amber-400">
              {stats[0] ? `p = ${stats[0].p_value}` : 'N/A'}
            </h3>
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex space-x-3 border-b border-slate-800 pb-2">
        <button
          onClick={() => setActiveTab('overview')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all ${
            activeTab === 'overview'
              ? 'bg-brand-600 text-white shadow-lg shadow-brand-500/20'
              : 'text-slate-400 hover:text-white hover:bg-slate-800/50'
          }`}
        >
          Baseline Comparison Table
        </button>
        <button
          onClick={() => setActiveTab('stats')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all ${
            activeTab === 'stats'
              ? 'bg-brand-600 text-white shadow-lg shadow-brand-500/20'
              : 'text-slate-400 hover:text-white hover:bg-slate-800/50'
          }`}
        >
          Dynamic Statistical Significance (p-values)
        </button>
        <button
          onClick={() => setActiveTab('ieee')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all ${
            activeTab === 'ieee'
              ? 'bg-brand-600 text-white shadow-lg shadow-brand-500/20'
              : 'text-slate-400 hover:text-white hover:bg-slate-800/50'
          }`}
        >
          IEEE Paper & LaTeX Generator
        </button>
        <button
          onClick={() => setActiveTab('hallucination')}
          className={`px-4 py-2 text-xs font-bold rounded-xl transition-all ${
            activeTab === 'hallucination'
              ? 'bg-brand-600 text-white shadow-lg shadow-brand-500/20'
              : 'text-slate-400 hover:text-white hover:bg-slate-800/50'
          }`}
        >
          Hallucination Reduction (7-Way)
        </button>
      </div>

      {/* Tab 1: Baseline Comparison Table */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="glass-panel rounded-3xl border border-white/10 overflow-hidden shadow-2xl">
            <div className="p-6 border-b border-white/10 flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-white">Comparative Matrix (N = 100 Real Research Papers)</h3>
                <p className="text-xs text-slate-400">Comparing 5 Prompting Strategies across 9 Evaluation Metrics</p>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-900/80 text-slate-400 font-bold uppercase border-b border-slate-800">
                  <tr>
                    <th className="p-4">Prompting Strategy</th>
                    <th className="p-4 text-center">Accuracy (%)</th>
                    <th className="p-4 text-center">Schema Adherence (%)</th>
                    <th className="p-4 text-center">Structural Reliability (%)</th>
                    <th className="p-4 text-center">F1 Score</th>
                    <th className="p-4 text-center">ROUGE-L</th>
                    <th className="p-4 text-center">Hallucination Rate (%)</th>
                    <th className="p-4 text-center">Latency (ms)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {baselines.map((b, idx) => {
                    const isProposed = b.method_name.includes('Proposed');
                    return (
                      <tr
                        key={idx}
                        className={`transition-colors ${
                          isProposed ? 'bg-brand-500/10 font-bold text-white' : 'hover:bg-slate-800/30'
                        }`}
                      >
                        <td className="p-4 flex items-center space-x-2">
                          {isProposed && <Sparkles className="w-4 h-4 text-amber-400 shrink-0" />}
                          <span>{b.method_name}</span>
                        </td>
                        <td className="p-4 text-center font-bold text-brand-400">{b.accuracy_score.toFixed(1)}%</td>
                        <td className="p-4 text-center font-bold text-emerald-400">{b.schema_adherence_score.toFixed(1)}%</td>
                        <td className="p-4 text-center font-bold text-indigo-400">{b.structural_reliability_score.toFixed(1)}%</td>
                        <td className="p-4 text-center">{b.f1_score.toFixed(4)}</td>
                        <td className="p-4 text-center">{b.rouge_l.toFixed(4)}</td>
                        <td className="p-4 text-center text-rose-400 font-bold">{b.hallucination_rate.toFixed(1)}%</td>
                        <td className="p-4 text-center text-slate-400">{b.execution_time_ms} ms</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Dynamic Statistical Analysis */}
      {activeTab === 'stats' && (
        <div className="space-y-6">
          <div className="glass-panel p-6 rounded-3xl border border-white/10 space-y-6">
            <div>
              <h3 className="text-lg font-bold text-white">Dynamic Student's t-test & Confidence Interval Metrics</h3>
              <p className="text-xs text-slate-400">
                Calculated dynamically from sample experimental runs (Proposed Framework vs Best Baseline: Chain-of-Thought).
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {stats.map((s, idx) => (
                <div key={idx} className="p-5 rounded-2xl bg-slate-900/60 border border-slate-800 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase text-slate-400">{s.metric_name}</span>
                    {s.is_statistically_significant ? (
                      <span className="px-2.5 py-1 bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 rounded-full text-[10px] font-bold">
                        p &lt; 0.001 (Statistically Significant)
                      </span>
                    ) : (
                      <span className="px-2.5 py-1 bg-slate-700 text-slate-300 rounded-full text-[10px] font-bold">
                        p &ge; 0.001 (Not Significant)
                      </span>
                    )}
                  </div>

                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="p-3 bg-slate-800/40 rounded-xl">
                      <span className="text-slate-400 block text-[10px]">Proposed Mean</span>
                      <span className="text-base font-black text-brand-400">{s.proposed_framework_mean}</span>
                    </div>
                    <div className="p-3 bg-slate-800/40 rounded-xl">
                      <span className="text-slate-400 block text-[10px]">Best Baseline Mean</span>
                      <span className="text-base font-black text-slate-300">{s.best_baseline_mean}</span>
                    </div>
                  </div>

                  <div className="pt-2 text-xs space-y-1 text-slate-400 border-t border-slate-800/60">
                    <div className="flex justify-between">
                      <span>Improvement:</span>
                      <span className="font-bold text-emerald-400">+{s.percentage_improvement}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span>t-Statistic:</span>
                      <span className="font-mono text-slate-200">{s.t_statistic}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>Exact p-Value:</span>
                      <span className="font-mono text-amber-400">{s.p_value}</span>
                    </div>
                    <div className="flex justify-between">
                      <span>95% Confidence Interval:</span>
                      <span className="font-mono text-slate-300">[{s.confidence_interval_95.join(', ')}]</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: IEEE Paper Generator */}
      {activeTab === 'ieee' && ieeePaper && (
        <div className="space-y-6">
          <div className="glass-panel p-6 rounded-3xl border border-white/10 space-y-6">
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-base font-bold text-white">IEEE Conference Paper Manuscript & LaTeX Tables</h3>
                <p className="text-xs text-slate-400">Publication-ready text and LaTeX code generated automatically from benchmark runs.</p>
              </div>
              <button
                onClick={handleCopyLatex}
                className="px-4 py-2 bg-brand-600 hover:bg-brand-500 text-white font-bold text-xs rounded-xl flex items-center space-x-2 shadow-lg transition-all"
              >
                <FileCode className="w-4 h-4" />
                <span>Copy LaTeX Code</span>
              </button>
            </div>

            {/* Abstract */}
            <div className="space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">Abstract</h4>
              <p className="text-xs text-slate-300 leading-relaxed p-4 bg-slate-900/80 rounded-2xl border border-slate-800 italic">
                "{ieeePaper.abstract}"
              </p>
            </div>

            {/* LaTeX Code Box */}
            <div className="space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">IEEE LaTeX Source Code (`.tex`)</h4>
              <pre className="p-4 bg-slate-950 text-emerald-400 font-mono text-[11px] rounded-2xl border border-slate-800 overflow-x-auto max-h-96 leading-relaxed">
                {ieeePaper.latex_code}
              </pre>
            </div>
          </div>
        </div>
      )}

      {/* Tab 4: 7-Way Hallucination Reduction Benchmark */}
      {activeTab === 'hallucination' && (
        <div className="space-y-6">
          <div className="glass-panel p-6 rounded-3xl border border-white/10 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-base font-bold text-white">
                  7-Way Hallucination Reduction & Claim Verification Benchmark
                </h3>
                <p className="text-xs text-slate-400">
                  Compares Zero-Shot, Basic, CoT, Few-Shot, Proposed, Proposed + RAG, and Proposed + RAG + Claim-Level Verification.
                </p>
              </div>
              <div className="flex items-center space-x-3">
                <button
                  onClick={handleRun7WayEvaluation}
                  disabled={running7Way}
                  className="px-4 py-2.5 bg-zinc-900 dark:bg-emerald-600 hover:bg-zinc-800 dark:hover:bg-emerald-500 text-white font-bold text-xs rounded-xl flex items-center space-x-2 transition-all disabled:opacity-50"
                >
                  {running7Way ? (
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <Play className="w-4 h-4 fill-white" />
                  )}
                  <span>{running7Way ? `Evaluating N=${numPapers}...` : `Run 7-Way Eval (N=${numPapers})`}</span>
                </button>
                <button
                  onClick={handleExport7WayCSV}
                  className="px-4 py-2.5 bg-emerald-500/10 hover:bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 font-bold text-xs rounded-xl flex items-center space-x-1.5 transition-all"
                >
                  <FileSpreadsheet className="w-4 h-4" />
                  <span>Export 7-Way CSV</span>
                </button>
              </div>
            </div>

            {hallucinationData?.hallucination_significance_vs_zero_shot && (
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 text-xs">
                <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800">
                  <span className="text-slate-400 block text-[10px] uppercase">Zero-Shot Hallucination</span>
                  <span className="text-xl font-black text-rose-400">
                    {hallucinationData.hallucination_significance_vs_zero_shot.zero_shot_mean_hallucination}%
                  </span>
                </div>
                <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800">
                  <span className="text-slate-400 block text-[10px] uppercase">Verified + RAG Hallucination</span>
                  <span className="text-xl font-black text-emerald-400">
                    {hallucinationData.hallucination_significance_vs_zero_shot.verified_rag_mean_hallucination}%
                  </span>
                </div>
                <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800">
                  <span className="text-slate-400 block text-[10px] uppercase">t-Statistic</span>
                  <span className="text-xl font-black text-white">
                    {hallucinationData.hallucination_significance_vs_zero_shot.t_statistic}
                  </span>
                </div>
                <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800">
                  <span className="text-slate-400 block text-[10px] uppercase">p-Value</span>
                  <span className="text-xl font-black text-amber-400">
                    {hallucinationData.hallucination_significance_vs_zero_shot.p_value}
                  </span>
                </div>
              </div>
            )}

            {!hallucinationData ? (
              <div className="py-12 text-center text-xs text-slate-400">
                Click <strong>Run 7-Way Eval (N={numPapers})</strong> above to evaluate RAG + Claim-Level Verification against all baselines.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="bg-slate-900/80 text-slate-400 font-bold uppercase border-b border-slate-800">
                    <tr>
                      <th className="p-4">Approach</th>
                      <th className="p-4 text-center">Accuracy (%)</th>
                      <th className="p-4 text-center">Hallucination (%)</th>
                      <th className="p-4 text-center">Faithfulness (%)</th>
                      <th className="p-4 text-center">Citation Acc (%)</th>
                      <th className="p-4 text-center">Evidence Cov (%)</th>
                      <th className="p-4 text-center">Schema (%)</th>
                      <th className="p-4 text-center">Abstention (%)</th>
                      <th className="p-4 text-center">Latency (ms)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {hallucinationData.methods.map((m, idx) => {
                      const isVerified = m.method_name.includes('Claim-Level Verification');
                      return (
                        <tr
                          key={idx}
                          className={isVerified ? 'bg-emerald-500/10 font-bold text-white' : 'hover:bg-slate-800/30'}
                        >
                          <td className="p-4">{m.method_name}</td>
                          <td className="p-4 text-center text-emerald-400">{m.accuracy_score.toFixed(1)}%</td>
                          <td className="p-4 text-center text-rose-400">{m.hallucination_rate.toFixed(1)}%</td>
                          <td className="p-4 text-center text-emerald-400">{m.faithfulness.toFixed(1)}%</td>
                          <td className="p-4 text-center">{m.citation_accuracy.toFixed(1)}%</td>
                          <td className="p-4 text-center">{m.evidence_coverage.toFixed(1)}%</td>
                          <td className="p-4 text-center">{m.schema_adherence_score.toFixed(1)}%</td>
                          <td className="p-4 text-center">{m.abstention_accuracy.toFixed(1)}%</td>
                          <td className="p-4 text-center text-slate-400">{m.execution_time_ms} ms</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Phase 8: Claim-Level Hallucination Analysis Dashboard */}
          <div className="glass-panel p-6 rounded-3xl border border-white/10 space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-base font-bold text-white">
                  Claim-Level Hallucination Analysis Dashboard
                </h3>
                <p className="text-xs text-slate-400">
                  Evaluates Unsupported, Contradicted, Partially Supported, and Supported claims + Citation Precision.
                </p>
              </div>
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => handleRunClaimAnalysis(false)}
                  disabled={runningClaimEval}
                  className="px-4 py-2.5 bg-zinc-900 dark:bg-emerald-600 hover:bg-zinc-800 dark:hover:bg-emerald-500 text-white font-bold text-xs rounded-xl flex items-center space-x-2 transition-all disabled:opacity-50"
                >
                  <span>{runningClaimEval ? `Analyzing N=${numPapers}...` : `Run Claim Analysis (N=${numPapers})`}</span>
                </button>
              </div>
            </div>

            {claimAnalysisData?.overall_summary && (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 text-xs">
                  <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Overall Hallucination</span>
                    <span className="text-lg font-black text-rose-400">
                      {claimAnalysisData.overall_summary.overall_hallucination_rate}%
                    </span>
                  </div>
                  <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Factual Accuracy</span>
                    <span className="text-lg font-black text-emerald-400">
                      {claimAnalysisData.overall_summary.factual_accuracy_pct}%
                    </span>
                  </div>
                  <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Citation Precision</span>
                    <span className="text-lg font-black text-emerald-400">
                      {claimAnalysisData.overall_summary.citation_precision_pct}%
                    </span>
                  </div>
                  <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Evidence Coverage</span>
                    <span className="text-lg font-black text-white">
                      {claimAnalysisData.overall_summary.evidence_coverage_pct}%
                    </span>
                  </div>
                  <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Unsupported Claims</span>
                    <span className="text-lg font-black text-amber-400">
                      {claimAnalysisData.overall_summary.unsupported_claim_count}
                    </span>
                  </div>
                  <div className="p-3.5 rounded-2xl bg-slate-900/60 border border-slate-800">
                    <span className="text-slate-400 block text-[10px] uppercase">Contradicted Claims</span>
                    <span className="text-lg font-black text-rose-400">
                      {claimAnalysisData.overall_summary.contradicted_claim_count}
                    </span>
                  </div>
                </div>

                {/* Strategy-wise Claim Comparison */}
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs text-slate-300">
                    <thead className="bg-slate-900/80 text-slate-400 font-bold uppercase border-b border-slate-800">
                      <tr>
                        <th className="p-3">Strategy</th>
                        <th className="p-3 text-center">Hallucination (%)</th>
                        <th className="p-3 text-center">Factual Acc (%)</th>
                        <th className="p-3 text-center">Evidence Cov (%)</th>
                        <th className="p-3 text-center">Citation Prec (%)</th>
                        <th className="p-3 text-center">Partial Claims</th>
                        <th className="p-3 text-center">Unsupported</th>
                        <th className="p-3 text-center">Schema (%)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {claimAnalysisData.strategy_comparison.map((s, idx) => (
                        <tr
                          key={idx}
                          className={s.strategy.includes('Proposed') ? 'bg-emerald-500/10 font-bold text-white' : ''}
                        >
                          <td className="p-3">{s.strategy}</td>
                          <td className="p-3 text-center text-rose-400">{s.hallucination_rate}%</td>
                          <td className="p-3 text-center text-emerald-400">{s.factual_accuracy}%</td>
                          <td className="p-3 text-center">{s.evidence_coverage}%</td>
                          <td className="p-3 text-center">{s.citation_precision}%</td>
                          <td className="p-3 text-center text-amber-400">{s.partially_supported_claims}</td>
                          <td className="p-3 text-center">{s.unsupported_claims}</td>
                          <td className="p-3 text-center">{s.schema_adherence}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Metric Formula Definitions */}
                <div className="p-4 rounded-2xl bg-slate-900/50 border border-slate-800 text-[11px] text-slate-400 space-y-1">
                  <p className="font-bold text-slate-200">Metric Calculation Methodology:</p>
                  <p>• <strong>Hallucination Rate</strong> = (Unsupported + Contradicted Claims) / Total Evaluated Claims × 100</p>
                  <p>• <strong>Factual Accuracy & Evidence Coverage</strong> = Supported Claims / Total Evaluated Claims × 100</p>
                  <p>• <strong>Citation Precision</strong> = Citations Validated Against Paper Bounds & Chunks / Total Citations × 100</p>
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default BenchmarkDashboard;
