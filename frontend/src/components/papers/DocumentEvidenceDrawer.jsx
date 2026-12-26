/* eslint-disable react/prop-types */
import { useEffect, useRef, useState } from 'react';
import api from '../../services/api';
import { X, FileText, MapPin, AlertCircle } from 'lucide-react';

const DocumentEvidenceDrawer = ({
  isOpen,
  onClose,
  paper,
  selectedEvidence,
}) => {
  const [paragraphs, setParagraphs] = useState([]);
  const [extractionMeta, setExtractionMeta] = useState(null);
  const [pdfUrl, setPdfUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const activeParaRef = useRef(null);

  useEffect(() => {
    if (!isOpen || !paper?.id) return;

    let objectUrl = '';
    const loadDocument = async () => {
      setLoading(true);
      setPdfUrl('');
      try {
        const paraRes = await api.get(`/papers/${paper.id}/paragraphs`);
        setParagraphs(paraRes.data?.paragraphs || []);
        setExtractionMeta(paraRes.data || null);

        try {
          const pdfRes = await api.get(`/papers/${paper.id}/download`, {
            responseType: 'blob',
          });
          objectUrl = URL.createObjectURL(
            new Blob([pdfRes.data], { type: 'application/pdf' })
          );
          const pageSuffix = selectedEvidence?.page_number
            ? `#page=${selectedEvidence.page_number}`
            : '';
          setPdfUrl(`${objectUrl}${pageSuffix}`);
        } catch {
          setPdfUrl('');
        }
      } finally {
        setLoading(false);
      }
    };

    loadDocument();
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [isOpen, paper?.id, selectedEvidence?.page_number]);

  useEffect(() => {
    if (!loading && activeParaRef.current) {
      activeParaRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [loading, selectedEvidence?.paragraph_id, paragraphs.length]);

  if (!isOpen || !paper) return null;

  const targetPid = selectedEvidence?.paragraph_id;
  const hasBboxes =
    Array.isArray(selectedEvidence?.bboxes) && selectedEvidence.bboxes.length > 0;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-slate-900/75 backdrop-blur-sm">
      <div className="w-full max-w-6xl h-[88vh] bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-3xl shadow-2xl flex flex-col overflow-hidden">
        {/* Header */}
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3 bg-slate-50 dark:bg-slate-900/60 shrink-0">
          <div className="min-w-0">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white truncate">
              Document Evidence Navigator — {paper.title}
            </h3>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Target Citation: <strong>{targetPid || 'None'}</strong>
              {selectedEvidence?.section_title
                ? ` • ${selectedEvidence.section_title}`
                : ''}
              {selectedEvidence?.page_number
                ? ` • Page ${selectedEvidence.page_number}`
                : ' • Page unavailable'}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close document navigator"
            className="p-2 rounded-xl text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 hover:bg-slate-200/70 dark:hover:bg-slate-800"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Highlight Accuracy Banner */}
        <div className="px-5 py-2 border-b border-slate-200 dark:border-slate-800 bg-slate-100/70 dark:bg-slate-900/40 text-[11px] text-slate-600 dark:text-slate-300 flex items-center space-x-2 shrink-0">
          {hasBboxes ? (
            <>
              <MapPin className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
              <span>
                Extracted PDF layout coordinates available (Page{' '}
                {selectedEvidence.bboxes[0].page}, bbox{' '}
                {JSON.stringify(selectedEvidence.bboxes[0].bbox)}). Exact source paragraph
                highlighted below.
              </span>
            </>
          ) : (
            <>
              <AlertCircle className="w-3.5 h-3.5 text-amber-500 shrink-0" />
              <span>
                Exact PDF highlight coordinates are unavailable for this source; displaying the
                matched extracted paragraph below without synthetic highlights.
              </span>
            </>
          )}
        </div>

        {/* Body: Split PDF Preview (when available) + Extracted Paragraph Reader */}
        <div className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-2 divide-y lg:divide-y-0 lg:divide-x divide-slate-200 dark:divide-slate-800">
          {/* Left: PDF Page Viewer */}
          <div className="min-h-[260px] bg-slate-100 dark:bg-slate-900 flex flex-col">
            {pdfUrl ? (
              <iframe
                title="Cited PDF Document Viewer"
                src={pdfUrl}
                className="w-full h-full flex-1 border-0"
              />
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center p-6 text-center text-slate-500 dark:text-slate-400 space-y-2">
                <FileText className="w-8 h-8 opacity-60" />
                <p className="text-xs font-semibold">
                  Original PDF binary preview is unavailable for this record.
                </p>
                <p className="text-[11px]">
                  Review the extracted source paragraphs on the right panel.
                </p>
              </div>
            )}
          </div>

          {/* Right: Extracted Paragraphs in Document Order */}
          <div className="overflow-y-auto p-4 space-y-3 bg-white dark:bg-slate-950">
            <div className="flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400 pb-1">
              <span>Extracted Paragraphs ({paragraphs.length})</span>
              <span>Engine: {extractionMeta?.extraction_engine || 'N/A'}</span>
            </div>

            {loading ? (
              <p className="text-xs text-slate-500">Loading document paragraphs...</p>
            ) : paragraphs.length === 0 ? (
              <p className="text-xs text-slate-500">
                {extractionMeta?.message || 'No paragraphs extracted.'}
              </p>
            ) : (
              paragraphs.map((p) => {
                const isTarget = p.paragraph_id === targetPid;
                return (
                  <div
                    key={p.paragraph_id}
                    ref={isTarget ? activeParaRef : null}
                    className={`p-3 rounded-xl border text-xs space-y-1 transition-colors ${
                      isTarget
                        ? 'bg-amber-50 dark:bg-emerald-950/50 border-amber-400 dark:border-emerald-500 ring-2 ring-amber-300/60 dark:ring-emerald-500/40'
                        : 'bg-slate-50 dark:bg-slate-900/60 border-slate-200 dark:border-slate-800'
                    }`}
                  >
                    <div className="flex items-center justify-between text-[10px] font-bold">
                      <span
                        className={
                          isTarget
                            ? 'text-amber-800 dark:text-emerald-300'
                            : 'text-brand-600 dark:text-brand-400'
                        }
                      >
                        {p.paragraph_id}
                        {p.section_title ? ` • ${p.section_title}` : ''}
                      </span>
                      <span className="text-slate-400">
                        {p.page_number ? `Page ${p.page_number}` : 'Page unavailable'}
                      </span>
                    </div>
                    <p className="text-slate-700 dark:text-slate-200 leading-relaxed">
                      {p.original_text}
                    </p>
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default DocumentEvidenceDrawer;
