import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { useToast } from '../components/common/Toast';
import LoadingSpinner from '../components/common/LoadingSpinner';
import {
  Sparkles,
  Layers,
  Play,
  ArrowRight,
  Code,
  CheckCircle,
  FileText,
  Terminal,
  Plus,
  Trash2,
  Activity,
  Zap,
} from 'lucide-react';

const PromptsFramework = () => {
  const [prompts, setPrompts] = useState([]);
  const [papers, setPapers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('catalog'); // 'catalog' | 'playground' | 'chaining'

  // Playground State
  const [selectedPaperId, setSelectedPaperId] = useState('');
  const [selectedPrompt, setSelectedPrompt] = useState('SummaryPrompt');
  const [executing, setExecuting] = useState(false);
  const [singleResult, setSingleResult] = useState(null);

  // Chaining State
  const [chainPrompts, setChainPrompts] = useState(['SummaryPrompt', 'MethodologyPrompt', 'GapPrompt']);
  const [chaining, setChaining] = useState(false);
  const [chainResult, setChainResult] = useState(null);

  const { addToast } = useToast();

  useEffect(() => {
    fetchInitialData();
  }, []);

  const fetchInitialData = async () => {
    setLoading(true);
    try {
      const [promptsRes, papersRes] = await Promise.all([
        api.get('/prompts'),
        api.get('/papers?limit=50'),
      ]);
      setPrompts(promptsRes.data);
      setPapers(papersRes.data.items);
      if (papersRes.data.items.length > 0) {
        setSelectedPaperId(String(papersRes.data.items[0].id));
      }
    } catch (err) {
      addToast('Failed to load prompting framework catalog.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleExecuteSingle = async () => {
    if (!selectedPaperId) {
      addToast('Please select a research paper to analyze.', 'error');
      return;
    }

    setExecuting(true);
    setSingleResult(null);
    try {
      const response = await api.post('/prompts/execute', {
        prompt_name: selectedPrompt,
        paper_id: parseInt(selectedPaperId, 10),
      });
      setSingleResult(response.data);
      addToast(`Executed ${selectedPrompt} successfully!`, 'success');
    } catch (err) {
      addToast('Failed to execute prompt.', 'error');
    } finally {
      setExecuting(false);
    }
  };

  const handleExecuteChain = async () => {
    if (!selectedPaperId) {
      addToast('Please select a research paper for chaining.', 'error');
      return;
    }
    if (chainPrompts.length === 0) {
      addToast('Add at least one prompt step to the pipeline chain.', 'error');
      return;
    }

    setChaining(true);
    setChainResult(null);
    try {
      const response = await api.post('/prompts/chain', {
        prompt_names: chainPrompts,
        paper_id: parseInt(selectedPaperId, 10),
      });
      setChainResult(response.data);
      addToast(`Completed ${chainPrompts.length}-step prompt pipeline chain!`, 'success');
    } catch (err) {
      addToast('Prompt chain pipeline execution failed.', 'error');
    } finally {
      setChaining(false);
    }
  };

  const addChainStep = (promptName) => {
    setChainPrompts((prev) => [...prev, promptName]);
  };

  const removeChainStep = (index) => {
    setChainPrompts((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-zinc-900 dark:bg-zinc-900 p-6 sm:p-8 text-white shadow-sm border border-zinc-800">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center space-x-2 px-3 py-1 rounded-full bg-zinc-800 border border-zinc-700 text-xs font-semibold tracking-wide text-zinc-200">
              <Sparkles className="w-3.5 h-3.5 text-emerald-400" />
              <span>Phase 5 Active • Novel Research Contribution</span>
            </div>
            <h1 className="text-2xl sm:text-4xl font-extrabold tracking-tight text-white">
              Reusable Structured Prompting Framework
            </h1>
            <p className="text-xs sm:text-sm text-zinc-400 max-w-2xl leading-relaxed">
              An OOP architecture with versioned, schema-validated, independent prompt classes and sequential prompt chaining pipelines.
            </p>
          </div>
        </div>
      </div>

      {/* Tabs Switcher */}
      <div className="glass-card p-2 rounded-2xl border flex items-center space-x-2 max-w-md">
        <button
          onClick={() => setActiveTab('catalog')}
          className={`flex-1 py-2 rounded-xl text-xs font-bold transition-all ${
            activeTab === 'catalog'
              ? 'bg-brand-500 text-white shadow-md'
              : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          Prompts Catalog ({prompts.length})
        </button>
        <button
          onClick={() => setActiveTab('playground')}
          className={`flex-1 py-2 rounded-xl text-xs font-bold transition-all ${
            activeTab === 'playground'
              ? 'bg-brand-500 text-white shadow-md'
              : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          Single Playground
        </button>
        <button
          onClick={() => setActiveTab('chaining')}
          className={`flex-1 py-2 rounded-xl text-xs font-bold transition-all ${
            activeTab === 'chaining'
              ? 'bg-brand-500 text-white shadow-md'
              : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
          }`}
        >
          Chaining Pipeline
        </button>
      </div>

      {/* Content Rendering */}
      {loading ? (
        <div className="py-20 flex justify-center">
          <LoadingSpinner size="lg" message="Loading prompt classes catalog..." />
        </div>
      ) : (
        <>
          {/* TAB 1: CATALOG VIEW */}
          {activeTab === 'catalog' && (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {prompts.map((p) => (
                <div
                  key={p.name}
                  className="glass-card p-5 rounded-2xl border space-y-4 hover:shadow-xl transition-all"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-extrabold text-brand-600 dark:text-brand-400">
                      {p.name}
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-purple-500/10 text-purple-600 dark:text-purple-300 font-bold text-[10px] border border-purple-500/20">
                      v{p.version}
                    </span>
                  </div>

                  <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed font-medium">
                    {p.description}
                  </p>

                  <div className="pt-3 border-t border-slate-200 dark:border-slate-800/80 space-y-2">
                    <p className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">
                      Input Schema Fields:
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {p.template_variables.map((varName) => (
                        <span
                          key={varName}
                          className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-900 text-slate-600 dark:text-slate-400 text-[10px] font-mono"
                        >
                          {varName}
                        </span>
                      ))}
                    </div>
                  </div>

                  <button
                    onClick={() => {
                      setSelectedPrompt(p.name);
                      setActiveTab('playground');
                    }}
                    className="w-full py-2 bg-brand-500/10 hover:bg-brand-500 text-brand-600 dark:text-brand-400 hover:text-white font-bold text-xs rounded-xl transition-all flex items-center justify-center space-x-1"
                  >
                    <span>Test in Playground</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* TAB 2: SINGLE PLAYGROUND */}
          {activeTab === 'playground' && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Controls Form */}
              <div className="md:col-span-1 glass-card p-6 rounded-3xl border space-y-5">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white border-b border-slate-200 dark:border-slate-800 pb-3">
                  Prompt Playground Setup
                </h3>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                    Select Research Paper
                  </label>
                  <select
                    value={selectedPaperId}
                    onChange={(e) => setSelectedPaperId(e.target.value)}
                    className="w-full px-3 py-2.5 bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 rounded-xl text-xs font-semibold text-slate-800 dark:text-slate-200"
                  >
                    {papers.map((paper) => (
                      <option key={paper.id} value={paper.id}>
                        {paper.title}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                    Select Structured Prompt Class
                  </label>
                  <select
                    value={selectedPrompt}
                    onChange={(e) => setSelectedPrompt(e.target.value)}
                    className="w-full px-3 py-2.5 bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 rounded-xl text-xs font-semibold text-slate-800 dark:text-slate-200"
                  >
                    {prompts.map((p) => (
                      <option key={p.name} value={p.name}>
                        {p.name} (v{p.version})
                      </option>
                    ))}
                  </select>
                </div>

                <button
                  onClick={handleExecuteSingle}
                  disabled={executing || !selectedPaperId}
                  className="w-full py-3 bg-gradient-to-r from-brand-600 to-indigo-600 hover:from-brand-500 hover:to-indigo-500 text-white font-bold text-xs rounded-xl shadow-md flex items-center justify-center space-x-2 disabled:opacity-50 transition-all"
                >
                  {executing ? (
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <>
                      <Play className="w-4 h-4 fill-current" />
                      <span>Execute Independent Prompt</span>
                    </>
                  )}
                </button>
              </div>

              {/* Output & Telemetry View */}
              <div className="md:col-span-2 glass-card p-6 rounded-3xl border space-y-4">
                <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                    Validated JSON Output & Telemetry
                  </h3>
                  {singleResult?.telemetry && (
                    <div className="flex items-center space-x-2 text-xs font-mono">
                      <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-500 font-bold">
                        {singleResult.telemetry.execution_time_ms} ms
                      </span>
                      <span className="px-2 py-0.5 rounded bg-purple-500/10 text-purple-400 font-bold">
                        Schema Valid: {singleResult.telemetry.output_valid ? 'TRUE' : 'FALSE'}
                      </span>
                    </div>
                  )}
                </div>

                {executing ? (
                  <div className="py-20 flex justify-center">
                    <LoadingSpinner size="lg" message="Validating schema and executing structured prompt..." />
                  </div>
                ) : singleResult ? (
                  <pre className="p-4 rounded-2xl bg-slate-950 text-emerald-400 font-mono text-[11px] overflow-x-auto max-h-[60vh]">
                    {JSON.stringify(singleResult, null, 2)}
                  </pre>
                ) : (
                  <p className="text-center text-xs text-slate-400 py-20">
                    Select a paper and click Execute to view structured prompt output.
                  </p>
                )}
              </div>
            </div>
          )}

          {/* TAB 3: PROMPT CHAINING PIPELINE */}
          {activeTab === 'chaining' && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Chain Builder Controls */}
              <div className="md:col-span-1 glass-card p-6 rounded-3xl border space-y-5">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white border-b border-slate-200 dark:border-slate-800 pb-3">
                  Pipeline Chain Builder
                </h3>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                    Target Paper
                  </label>
                  <select
                    value={selectedPaperId}
                    onChange={(e) => setSelectedPaperId(e.target.value)}
                    className="w-full px-3 py-2.5 bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 rounded-xl text-xs font-semibold text-slate-800 dark:text-slate-200"
                  >
                    {papers.map((paper) => (
                      <option key={paper.id} value={paper.id}>
                        {paper.title}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Selected Steps Chain */}
                <div>
                  <p className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-2">
                    Chain Sequence ({chainPrompts.length} Steps)
                  </p>
                  <div className="space-y-2">
                    {chainPrompts.map((pName, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between p-2.5 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs font-semibold"
                      >
                        <div className="flex items-center space-x-2">
                          <span className="w-5 h-5 rounded-full bg-brand-500 text-white flex items-center justify-center text-[10px] font-bold">
                            {idx + 1}
                          </span>
                          <span className="text-slate-800 dark:text-slate-200">{pName}</span>
                        </div>
                        <button
                          onClick={() => removeChainStep(idx)}
                          className="p-1 text-slate-400 hover:text-rose-500"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Add Prompt Step Selector */}
                <div>
                  <label className="block text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1.5">
                    Add Next Prompt Step
                  </label>
                  <div className="flex space-x-2">
                    <select
                      id="addPromptSelect"
                      className="flex-1 px-3 py-2 bg-slate-50 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 rounded-xl text-xs font-semibold"
                    >
                      {prompts.map((p) => (
                        <option key={p.name} value={p.name}>
                          {p.name}
                        </option>
                      ))}
                    </select>
                    <button
                      onClick={() => {
                        const el = document.getElementById('addPromptSelect');
                        if (el) addChainStep(el.value);
                      }}
                      className="px-3 py-2 bg-slate-200 dark:bg-slate-800 hover:bg-slate-300 dark:hover:bg-slate-700 rounded-xl text-xs font-bold flex items-center"
                    >
                      <Plus className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                <button
                  onClick={handleExecuteChain}
                  disabled={chaining || chainPrompts.length === 0 || !selectedPaperId}
                  className="w-full py-3 bg-gradient-to-r from-purple-600 via-indigo-600 to-brand-600 hover:from-purple-500 hover:to-brand-500 text-white font-bold text-xs rounded-xl shadow-md flex items-center justify-center space-x-2 disabled:opacity-50 transition-all"
                >
                  {chaining ? (
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  ) : (
                    <>
                      <Zap className="w-4 h-4 fill-current" />
                      <span>Execute Multi-Prompt Chain</span>
                    </>
                  )}
                </button>
              </div>

              {/* Chain Results Log View */}
              <div className="md:col-span-2 glass-card p-6 rounded-3xl border space-y-4">
                <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                    Sequential Prompt Chain Pipeline Output
                  </h3>
                  {chainResult && (
                    <span className="px-2.5 py-1 rounded-full bg-brand-500/10 text-brand-600 dark:text-brand-400 font-bold text-xs border border-brand-500/20">
                      {chainResult.chain_length} Steps Completed
                    </span>
                  )}
                </div>

                {chaining ? (
                  <div className="py-20 flex justify-center">
                    <LoadingSpinner size="lg" message="Executing sequential prompt chaining pipeline..." />
                  </div>
                ) : chainResult ? (
                  <div className="space-y-4 max-h-[65vh] overflow-y-auto pr-1">
                    {chainResult.steps.map((step, idx) => (
                      <div key={idx} className="p-4 rounded-2xl bg-slate-900 border border-slate-800 space-y-2">
                        <div className="flex items-center justify-between text-xs font-bold text-brand-400">
                          <span>
                            Step {idx + 1}: {step.prompt_name} (v{step.version})
                          </span>
                          <span className="text-slate-400 font-mono text-[10px]">
                            {step.telemetry.execution_time_ms} ms
                          </span>
                        </div>
                        <pre className="text-emerald-400 font-mono text-[10px] overflow-x-auto">
                          {JSON.stringify(step.output, null, 2)}
                        </pre>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-center text-xs text-slate-400 py-20">
                    Configure prompt sequence and click Execute to run the chaining pipeline.
                  </p>
                )}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};

export default PromptsFramework;
