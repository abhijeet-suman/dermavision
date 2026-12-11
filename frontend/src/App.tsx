import React from 'react';
import { Loader2 } from 'lucide-react';
import { AppProvider, useApp } from './context/AppContext';
import { Layout } from './components/Layout';
import { WelcomePage } from './pages/WelcomePage';
import { AuthPage } from './pages/AuthPage';
import { ProfileOnboardingPage } from './pages/ProfileOnboardingPage';
import { SkinAssessmentPage } from './pages/SkinAssessmentPage';
import { AssessmentResultsPage } from './pages/AssessmentResultsPage';
import { Dashboard } from './pages/Dashboard';
import { WoundTracking } from './pages/WoundTracking';
import { TreatmentCare } from './pages/TreatmentCare';
import { NaturalRemedies } from './pages/NaturalRemedies';
import { FindDoctors } from './pages/FindDoctors';
import { MyReports } from './pages/MyReports';
import { ProfileSettings } from './pages/ProfileSettings';

const AppRouter: React.FC = () => {
  const { user, authLoading, view } = useApp();

  if (authLoading) {
    return (
      <div className="min-h-screen bg-warm-50 flex flex-col items-center justify-center gap-3">
        <Loader2 className="h-8 w-8 text-sage-500 animate-spin" />
        <p className="text-sm text-charcoal-600">Loading DermaVision...</p>
      </div>
    );
  }

  // Protected route gates enforcing complete user journey
  if (!user) {
    if (view === 'login' || view === 'register' || view === 'forgot-password') {
      return <AuthPage />;
    }
    return <WelcomePage />;
  }

  if (!user.profile.onboarding_completed) {
    return <ProfileOnboardingPage />;
  }

  if (!user.profile.first_assessment_completed && view !== 'assessment-results') {
    return <SkinAssessmentPage isFirstTimeFlow />;
  }

  if (view === 'first-assessment') {
    return <SkinAssessmentPage isFirstTimeFlow />;
  }

  const renderPage = () => {
    switch (view) {
      case 'dashboard':
        return <Dashboard />;
      case 'skin-assessment':
        return <SkinAssessmentPage />;
      case 'assessment-results':
        return <AssessmentResultsPage />;
      case 'wound-tracking':
        return <WoundTracking />;
      case 'treatment-care':
        return <TreatmentCare />;
      case 'natural-remedies':
        return <NaturalRemedies />;
      case 'find-doctors':
        return <FindDoctors />;
      case 'my-reports':
        return <MyReports />;
      case 'profile-settings':
        return <ProfileSettings />;
      default:
        return <Dashboard />;
    }
  };

  return <Layout>{renderPage()}</Layout>;
};

export function App() {
  return (
    <AppProvider>
      <AppRouter />
    </AppProvider>
  );
}

export default App;
