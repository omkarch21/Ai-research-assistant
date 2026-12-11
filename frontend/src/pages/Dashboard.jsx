import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/common/Toast';
import api from '../services/api';
import LoadingSpinner from '../components/common/LoadingSpinner';
import {
  FileText,
  Upload,
  BookOpen,
  Sparkles,
  TrendingUp,
  Cpu,
  Database,
  PieChart as PieChartIcon,
  BarChart2,
  LineChart as LineChartIcon,
  Grid,
  Download,
  Search,
  ArrowUpRight,
  Layers,
  CheckCircle,
} from 'lucide-react';

const Dashboard = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { addToast } = useToast();

  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetchDashboardAnalytics();
  }, []);

  const fetchDashboardAnalytics = async () => {
    setLoading(true);
    try {
      const response = await api.get('/analytics/dashboard');
      setAnalytics(response.data);
    } catch (err) {
      addToast('Failed to load literature analytics.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleExportDashboard = async () => {
    try {
      const response = await api.get('/analytics/export', { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'literature_analytics_dashboard.json');
      document.body.appendChild(link);
      link.click();
      link.remove();
      addToast('Dashboard Analytics exported successfully!', 'success');
    } catch (err) {
      addToast('Failed to export dashboard.', 'error');
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Welcome Banner & Export Actions */}
      <div className="relative overflow-hidden rounded-3xl bg-zinc-900 dark:bg-zinc-900 p-6 sm:p-8 text-white shadow-sm border border-zinc-800">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-zinc-800 border border-zinc-700 text-xs font-semibold tracking-wide text-zinc-200">
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
              <span>Scientific Literature Workspace • Analytics Overview</span>
            </div>
            <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight text-white">
              Welcome back, {user?.full_name || 'Researcher'}
            </h1>
            <p className="text-xs sm:text-sm text-zinc-400 max-w-xl leading-relaxed">
              Real-time scientific literature metrics, domain distributions, dataset/algorithm rankings, and publication trends.
            </p>
          </div>

          <div className="flex items-center space-x-3 shrink-0">
            <button
              onClick={() => navigate('/papers')}
              className="px-4 py-2.5 bg-white text-brand-700 hover:bg-slate-100 font-bold text-xs rounded-xl shadow-md transition-all flex items-center space-x-2"
            >
              <Upload className="w-4 h-4" />
              <span>Upload Paper</span>
            </button>
            <button
              onClick={handleExportDashboard}
              className="px-4 py-2.5 bg-white/20 hover:bg-white/30 text-white font-bold text-xs rounded-xl backdrop-blur-md transition-all flex items-center space-x-2"
            >
              <Download className="w-4 h-4" />
              <span>Export Dashboard</span>
            </button>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="py-20 flex justify-center">
          <LoadingSpinner size="lg" message="Computing literature analytics and trends..." />
        </div>
      ) : !analytics ? null : (
        <div className="space-y-8">
          {/* Top 4 Key Stat Widgets */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <div className="glass-card p-6 rounded-3xl border space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                  Total Papers
                </span>
                <div className="w-9 h-9 rounded-2xl bg-brand-500/10 text-brand-500 flex items-center justify-center font-bold">
                  <BookOpen className="w-5 h-5" />
                </div>
              </div>
              <div className="flex items-baseline space-x-2">
                <span className="text-3xl font-extrabold text-slate-900 dark:text-white">
                  {analytics.total_papers}
                </span>
                <span className="text-xs font-bold text-emerald-500 flex items-center">
                  <TrendingUp className="w-3 h-3 mr-0.5" />
                  +{analytics.research_growth_rate}%
                </span>
              </div>
              <p className="text-[11px] text-slate-400">
                {analytics.processed_papers} Structured JSON Extracted
              </p>
            </div>

            <div className="glass-card p-6 rounded-3xl border space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                  Research Domains
                </span>
                <div className="w-9 h-9 rounded-2xl bg-purple-500/10 text-purple-500 flex items-center justify-center font-bold">
                  <PieChartIcon className="w-5 h-5" />
                </div>
              </div>
              <div className="flex items-baseline space-x-2">
                <span className="text-3xl font-extrabold text-slate-900 dark:text-white">
                  {analytics.domain_distribution.length}
                </span>
                <span className="text-xs text-slate-400 font-semibold">Subfields</span>
              </div>
              <p className="text-[11px] text-slate-400">
                Top: {analytics.domain_distribution[0]?.domain || 'Machine Learning'}
              </p>
            </div>

            <div className="glass-card p-6 rounded-3xl border space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                  DOI Coverage
                </span>
                <div className="w-9 h-9 rounded-2xl bg-emerald-500/10 text-emerald-500 flex items-center justify-center font-bold">
                  <CheckCircle className="w-5 h-5" />
                </div>
              </div>
              <div className="flex items-baseline space-x-2">
                <span className="text-3xl font-extrabold text-slate-900 dark:text-white">
                  {analytics.citation_stats.doi_coverage_percentage}%
                </span>
                <span className="text-xs text-emerald-500 font-bold">Indexed</span>
              </div>
              <p className="text-[11px] text-slate-400">
                Est. Citations: {analytics.citation_stats.estimated_total_citations}
              </p>
            </div>

            <div className="glass-card p-6 rounded-3xl border space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                  Avg Publication Year
                </span>
                <div className="w-9 h-9 rounded-2xl bg-amber-500/10 text-amber-500 flex items-center justify-center font-bold">
                  <LineChartIcon className="w-5 h-5" />
                </div>
              </div>
              <div className="flex items-baseline space-x-2">
                <span className="text-3xl font-extrabold text-slate-900 dark:text-white">
                  {analytics.citation_stats.avg_publication_year}
                </span>
              </div>
              <p className="text-[11px] text-slate-400">Recent Literature Index</p>
            </div>
          </div>

          {/* Search & Filter Bar */}
          <div className="glass-card p-4 rounded-2xl border flex items-center space-x-3">
            <Search className="w-4 h-4 text-slate-400 ml-2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter analytics by domain, algorithm, dataset..."
              className="flex-1 bg-transparent text-xs font-medium text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none"
            />
          </div>

          {/* Grid Row 1: Pie Chart (Domains) & Bar Chart (Top Datasets & Algorithms) */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* PIE / DONUT CHART CARD */}
            <div className="glass-card p-6 rounded-3xl border space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center space-x-2">
                  <PieChartIcon className="w-4 h-4 text-brand-500" />
                  <span>Research Domains Distribution</span>
                </h3>
                <span className="text-[11px] font-semibold text-slate-400">Pie / Donut View</span>
              </div>

              <div className="flex flex-col sm:flex-row items-center justify-around gap-6 py-4">
                {/* SVG Donut Chart */}
                <div className="relative w-40 h-40 shrink-0">
                  <svg className="w-full h-full transform -rotate-90" viewBox="0 0 36 36">
                    <path
                      className="text-slate-200 dark:text-slate-800"
                      strokeWidth="3.8"
                      stroke="currentColor"
                      fill="none"
                      d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                    />
                    {analytics.domain_distribution.map((item, idx) => {
                      const dashArray = `${item.percentage} ${100 - item.percentage}`;
                      const dashOffset = analytics.domain_distribution
                        .slice(0, idx)
                        .reduce((acc, curr) => acc - curr.percentage, 0);
                      return (
                        <circle
                          key={item.domain}
                          stroke={item.color}
                          strokeWidth="3.8"
                          strokeDasharray={dashArray}
                          strokeDashoffset={dashOffset}
                          strokeLinecap="round"
                          fill="none"
                          cx="18"
                          cy="18"
                          r="15.9155"
                        />
                      );
                    })}
                  </svg>
                  <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                    <span className="text-lg font-extrabold text-slate-900 dark:text-white">
                      {analytics.total_papers}
                    </span>
                    <span className="text-[10px] text-slate-400 font-bold uppercase">Papers</span>
                  </div>
                </div>

                {/* Legend List */}
                <div className="space-y-2.5 w-full sm:w-auto">
                  {analytics.domain_distribution.map((item) => (
                    <div key={item.domain} className="flex items-center justify-between text-xs space-x-4">
                      <div className="flex items-center space-x-2">
                        <span
                          className="w-3 h-3 rounded-full shrink-0"
                          style={{ backgroundColor: item.color }}
                        />
                        <span className="font-semibold text-slate-700 dark:text-slate-300">
                          {item.domain}
                        </span>
                      </div>
                      <span className="font-mono text-slate-500 font-bold">{item.percentage}%</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* BAR CHART CARD (Top Datasets & Algorithms) */}
            <div className="glass-card p-6 rounded-3xl border space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center space-x-2">
                  <BarChart2 className="w-4 h-4 text-purple-500" />
                  <span>Top Datasets & Algorithms Frequency Ranking</span>
                </h3>
              </div>

              <div className="space-y-3 py-2">
                <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                  Top Algorithms:
                </p>
                {analytics.top_algorithms.slice(0, 3).map((item) => (
                  <div key={item.name} className="space-y-1">
                    <div className="flex justify-between text-xs font-semibold">
                      <span className="text-slate-700 dark:text-slate-300">{item.name}</span>
                      <span className="text-purple-500 font-mono font-bold">{item.count} papers ({item.percentage}%)</span>
                    </div>
                    <div className="w-full h-2 bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-purple-500 to-indigo-600 rounded-full"
                        style={{ width: `${Math.min(100, item.percentage * 2)}%` }}
                      />
                    </div>
                  </div>
                ))}

                <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider pt-2">
                  Top Datasets:
                </p>
                {analytics.top_datasets.slice(0, 2).map((item) => (
                  <div key={item.name} className="space-y-1">
                    <div className="flex justify-between text-xs font-semibold">
                      <span className="text-slate-700 dark:text-slate-300">{item.name}</span>
                      <span className="text-brand-500 font-mono font-bold">{item.count} papers</span>
                    </div>
                    <div className="w-full h-2 bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-zinc-700 to-emerald-600 rounded-full"
                        style={{ width: `${Math.min(100, item.percentage * 2)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Grid Row 2: Line Chart (Publication Trends) & Heatmap Matrix */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* LINE CHART (Publication Trends) */}
            <div className="glass-card p-6 rounded-3xl border space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center space-x-2">
                  <LineChartIcon className="w-4 h-4 text-emerald-500" />
                  <span>Publication Year Timeline Trends</span>
                </h3>
              </div>

              <div className="flex items-end justify-between space-x-2 pt-6 pb-2 h-36">
                {analytics.publication_trends.map((pt) => {
                  const heightPct = Math.min(100, (pt.paper_count / Math.max(1, analytics.total_papers)) * 200 + 20);
                  return (
                    <div key={pt.year} className="flex-1 flex flex-col items-center space-y-2 group">
                      <span className="text-[10px] font-mono text-emerald-400 font-bold opacity-0 group-hover:opacity-100 transition-opacity">
                        {pt.paper_count}
                      </span>
                      <div
                        className="w-full bg-gradient-to-t from-emerald-600 to-teal-400 rounded-t-xl group-hover:brightness-125 transition-all"
                        style={{ height: `${heightPct}%` }}
                      />
                      <span className="text-[10px] text-slate-400 font-semibold">{pt.year}</span>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* HEATMAP MATRIX */}
            <div className="glass-card p-6 rounded-3xl border space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white flex items-center space-x-2">
                  <Grid className="w-4 h-4 text-amber-500" />
                  <span>Domain x Method Complexity Heatmap Matrix</span>
                </h3>
              </div>

              <div className="grid grid-cols-2 gap-3 py-2">
                {analytics.heatmap_matrix.map((cell, idx) => (
                  <div
                    key={idx}
                    className="p-3 rounded-2xl bg-amber-500/10 border border-amber-500/20 text-xs flex items-center justify-between"
                  >
                    <div>
                      <span className="font-bold text-slate-800 dark:text-slate-200 block">
                        {cell.category}
                      </span>
                      <span className="text-[10px] text-amber-500 font-semibold">
                        {cell.complexity} Complexity
                      </span>
                    </div>
                    <span className="w-7 h-7 rounded-full bg-amber-500 text-white font-mono font-bold text-xs flex items-center justify-center">
                      {cell.count}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Dashboard;
