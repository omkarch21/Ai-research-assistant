import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { useToast } from '../components/common/Toast';
import LoadingSpinner from '../components/common/LoadingSpinner';
import {
  Download,
  FileText,
  FileSpreadsheet,
  Code,
  BookOpen,
  Bookmark,
  CheckSquare,
  Square,
  Sparkles,
  Layers,
  Check,
  File,
} from 'lucide-react';

const ExportCenter = () => {
  const [availablePapers, setAvailablePapers] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [selectedFormat, setSelectedFormat] = useState('docx'); // pdf | docx | markdown | csv | json | bibtex | ris
  const [includeSections, setIncludeSections] = useState(true);
  const [includeTables, setIncludeTables] = useState(true);
  const [includeReferences, setIncludeReferences] = useState(true);

  const [loadingPapers, setLoadingPapers] = useState(true);
  const [exporting, setExporting] = useState(false);
  const { addToast } = useToast();

  const exportFormats = [
    { id: 'pdf', name: 'PDF Report', ext: '.pdf', icon: FileText, desc: 'Publication-quality document with styling', color: 'from-rose-500 to-red-600' },
    { id: 'docx', name: 'DOCX Word', ext: '.docx', icon: File, desc: 'Editable Microsoft Word manuscript', color: 'from-zinc-700 to-zinc-900' },
    { id: 'markdown', name: 'Markdown', ext: '.md', icon: Code, desc: 'GitHub Flavored Markdown text', color: 'from-slate-700 to-slate-900' },
    { id: 'csv', name: 'CSV Matrix', ext: '.csv', icon: FileSpreadsheet, desc: 'Tabular dataset matrix for Excel / Python', color: 'from-emerald-600 to-teal-600' },
    { id: 'json', name: 'JSON Schema', ext: '.json', icon: Code, desc: 'Full structured extractions payload', color: 'from-amber-500 to-orange-600' },
    { id: 'bibtex', name: 'BibTeX', ext: '.bib', icon: BookOpen, desc: 'Standard LaTeX citation reference format', color: 'from-purple-600 to-indigo-700' },
    { id: 'ris', name: 'RIS Reference', ext: '.ris', icon: Bookmark, desc: 'Zotero, EndNote, and Mendeley format', color: 'from-pink-600 to-rose-700' },
  ];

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
        setSelectedIds(items.map((p) => p.id));
      }
    } catch (err) {
      addToast('Failed to load papers for export center.', 'error');
    } finally {
      setLoadingPapers(false);
    }
  };

  const togglePaperSelection = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]
    );
  };

  const handleSelectAll = () => {
    if (selectedIds.length === availablePapers.length) {
      setSelectedIds([]);
    } else {
      setSelectedIds(availablePapers.map((p) => p.id));
    }
  };

  const handleExport = async () => {
    if (selectedIds.length === 0) {
      addToast('Select at least 1 paper to export.', 'error');
      return;
    }

    setExporting(true);
    try {
      const response = await api.post(
        '/export/batch',
        {
          paper_ids: selectedIds,
          export_format: selectedFormat,
          include_sections: includeSections,
          include_tables: includeTables,
          include_references: includeReferences,
        },
        { responseType: 'blob' }
      );

      const targetFmt = exportFormats.find((f) => f.id === selectedFormat);
      const ext = targetFmt ? targetFmt.ext : `.${selectedFormat}`;

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `literature_batch_export${ext}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      addToast(`Batch export downloaded in ${selectedFormat.toUpperCase()} format!`, 'success');
    } catch (err) {
      addToast('Batch export failed.', 'error');
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-zinc-900 dark:bg-zinc-900 p-6 sm:p-8 text-white shadow-sm border border-zinc-800">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-zinc-800 border border-zinc-700 text-xs font-semibold tracking-wide text-zinc-200">
              <Download className="w-3.5 h-3.5 text-emerald-400" />
              <span>Phase 11 Active • Universal Export Hub</span>
            </div>
            <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight text-white">
              Multi-Format Batch Export Center
            </h1>
            <p className="text-xs sm:text-sm text-zinc-400 max-w-2xl leading-relaxed">
              Export paper literature, structured extractions, and metadata into PDF, DOCX, Markdown, CSV, JSON, BibTeX, and RIS reference formats.
            </p>
          </div>

          <div className="flex items-center space-x-3 shrink-0">
            <button
              onClick={handleExport}
              disabled={exporting || selectedIds.length === 0}
              className="px-6 py-3 bg-white text-zinc-900 hover:bg-zinc-100 font-extrabold text-xs rounded-2xl shadow-sm transition-all flex items-center space-x-2 disabled:opacity-50"
            >
              {exporting ? (
                <div className="w-4 h-4 border-2 border-zinc-900 border-t-transparent rounded-full animate-spin" />
              ) : (
                <>
                  <Download className="w-4 h-4" />
                  <span>Download Batch ({selectedIds.length} Papers)</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* 7 Export Format Selection Grid */}
      <div className="space-y-3">
        <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
          Select Export Format (7 Supported Formats)
        </h3>

        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
          {exportFormats.map((fmt) => {
            const isSelected = selectedFormat === fmt.id;
            return (
              <div
                key={fmt.id}
                onClick={() => setSelectedFormat(fmt.id)}
                className={`p-4 rounded-3xl border cursor-pointer transition-all flex flex-col justify-between space-y-3 ${
                  isSelected
                    ? 'glass-card border-brand-500 ring-2 ring-brand-500/20 shadow-lg'
                    : 'glass-card border-slate-200 dark:border-slate-800 opacity-75 hover:opacity-100'
                }`}
              >
                <div className="flex items-center justify-between">
                  <div
                    className={`w-9 h-9 rounded-2xl bg-gradient-to-tr ${fmt.color} text-white flex items-center justify-center font-bold shadow-md`}
                  >
                    <fmt.icon className="w-4 h-4" />
                  </div>
                  {isSelected && (
                    <span className="w-5 h-5 rounded-full bg-brand-500 text-white flex items-center justify-center">
                      <Check className="w-3 h-3" />
                    </span>
                  )}
                </div>

                <div>
                  <h4 className="text-sm font-extrabold text-slate-900 dark:text-white">
                    {fmt.name} <span className="text-brand-500 font-mono text-xs">{fmt.ext}</span>
                  </h4>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-tight mt-1">
                    {fmt.desc}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Content Options & Batch Paper Selector */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Content Toggle Settings */}
        <div className="md:col-span-1 glass-card p-6 rounded-3xl border space-y-4">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white border-b border-slate-200 dark:border-slate-800 pb-3">
            Content Inclusions
          </h3>

          <div className="space-y-3">
            <label className="flex items-center space-x-3 cursor-pointer text-xs font-semibold text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={includeSections}
                onChange={(e) => setIncludeSections(e.target.checked)}
                className="w-4 h-4 rounded text-brand-500 focus:ring-brand-500"
              />
              <span>Include Extracted Section Text</span>
            </label>

            <label className="flex items-center space-x-3 cursor-pointer text-xs font-semibold text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={includeTables}
                onChange={(e) => setIncludeTables(e.target.checked)}
                className="w-4 h-4 rounded text-brand-500 focus:ring-brand-500"
              />
              <span>Include Extracted Table Matrices</span>
            </label>

            <label className="flex items-center space-x-3 cursor-pointer text-xs font-semibold text-slate-700 dark:text-slate-300">
              <input
                type="checkbox"
                checked={includeReferences}
                onChange={(e) => setIncludeReferences(e.target.checked)}
                className="w-4 h-4 rounded text-brand-500 focus:ring-brand-500"
              />
              <span>Include Reference Bibliographies</span>
            </label>
          </div>
        </div>

        {/* Paper Selector Grid */}
        <div className="md:col-span-2 glass-card p-6 rounded-3xl border space-y-4">
          <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Select Batch Papers ({selectedIds.length}/{availablePapers.length})
            </h3>
            <button
              onClick={handleSelectAll}
              className="text-xs font-bold text-brand-500 hover:underline"
            >
              {selectedIds.length === availablePapers.length ? 'Deselect All' : 'Select All'}
            </button>
          </div>

          {loadingPapers ? (
            <div className="py-12 flex justify-center">
              <LoadingSpinner size="md" message="Loading paper library..." />
            </div>
          ) : (
            <div className="space-y-2 max-h-[40vh] overflow-y-auto pr-1">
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
                    <div className="flex items-center space-x-3 truncate pr-2">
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
          )}
        </div>
      </div>
    </div>
  );
};

export default ExportCenter;
