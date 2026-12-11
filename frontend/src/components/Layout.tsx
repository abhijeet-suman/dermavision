import React, { useState } from 'react';
import {
  Bandage,
  ClipboardPlus,
  FileText,
  HeartPulse,
  LayoutDashboard,
  Leaf,
  LogOut,
  MapPin,
  Menu,
  ScanLine,
  Settings,
  X,
} from 'lucide-react';
import { NavSection } from '../types/dermavision';
import { useApp } from '../context/AppContext';

interface NavItem {
  id: NavSection;
  label: string;
  shortLabel: string;
  icon: React.FC<{ className?: string }>;
}

const NAV_ITEMS: NavItem[] = [
  { id: 'dashboard', label: 'Dashboard', shortLabel: 'Home', icon: LayoutDashboard },
  { id: 'skin-assessment', label: 'Skin Assessment', shortLabel: 'Assess', icon: ScanLine },
  { id: 'wound-tracking', label: 'Wound Tracking', shortLabel: 'Wounds', icon: Bandage },
  { id: 'treatment-care', label: 'Treatment & Care', shortLabel: 'Care', icon: ClipboardPlus },
  { id: 'natural-remedies', label: 'Natural Remedies', shortLabel: 'Remedies', icon: Leaf },
  { id: 'find-doctors', label: 'Find Doctors', shortLabel: 'Doctors', icon: MapPin },
  { id: 'my-reports', label: 'My Reports', shortLabel: 'Reports', icon: FileText },
  { id: 'profile-settings', label: 'Profile & Settings', shortLabel: 'Profile', icon: Settings },
];

const MOBILE_BOTTOM_IDS: NavSection[] = [
  'dashboard',
  'skin-assessment',
  'wound-tracking',
  'treatment-care',
  'find-doctors',
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { view, navigateSection, user, logout } = useApp();
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);

  const activeNav = NAV_ITEMS.find((n) => n.id === view);
  const headerTitle =
    activeNav?.label ||
    (view === 'assessment-results' ? 'Skin Analysis Results' : 'DermaVision');

  const handleNav = (id: NavSection) => {
    navigateSection(id);
    setMobileDrawerOpen(false);
  };

  const sidebar = (
    <div className="flex h-full flex-col bg-white border-r border-warm-200">
      <div className="flex items-center justify-between px-5 py-5 border-b border-warm-200">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sage-500 text-white shadow-card">
            <HeartPulse className="h-5 w-5" />
          </div>
          <div>
            <p className="text-base font-semibold tracking-tight text-charcoal-900 leading-tight">
              DermaVision
            </p>
            <p className="text-[11px] text-charcoal-400">Your Skin. Your Care.</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setMobileDrawerOpen(false)}
          className="lg:hidden rounded-lg p-1.5 text-charcoal-500 hover:bg-warm-100"
          aria-label="Close navigation"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" aria-label="Main navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active =
            view === item.id ||
            (view === 'assessment-results' && item.id === 'skin-assessment');
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => handleNav(item.id)}
              className={`w-full flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                active
                  ? 'bg-sage-50 text-sage-700 border border-sage-200'
                  : 'text-charcoal-700 hover:bg-warm-50 hover:text-charcoal-900 border border-transparent'
              }`}
            >
              <Icon
                className={`h-4 w-4 shrink-0 ${active ? 'text-sage-600' : 'text-charcoal-400'}`}
              />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-warm-200 space-y-3">
        {user && (
          <div className="rounded-xl bg-warm-50 border border-warm-200 px-3 py-2.5">
            <p className="text-xs font-semibold text-charcoal-900 truncate">{user.full_name}</p>
            <p className="text-[11px] text-charcoal-500 truncate">{user.email}</p>
          </div>
        )}
        <button
          type="button"
          onClick={logout}
          className="w-full flex items-center justify-center gap-2 rounded-xl border border-warm-200 bg-white px-3 py-2 text-xs font-medium text-charcoal-700 hover:bg-warm-50"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-warm-50 text-charcoal-900 pb-16 lg:pb-0">
      <aside className="hidden lg:block lg:w-64 lg:shrink-0 lg:sticky lg:top-0 lg:h-screen">
        {sidebar}
      </aside>

      {mobileDrawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-charcoal-900/30"
            onClick={() => setMobileDrawerOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] h-full z-10">{sidebar}</aside>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-warm-200 px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileDrawerOpen(true)}
              className="lg:hidden rounded-xl border border-warm-200 p-2 text-charcoal-700 hover:bg-warm-50"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <h2 className="text-base sm:text-lg font-semibold text-charcoal-900 truncate">
              {headerTitle}
            </h2>
          </div>

          {view !== 'skin-assessment' && (
            <button
              type="button"
              onClick={() => handleNav('skin-assessment')}
              className="dv-btn-primary text-xs sm:text-sm py-2 px-3.5"
            >
              <ScanLine className="h-4 w-4" />
              <span className="hidden sm:inline">New Skin Assessment</span>
              <span className="sm:hidden">Assess</span>
            </button>
          )}
        </header>

        <main className="flex-1 px-4 sm:px-6 lg:px-8 py-6 max-w-6xl w-full mx-auto">
          {children}
        </main>
      </div>

      {/* Bottom Navigation on Mobile */}
      <nav
        className="lg:hidden fixed bottom-0 inset-x-0 z-40 bg-white border-t border-warm-200 grid grid-cols-5 h-16"
        aria-label="Mobile navigation"
      >
        {MOBILE_BOTTOM_IDS.map((id) => {
          const item = NAV_ITEMS.find((n) => n.id === id)!;
          const Icon = item.icon;
          const active =
            view === item.id ||
            (view === 'assessment-results' && item.id === 'skin-assessment');
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => handleNav(item.id)}
              className={`flex flex-col items-center justify-center gap-1 text-[11px] font-medium ${
                active ? 'text-sage-700' : 'text-charcoal-500'
              }`}
            >
              <Icon className={`h-4 w-4 ${active ? 'text-sage-600' : 'text-charcoal-400'}`} />
              <span>{item.shortLabel}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
};
