import { useMemo, useState } from "react";
import AnalysisContext from "./analysis-context";

export function AnalysisProvider({ children }) {
  const [analysis, setAnalysis] = useState(null);
  const value = useMemo(() => ({ analysis, setAnalysis }), [analysis]);
  return (
    <AnalysisContext.Provider value={value}>{children}</AnalysisContext.Provider>
  );
}
