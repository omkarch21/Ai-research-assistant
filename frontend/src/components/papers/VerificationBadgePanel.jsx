import React, { useState } from 'react';
import {
  ShieldCheck,
  AlertTriangle,
  XCircle,
  ChevronDown,
  ChevronUp,
  Ban,
} from 'lucide-react';

const STATUS_STYLES = {
  SUPPORTED: {
    badge: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
    dot: 'bg-emerald-500',
    label: 'Supported',
    Icon: ShieldCheck,
  },
  PARTIALLY_SUPPORTED: {
    badge: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30',
    dot: 'bg-amber-500',
    label: 'Partially Supported',
    Icon: AlertTriangle,
  },
  UNSUPPORTED: {
    badge: 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/30',
    dot: 'bg-rose-500',
    label: 'Unsupported',
    Icon: XCircle,
  },
  CONTRADICTED: {
    badge: 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/30',
    dot: 'bg-rose-500',
    label: 'Contradicted',
    Icon: XCircle,
  },
};

const VerificationBadgePanel = ({ verification }) => {
  const [expanded, setExpanded] = useState(false);

  if (!verification) return null;

  const statusMeta = STATUS_STYLES[verification.verification_status] || STATUS_STYLES.UNSUPPORTED;
  const StatusIcon = statusMeta.Icon;
  const claims = verification.claims || [];
  const supportedClaims = claims.filter((c) => c.status === 'SUPPORTED' || c.status === 'PARTIALLY_SUPPORTED');
  const rejectedClaims = claims.filter((c) => c.status === 'UNSUPPORTED' || c.status === 'CONTRADICTED');

  return (
    <div className="space-y-2 pt-1">
      {/* Status Summary Bar */}
      <div className="flex flex-wrap items-center gap-2">
        <span
          className={`inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-full border text-[10px] font-bold ${statusMeta.badge}`}
        >
          <StatusIcon className="w-3 h-3" />
          <span>{statusMeta.label}</span>
        </span>

        <span className="text-[10px] font-semibold text-zinc-500 dark:text-zinc-400">
          Evidence Coverage: {Math.round((verification.evidence_coverage || 0) * 100)}%
        </span>

        {claims.length > 0 && (
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            className="inline-flex items-center space-x-1 text-[10px] font-bold text-zinc-600 dark:text-zinc-300 hover:text-emerald-600 dark:hover:text-emerald-400 transition-colors"
          >
            <span>
              {expanded ? 'Hide' : 'Inspect'} Claims ({supportedClaims.length} verified / {rejectedClaims.length} flagged)
            </span>
            {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          </button>
        )}
      </div>

      {/* Abstention Banner */}
      {verification.abstention_status && (
        <div className="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-[11px] text-rose-700 dark:text-rose-300 flex items-start space-x-2">
          <Ban className="w-3.5 h-3.5 shrink-0 mt-0.5" />
          <span>
            <strong>Abstention Triggered:</strong> Insufficient verified paper evidence to answer reliably.
          </span>
        </div>
      )}

      {/* Warnings List */}
      {verification.warnings && verification.warnings.length > 0 && (
        <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-[11px] text-amber-700 dark:text-amber-300 space-y-1">
          {verification.warnings.map((w, idx) => (
            <div key={idx} className="flex items-start space-x-1.5">
              <AlertTriangle className="w-3 h-3 shrink-0 mt-0.5" />
              <span>{w}</span>
            </div>
          ))}
        </div>
      )}

      {/* Expandable Claim-Level Evidence Breakdown */}
      {expanded && claims.length > 0 && (
        <div className="p-3 rounded-xl bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 space-y-2.5">
          <p className="text-[10px] font-bold text-zinc-400 uppercase tracking-wider">
            Claim-Level Verification Breakdown
          </p>
          {claims.map((c, idx) => {
            const cStyle = STATUS_STYLES[c.status] || STATUS_STYLES.UNSUPPORTED;
            return (
              <div
                key={idx}
                className="p-2.5 rounded-lg bg-white dark:bg-zinc-950 border border-zinc-200 dark:border-zinc-800 space-y-1 text-[11px]"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full border text-[9px] font-bold ${cStyle.badge}`}>
                    <span className={`w-1.5 h-1.5 rounded-full ${cStyle.dot}`} />
                    <span>{c.status}</span>
                  </span>
                  {c.section && (
                    <span className="text-[10px] text-zinc-400">
                      {c.section}{c.page ? ` • p.${c.page}` : ''}
                    </span>
                  )}
                </div>
                <p className="text-zinc-800 dark:text-zinc-200 font-medium">{c.claim}</p>
                {c.evidence_excerpt && (
                  <p className="text-zinc-500 dark:text-zinc-400 italic text-[10px] border-l-2 border-emerald-500/40 pl-2">
                    Evidence: "{c.evidence_excerpt}"
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default VerificationBadgePanel;
