import { Navigate } from "react-router-dom";
import { useAnalysis } from "../hooks/useAnalysis";
import { loadHistory } from "../utils/reportStore";

/**
 * Legacy results route. Full results now live at the refresh-safe
 * /report/:analysisId URL; keep /results working by redirecting there.
 */
export default function Results() {
  const { analysis } = useAnalysis();
  const latestId = analysis?.analysis_id || loadHistory()[0]?.analysis_id;
  if (!latestId) {
    return <Navigate to="/analyze" replace />;
  }
  return <Navigate to={`/report/${latestId}`} replace />;
}
