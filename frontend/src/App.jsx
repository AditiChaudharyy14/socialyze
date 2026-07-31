import { Navigate, Route, Routes } from "react-router-dom";
import Sidebar from "../components/Sidebar.jsx";
import Overview from "../pages/Overview.jsx";
import Content from "../pages/Content.jsx";
import Audience from "../pages/Audience.jsx";
import AiInsights from "../pages/AiInsights.jsx";
import BestTime from "../pages/BestTime.jsx";
import Forecast from "../pages/Forecast.jsx";
import Predictions from "../pages/Predictions.jsx";
import Settings from "../pages/Settings.jsx";
import Login from "../pages/Login.jsx";
import Signup from "../pages/Signup.jsx";
import ForgotPassword from "../pages/ForgotPassword.jsx";
import ResetPassword from "../pages/ResetPassword.jsx";
import Connect from "../pages/Connect.jsx";
import ConnectCallback from "../pages/ConnectCallback.jsx";
import Landing from "./pages/Landing.jsx";
import { useAuth } from "./AuthContext.jsx";

export default function App() {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return (
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route path="/reset-password" element={<ResetPassword />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    );
  }

  // Connecting Instagram is optional, not a gate: resolve_access_token()
  // on the backend already falls back to the shared .env token for any
  // user who hasn't linked their own account, so the dashboard is fully
  // usable without it. `connected` is only consulted by Settings/Connect
  // now, to drive their own UI - it no longer decides which routes exist.
  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <main className="flex-1 p-8">
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/content" element={<Content />} />
          <Route path="/audience" element={<Audience />} />
          <Route path="/ai-insights" element={<AiInsights />} />
          <Route path="/best-time" element={<BestTime />} />
          <Route path="/forecast" element={<Forecast />} />
          <Route path="/predictions" element={<Predictions />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/connect" element={<Connect />} />
          <Route path="/connect/callback" element={<ConnectCallback />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
