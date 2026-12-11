import React from 'react';
import {
  Sparkles,
  Zap,
  Layers,
  FlaskConical,
  BarChart3,
  ShieldAlert,
} from 'lucide-react';

export const DEPTH_MODES = [
  {
    id: 'standard',
    label: 'Standard',
    description: 'Balanced contextual synthesis & key findings',
    icon: Sparkles,
    color: 'text-emerald-600 dark:text-emerald-400',
    activeBg: 'bg-zinc-900 dark:bg-emerald-600 text-white',
  },
  {
    id: 'quick',
    label: 'Quick',
    description: 'Concise executive summary & bullet takeaways',
    icon: Zap,
    color: 'text-zinc-600 dark:text-zinc-300',
    activeBg: 'bg-zinc-900 dark:bg-emerald-600 text-white',
  },
  {
    id: 'deep',
    label: 'Deep Academic',
    description: 'Exhaustive theoretical & contextual review',
    icon: Layers,
    color: 'text-zinc-600 dark:text-zinc-300',
    activeBg: 'bg-zinc-900 dark:bg-emerald-600 text-white',
  },
  {
    id: 'methodology',
    label: 'Methodology',
    description: 'Algorithms, mathematical proofs, formulation',
    icon: FlaskConical,
    color: 'text-emerald-600 dark:text-emerald-400',
    activeBg: 'bg-zinc-900 dark:bg-emerald-600 text-white',
  },
  {
    id: 'experimental',
    label: 'Experiments',
    description: 'Benchmark tables, baselines & ablation metrics',
    icon: BarChart3,
    color: 'text-zinc-600 dark:text-zinc-300',
    activeBg: 'bg-zinc-900 dark:bg-emerald-600 text-white',
  },
  {
    id: 'critique',
    label: 'Peer Critique',
    description: 'Critical analysis of flaws, risks & threats',
    icon: ShieldAlert,
    color: 'text-zinc-600 dark:text-zinc-300',
    activeBg: 'bg-zinc-900 dark:bg-emerald-600 text-white',
  },
];

const DepthSelector = ({ selectedDepth, onSelectDepth, disabled = false }) => {
  return (
    <div className="flex items-center space-x-1.5 overflow-x-auto pb-1 text-xs">
      <span className="text-[10px] font-bold text-zinc-400 uppercase tracking-wider shrink-0 mr-1">
        Depth:
      </span>
      {DEPTH_MODES.map((mode) => {
        const IconComponent = mode.icon;
        const isSelected = selectedDepth === mode.id;

        return (
          <button
            key={mode.id}
            type="button"
            disabled={disabled}
            onClick={() => onSelectDepth(mode.id)}
            title={mode.description}
            className={`px-2.5 py-1 rounded-xl font-medium flex items-center space-x-1.5 whitespace-nowrap transition-all duration-150 ${
              isSelected
                ? `${mode.activeBg} font-bold shadow-sm`
                : 'bg-white dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-600 dark:text-zinc-300 hover:border-emerald-500/60 hover:text-zinc-900 dark:hover:text-white'
            } disabled:opacity-50`}
          >
            <IconComponent
              className={`w-3.5 h-3.5 shrink-0 ${
                isSelected ? 'text-white' : mode.color
              }`}
            />
            <span className="text-[11px]">{mode.label}</span>
          </button>
        );
      })}
    </div>
  );
};

export default DepthSelector;
