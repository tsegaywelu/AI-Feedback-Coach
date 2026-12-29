import { useEffect } from "react";

/** Sets the browser tab title, which screen readers announce when a page changes. */
export function usePageTitle(title: string) {
  useEffect(() => {
    document.title = title ? `${title} · AI Feedback Coach` : "AI Feedback Coach";
  }, [title]);
}
