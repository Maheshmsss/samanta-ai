import { useEffect } from "react";

const BASE_TITLE = "Samanta AI";

/** Set a descriptive per-page document title (screen reader + browser tab). */
export function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} — ${BASE_TITLE}` : BASE_TITLE;
    return () => {
      document.title = BASE_TITLE;
    };
  }, [title]);
}
