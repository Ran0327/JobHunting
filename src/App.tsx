import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, RequireAuth } from "./auth";
import { Shell } from "./components/Shell";
import { FavoritesProvider } from "./favorites";
import { ApplicationsProvider } from "./applications";
import { ResumesProvider } from "./resumes";
import { CommunityProvider } from "./communityStore";
import { ProfileSync } from "./profileSync";
import { Login } from "./pages/Login";
import { Assistant } from "./pages/Assistant";
import { Community } from "./pages/Community";
import { Dashboard } from "./pages/Dashboard";
import { Favorites } from "./pages/Favorites";
import { Mine } from "./pages/Mine";
import { Interview } from "./pages/Interview";
import { JobDetail } from "./pages/JobDetail";
import { Jobs } from "./pages/Jobs";
import { ProfilePage } from "./pages/Profile";
import { Progress } from "./pages/Progress";
import { Resumes } from "./pages/Resumes";
import { AppProvider } from "./store";

export function App() {
  return (
    <AuthProvider>
      <AppProvider>
        <ProfileSync />
        <FavoritesProvider>
          <ApplicationsProvider>
            <ResumesProvider>
              <CommunityProvider>
                <BrowserRouter>
            <Routes>
              <Route path="login" element={<Login />} />
              <Route
                element={
                  <RequireAuth>
                    <Shell />
                  </RequireAuth>
                }
              >
                <Route index element={<Dashboard />} />
                <Route path="jobs" element={<Jobs />} />
                <Route path="jobs/:id" element={<JobDetail />} />
                <Route path="resumes" element={<Resumes />} />
                <Route path="assistant" element={<Assistant />} />
                <Route path="interview" element={<Interview />} />
                <Route path="favorites" element={<Favorites />} />
                <Route path="mine" element={<Mine />} />
                <Route path="community/notices" element={<Community />} />
                <Route path="community" element={<Community />} />
                <Route path="community/:id" element={<Community />} />
                <Route path="progress" element={<Progress />} />
                <Route path="profile" element={<ProfilePage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Route>
            </Routes>
                </BrowserRouter>
              </CommunityProvider>
            </ResumesProvider>
          </ApplicationsProvider>
        </FavoritesProvider>
      </AppProvider>
    </AuthProvider>
  );
}
