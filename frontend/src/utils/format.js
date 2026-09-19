export const CATEGORY_LABELS = {
  language_accessibility: "Language Accessibility",
  readability: "Readability",
  instruction_clarity: "Instruction Clarity",
  visual_document_accessibility: "Visual / Document Accessibility",
  digital_accessibility: "Digital Accessibility",
  information_completeness: "Information Completeness",
};

export function formatCategory(category) {
  return CATEGORY_LABELS[category] || category;
}

export function formatDate(isoString) {
  try {
    return new Date(isoString).toLocaleString(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return isoString;
  }
}
