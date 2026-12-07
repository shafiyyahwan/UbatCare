// Display-only name formatting. Stored names in Firebase are never
// modified — every view capitalises on render through this helper.
export function displayName(name) {
  return String(name || "")
    .trim()
    .replace(/\S+/g, (word) => word.charAt(0).toUpperCase() + word.slice(1));
}
