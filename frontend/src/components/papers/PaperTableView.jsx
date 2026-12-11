import React from 'react';
import { Download, Edit2, Trash2, FileText, Calendar, Sparkles, BrainCircuit } from 'lucide-react';

const PaperTableView = ({ papers, onRename, onDelete, onDownload, onAnalyze, onAIAnalysis }) => {
  return (
    <div className="glass-card rounded-2xl border overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-slate-100/70 dark:bg-slate-900/70 text-slate-500 dark:text-slate-400 text-xs font-bold uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
              <th className="py-3.5 px-4">Research Paper Title</th>
              <th className="py-3.5 px-4">Authors</th>
              <th className="py-3.5 px-4">Year / Journal</th>
              <th className="py-3.5 px-4">Details</th>
              <th className="py-3.5 px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800 text-xs">
            {papers.map((paper) => (
              <tr
                key={paper.id}
                className="hover:bg-slate-50/80 dark:hover:bg-slate-900/40 transition-colors"
              >
                {/* Title */}
                <td className="py-4 px-4 max-w-xs">
                  <div className="flex items-start space-x-3">
                    <FileText className="w-4 h-4 text-brand-500 shrink-0 mt-0.5" />
                    <div>
                      <p className="font-bold text-slate-900 dark:text-white line-clamp-1 hover:text-brand-500">
                        {paper.title}
                      </p>
                      <p className="text-[11px] text-slate-400 line-clamp-1 mt-0.5">
                        {paper.abstract || 'No abstract text'}
                      </p>
                    </div>
                  </div>
                </td>

                {/* Authors */}
                <td className="py-4 px-4 font-medium text-slate-700 dark:text-slate-300 max-w-[180px] truncate">
                  {paper.authors || 'Unknown'}
                </td>

                {/* Year / Journal / DOI */}
                <td className="py-4 px-4">
                  <div className="space-y-1">
                    <span className="inline-flex items-center px-2 py-0.5 rounded bg-brand-500/10 text-brand-600 dark:text-brand-400 font-semibold text-[10px]">
                      <Calendar className="w-3 h-3 mr-1" />
                      {paper.publication_year || 'N/A'}
                    </span>
                    {paper.journal && (
                      <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 truncate max-w-[140px]">
                        {paper.journal}
                      </p>
                    )}
                  </div>
                </td>

                {/* Pages & Size */}
                <td className="py-4 px-4 text-slate-500 font-mono text-[11px]">
                  {paper.page_count} pgs • {(paper.file_size / (1024 * 1024)).toFixed(1)}MB
                </td>

                {/* Actions */}
                <td className="py-4 px-4 text-right">
                  <div className="flex items-center justify-end space-x-1.5">
                    <button
                      onClick={() => onAIAnalysis(paper)}
                      className="px-2.5 py-1 rounded-xl bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white text-[11px] font-bold shadow-sm flex items-center space-x-1"
                    >
                      <BrainCircuit className="w-3 h-3" />
                      <span>AI Insights</span>
                    </button>
                    <button
                      onClick={() => onAnalyze(paper)}
                      className="px-2 py-1 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-[11px] font-semibold flex items-center space-x-1"
                    >
                      <Sparkles className="w-3 h-3 text-brand-500" />
                      <span>Structure</span>
                    </button>
                    <button
                      onClick={() => onDownload(paper)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-brand-500 transition-colors"
                      title="Download PDF"
                    >
                      <Download className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => onRename(paper)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-brand-500 transition-colors"
                      title="Rename Title"
                    >
                      <Edit2 className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => onDelete(paper)}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500 transition-colors"
                      title="Delete Paper"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default PaperTableView;
