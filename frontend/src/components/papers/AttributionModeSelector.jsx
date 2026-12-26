/* eslint-disable react/prop-types */
import { Sparkles, Zap, ShieldCheck, AlertTriangle } from 'lucide-react';

const ATTRIBUTION_MODES = [
  {
    id: 'quality',
    label: 'Quality Mode',
    subtitle: 'Full-context paragraph attribution',
    icon: Sparkles,
  },
  {
    id: 'efficient',
    label: 'Efficient Mode',
    subtitle: 'Hybrid retrieval with reduced context',
    icon: Zap,
  },
  {
    id: 'legacy',
    label: 'Legacy Verified Mode',
    subtitle: 'Existing rule-based verification',
    icon: ShieldCheck,
  },
];

const AttributionModeSelector = ({
  selectedMode,
  onSelectMode,
  contextBudget,
  disabled = false,
}) => {
  const fitsQuality = contextBudget?.budget?.fits_quality_mode ?? true;
  const ocrRequired = Boolean(contextBudget?.ocr_required);
  const paraCount = contextBudget?.paragraph_count;
  const estTokens = contextBudget?.budget?.total_estimated_tokens;

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-[10px] font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
          Attribution Mode
        </span>
        {contextBudget && (
          <span className="text-[10px] font-medium text-slate-500 dark:text-slate-400">
            {paraCount ?? 0} paragraphs
            {typeof estTokens === 'number'
              ? ` • ~${estTokens.toLocaleString('en-US')} est. tokens`
              : ''}
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
        {ATTRIBUTION_MODES.map((mode) => {
          const IconComponent = mode.icon;
          const isSelected = selectedMode === mode.id;
          const qualityOverflow = mode.id === 'quality' && contextBudget && !fitsQuality;

          return (
            <button
              key={mode.id}
              type="button"
              disabled={disabled}
              aria-pressed={isSelected}
              onClick={() => onSelectMode(mode.id)}
              className={`text-left px-3 py-2 rounded-xl border transition-all duration-150 flex items-start space-x-2 ${
                isSelected
                  ? 'bg-zinc-900 dark:bg-emerald-600 text-white border-zinc-900 dark:border-emerald-500 shadow-sm'
                  : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-200 hover:border-brand-500/60'
              } ${qualityOverflow ? 'ring-1 ring-amber-400/70' : ''} disabled:opacity-50`}
            >
              <IconComponent
                className={`w-3.5 h-3.5 mt-0.5 shrink-0 ${
                  isSelected ? 'text-white' : 'text-brand-500 dark:text-emerald-400'
                }`}
              />
              <div className="min-w-0">
                <div className="text-[11px] font-bold leading-tight truncate">
                  {mode.label}
                </div>
                <div
                  className={`text-[10px] leading-tight mt-0.5 truncate ${
                    isSelected ? 'text-white/85' : 'text-slate-500 dark:text-slate-400'
                  }`}
                >
                  {mode.subtitle}
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {ocrRequired && (
        <div className="px-3 py-2 rounded-xl bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-800 dark:text-amber-300 flex items-start space-x-2">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
          <span>
            {contextBudget?.extraction_message ||
              'This PDF appears to be scanned and requires OCR (OCR is unavailable).'}
          </span>
        </div>
      )}

      {selectedMode === 'quality' && contextBudget && !fitsQuality && (
        <div className="px-3 py-2 rounded-xl bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-800 dark:text-amber-300 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-start space-x-2">
            <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
            <span>{contextBudget.budget?.reason}</span>
          </div>
          <button
            type="button"
            onClick={() => onSelectMode('efficient')}
            className="px-2.5 py-1 rounded-lg bg-amber-600 hover:bg-amber-500 text-white font-bold text-[10px] shrink-0"
          >
            Switch to Efficient Mode
          </button>
        </div>
      )}
    </div>
  );
};

export default AttributionModeSelector;
