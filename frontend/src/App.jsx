import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { AnalysisProvider } from "./context/AnalysisContext";
import { useAnalysis } from "./hooks/useAnalysis";
import { loadHistory } from "./utils/reportStore";
import Home from "./pages/Home";
import Analyze from "./pages/Analyze";
import Results from "./pages/Results";
import Report from "./pages/Report";
import ReportHistory from "./pages/ReportHistory";
import About from "./pages/About";
import ResponsibleAI from "./pages/ResponsibleAI";
import NotFound from "./pages/NotFound";

/** Legacy /report and /results routes open the most recent local report. */
function LatestReportRedirect() {
  const { analysis } = useAnalysis();
  const latestId = analysis?.analysis_id || loadHistory()[0]?.analysis_id;
  return latestId ? (
    <Navigate to={`/report/${latestId}`} replace />
  ) : (
    <Navigate to="/analyze" replace />
  );
}

export default function App() {
  return (
    <AnalysisProvider>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/analyze" element={<Analyze />} />
            <Route path="/results" element={<Results />} />
            <Route path="/report" element={<LatestReportRedirect />} />
            <Route path="/report/:analysisId" element={<Report />} />
            <Route path="/history" element={<ReportHistory />} />
            <Route path="/about" element={<About />} />
            <Route path="/responsible-ai" element={<ResponsibleAI />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </AnalysisProvider>
  );
}
