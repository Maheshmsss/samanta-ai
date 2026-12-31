import { createContext } from "react";

// Kept in a separate module from the provider component so Fast Refresh can
// update the provider without invalidating the context identity.
const AnalysisContext = createContext(null);

export default AnalysisContext;
