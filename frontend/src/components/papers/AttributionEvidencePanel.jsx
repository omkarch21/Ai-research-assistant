/* eslint-disable react/prop-types */
import { useState } from 'react';
import {
  Bookmark,
  ChevronDown,
  ChevronUp,
  Copy,
  Check,
  ExternalLink,
  AlertTriangle,
  Info,
  Cpu,
} from 'lucide-react';

const formatMetric = (val, suffix = '') => {
  if (val === null || val === undefined || val === '') {
    return 'Unavailable';
  }
  if (typeof val === 'number') {
    return `${val.toLocaleString('en-US')}${suffix}`;
  }
  return `${val}${suffix}`;
};

const AttributionEvidencePanel = ({
  attribution,
  onViewInDocument,
  onSwitchMode,
}) => {
  const [expandedItems, setExpandedItems] = useState({});
  const [copiedId, setCopiedId] = useState(null);
  const [showDetails, setShowDetails] = useState(false);

  if (!attribution) return null;

  const evidenceItems = attribution.evidence_items || [];
  const invalidCitations = attribution.invalid_citations || [];
  const warnings = attribution.warnings || [];
  const details = attribution.response_details || {};
  const fitsQuality = attribution.budget_status?.fits_quality_mode;

  const toggleExpand = (pid) => {
    setExpandedItems((prev) => ({ ...prev, [pid]: !prev[pid] }));
  };

  const handleCopyCitation = (item) => {
    const loc = [
      item.paragraph_id,
      item.section_title || 'Section unavailable',
      item.page_number ? `Page ${item.page_number}` : 'Page unavailable',
    ].join(' | ');
    navigator.clipboard.writeText(`[${loc}]\n${item.original_text}`);
    setCopiedId(item.paragraph_id);
    setTimeout(() => setCopiedId(null), 1800);
  };

  const statusTone =
    attribution.provenance_status === 'valid_source_references'
      ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30'
      : attribution.provenance_status === 'partial_provenance'
      ? 'bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/30'
      : 'bg-slate-500/10 text-slate-700 dark:text-slate-300 border-slate-500/30';

  return (
    <div className="space-y-2.5 pt-1">
      {/* Methodology & Provenance Header */}
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center px-2.5 py-1 rounded-full bg-brand-500/10 border border-brand-500/30 text-brand-700 dark:text-brand-300 text-[10px] font-bold">
          {attribution.methodology_label}
        </span>

        <span
          className={`inline-flex items-center px-2.5 py-1 rounded-full border text-[10px] font-bold ${statusTone}`}
        >
          {attribution.evidence_availability === 'valid_references_available'
            ? `Valid Source References (${evidenceItems.length})`
            : attribution.evidence_availability === 'partial_valid_references'
            ? `Partial Source References (${evidenceItems.length})`
            : attribution.evidence_availability === 'insufficient_retrieved_evidence'
            ? 'Insufficient Retrieved Evidence'
            : 'No Cited Paragraph References'}
        </span>

        <button
          type="button"
          onClick={() => setShowDetails((prev) => !prev)}
          className="inline-flex items-center space-x-1 text-[10px] font-bold text-slate-500 dark:text-slate-400 hover:text-brand-600 dark:hover:text-brand-400"
        >
          <Cpu className="w-3 h-3" />
          <span>{showDetails ? 'Hide' : 'Response'} Details</span>
          {showDetails ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
        </button>
      </div>

      {/* Explicit Provenance vs Factual Support Distinction */}
      <div className="px-2.5 py-1.5 rounded-xl bg-slate-100/80 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 text-[10px] text-slate-600 dark:text-slate-400 flex items-start space-x-1.5">
        <Info className="w-3.5 h-3.5 shrink-0 mt-0.5 text-brand-500" />
        <span>
          <strong>Source Provenance Only:</strong>{' '}
          {attribution.provenance_notice ||
            'Valid paragraph IDs confirm source provenance within this document; they do not independently prove factual correctness.'}
        </span>
      </div>

      {/* Context Overflow or Empty Retrieval Pool Actions */}
      {attribution.empty_candidate_pool && fitsQuality && onSwitchMode && (
        <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-800 dark:text-amber-300 flex flex-wrap items-center justify-between gap-2">
          <span>
            Efficient Mode (C2) retrieved zero paragraphs above the 0.08 threshold.
          </span>
          <button
            type="button"
            onClick={() => onSwitchMode('quality')}
            className="px-2.5 py-1 rounded-lg bg-zinc-900 dark:bg-emerald-600 text-white font-bold text-[10px]"
          >
            Switch to Quality Mode
          </button>
        </div>
      )}

      {attribution.provenance_status === 'context_budget_exceeded' && onSwitchMode && (
        <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-800 dark:text-amber-300 flex flex-wrap items-center justify-between gap-2">
          <span>Quality Mode budget exceeded for this paper.</span>
          <button
            type="button"
            onClick={() => onSwitchMode('efficient')}
            className="px-2.5 py-1 rounded-lg bg-amber-600 text-white font-bold text-[10px]"
          >
            Switch to Efficient Mode
          </button>
        </div>
      )}

      {/* Warnings & Rejected Citations */}
      {warnings.length > 0 && (
        <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-800 dark:text-amber-300 space-y-1">
          {warnings.map((w, idx) => (
            <div key={idx} className="flex items-start space-x-1.5">
              <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
              <span>{w}</span>
            </div>
          ))}
        </div>
      )}

      {invalidCitations.length > 0 && (
        <div className="text-[10px] text-rose-600 dark:text-rose-400">
          Rejected IDs:{' '}
          {invalidCitations.map((ic) => `${ic.raw_id} (${ic.reason})`).join(', ')}
        </div>
      )}

      {/* B. Supporting Evidence Numbered Citation Cards */}
      {evidenceItems.length > 0 && (
        <div className="space-y-2">
          <p className="text-[10px] font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center">
            <Bookmark className="w-3 h-3 mr-1 text-brand-500" />
            Supporting Evidence ({evidenceItems.length})
          </p>

          {evidenceItems.map((item) => {
            const isExpanded = Boolean(expandedItems[item.paragraph_id]);
            const previewLimit = 240;
            const needsCollapse = item.original_text.length > previewLimit;
            const displayText =
              isExpanded || !needsCollapse
                ? item.original_text
                : `${item.original_text.slice(0, previewLimit)}...`;

            return (
              <div
                key={item.paragraph_id}
                className="p-3 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-[11px] space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="px-2 py-0.5 rounded-md bg-brand-600 text-white font-bold text-[10px]">
                      [{item.rank}] {item.paragraph_id}
                    </span>
                    {item.section_title && (
                      <span className="font-semibold text-slate-800 dark:text-slate-200">
                        {item.section_title}
                      </span>
                    )}
                  </div>

                  <span className="text-[10px] text-slate-500 dark:text-slate-400">
                    {item.page_number ? `Page ${item.page_number}` : 'Page unavailable'}
                  </span>
                </div>

                <p className="text-slate-700 dark:text-slate-300 leading-relaxed">
                  {displayText}
                </p>

                <div className="flex flex-wrap items-center gap-2 pt-0.5">
                  {needsCollapse && (
                    <button
                      type="button"
                      onClick={() => toggleExpand(item.paragraph_id)}
                      className="inline-flex items-center space-x-1 text-[10px] font-bold text-slate-600 dark:text-slate-300 hover:text-brand-600"
                    >
                      <span>{isExpanded ? 'Collapse' : 'Expand'} paragraph</span>
                      {isExpanded ? (
                        <ChevronUp className="w-3 h-3" />
                      ) : (
                        <ChevronDown className="w-3 h-3" />
                      )}
                    </button>
                  )}

                  {onViewInDocument && (
                    <button
                      type="button"
                      onClick={() => onViewInDocument(item)}
                      className="inline-flex items-center space-x-1 text-[10px] font-bold text-brand-600 dark:text-emerald-400 hover:underline"
                    >
                      <ExternalLink className="w-3 h-3" />
                      <span>View in document</span>
                    </button>
                  )}

                  <button
                    type="button"
                    onClick={() => handleCopyCitation(item)}
                    className="inline-flex items-center space-x-1 text-[10px] font-bold text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200"
                  >
                    {copiedId === item.paragraph_id ? (
                      <>
                        <Check className="w-3 h-3 text-emerald-500" />
                        <span>Copied</span>
                      </>
                    ) : (
                      <>
                        <Copy className="w-3 h-3" />
                        <span>Copy citation</span>
                      </>
                    )}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* D. Response Details */}
      {showDetails && (
        <div className="p-3 rounded-xl bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 grid grid-cols-2 sm:grid-cols-3 gap-2 text-[10px]">
          <div>
            <span className="text-slate-400 block">Selected Mode</span>
            <strong className="text-slate-800 dark:text-slate-200">
              {formatMetric(details.selected_mode)}
            </strong>
          </div>
          <div>
            <span className="text-slate-400 block">Model ID</span>
            <strong className="text-slate-800 dark:text-slate-200">
              {formatMetric(details.model_id)}
            </strong>
          </div>
          <div>
            <span className="text-slate-400 block">Candidate Paragraphs</span>
            <strong className="text-slate-800 dark:text-slate-200">
              {formatMetric(details.candidate_paragraphs)}
            </strong>
          </div>
          <div>
            <span className="text-slate-400 block">Selected Evidence</span>
            <strong className="text-slate-800 dark:text-slate-200">
              {formatMetric(details.selected_evidence_paragraphs)}
            </strong>
          </div>
          <div>
            <span className="text-slate-400 block">Input Tokens</span>
            <strong className="text-slate-800 dark:text-slate-200">
              {formatMetric(details.input_tokens)}
            </strong>
          </div>
          <div>
            <span className="text-slate-400 block">Output Tokens</span>
            <strong className="text-slate-800 dark:text-slate-200">
              {formatMetric(details.output_tokens)}
            </strong>
          </div>
          <div>
            <span className="text-slate-400 block">Total Tokens</span>
            <strong className="text-slate-800 dark:text-slate-200">
              {formatMetric(details.total_tokens)}
            </strong>
          </div>
          <div>
            <span className="text-slate-400 block">Retrieval Latency</span>
            <strong className="text-slate-800 dark:text-slate-200">
              {formatMetric(details.retrieval_latency_ms, ' ms')}
            </strong>
          </div>
          <div>
            <span className="text-slate-400 block">Generation / Total</span>
            <strong className="text-slate-800 dark:text-slate-200">
              {formatMetric(details.generation_latency_ms, ' ms')} /{' '}
              {formatMetric(details.total_response_ms, ' ms')}
            </strong>
          </div>
        </div>
      )}
    </div>
  );
};

export default AttributionEvidencePanel;
