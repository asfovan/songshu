declare global {
  interface Window {
    /** Set true by the server only for `songshu dashboard --tui` (or SONGSHU_DASHBOARD_TUI=1). */
    __SONGSHU_DASHBOARD_EMBEDDED_CHAT__?: boolean;
    /** @deprecated Older injected name; treated as on when true. */
    __SONGSHU_DASHBOARD_TUI__?: boolean;
  }
}

/** True only when the dashboard was started with embedded TUI Chat (`songshu dashboard --tui`). */
export function isDashboardEmbeddedChatEnabled(): boolean {
  if (typeof window === "undefined") return false;
  if (window.__SONGSHU_DASHBOARD_EMBEDDED_CHAT__ === true) return true;
  return window.__SONGSHU_DASHBOARD_TUI__ === true;
}
