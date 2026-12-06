import { ref } from "vue";

// Holds the result of a label scan while the user moves from the
// scan page to the medicine form. It lives in memory only and is
// cleared as soon as the form reads it.
const draft = ref(null);

export function useScanDraft() {
  function setDraft(data, previewUrl = "") {
    draft.value = { data, previewUrl };
  }

  // Returns the draft once and clears it.
  function takeDraft() {
    const current = draft.value;
    draft.value = null;
    return current;
  }

  return { setDraft, takeDraft };
}