import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { useToast } from '../components/common/Toast';
import LoadingSpinner from '../components/common/LoadingSpinner';
import {
  FileText,
  Download,
  Copy,
  Check,
  Sparkles,
  BookOpen,
  CheckSquare,
  Square,
  FileCheck,
  Bookmark,
  Layers,
  Zap,
} from 'lucide-react';

const LiteratureReview = () => {
  const [availablePapers, setAvailablePapers] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [citationStyle, setCitationStyle] = useState('IEEE');
  const [reviewData, setReviewData] = useState(null);
  const [loadingPapers, setLoadingPapers] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [copied, setCopied] = useState(false);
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
        fetchReview(initialSelected, 'IEEE');
      }
    } catch (err) {
      addToast('Failed to fetch research papers for review generation.', 'error');
    } finally {
      setLoadingPapers(false);
    }
  };

  const togglePaperSelection = (id) => {
    setSelectedIds((prev) => {
      if (prev.includes(id)) {
        if (prev.length <= 1) {
          addToast('At least 1 paper must be selected for review.', 'info');
          return prev;
        }
        return prev.filter((item) => item !== id);
      } else {
        return [...prev, id];
      }
    });
  };

  const fetchReview = async (ids = selectedIds, style = citationStyle) => {
    if (ids.length === 0) {
      addToast('Select at least 1 paper to generate literature review.', 'error');
      return;
    }

    setGenerating(true);
    try {
      const response = await api.post('/review/generate', {
        paper_ids: ids,
        citation_style: style,
      });
      setReviewData(response.data);
    } catch (err) {
      addToast('Failed to generate publication literature review.', 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleExportDOCX = async () => {
    if (selectedIds.length === 0) return;
    try {
      const response = await api.post(
        '/review/export/docx',
        { paper_ids: selectedIds, citation_style: citationStyle },
        { responseType: 'blob' }
      );
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `literature_review_${citationStyle.toLowerCase()}.docx`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      addToast('DOCX Word manuscript exported successfully!', 'success');
    } catch (err) {
      addToast('Failed to export DOCX document.', 'error');
    }
  };

  const handleExportMarkdown = async () => {
    if (selectedIds.length === 0) return;
    try {
      const response = await api.post(
        '/review/export/markdown',
        { paper_ids: selectedIds, citation_style: citationStyle },
        { responseType: 'blob' }
      );
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `literature_review_${citationStyle.toLowerCase()}.md`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      addToast('Markdown document exported successfully!', 'success');
    } catch (err) {
      addToast('Failed to export Markdown document.', 'error');
    }
  };

  const handleCopyText = () => {
    if (!reviewData) return;
    let fullText = `${reviewData.title}\n\n`;
    for (const [secName, secContent] of Object.entries(reviewData.sections)) {
      fullText += `## ${secName}\n${secContent}\n\n`;
    }
    navigator.clipboard.writeText(fullText);
    setCopied(true);
    addToast('Literature Review text copied to clipboard!', 'success');
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-zinc-900 dark:bg-zinc-900 p-6 sm:p-8 text-white shadow-sm border border-zinc-800">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-zinc-800 border border-zinc-700 text-xs font-semibold tracking-wide text-zinc-200">
              <FileCheck className="w-3.5 h-3.5 text-emerald-400" />
              <span>Phase 8 Active • Publication-Grade Generator</span>
            </div>
            <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight text-white">
              Literature Review Generator
            </h1>
            <p className="text-xs sm:text-sm text-zinc-400 max-w-2xl leading-relaxed">
              Synthesize multi-paper literature into an 8-section manuscript with formatted citations (IEEE, APA, BibTeX, MLA) and DOCX / Markdown downloads.
            </p>
          </div>

          <div className="flex items-center space-x-3 shrink-0">
            <button
              onClick={handleExportDOCX}
              disabled={selectedIds.length === 0 || generating}
              className="px-4 py-2.5 bg-white text-zinc-900 hover:bg-zinc-100 font-bold text-xs rounded-xl shadow-sm transition-all flex items-center space-x-2 disabled:opacity-50"
            >
              <Download className="w-4 h-4 text-emerald-600" />
              <span>Export DOCX (Word)</span>
            </button>
            <button
              onClick={handleExportMarkdown}
              disabled={selectedIds.length === 0 || generating}
              className="px-4 py-2.5 bg-zinc-800 hover:bg-zinc-700 text-white border border-zinc-700 font-bold text-xs rounded-xl transition-all flex items-center space-x-2 disabled:opacity-50"
            >
              <FileText className="w-4 h-4" />
              <span>Export Markdown</span>
            </button>
          </div>
        </div>
      </div>

      {/* Controls Bar: Paper Selector & Citation Format Picker */}
      {loadingPapers ? (
        <div className="py-10 flex justify-center">
          <LoadingSpinner size="md" message="Loading paper library..." />
        </div>
      ) : (
        <div className="glass-card p-5 rounded-3xl border space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            {/* Citation Format Switcher */}
            <div className="flex items-center space-x-3">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                Citation Standard:
              </span>
              <div className="flex items-center p-1 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
                {['IEEE', 'APA', 'BibTeX', 'MLA'].map((style) => (
                  <button
                    key={style}
                    onClick={() => {
                      setCitationStyle(style);
                      fetchReview(selectedIds, style);
                    }}
                    className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                      citationStyle === style
                        ? 'bg-brand-500 text-white shadow-sm'
                        : 'text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
                    }`}
                  >
                    {style}
                  </button>
                ))}
              </div>
            </div>

            <button
              onClick={() => fetchReview()}
              disabled={generating || selectedIds.length === 0}
              className="px-5 py-2.5 rounded-2xl bg-gradient-to-r from-brand-600 to-indigo-600 hover:from-brand-500 hover:to-indigo-500 text-white font-bold text-xs shadow-md shadow-brand-500/20 flex items-center space-x-2 disabled:opacity-50 transition-all"
            >
              <Sparkles className="w-4 h-4 animate-pulse" />
              <span>Synthesize 8-Section Review</span>
            </button>
          </div>

          {/* Paper Checkbox Grid */}
          <div className="pt-2 border-t border-slate-200 dark:border-slate-800 space-y-2">
            <p className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
              Included Publications ({selectedIds.length} Selected)
            </p>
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
                      <BookOpen className="w-4 h-4 shrink-0 text-brand-500" />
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
        </div>
      )}

      {/* Manuscript Content Viewer */}
      {generating ? (
        <div className="py-20 flex justify-center">
          <LoadingSpinner size="lg" message="Synthesizing publication-grade literature review manuscript..." />
        </div>
      ) : !reviewData ? null : (
        <div className="glass-card rounded-3xl border overflow-hidden">
          {/* Manuscript Toolbar Header */}
          <div className="p-6 border-b border-slate-200 dark:border-slate-800 bg-slate-100/50 dark:bg-slate-900/50 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-extrabold text-slate-900 dark:text-white">
                {reviewData.title}
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Formatted in <span className="font-bold text-brand-500">{reviewData.citation_style}</span> Standard • {reviewData.total_papers} Papers Reviewed
              </p>
            </div>

            <button
              onClick={handleCopyText}
              className="px-3.5 py-2 rounded-xl bg-slate-200 dark:bg-slate-800 hover:bg-slate-300 dark:hover:bg-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-200 transition-colors flex items-center space-x-1.5 shrink-0"
            >
              {copied ? <Check className="w-4 h-4 text-emerald-500" /> : <Copy className="w-4 h-4" />}
              <span>{copied ? 'Copied!' : 'Copy Review Text'}</span>
            </button>
          </div>

          {/* Manuscript Document Reader */}
          <div className="p-6 sm:p-10 space-y-8 max-w-4xl mx-auto">
            {Object.entries(reviewData.sections).map(([secName, secContent]) => (
              <div key={secName} className="space-y-3">
                <h3 className="text-base sm:text-lg font-bold text-brand-600 dark:text-brand-400 border-b border-slate-200 dark:border-slate-800 pb-2 flex items-center space-x-2">
                  <Bookmark className="w-4 h-4 text-brand-500 shrink-0" />
                  <span>{secName}</span>
                </h3>
                <div className="text-xs sm:text-sm text-slate-700 dark:text-slate-300 leading-relaxed whitespace-pre-line font-serif">
                  {secContent}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default LiteratureReview;
