import React, { createContext, useContext, useEffect, useState } from 'react';
import {
  AppView,
  AuthUser,
  NavSection,
  SkinAssessmentRecord,
} from '../types/dermavision';
import {
  fetchMe,
  getStoredToken,
  logoutUser,
  setStoredToken,
} from '../services/backendApi';

interface AppContextValue {
  user: AuthUser | null;
  authLoading: boolean;
  view: AppView;
  setView: (v: AppView) => void;
  navigateSection: (s: NavSection) => void;
  activeAssessmentResult: SkinAssessmentRecord | null;
  setActiveAssessmentResult: (r: SkinAssessmentRecord | null) => void;
  selectedKnowledgeCondition: string | undefined;
  openTreatmentForCondition: (condition: string) => void;
  openRemediesForCondition: (condition: string) => void;
  selectedWoundId: number | null;
  setSelectedWoundId: (id: number | null) => void;
  handleAuthSuccess: (token: string, user: AuthUser) => void;
  refreshUser: () => Promise<AuthUser | null>;
  logout: () => Promise<void>;
}

const AppContext = createContext<AppContextValue | undefined>(undefined);

function resolveInitialAuthedView(u: AuthUser): AppView {
  if (!u.profile.onboarding_completed) return 'onboarding';
  if (!u.profile.first_assessment_completed) return 'first-assessment';
  return 'dashboard';
}

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [authLoading, setAuthLoading] = useState<boolean>(true);
  const [view, setView] = useState<AppView>('welcome');
  const [activeAssessmentResult, setActiveAssessmentResult] =
    useState<SkinAssessmentRecord | null>(null);
  const [selectedKnowledgeCondition, setSelectedKnowledgeCondition] = useState<
    string | undefined
  >(undefined);
  const [selectedWoundId, setSelectedWoundId] = useState<number | null>(null);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setAuthLoading(false);
      setView('welcome');
      return;
    }

    fetchMe()
      .then((u) => {
        setUser(u);
        setView(resolveInitialAuthedView(u));
      })
      .catch(() => {
        setStoredToken(null);
        setUser(null);
        setView('welcome');
      })
      .finally(() => {
        setAuthLoading(false);
      });
  }, []);

  const handleAuthSuccess = (token: string, loggedUser: AuthUser) => {
    setStoredToken(token);
    setUser(loggedUser);
    setView(resolveInitialAuthedView(loggedUser));
  };

  const refreshUser = async (): Promise<AuthUser | null> => {
    try {
      const updated = await fetchMe();
      setUser(updated);
      return updated;
    } catch {
      return null;
    }
  };

  const logout = async () => {
    try {
      await logoutUser();
    } catch {
      // ignore if token already expired
    }
    setStoredToken(null);
    setUser(null);
    setActiveAssessmentResult(null);
    setView('welcome');
  };

  const navigateSection = (section: NavSection) => {
    setView(section);
  };

  const openTreatmentForCondition = (condition: string) => {
    setSelectedKnowledgeCondition(condition);
    setView('treatment-care');
  };

  const openRemediesForCondition = (condition: string) => {
    setSelectedKnowledgeCondition(condition);
    setView('natural-remedies');
  };

  return (
    <AppContext.Provider
      value={{
        user,
        authLoading,
        view,
        setView,
        navigateSection,
        activeAssessmentResult,
        setActiveAssessmentResult,
        selectedKnowledgeCondition,
        openTreatmentForCondition,
        openRemediesForCondition,
        selectedWoundId,
        setSelectedWoundId,
        handleAuthSuccess,
        refreshUser,
        logout,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
