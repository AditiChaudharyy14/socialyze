import { Routes, Route } from "react-router-dom";
import Sidebar from "../components/Sidebar.jsx";
import Overview from "../pages/Overview.jsx";
import Content from "../pages/Content.jsx";
import Audience from "../pages/Audience.jsx";
import AiInsights from "../pages/AiInsights.jsx";

export default function App() {
  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <main className="flex-1 p-8">
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/content" element={<Content />} />
          <Route path="/audience" element={<Audience />} />
          <Route path="/ai-insights" element={<AiInsights />} />
        </Routes>
      </main>
    </div>
  );
}
