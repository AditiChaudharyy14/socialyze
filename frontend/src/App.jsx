import { Navigate, Route, Routes } from "react-router-dom";
import Sidebar from "../components/Sidebar.jsx";
import Overview from "../pages/Overview.jsx";
import Content from "../pages/Content.jsx";
import Audience from "../pages/Audience.jsx";
import AiInsights from "../pages/AiInsights.jsx";
import BestTime from "../pages/BestTime.jsx";
import Forecast from "../pages/Forecast.jsx";
import Settings from "../pages/Settings.jsx";
import Login from "../pages/Login.jsx";
import Signup from "../pages/Signup.jsx";
import { useAuth } from "./AuthContext.jsx";

export default function App() {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return (
      <Routes>
        <Route path="/signup" element={<Signup />} />
        <Route path="*" element={<Login />} />
      </Routes>
    );
  }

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
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
