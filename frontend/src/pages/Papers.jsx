import React, { useState, useEffect, useCallback } from 'react';
import api from '../services/api';
import { useToast } from '../components/common/Toast';
import PaperCard from '../components/papers/PaperCard';
import PaperTableView from '../components/papers/PaperTableView';
import PaperUploadModal from '../components/papers/PaperUploadModal';
import RenamePaperModal from '../components/papers/RenamePaperModal';
import PaperAnalysisModal from '../components/papers/PaperAnalysisModal';
import AIAnalysisModal from '../components/papers/AIAnalysisModal';
import LoadingSpinner from '../components/common/LoadingSpinner';
import {
  UploadCloud,
  Search,
  Grid,
  List,
  Filter,
  ChevronLeft,
  ChevronRight,
  BookOpen,
  Trash2,
} from 'lucide-react';

const Papers = () => {
  const [papers, setPapers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [yearFilter, setYearFilter] = useState('');
  const [viewMode, setViewMode] = useState('grid');
  const [page, setPage] = useState(1);
  const [limit] = useState(12);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);

  // Modals state
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [paperToRename, setPaperToRename] = useState(null);
  const [paperToDelete, setPaperToDelete] = useState(null);
  const [paperToAnalyze, setPaperToAnalyze] = useState(null);
  const [paperToAIAnalyze, setPaperToAIAnalyze] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const { addToast } = useToast();

  const fetchPapers = useCallback(async () => {
    setLoading(true);
    try {
      const params = { page, limit };
      if (search.trim()) params.search = search.trim();
      if (yearFilter) params.year = yearFilter;

      const response = await api.get('/papers', { params });
      setPapers(response.data.items);
      setTotal(response.data.total);
      setTotalPages(response.data.pages);
    } catch (err) {
      addToast('Failed to fetch research papers.', 'error');
    } finally {
      setLoading(false);
    }
  }, [page, limit, search, yearFilter, addToast]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchPapers();
    }, 300);
    return () => clearTimeout(timer);
  }, [fetchPapers]);

  const handleDeleteConfirmed = async () => {
    if (!paperToDelete) return;
    setDeleting(true);
    try {
      await api.delete(`/papers/${paperToDelete.id}`);
      addToast('Paper deleted successfully.', 'success');
      setPaperToDelete(null);
      fetchPapers();
    } catch (err) {
      addToast('Failed to delete paper.', 'error');
    } finally {
      setDeleting(false);
    }
  };

  const handleDownload = async (paper) => {
    try {
      const response = await api.get(`/papers/${paper.id}/download`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', paper.filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      addToast('Failed to download paper file.', 'error');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white tracking-tight">
            Research Paper Library
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-1">
            Manage your scientific literature repository with OpenAI AI Insights & PyMuPDF analysis.
          </p>
        </div>

        <button
          onClick={() => setIsUploadOpen(true)}
          className="px-5 py-3 rounded-2xl bg-gradient-to-r from-brand-600 to-indigo-600 hover:from-brand-500 hover:to-indigo-500 text-white font-bold text-xs shadow-lg shadow-brand-500/25 flex items-center space-x-2 shrink-0 transition-all"
        >
          <UploadCloud className="w-4 h-4" />
          <span>Upload Research Papers</span>
        </button>
      </div>

      {/* Controls Bar (Search, Filters, Grid/Table view) */}
      <div className="glass-card p-4 rounded-2xl border flex flex-col md:flex-row md:items-center justify-between gap-4">
        {/* Search */}
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search title, author, keyword, DOI..."
            className="w-full pl-10 pr-4 py-2 text-xs bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500 text-slate-900 dark:text-white placeholder:text-slate-400"
          />
        </div>

        {/* Filter Dropdown & View Mode Switcher */}
        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-2 text-xs text-slate-500">
            <Filter className="w-3.5 h-3.5" />
            <select
              value={yearFilter}
              onChange={(e) => {
                setYearFilter(e.target.value);
                setPage(1);
              }}
              className="py-1.5 px-3 bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 rounded-xl font-semibold text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              <option value="">All Years</option>
              <option value="2024">2024</option>
              <option value="2023">2023</option>
              <option value="2022">2022</option>
              <option value="2021">2021</option>
            </select>
          </div>

          <div className="h-5 w-[1px] bg-slate-200 dark:bg-slate-800"></div>

          {/* Grid / Table Toggle */}
          <div className="flex items-center p-1 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <button
              onClick={() => setViewMode('grid')}
              className={`p-1.5 rounded-lg transition-colors ${
                viewMode === 'grid'
                  ? 'bg-white dark:bg-slate-800 text-brand-500 shadow-sm'
                  : 'text-slate-400 hover:text-slate-600 dark:hover:text-slate-200'
              }`}
              title="Grid View"
            >
              <Grid className="w-4 h-4" />
            </button>
            <button
              onClick={() => setViewMode('table')}
              className={`p-1.5 rounded-lg transition-colors ${
                viewMode === 'table'
                  ? 'bg-white dark:bg-slate-800 text-brand-500 shadow-sm'
                  : 'text-slate-400 hover:text-slate-600 dark:hover:text-slate-200'
              }`}
              title="Table View"
            >
              <List className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Content Rendering */}
      {loading ? (
        <div className="py-20 flex justify-center">
          <LoadingSpinner size="lg" message="Loading research papers..." />
        </div>
      ) : papers.length === 0 ? (
        <div className="glass-card rounded-3xl border p-12 text-center space-y-4">
          <div className="w-16 h-16 mx-auto rounded-3xl bg-brand-500/10 text-brand-500 flex items-center justify-center">
            <BookOpen className="w-8 h-8" />
          </div>
          <h3 className="text-lg font-bold text-slate-900 dark:text-white">
            No Research Papers Found
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 max-w-sm mx-auto">
            {search || yearFilter
              ? 'No papers matched your search criteria.'
              : 'Upload PDF papers to trigger the OpenAI AI Analysis Engine.'}
          </p>
          <button
            onClick={() => setIsUploadOpen(true)}
            className="px-4 py-2.5 bg-brand-500 hover:bg-brand-600 text-white font-semibold text-xs rounded-xl shadow-md transition-all inline-flex items-center space-x-2"
          >
            <UploadCloud className="w-4 h-4" />
            <span>Upload Your First Paper</span>
          </button>
        </div>
      ) : viewMode === 'grid' ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {papers.map((paper) => (
            <PaperCard
              key={paper.id}
              paper={paper}
              onRename={(p) => setPaperToRename(p)}
              onDelete={(p) => setPaperToDelete(p)}
              onDownload={handleDownload}
              onAnalyze={(p) => setPaperToAnalyze(p)}
              onAIAnalysis={(p) => setPaperToAIAnalyze(p)}
            />
          ))}
        </div>
      ) : (
        <PaperTableView
          papers={papers}
          onRename={(p) => setPaperToRename(p)}
          onDelete={(p) => setPaperToDelete(p)}
          onDownload={handleDownload}
          onAnalyze={(p) => setPaperToAnalyze(p)}
          onAIAnalysis={(p) => setPaperToAIAnalyze(p)}
        />
      )}

      {/* Pagination Footer */}
      {!loading && totalPages > 1 && (
        <div className="flex items-center justify-between pt-4 border-t border-slate-200 dark:border-slate-800 text-xs">
          <p className="text-slate-500 dark:text-slate-400">
            Showing <span className="font-semibold text-slate-800 dark:text-slate-200">{papers.length}</span> of{' '}
            <span className="font-semibold text-slate-800 dark:text-slate-200">{total}</span> papers
          </p>

          <div className="flex items-center space-x-2">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 disabled:opacity-40 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="font-bold text-slate-800 dark:text-slate-200 px-2">
              Page {page} of {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 disabled:opacity-40 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Upload Modal */}
      <PaperUploadModal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
        onUploadSuccess={fetchPapers}
      />

      {/* Rename Modal */}
      <RenamePaperModal
        paper={paperToRename}
        isOpen={!!paperToRename}
        onClose={() => setPaperToRename(null)}
        onSuccess={fetchPapers}
      />

      {/* Section Analysis Explorer Modal */}
      <PaperAnalysisModal
        paper={paperToAnalyze}
        isOpen={!!paperToAnalyze}
        onClose={() => setPaperToAnalyze(null)}
      />

      {/* OpenAI AI Analysis Report Explorer Modal */}
      <AIAnalysisModal
        paper={paperToAIAnalyze}
        isOpen={!!paperToAIAnalyze}
        onClose={() => setPaperToAIAnalyze(null)}
      />

      {/* Delete Confirmation Modal */}
      {paperToDelete && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm">
          <div className="w-full max-w-md glass-panel p-6 rounded-3xl border border-white/20 dark:border-slate-800 space-y-4 text-center">
            <div className="w-12 h-12 mx-auto rounded-2xl bg-rose-500/10 text-rose-500 flex items-center justify-center">
              <Trash2 className="w-6 h-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">
              Delete Research Paper?
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Are you sure you want to delete <span className="font-semibold text-slate-800 dark:text-slate-200">"{paperToDelete.title}"</span>? This will permanently remove the paper record and PDF file.
            </p>
            <div className="flex items-center justify-center space-x-3 pt-2">
              <button
                onClick={() => setPaperToDelete(null)}
                disabled={deleting}
                className="px-4 py-2 text-xs font-semibold rounded-xl border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                Cancel
              </button>
              <button
                onClick={handleDeleteConfirmed}
                disabled={deleting}
                className="px-5 py-2 text-xs font-bold rounded-xl bg-rose-600 hover:bg-rose-500 text-white shadow-md shadow-rose-500/20"
              >
                {deleting ? 'Deleting...' : 'Delete Permanently'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Papers;
