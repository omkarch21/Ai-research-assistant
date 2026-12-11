import React from 'react';
import {
  FileText,
  Calendar,
  BookOpen,
  Download,
  Edit2,
  Trash2,
  ExternalLink,
  Sparkles,
  BrainCircuit,
} from 'lucide-react';

const PaperCard = ({ paper, onRename, onDelete, onDownload, onAnalyze, onAIAnalysis }) => {
  return (
    <div className="glass-card rounded-2xl p-5 border flex flex-col justify-between hover:shadow-xl hover:-translate-y-1 transition-all duration-200 group">
      <div className="space-y-3">
        {/* Badges Header */}
        <div className="flex items-center justify-between text-[11px] font-semibold">
          <div className="flex items-center space-x-2">
            {paper.publication_year ? (
              <span className="px-2.5 py-0.5 rounded-md bg-brand-500/10 text-brand-600 dark:text-brand-400 border border-brand-500/20 flex items-center">
                <Calendar className="w-3 h-3 mr-1" />
                {paper.publication_year}
              </span>
            ) : (
              <span className="px-2.5 py-0.5 rounded-md bg-slate-200 dark:bg-slate-800 text-slate-500">
                Unknown Year
              </span>
            )}

            {paper.journal && (
              <span className="px-2 py-0.5 rounded-md bg-purple-500/10 text-purple-600 dark:text-purple-300 border border-purple-500/20 truncate max-w-[120px]">
                {paper.journal}
              </span>
            )}
          </div>

          <span className="text-[10px] text-slate-400 font-mono">
            {paper.page_count} pgs • {(paper.file_size / (1024 * 1024)).toFixed(1)}MB
          </span>
        </div>

        {/* Paper Title */}
        <h3 className="text-sm font-bold text-slate-900 dark:text-white line-clamp-2 leading-snug group-hover:text-brand-500 transition-colors">
          {paper.title}
        </h3>

        {/* Authors */}
        <p className="text-xs font-medium text-slate-500 dark:text-slate-400 line-clamp-1">
          <span className="font-semibold text-slate-700 dark:text-slate-300">Authors:</span>{' '}
          {paper.authors || 'Unknown Authors'}
        </p>

        {/* Abstract Preview */}
        {paper.abstract ? (
          <p className="text-[11px] text-slate-500 dark:text-slate-400 line-clamp-3 leading-relaxed bg-slate-50 dark:bg-slate-900/60 p-2.5 rounded-xl border border-slate-200/60 dark:border-slate-800/60">
            {paper.abstract}
          </p>
        ) : (
          <p className="text-[11px] text-slate-400 italic">No abstract section extracted.</p>
        )}

        {/* DOI Link if present */}
        {paper.doi && (
          <a
            href={`https://doi.org/${paper.doi}`}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center space-x-1 text-[11px] font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
          >
            <span>DOI: {paper.doi}</span>
            <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>

      {/* Footer Action Controls */}
      <div className="pt-4 mt-4 border-t border-slate-200 dark:border-slate-800/80 flex items-center justify-between gap-1">
        <div className="flex items-center space-x-1.5">
          <button
            onClick={() => onAIAnalysis(paper)}
            className="px-2.5 py-1.5 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white text-xs font-bold shadow-md shadow-purple-500/20 flex items-center space-x-1 transition-all"
            title="OpenAI 17-field Scientific Report"
          >
            <BrainCircuit className="w-3.5 h-3.5" />
            <span>AI Insights</span>
          </button>
          <button
            onClick={() => onAnalyze(paper)}
            className="px-2.5 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800/80 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-semibold transition-all flex items-center space-x-1"
            title="PyMuPDF / pdfplumber Structure"
          >
            <Sparkles className="w-3.5 h-3.5 text-brand-500" />
            <span>Structure</span>
          </button>
        </div>

        <div className="flex items-center space-x-1">
          <button
            onClick={() => onDownload(paper)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-brand-500 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            title="Download PDF File"
          >
            <Download className="w-4 h-4" />
          </button>
          <button
            onClick={() => onRename(paper)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-brand-500 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            title="Edit Title / Metadata"
          >
            <Edit2 className="w-4 h-4" />
          </button>
          <button
            onClick={() => onDelete(paper)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors"
            title="Delete Paper"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default PaperCard;
