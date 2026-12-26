import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  BarChart3,
  LayoutDashboard,
  User,
  BookOpen,
  Sparkles,
  MessageSquare,
  Layers,
  FileCheck,
  Compass,
  Download,
  FlaskConical,
  Cpu,
  X,
} from 'lucide-react';

const Sidebar = ({ isMobileOpen, onMobileClose }) => {
  const navItems = [
    {
      name: 'Dashboard',
      path: '/dashboard',
      icon: LayoutDashboard,
    },
    {
      name: 'Research Results',
      path: '/research-results',
      icon: BarChart3,
    },
    {
      name: 'Paper Library',
      path: '/papers',
      icon: BookOpen,
      badge: 'Phase 2',
    },
    {
      name: 'Structured Prompts',
      path: '/prompts',
      icon: Sparkles,
      badge: 'Phase 5',
    },
    {
      name: 'Research Copilot',
      path: '/chat',
      icon: MessageSquare,
      badge: 'Phase 6',
    },
    {
      name: 'Literature Matrix',
      path: '/compare',
      icon: Layers,
      badge: 'Phase 7',
    },
    {
      name: 'AI Review Generator',
      path: '/review',
      icon: FileCheck,
      badge: 'Phase 8',
    },
    {
      name: 'Research Gap Radar',
      path: '/gaps',
      icon: Compass,
      badge: 'Phase 9',
    },
    {
      name: 'Export Center',
      path: '/export',
      icon: Download,
      badge: 'Phase 11',
    },
    {
      name: 'Benchmark Evaluation',
      path: '/benchmarks',
      icon: FlaskConical,
      badge: 'Phase 13',
    },
    {
      name: 'User Profile',
      path: '/profile',
      icon: User,
    },
  ];

  const frameworkItems = [
    { name: 'AI Synthesis Engine', path: '/prompts', icon: Cpu, badge: 'Phase 12' },
  ];

  return (
    <>
      {/* Mobile overlay backdrop */}
      {isMobileOpen && (
        <div
          onClick={onMobileClose}
          className="fixed inset-0 z-40 bg-slate-900/60 backdrop-blur-sm lg:hidden transition-opacity"
        />
      )}

      <aside
        className={`fixed top-0 left-0 z-40 h-screen w-64 glass-panel border-r border-slate-200 dark:border-slate-800/80 flex flex-col transition-transform duration-300 ease-in-out lg:translate-x-0 ${
          isMobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Brand Header */}
        <div className="h-16 px-6 flex items-center justify-between border-b border-zinc-200 dark:border-zinc-800/80">
          <NavLink to="/dashboard" className="flex items-center space-x-3 group">
            <div className="w-9 h-9 rounded-xl bg-zinc-900 dark:bg-emerald-600 flex items-center justify-center text-white shadow-sm group-hover:scale-105 transition-transform">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <span className="font-heading font-bold text-base tracking-tight text-zinc-900 dark:text-white block leading-tight">
                Researc<span className="text-emerald-600 dark:text-emerald-400">hAI</span>
              </span>
              <span className="text-[10px] text-zinc-500 dark:text-zinc-400 font-medium tracking-wider uppercase">
                Prompt Framework
              </span>
            </div>
          </NavLink>

          <button
            onClick={onMobileClose}
            className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation Section */}
        <div className="flex-1 overflow-y-auto px-4 py-6 space-y-8">
          <div>
            <p className="px-3 text-[11px] font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-3">
              Main Menu
            </p>
            <nav className="space-y-1">
              {navItems.map((item) => (
                <NavLink
                  key={item.path}
                  to={item.path}
                  onClick={onMobileClose}
                  className={({ isActive }) =>
                    `flex items-center justify-between px-3 py-2.5 rounded-xl font-medium text-sm transition-all duration-200 ${
                      isActive
                        ? 'bg-zinc-900 dark:bg-zinc-800 text-white border border-zinc-800 dark:border-zinc-700 font-semibold shadow-sm'
                        : 'text-zinc-600 dark:text-zinc-400 hover:bg-zinc-100 dark:hover:bg-zinc-800/60 hover:text-zinc-900 dark:hover:text-zinc-100'
                    }`
                  }
                >
                  <div className="flex items-center space-x-3 truncate">
                    <item.icon className="w-4 h-4 shrink-0" />
                    <span className="truncate">{item.name}</span>
                  </div>
                  {item.badge && (
                    <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-brand-400/20 text-brand-300 shrink-0">
                      {item.badge}
                    </span>
                  )}
                </NavLink>
              ))}
            </nav>
          </div>

          {/* Research Modules Framework Preview */}
          <div>
            <p className="px-3 text-[11px] font-semibold text-slate-400 dark:text-slate-500 uppercase tracking-wider mb-3">
              Analysis Framework
            </p>
            <div className="space-y-1">
              {frameworkItems.map((item) => (
                <NavLink
                  key={item.name}
                  to={item.path}
                  onClick={onMobileClose}
                  className={({ isActive }) =>
                    `flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 ${
                      isActive
                        ? 'bg-brand-500 text-white shadow-md shadow-brand-500/20 font-semibold'
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/60 hover:text-slate-900 dark:hover:text-slate-100'
                    }`
                  }
                >
                  <div className="flex items-center space-x-3">
                    <item.icon className="w-4 h-4 text-brand-500" />
                    <span className="text-xs font-semibold">{item.name}</span>
                  </div>
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-600 dark:text-emerald-400">
                    {item.badge}
                  </span>
                </NavLink>
              ))}
            </div>
          </div>
        </div>

        {/* Footer Status Card */}
        <div className="p-4 m-4 rounded-2xl bg-zinc-100 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-xs">
          <div className="flex items-center space-x-2 text-emerald-600 dark:text-emerald-400 font-semibold mb-1">
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
            <span>Phase 13 Active</span>
          </div>
          <p className="text-[11px] text-zinc-500 dark:text-zinc-400">
            All 13 Modules & Benchmarks Active.
          </p>
        </div>
      </aside>
    </>
  );
};

export default Sidebar;
