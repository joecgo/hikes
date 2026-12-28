// Only a page saved before December 28, 2026 asks for this file. It fetches the current page, once.
try {
  if (!sessionStorage.getItem('refreshed')) { sessionStorage.setItem('refreshed', '1'); location.reload(); }
} catch { /* no storage: leave the page as it is */ }
