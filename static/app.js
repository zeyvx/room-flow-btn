(function () {
  "use strict";

  const ICON_PATHS = {
    "layout-grid": [
      { tag: "rect", attrs: { width: "7", height: "7", x: "3", y: "3", rx: "1" } },
      { tag: "rect", attrs: { width: "7", height: "7", x: "14", y: "3", rx: "1" } },
      { tag: "rect", attrs: { width: "7", height: "7", x: "14", y: "14", rx: "1" } },
      { tag: "rect", attrs: { width: "7", height: "7", x: "3", y: "14", rx: "1" } },
    ],
    users: [
      { tag: "path", attrs: { d: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" } },
      { tag: "circle", attrs: { cx: "9", cy: "7", r: "4" } },
      { tag: "path", attrs: { d: "M22 21v-2a4 4 0 0 0-3-3.87" } },
      { tag: "path", attrs: { d: "M16 3.13a4 4 0 0 1 0 7.75" } },
    ],
    "user-plus": [
      { tag: "path", attrs: { d: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" } },
      { tag: "circle", attrs: { cx: "9", cy: "7", r: "4" } },
      { tag: "line", attrs: { x1: "19", x2: "19", y1: "8", y2: "14" } },
      { tag: "line", attrs: { x1: "22", x2: "16", y1: "11", y2: "11" } },
    ],
    "user-check": [
      { tag: "path", attrs: { d: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" } },
      { tag: "circle", attrs: { cx: "9", cy: "7", r: "4" } },
      { tag: "polyline", attrs: { points: "16 11 18 13 22 9" } },
    ],
    history: [
      { tag: "path", attrs: { d: "M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" } },
      { tag: "path", attrs: { d: "M3 3v5h5" } },
      { tag: "path", attrs: { d: "M12 7v5l4 2" } },
    ],
    bot: [
      { tag: "path", attrs: { d: "M12 8V4H8" } },
      { tag: "rect", attrs: { width: "16", height: "12", x: "4", y: "8", rx: "2" } },
      { tag: "path", attrs: { d: "M2 14h2" } },
      { tag: "path", attrs: { d: "M20 14h2" } },
      { tag: "path", attrs: { d: "M15 13v2" } },
      { tag: "path", attrs: { d: "M9 13v2" } },
    ],
    key: [
      { tag: "path", attrs: { d: "M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z" } },
      { tag: "circle", attrs: { cx: "16.5", cy: "7.5", r: ".5", fill: "currentColor" } },
    ],
    search: [
      { tag: "circle", attrs: { cx: "11", cy: "11", r: "8" } },
      { tag: "path", attrs: { d: "m21 21-4.3-4.3" } },
    ],
    plus: [
      { tag: "path", attrs: { d: "M5 12h14" } },
      { tag: "path", attrs: { d: "M12 5v14" } },
    ],
    send: [
      { tag: "path", attrs: { d: "M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z" } },
      { tag: "path", attrs: { d: "m21.854 2.147-10.94 10.939" } },
    ],
    bell: [
      { tag: "path", attrs: { d: "M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9" } },
      { tag: "path", attrs: { d: "M10.3 21a1.94 1.94 0 0 0 3.4 0" } },
    ],
    check: [{ tag: "path", attrs: { d: "M20 6 9 17l-5-5" } }],
    "check-circle": [
      { tag: "circle", attrs: { cx: "12", cy: "12", r: "10" } },
      { tag: "path", attrs: { d: "m9 12 2 2 4-4" } },
    ],
    "alert-circle": [
      { tag: "circle", attrs: { cx: "12", cy: "12", r: "10" } },
      { tag: "path", attrs: { d: "M12 8v4" } },
      { tag: "path", attrs: { d: "M12 16h.01" } },
    ],
    x: [
      { tag: "path", attrs: { d: "M18 6 6 18" } },
      { tag: "path", attrs: { d: "m6 6 12 12" } },
    ],
    pencil: [
      { tag: "path", attrs: { d: "M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z" } },
    ],
    trash: [
      { tag: "path", attrs: { d: "M3 6h18" } },
      { tag: "path", attrs: { d: "M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" } },
      { tag: "path", attrs: { d: "M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" } },
    ],
    "rotate-ccw": [
      { tag: "path", attrs: { d: "M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" } },
      { tag: "path", attrs: { d: "M3 3v5h5" } },
    ],
    "refresh-cw": [
      { tag: "path", attrs: { d: "M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" } },
      { tag: "path", attrs: { d: "M21 3v5h-5" } },
      { tag: "path", attrs: { d: "M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" } },
      { tag: "path", attrs: { d: "M8 16H3v5" } },
    ],
    copy: [
      { tag: "rect", attrs: { width: "14", height: "14", x: "8", y: "8", rx: "2", ry: "2" } },
      { tag: "path", attrs: { d: "M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" } },
    ],
    "external-link": [
      { tag: "path", attrs: { d: "M15 3h6v6" } },
      { tag: "path", attrs: { d: "M10 14 21 3" } },
      { tag: "path", attrs: { d: "M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" } },
    ],
    download: [
      { tag: "path", attrs: { d: "M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" } },
      { tag: "polyline", attrs: { points: "7 10 12 15 17 10" } },
      { tag: "line", attrs: { x1: "12", x2: "12", y1: "15", y2: "3" } },
    ],
    "arrow-right": [
      { tag: "path", attrs: { d: "M5 12h14" } },
      { tag: "path", attrs: { d: "m12 5 7 7-7 7" } },
    ],
    "log-out": [
      { tag: "path", attrs: { d: "M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" } },
      { tag: "polyline", attrs: { points: "16 17 21 12 16 7" } },
      { tag: "line", attrs: { x1: "21", x2: "9", y1: "12", y2: "12" } },
    ],
    menu: [
      { tag: "line", attrs: { x1: "4", x2: "20", y1: "12", y2: "12" } },
      { tag: "line", attrs: { x1: "4", x2: "20", y1: "6", y2: "6" } },
      { tag: "line", attrs: { x1: "4", x2: "20", y1: "18", y2: "18" } },
    ],
    sun: [
      { tag: "circle", attrs: { cx: "12", cy: "12", r: "4" } },
      { tag: "path", attrs: { d: "M12 2v2" } },
      { tag: "path", attrs: { d: "M12 20v2" } },
      { tag: "path", attrs: { d: "m4.93 4.93 1.41 1.41" } },
      { tag: "path", attrs: { d: "m17.66 17.66 1.41 1.41" } },
      { tag: "path", attrs: { d: "M2 12h2" } },
      { tag: "path", attrs: { d: "M20 12h2" } },
      { tag: "path", attrs: { d: "m6.34 17.66-1.41 1.41" } },
      { tag: "path", attrs: { d: "m19.07 4.93-1.41 1.41" } },
    ],
    moon: [{ tag: "path", attrs: { d: "M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z" } }],
    clock: [
      { tag: "circle", attrs: { cx: "12", cy: "12", r: "10" } },
      { tag: "polyline", attrs: { points: "12 6 12 12 16 14" } },
    ],
    lock: [
      { tag: "rect", attrs: { width: "18", height: "11", x: "3", y: "11", rx: "2", ry: "2" } },
      { tag: "path", attrs: { d: "M7 11V7a5 5 0 0 1 10 0v4" } },
    ],
    shield: [
      { tag: "path", attrs: { d: "M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z" } },
    ],
    sliders: [
      { tag: "line", attrs: { x1: "4", x2: "4", y1: "21", y2: "14" } },
      { tag: "line", attrs: { x1: "4", x2: "4", y1: "10", y2: "3" } },
      { tag: "line", attrs: { x1: "12", x2: "12", y1: "21", y2: "12" } },
      { tag: "line", attrs: { x1: "12", x2: "12", y1: "8", y2: "3" } },
      { tag: "line", attrs: { x1: "20", x2: "20", y1: "21", y2: "16" } },
      { tag: "line", attrs: { x1: "20", x2: "20", y1: "12", y2: "3" } },
      { tag: "line", attrs: { x1: "2", x2: "6", y1: "14", y2: "14" } },
      { tag: "line", attrs: { x1: "10", x2: "14", y1: "8", y2: "8" } },
      { tag: "line", attrs: { x1: "18", x2: "22", y1: "16", y2: "16" } },
    ],
  };

  function svgIcon(name, size = 16) {
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("width", String(size));
    svg.setAttribute("height", String(size));
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.85");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");

    const shapes = ICON_PATHS[name] || [];
    for (const s of shapes) {
      const node = document.createElementNS(svgNS, s.tag);
      for (const [k, v] of Object.entries(s.attrs)) {
        node.setAttribute(k, v);
      }
      svg.appendChild(node);
    }
    return svg;
  }

  function hydrateIcons() {
    document.querySelectorAll("[data-icon]").forEach((slot) => {
      const iconName = slot.dataset.icon;
      const size = Number(slot.dataset.size || 16);
      while (slot.firstChild) slot.removeChild(slot.firstChild);
      slot.appendChild(svgIcon(iconName, size));
    });
  }

  function makeButton(className, iconName, label, title) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = className;
    if (title) btn.title = title;
    if (iconName) {
      const sp = document.createElement("span");
      sp.className = "btn-icon";
      sp.appendChild(svgIcon(iconName, className.includes("btn-xs") ? 13 : 14));
      btn.appendChild(sp);
    }
    if (label) {
      const txt = document.createElement("span");
      txt.textContent = label;
      btn.appendChild(txt);
    }
    return btn;
  }

  async function withButtonLoading(btn, asyncFn) {
    if (!btn) {
      return await asyncFn();
    }
    btn.disabled = true;
    btn.classList.add("is-loading");
    try {
      return await asyncFn();
    } finally {
      btn.disabled = false;
      btn.classList.remove("is-loading");
    }
  }

  // Tactile click ripple on all buttons
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn");
    if (!btn || btn.disabled) return;
    const rect = btn.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const size = Math.max(rect.width, rect.height);
    const ripple = document.createElement("span");
    ripple.className = "btn-ripple";
    ripple.style.width = size + "px";
    ripple.style.height = size + "px";
    const clickX = e.clientX ? e.clientX - rect.left : rect.width / 2;
    const clickY = e.clientY ? e.clientY - rect.top : rect.height / 2;
    ripple.style.left = clickX - size / 2 + "px";
    ripple.style.top = clickY - size / 2 + "px";
    btn.appendChild(ripple);
    const cleanup = () => {
      if (ripple.parentNode) ripple.remove();
    };
    ripple.addEventListener("animationend", cleanup, { once: true });
    setTimeout(cleanup, 520);
  });

  const state = {
    token: null,
    activeTab: "keys",
    keyView: "grid",
    keyFilter: "all",
    keySearch: "",
    userFilter: "all",
    userSearch: "",
    auditAction: "",
    auditSearch: "",
    dashboard: null,
    ws: null,
    wsPingTimer: null,
    wsReconnectTimer: null,
    wsRetryDelay: 1500,
    flashKeyName: "",
    flashTimer: null,
    prevKpis: {},
    drawerKeyId: null,
    modalMode: null,
    modalTargetId: null,
    confirmCallback: null,
  };

  const els = {
    authScreen: document.getElementById("auth-screen"),
    authTitle: document.getElementById("auth-title"),
    authSubtitle: document.getElementById("auth-subtitle"),
    authLabel: document.getElementById("auth-label"),
    authForm: document.getElementById("auth-form"),
    authPassword: document.getElementById("auth-password"),
    authError: document.getElementById("auth-error"),
    authSubmit: document.getElementById("auth-submit"),
    appShell: document.getElementById("app-shell"),
    sidebar: document.querySelector(".sidebar"),
    mobileMenuBtn: document.getElementById("mobile-menu-btn"),
    themeToggleBtn: document.getElementById("theme-toggle-btn"),
    themeToggleIcon: document.getElementById("theme-toggle-icon"),
    themeToggleLabel: document.getElementById("theme-toggle-label"),
    logoutBtn: document.getElementById("logout-btn"),
    breadcrumb: document.getElementById("topbar-breadcrumb"),
    wsIndicator: document.getElementById("ws-status-indicator"),
    wsStatusText: document.getElementById("ws-status-text"),
    refreshBtn: document.getElementById("refresh-btn"),
    quickIssueBtn: document.getElementById("quick-issue-btn"),
    primaryBtn: document.getElementById("primary-action-btn"),
    primaryBtnLabel: document.getElementById("primary-action-label"),
    navReturnsCount: document.getElementById("nav-returns-count"),
    botSummary: document.getElementById("bot-connection-summary"),
    toast: document.getElementById("toast-banner"),
    toastIcon: document.getElementById("toast-icon"),
    toastText: document.getElementById("toast-text"),
    toastClose: document.getElementById("toast-close"),
    toastProgress: document.getElementById("toast-progress"),
    kpiStrip: document.getElementById("keys-kpi-strip"),
    pendingReturnsSection: document.getElementById("pending-returns-section"),
    pendingReturnsTbody: document.getElementById("pending-returns-tbody"),
    pendingTransfersSection: document.getElementById("pending-transfers-section"),
    pendingTransfersTbody: document.getElementById("pending-transfers-tbody"),
    keysGrid: document.getElementById("keys-grid"),
    keysTableWrap: document.getElementById("keys-table-wrap"),
    keysTbody: document.getElementById("keys-tbody"),
    keysEmpty: document.getElementById("keys-empty"),
    keysSearch: document.getElementById("keys-search"),
    liveActivityList: document.getElementById("live-activity-list"),
    feedToAuditBtn: document.getElementById("feed-to-audit-btn"),
    usersKpiStrip: document.getElementById("users-kpi-strip"),
    usersTbody: document.getElementById("users-tbody"),
    usersSearch: document.getElementById("users-search"),
    usersEmpty: document.getElementById("users-empty"),
    addUserInlineBtn: document.getElementById("add-user-inline-btn"),
    auditTbody: document.getElementById("audit-tbody"),
    auditEmpty: document.getElementById("audit-empty"),
    auditSearch: document.getElementById("audit-search"),
    auditActionFilter: document.getElementById("audit-action-filter"),
    downloadCsvBtn: document.getElementById("download-csv-btn"),
    botStatusBox: document.getElementById("bot-status-box"),
    settingsForm: document.getElementById("settings-form"),
    settingAdminChat: document.getElementById("setting-admin-chat"),
    settingEodTime: document.getElementById("setting-eod-time"),
    testAdminChatBtn: document.getElementById("test-admin-chat-btn"),
    triggerEodBtn: document.getElementById("trigger-eod-btn"),
    notificationsFeed: document.getElementById("notifications-feed"),
    drawerBackdrop: document.getElementById("drawer-backdrop"),
    keyDrawer: document.getElementById("key-drawer"),
    drawerTitle: document.getElementById("drawer-title"),
    drawerSubtitle: document.getElementById("drawer-subtitle"),
    drawerClose: document.getElementById("drawer-close"),
    drawerBody: document.getElementById("drawer-body"),
    modalBackdrop: document.getElementById("modal-backdrop"),
    modalTitle: document.getElementById("modal-title"),
    modalForm: document.getElementById("modal-form"),
    modalFields: document.getElementById("modal-fields"),
    modalError: document.getElementById("modal-error"),
    modalSubmit: document.getElementById("modal-submit"),
    modalClose: document.getElementById("modal-close"),
    modalCancel: document.getElementById("modal-cancel"),
  };

  let authNeedsSetup = false;
  let toastTimer = null;

  function clearNode(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function applyTheme(dark) {
    document.documentElement.classList.toggle("dark", dark);
    try {
      localStorage.setItem("rf_theme", dark ? "dark" : "light");
    } catch (_err) {}
    clearNode(els.themeToggleIcon);
    els.themeToggleIcon.appendChild(svgIcon(dark ? "sun" : "moon", 15));
    els.themeToggleLabel.textContent = dark ? "Светлая тема" : "Тёмная тема";
  }

  function initTheme() {
    let saved = "light";
    try {
      saved = localStorage.getItem("rf_theme") || "light";
    } catch (_err) {}
    applyTheme(saved === "dark");
  }

  function showToast(message, isError = false) {
    clearNode(els.toastIcon);
    els.toastIcon.appendChild(svgIcon(isError ? "alert-circle" : "check-circle", 17));
    els.toastText.textContent = message;
    els.toast.className = "toast " + (isError ? "toast-error" : "toast-ok");

    if (els.toastProgress) {
      els.toastProgress.classList.remove("is-running");
      void els.toastProgress.offsetWidth;
      els.toastProgress.classList.add("is-running");
    }

    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      els.toast.classList.add("hidden");
    }, 4500);
  }

  function initials(fullName) {
    if (!fullName) return "?";
    const parts = fullName.trim().split(/\s+/);
    if (parts.length >= 2) {
      return (parts[0][0] + parts[1][0]).toUpperCase();
    }
    return fullName.slice(0, 2).toUpperCase();
  }

  function formatTs(ts) {
    if (!ts) return "—";
    const parts = ts.split(" ");
    if (parts.length !== 2) return ts;
    const d = parts[0].split("-");
    const t = parts[1].slice(0, 5);
    if (d.length === 3) {
      return `${t} · ${d[2]}.${d[1]}.${d[0]}`;
    }
    return ts;
  }

  function formatShortTime(ts) {
    if (!ts) return "—";
    const parts = ts.split(" ");
    if (parts.length !== 2) return ts;
    return parts[1].slice(0, 5);
  }

  function setWsUi(live, label) {
    els.wsIndicator.classList.remove("ws-live", "ws-connecting");
    els.wsIndicator.classList.add(live ? "ws-live" : "ws-connecting");
    els.wsStatusText.textContent = label;
  }

  function closeWebSocket() {
    if (state.wsPingTimer) {
      clearInterval(state.wsPingTimer);
      state.wsPingTimer = null;
    }
    if (state.wsReconnectTimer) {
      clearTimeout(state.wsReconnectTimer);
      state.wsReconnectTimer = null;
    }
    if (state.ws) {
      try {
        state.ws.onclose = null;
        state.ws.close();
      } catch (_err) {}
      state.ws = null;
    }
  }

  function connectWebSocket() {
    if (!state.token) return;
    closeWebSocket();
    setWsUi(false, "Подключение");

    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${proto}//${window.location.host}/ws?token=${encodeURIComponent(state.token)}`;
    const ws = new WebSocket(wsUrl);
    state.ws = ws;

    ws.onopen = () => {
      state.wsRetryDelay = 1500;
      setWsUi(true, "Live");
      state.wsPingTimer = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send("ping");
        }
      }, 25000);
    };

    ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        if (msg.type === "event") {
          if (msg.key_name) {
            state.flashKeyName = msg.key_name;
            if (state.flashTimer) clearTimeout(state.flashTimer);
            state.flashTimer = setTimeout(() => {
              state.flashKeyName = "";
            }, 2200);
          }
          const summary = msg.details ? `${msg.title} — ${msg.details}` : msg.title;
          if (summary) {
            showToast(summary);
          }
          loadDashboard();
        }
      } catch (_err) {}
    };

    ws.onclose = (evt) => {
      if (state.wsPingTimer) {
        clearInterval(state.wsPingTimer);
        state.wsPingTimer = null;
      }
      if (!state.token) return;
      if (evt.code === 4401) {
        logout();
        return;
      }
      setWsUi(false, "Переподключение");
      state.wsReconnectTimer = setTimeout(() => {
        state.wsRetryDelay = Math.min(5000, state.wsRetryDelay + 1000);
        connectWebSocket();
      }, state.wsRetryDelay);
    };

    ws.onerror = () => {
      setWsUi(false, "Переподключение");
    };
  }

  async function apiFetch(url, options = {}) {
    const headers = Object.assign({}, options.headers || {});
    if (state.token) {
      headers["Authorization"] = "Bearer " + state.token;
    }
    if (options.body && !(options.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
    }
    const resp = await fetch(url, Object.assign({}, options, { headers }));
    if (resp.status === 401) {
      logout();
      throw new Error("Сессия завершена. Войдите снова.");
    }
    const contentType = resp.headers.get("content-type") || "";
    const data = contentType.includes("application/json") ? await resp.json() : await resp.text();
    if (!resp.ok) {
      const detail = typeof data === "object" && data && data.detail ? data.detail : "Ошибка запроса";
      throw new Error(detail);
    }
    return data;
  }

  async function checkAuthStatus() {
    try {
      const info = await apiFetch("/api/auth/status");
      authNeedsSetup = Boolean(info.needs_setup);
      if (authNeedsSetup) {
        els.authTitle.textContent = "Первичная настройка администратора";
        els.authSubtitle.textContent =
          "Задайте пароль администратора для входа в веб-панель (или укажите ADMIN_PASSCODE на сервере).";
        els.authLabel.textContent = "Новый пароль (минимум 4 символа)";
        els.authSubmit.textContent = "Создать пароль и войти";
      } else {
        els.authTitle.textContent = "Вход в панель администратора";
        els.authSubtitle.textContent = "Управление ключами, подтверждение возвратов и контроль доступа сотрудников.";
        els.authLabel.textContent = "Пароль администратора";
        els.authSubmit.textContent = "Войти в систему";
      }
    } catch (err) {
      els.authError.textContent = err.message;
      els.authError.classList.remove("hidden");
    }
  }

  function enterApp() {
    els.authScreen.classList.add("hidden");
    els.appShell.classList.remove("hidden");
    loadDashboard();
    connectWebSocket();
  }

  function logout() {
    state.token = null;
    closeDrawer();
    closeModal();
    closeWebSocket();
    els.appShell.classList.add("hidden");
    els.authScreen.classList.remove("hidden");
    els.authPassword.value = "";
    checkAuthStatus();
  }

  async function loadDashboard() {
    if (!state.token) return;
    try {
      const data = await apiFetch("/api/dashboard");
      state.dashboard = data;
      renderAll();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function renderAll() {
    const data = state.dashboard;
    if (!data) return;

    const pendingCount = data.pending_returns.length;
    if (pendingCount > 0) {
      els.navReturnsCount.textContent = String(pendingCount);
      els.navReturnsCount.classList.remove("hidden");
    } else {
      els.navReturnsCount.classList.add("hidden");
    }

    if (data.bot && data.bot.running) {
      els.botSummary.textContent = "Telegram-бот активен: @" + (data.bot.username || "bot");
    } else if (data.bot && data.bot.configured) {
      els.botSummary.textContent = "Telegram-бот: ошибка подключения";
    } else {
      els.botSummary.textContent = "Telegram-бот: токен не задан";
    }

    renderKeysTab();
    renderUsersTab();
    renderAuditTab();
    renderNotificationsTab();

    if (state.drawerKeyId !== null && !els.drawerBackdrop.classList.contains("hidden")) {
      renderKeyDrawer();
    }
  }

  const ACTION_LABELS = {
    pickup: "Взятие в боте",
    admin_issue: "Выдача из панели",
    transfer_request: "Запрос передачи",
    transfer_accept: "Передача завершена",
    transfer_decline: "Передача отклонена",
    transfer_cancel: "Передача отменена",
    return_request: "Запрос возврата",
    return_confirm: "Возврат подтверждён",
    return_reject: "Возврат отклонён",
    admin_force_return: "Закрыто админом",
    reminder: "Напоминание",
    user_deleted: "Удаление сотрудника",
  };

  function buildKpiCard(kpiKey, label, val, sub, icon, isActive, onClick) {
    const card = el("button", "kpi-card");
    card.type = "button";
    if (isActive) card.classList.add("kpi-active");
    card.addEventListener("click", onClick);

    const top = el("div", "kpi-top");
    top.appendChild(el("span", "kpi-label", label));
    const ic = el("span", "kpi-icon");
    ic.appendChild(svgIcon(icon, 16));
    top.appendChild(ic);
    card.appendChild(top);

    const valEl = el("div", "kpi-value", val);
    const prev = state.prevKpis[kpiKey];
    if (prev !== undefined && prev !== val) {
      valEl.classList.add("kpi-pop");
    }
    state.prevKpis[kpiKey] = val;

    card.appendChild(valEl);
    card.appendChild(el("div", "kpi-sub", sub));
    return card;
  }

  function setKeyFilter(filterValue) {
    state.keyFilter = filterValue;
    document.querySelectorAll("[data-key-filter]").forEach((b) => {
      b.classList.toggle("active", b.dataset.keyFilter === filterValue);
    });
    renderKeysTab();
  }

  function setUserFilter(filterValue) {
    state.userFilter = filterValue;
    document.querySelectorAll("[data-user-filter]").forEach((b) => {
      b.classList.toggle("active", b.dataset.userFilter === filterValue);
    });
    renderUsersTab();
  }

  function statusTagFor(k) {
    if (k.status === "available") return el("span", "status-tag status-available", "Свободен");
    if (k.status === "pending_return") return el("span", "status-tag status-pending", "Возврат");
    return el("span", "status-tag status-issued", "Выдан");
  }

  function renderKeysTab() {
    const { keys, pending_returns, pending_transfers = [], audit_logs } = state.dashboard;
    const total = keys.length;
    const avail = keys.filter((k) => k.status === "available").length;
    const issued = keys.filter((k) => k.status === "issued").length;
    const pend = keys.filter((k) => k.status === "pending_return").length;

    clearNode(els.kpiStrip);
    const metrics = [
      { filter: "all", label: "Всего ключей", val: total, sub: "Показать все", icon: "key" },
      { filter: "available", label: "Свободны", val: avail, sub: "Готовы к выдаче", icon: "check-circle" },
      { filter: "issued", label: "На руках", val: issued, sub: "У преподавателей", icon: "users" },
      { filter: "pending_return", label: "На возврате", val: pend, sub: "Ждут подтверждения", icon: "clock" },
    ];
    for (const m of metrics) {
      els.kpiStrip.appendChild(
        buildKpiCard(
          "keys_" + m.filter,
          m.label,
          m.val,
          m.sub,
          m.icon,
          state.keyFilter === m.filter,
          () => setKeyFilter(m.filter)
        )
      );
    }

    // Pending returns
    clearNode(els.pendingReturnsTbody);
    if (pending_returns.length > 0) {
      els.pendingReturnsSection.classList.remove("hidden");
      for (const rr of pending_returns) {
        const tr = el("tr");
        const tdKey = el("td");
        const keyLink = el("button", "key-name-link", rr.key_name);
        keyLink.type = "button";
        keyLink.addEventListener("click", () => openKeyDrawer(rr.key_id));
        tdKey.appendChild(keyLink);
        tr.appendChild(tdKey);

        const tdUser = el("td");
        const pWrap = el("div", "person-cell");
        pWrap.appendChild(el("span", "avatar-initials", initials(rr.holder_name)));
        const pInfo = el("div");
        pInfo.appendChild(el("div", "cell-primary", rr.holder_name));
        if (rr.holder_username) {
          pInfo.appendChild(el("div", "cell-sub mono", "@" + rr.holder_username));
        }
        pWrap.appendChild(pInfo);
        tdUser.appendChild(pWrap);
        tr.appendChild(tdUser);

        tr.appendChild(el("td", "mono", formatTs(rr.created_at)));

        const tdAct = el("td", "col-right");
        const wrap = el("div", "row-actions");
        const btnConfirm = makeButton("btn btn-primary btn-sm", "check", "Подтвердить возврат");
        btnConfirm.addEventListener("click", () => handleReturnAction(rr.id, true, btnConfirm));

        const btnReject = makeButton("btn btn-danger btn-sm", "x", "Отклонить");
        btnReject.addEventListener("click", () => handleReturnAction(rr.id, false, btnReject));

        wrap.appendChild(btnConfirm);
        wrap.appendChild(btnReject);
        tdAct.appendChild(wrap);
        tr.appendChild(tdAct);
        els.pendingReturnsTbody.appendChild(tr);
      }
    } else {
      els.pendingReturnsSection.classList.add("hidden");
    }

    // Active transfers
    clearNode(els.pendingTransfersTbody);
    if (pending_transfers.length > 0) {
      els.pendingTransfersSection.classList.remove("hidden");
      for (const tx of pending_transfers) {
        const tr = el("tr");
        const tdKey = el("td");
        const keyLink = el("button", "key-name-link", tx.key_name);
        keyLink.type = "button";
        keyLink.addEventListener("click", () => openKeyDrawer(tx.key_id));
        tdKey.appendChild(keyLink);
        tr.appendChild(tdKey);

        const tdFrom = el("td");
        tdFrom.appendChild(el("div", "cell-primary", tx.from_name));
        if (tx.from_username) tdFrom.appendChild(el("div", "cell-sub mono", "@" + tx.from_username));
        tr.appendChild(tdFrom);

        const tdTo = el("td");
        tdTo.appendChild(el("div", "cell-primary", tx.to_name));
        if (tx.to_username) tdTo.appendChild(el("div", "cell-sub mono", "@" + tx.to_username));
        tr.appendChild(tdTo);

        tr.appendChild(el("td", "mono", formatTs(tx.created_at)));

        const tdAct = el("td", "col-right");
        const cancelBtn = makeButton("btn btn-secondary btn-sm", "x", "Отменить передачу");
        cancelBtn.addEventListener("click", () => handleCancelTransfer(tx.id, tx.key_name));
        tdAct.appendChild(cancelBtn);
        tr.appendChild(tdAct);
        els.pendingTransfersTbody.appendChild(tr);
      }
    } else {
      els.pendingTransfersSection.classList.add("hidden");
    }

    // Filter keys
    const query = state.keySearch.trim().toLowerCase();
    const filtered = keys.filter((k) => {
      if (state.keyFilter !== "all" && k.status !== state.keyFilter) return false;
      if (!query) return true;
      return (
        k.name.toLowerCase().includes(query) ||
        (k.holder_name && k.holder_name.toLowerCase().includes(query))
      );
    });

    clearNode(els.keysGrid);
    clearNode(els.keysTbody);

    if (filtered.length === 0) {
      els.keysEmpty.classList.remove("hidden");
      els.keysGrid.classList.add("hidden");
      els.keysTableWrap.classList.add("hidden");
    } else {
      els.keysEmpty.classList.add("hidden");
      const showGrid = state.keyView === "grid";
      els.keysGrid.classList.toggle("hidden", !showGrid);
      els.keysTableWrap.classList.toggle("hidden", showGrid);

      if (showGrid) {
        renderKeysGrid(filtered);
      } else {
        renderKeysTable(filtered);
      }
    }

    // Live activity feed
    clearNode(els.liveActivityList);
    const recent = (audit_logs || []).slice(0, 16);
    if (recent.length === 0) {
      const empty = el("div", "empty-state", "Операции появятся здесь в реальном времени.");
      els.liveActivityList.appendChild(empty);
    } else {
      for (const item of recent) {
        const row = el("div", "activity-item");
        if (state.flashKeyName && item.key_name_snapshot === state.flashKeyName) {
          row.classList.add("row-flash");
        }
        const top = el("div", "activity-top");
        const label = ACTION_LABELS[item.action] || item.action;
        const kindText = item.key_name_snapshot ? `${label} · ${item.key_name_snapshot}` : label;
        top.appendChild(el("span", "activity-kind", kindText));
        top.appendChild(el("span", "activity-time mono", formatShortTime(item.created_at)));
        row.appendChild(top);
        row.appendChild(el("div", "activity-details", item.details));
        els.liveActivityList.appendChild(row);
      }
    }
  }

  function renderKeysGrid(filtered) {
    filtered.forEach((k, idx) => {
      const tile = el("div", "key-tile");
      tile.style.animationDelay = Math.min(idx * 25, 220) + "ms";
      if (state.flashKeyName && state.flashKeyName === k.name) {
        tile.classList.add("row-flash");
      }

      tile.addEventListener("click", (e) => {
        if (e.target.closest("button, a")) return;
        openKeyDrawer(k.id);
      });

      const top = el("div", "key-tile-top");
      const titleWrap = el("div");
      titleWrap.appendChild(el("div", "key-tile-name", k.name));
      titleWrap.appendChild(
        el("div", "key-tile-meta", k.access_level === "restricted" ? "Спецдоступ" : "Обычный кабинет")
      );
      top.appendChild(titleWrap);
      top.appendChild(statusTagFor(k));
      tile.appendChild(top);

      if (k.holder_name) {
        const holder = el("div", "key-tile-holder");
        holder.appendChild(el("span", "avatar-initials", initials(k.holder_name)));
        const hInfo = el("div");
        hInfo.appendChild(el("div", "cell-primary", k.holder_name));
        const via = k.acquired_via === "transfer" ? "по передаче" : "взял сам";
        const subParts = [via, formatShortTime(k.issued_at)];
        if (k.pending_transfer_to_name) {
          subParts.push("→ " + k.pending_transfer_to_name);
        }
        hInfo.appendChild(el("div", "cell-sub mono", subParts.join(" · ")));
        holder.appendChild(hInfo);
        tile.appendChild(holder);
      } else {
        tile.appendChild(el("div", "key-tile-free", "Ключ на месте, готов к выдаче"));
      }

      const footer = el("div", "key-tile-footer");
      const leftActs = el("div", "key-tile-actions");

      if (k.status === "available") {
        const issueBtn = makeButton("btn btn-primary btn-xs", "send", "Выдать");
        issueBtn.addEventListener("click", () => openIssueModal(k.id, null));
        leftActs.appendChild(issueBtn);
      } else if (k.status === "pending_return" && k.pending_return_id) {
        const confirmBtn = makeButton("btn btn-primary btn-xs", "check", "Принять");
        confirmBtn.addEventListener("click", () => handleReturnAction(k.pending_return_id, true, confirmBtn));
        leftActs.appendChild(confirmBtn);

        const rejBtn = makeButton("btn btn-danger btn-xs", "x", null, "Отклонить возврат");
        rejBtn.addEventListener("click", () => handleReturnAction(k.pending_return_id, false, rejBtn));
        leftActs.appendChild(rejBtn);
      } else if (k.status === "issued") {
        const remindBtn = makeButton("btn btn-secondary btn-xs", "bell", "Напомнить", "Отправить напоминание в Telegram");
        remindBtn.addEventListener("click", () => handleRemindKey(k.id, remindBtn));
        leftActs.appendChild(remindBtn);

        const forceBtn = makeButton("btn btn-secondary btn-xs", "rotate-ccw", "Закрыть", "Принудительно вернуть в базу");
        forceBtn.addEventListener("click", () => handleForceReturn(k.id, k.name));
        leftActs.appendChild(forceBtn);
      }

      const rightActs = el("div", "key-tile-actions");
      const editBtn = makeButton("btn btn-ghost btn-xs btn-icon-only", "pencil", null, "Редактировать ключ");
      editBtn.addEventListener("click", () => openKeyModal(k));
      rightActs.appendChild(editBtn);

      if (k.status === "available") {
        const delBtn = makeButton("btn btn-ghost btn-xs btn-icon-only", "trash", null, "Удалить ключ");
        delBtn.addEventListener("click", () => handleDeleteKey(k.id, k.name));
        rightActs.appendChild(delBtn);
      }

      footer.appendChild(leftActs);
      footer.appendChild(rightActs);
      tile.appendChild(footer);
      els.keysGrid.appendChild(tile);
    });
  }

  function renderKeysTable(filtered) {
    for (const k of filtered) {
      const tr = el("tr");
      if (state.flashKeyName && state.flashKeyName === k.name) {
        tr.classList.add("row-flash");
      }

      const tdName = el("td");
      const nameBtn = el("button", "key-name-link", k.name);
      nameBtn.type = "button";
      nameBtn.addEventListener("click", () => openKeyDrawer(k.id));
      tdName.appendChild(nameBtn);
      if (k.access_level === "restricted") {
        tdName.appendChild(el("div", "cell-sub", "Спецдоступ"));
      }
      tr.appendChild(tdName);

      const tdStatus = el("td");
      tdStatus.appendChild(statusTagFor(k));
      tr.appendChild(tdStatus);

      const tdHolder = el("td");
      if (k.holder_name) {
        const wrap = el("div", "person-cell");
        wrap.appendChild(el("span", "avatar-initials", initials(k.holder_name)));
        const info = el("div");
        info.appendChild(el("div", "cell-primary", k.holder_name));
        const via = k.acquired_via === "transfer" ? "по передаче" : "взял сам";
        const tgNote = k.holder_telegram_id ? (k.holder_username ? "@" + k.holder_username : "Telegram привязан") : "без Telegram";
        info.appendChild(el("div", "cell-sub", `${via} · ${tgNote}`));
        if (k.pending_transfer_to_name) {
          info.appendChild(el("div", "cell-sub", "Передаётся → " + k.pending_transfer_to_name));
        }
        wrap.appendChild(info);
        tdHolder.appendChild(wrap);
      } else {
        tdHolder.textContent = "—";
      }
      tr.appendChild(tdHolder);

      tr.appendChild(el("td", "mono", formatTs(k.issued_at)));

      const tdActions = el("td", "col-right");
      const wrap = el("div", "row-actions");

      if (k.status === "available") {
        const issueBtn = makeButton("btn btn-primary btn-sm", "send", "Выдать");
        issueBtn.addEventListener("click", () => openIssueModal(k.id, null));
        wrap.appendChild(issueBtn);
      } else if (k.status === "pending_return" && k.pending_return_id) {
        const confirmBtn = makeButton("btn btn-primary btn-sm", "check", "Принять");
        confirmBtn.addEventListener("click", () => handleReturnAction(k.pending_return_id, true, confirmBtn));
        wrap.appendChild(confirmBtn);

        const rejBtn = makeButton("btn btn-danger btn-sm", "x", "Откл.");
        rejBtn.addEventListener("click", () => handleReturnAction(k.pending_return_id, false, rejBtn));
        wrap.appendChild(rejBtn);
      } else if (k.status === "issued") {
        const remindBtn = makeButton("btn btn-secondary btn-sm", "bell", "Напомнить", "Напомнить держателю в Telegram");
        remindBtn.addEventListener("click", () => handleRemindKey(k.id, remindBtn));
        wrap.appendChild(remindBtn);

        const forceBtn = makeButton("btn btn-secondary btn-sm", "rotate-ccw", "Закрыть", "Принудительно вернуть в базу");
        forceBtn.addEventListener("click", () => handleForceReturn(k.id, k.name));
        wrap.appendChild(forceBtn);
      }

      const editBtn = makeButton("btn btn-ghost btn-sm btn-icon-only", "pencil", null, "Редактировать");
      editBtn.addEventListener("click", () => openKeyModal(k));
      wrap.appendChild(editBtn);

      if (k.status === "available") {
        const delBtn = makeButton("btn btn-ghost btn-sm btn-icon-only", "trash", null, "Удалить");
        delBtn.addEventListener("click", () => handleDeleteKey(k.id, k.name));
        wrap.appendChild(delBtn);
      }

      tdActions.appendChild(wrap);
      tr.appendChild(tdActions);
      els.keysTbody.appendChild(tr);
    }
  }

  function renderUsersTab() {
    const { users, bot } = state.dashboard;
    const botUsername = bot && bot.running && bot.username ? bot.username : null;

    const totalUsers = users.length;
    const boundUsers = users.filter((u) => Boolean(u.telegram_id)).length;
    const unboundUsers = totalUsers - boundUsers;
    const holdingUsers = users.filter((u) => Number(u.held_keys_count || 0) > 0).length;

    clearNode(els.usersKpiStrip);
    const staffMetrics = [
      {
        filter: "all",
        label: "Всего сотрудников",
        val: totalUsers,
        sub: `Активных: ${users.filter((u) => u.is_active).length}`,
        icon: "users",
      },
      {
        filter: "bound",
        label: "Подключены к Telegram",
        val: boundUsers,
        sub: unboundUsers > 0 ? `Без привязки: ${unboundUsers}` : "Все сотрудники в боте",
        icon: "user-check",
      },
      {
        filter: "holding",
        label: "С ключами на руках",
        val: holdingUsers,
        sub: "Фильтр по текущим держателям",
        icon: "key",
      },
    ];
    for (const sm of staffMetrics) {
      els.usersKpiStrip.appendChild(
        buildKpiCard(
          "users_" + sm.filter,
          sm.label,
          sm.val,
          sm.sub,
          sm.icon,
          state.userFilter === sm.filter,
          () => setUserFilter(sm.filter)
        )
      );
    }

    const query = state.userSearch.trim().toLowerCase();
    const filtered = users.filter((u) => {
      if (state.userFilter === "teacher" && u.role !== "teacher") return false;
      if (state.userFilter === "holding" && Number(u.held_keys_count || 0) <= 0) return false;
      if (state.userFilter === "unbound" && Boolean(u.telegram_id)) return false;
      if (state.userFilter === "bound" && !u.telegram_id) return false;
      if (!query) return true;
      return (
        u.full_name.toLowerCase().includes(query) ||
        (u.department && u.department.toLowerCase().includes(query)) ||
        (u.telegram_username && u.telegram_username.toLowerCase().includes(query))
      );
    });

    clearNode(els.usersTbody);
    if (filtered.length === 0) {
      els.usersEmpty.classList.remove("hidden");
      return;
    }
    els.usersEmpty.classList.add("hidden");

    for (const u of filtered) {
      const tr = el("tr");

      const tdName = el("td");
      const pWrap = el("div", "person-cell");
      pWrap.appendChild(el("span", "avatar-initials", initials(u.full_name)));
      const pInfo = el("div");
      pInfo.appendChild(el("div", "cell-primary", u.full_name));
      const meta = [u.department || "Без кафедры", u.is_active ? "Активен" : "Отключён"].join(" · ");
      pInfo.appendChild(el("div", "cell-sub", meta));
      pWrap.appendChild(pInfo);
      tdName.appendChild(pWrap);
      tr.appendChild(tdName);

      const tdTg = el("td");
      if (u.telegram_id) {
        tdTg.appendChild(el("div", "status-tag status-available", "Подключён"));
        const subLine = [
          u.telegram_username ? "@" + u.telegram_username : "",
          "ID " + String(u.telegram_id),
        ]
          .filter(Boolean)
          .join(" · ");
        tdTg.appendChild(el("div", "cell-sub mono", subLine));
      } else {
        tdTg.appendChild(el("div", "cell-sub", "Не привязан"));
        if (u.telegram_username) {
          tdTg.appendChild(el("div", "cell-sub mono", "@" + u.telegram_username));
        }
      }
      tr.appendChild(tdTg);

      const tdBind = el("td");
      if (u.bind_code) {
        tdBind.appendChild(el("div", "mono cell-primary", u.bind_code));
        const bindActions = el("div", "inline-actions");
        const copyBtn = makeButton("btn btn-secondary btn-xs", "copy", "Копировать /start");
        copyBtn.addEventListener("click", () => copyBindCommand(u.bind_code, copyBtn));
        bindActions.appendChild(copyBtn);

        if (botUsername && !u.telegram_id && u.role === "teacher") {
          const tgLink = el("a", "btn btn-ghost btn-xs");
          tgLink.href = `https://t.me/${encodeURIComponent(botUsername)}?start=${encodeURIComponent(u.bind_code)}`;
          tgLink.target = "_blank";
          tgLink.rel = "noopener noreferrer";
          const linkIc = el("span", "btn-icon");
          linkIc.appendChild(svgIcon("external-link", 13));
          tgLink.appendChild(linkIc);
          tgLink.appendChild(el("span", "", "Открыть в боте"));
          bindActions.appendChild(tgLink);
        }
        tdBind.appendChild(bindActions);
      } else {
        tdBind.textContent = "—";
      }
      tr.appendChild(tdBind);

      const tdRole = el("td");
      tdRole.appendChild(
        el(
          "span",
          u.role === "admin" ? "status-tag status-pending" : "status-tag status-available",
          u.role === "admin" ? "Администратор (веб)" : "Преподаватель (бот)"
        )
      );
      tdRole.appendChild(
        el(
          "div",
          "cell-sub",
          u.can_access_restricted || u.role === "admin" ? "Спецключи: разрешено" : "Спецключи: нет"
        )
      );
      tr.appendChild(tdRole);

      const tdKey = el("td");
      if (u.held_key_name) {
        tdKey.appendChild(el("div", "mono cell-primary", u.held_key_name));
        tdKey.appendChild(el("div", "cell-sub", `Всего ключей: ${u.held_keys_count || 1}`));
      } else {
        tdKey.textContent = "—";
      }
      tr.appendChild(tdKey);

      const tdAct = el("td", "col-right");
      const actWrap = el("div", "row-actions");

      if (u.held_keys_count > 0 && u.role === "teacher") {
        const remBtn = makeButton("btn btn-secondary btn-sm", "bell", "Напомнить");
        remBtn.addEventListener("click", () => handleRemindUser(u.id, remBtn));
        actWrap.appendChild(remBtn);
      }
      if (u.role === "teacher" && u.is_active) {
        const giveBtn = makeButton("btn btn-secondary btn-sm", "send", "Выдать ключ");
        giveBtn.addEventListener("click", () => openIssueModal(null, u.id));
        actWrap.appendChild(giveBtn);
      }

      const editBtn = makeButton("btn btn-ghost btn-sm btn-icon-only", "sliders", null, "Настроить сотрудника");
      editBtn.addEventListener("click", () => openUserModal(u));
      actWrap.appendChild(editBtn);

      const delBtn = makeButton("btn btn-ghost btn-sm btn-icon-only", "trash", null, "Удалить сотрудника");
      delBtn.addEventListener("click", () => handleDeleteUser(u));
      actWrap.appendChild(delBtn);

      tdAct.appendChild(actWrap);
      tr.appendChild(tdAct);
      els.usersTbody.appendChild(tr);
    }
  }

  function renderAuditTab() {
    const logs = state.dashboard.audit_logs;
    const query = state.auditSearch.trim().toLowerCase();
    const filtered = logs.filter((item) => {
      if (state.auditAction && item.action !== state.auditAction) return false;
      if (!query) return true;
      return (
        (item.key_name_snapshot && item.key_name_snapshot.toLowerCase().includes(query)) ||
        (item.details && item.details.toLowerCase().includes(query))
      );
    });

    clearNode(els.auditTbody);
    if (filtered.length === 0) {
      els.auditEmpty.classList.remove("hidden");
      return;
    }
    els.auditEmpty.classList.add("hidden");

    for (const item of filtered) {
      const tr = el("tr");
      tr.appendChild(el("td", "mono", formatTs(item.created_at)));
      tr.appendChild(el("td", "", ACTION_LABELS[item.action] || item.action));
      tr.appendChild(el("td", "mono", item.key_name_snapshot || "—"));
      tr.appendChild(el("td", "", item.details));
      els.auditTbody.appendChild(tr);
    }
  }

  function renderSafeTelegramHtml(container, rawHtml) {
    const parser = new DOMParser();
    const doc = parser.parseFromString(rawHtml || "", "text/html");
    function walk(srcNode, dstParent) {
      for (const child of srcNode.childNodes) {
        if (child.nodeType === Node.TEXT_NODE) {
          dstParent.appendChild(document.createTextNode(child.textContent));
        } else if (child.nodeType === Node.ELEMENT_NODE) {
          const tag = child.tagName.toLowerCase();
          if (tag === "b" || tag === "strong") {
            const b = document.createElement("strong");
            walk(child, b);
            dstParent.appendChild(b);
          } else if (tag === "code") {
            const c = document.createElement("code");
            walk(child, c);
            dstParent.appendChild(c);
          } else if (tag === "i" || tag === "em") {
            const em = document.createElement("em");
            walk(child, em);
            dstParent.appendChild(em);
          } else {
            walk(child, dstParent);
          }
        }
      }
    }
    walk(doc.body, container);
  }

  function renderNotificationsTab() {
    const { bot, settings, notifications, ws_clients = 0 } = state.dashboard;

    clearNode(els.botStatusBox);
    const statusLine = el("div");
    if (bot.running) {
      statusLine.textContent = "Telegram-бот (Aiogram 3): подключён (@" + (bot.username || "bot") + ")";
    } else if (bot.configured) {
      statusLine.textContent = "Telegram-бот (Aiogram 3): ошибка (" + (bot.error || "проверьте токен") + ")";
    } else {
      statusLine.textContent =
        "Telegram-бот (Aiogram 3): токен TELEGRAM_BOT_TOKEN не задан в переменных окружения сервера.";
    }
    els.botStatusBox.appendChild(statusLine);
    els.botStatusBox.appendChild(el("div", "cell-sub", `Активных WebSocket-сессий панели: ${ws_clients}`));

    if (document.activeElement !== els.settingAdminChat) {
      els.settingAdminChat.value = settings.admin_chat_id || "";
    }
    if (document.activeElement !== els.settingEodTime) {
      els.settingEodTime.value = settings.eod_reminder_time || "19:00";
    }

    clearNode(els.notificationsFeed);
    if (!notifications.length) {
      const empty = el("div", "empty-state");
      empty.textContent = "Уведомления появятся здесь после операций с ключами.";
      els.notificationsFeed.appendChild(empty);
      return;
    }

    for (const n of notifications) {
      const card = el("div", "notif-item");
      const meta = el("div", "notif-meta");
      meta.appendChild(el("span", "cell-primary", n.title));
      const rightMeta = n.delivered_telegram
        ? formatTs(n.created_at) + " · отправлено в Telegram"
        : formatTs(n.created_at) + " · локальный журнал";
      meta.appendChild(el("span", "mono", rightMeta));
      card.appendChild(meta);

      const body = el("div", "notif-body");
      renderSafeTelegramHtml(body, n.html_body);
      card.appendChild(body);
      els.notificationsFeed.appendChild(card);
    }
  }

  /* Slide-Over Key Inspector Drawer */
  function openKeyDrawer(keyId) {
    if (!state.dashboard) return;
    state.drawerKeyId = keyId;
    renderKeyDrawer();
    els.drawerBackdrop.classList.remove("hidden");
  }

  function closeDrawer() {
    state.drawerKeyId = null;
    els.drawerBackdrop.classList.add("hidden");
  }

  function renderKeyDrawer() {
    if (!state.dashboard || state.drawerKeyId === null) return;
    const k = state.dashboard.keys.find((item) => item.id === state.drawerKeyId);
    if (!k) {
      closeDrawer();
      return;
    }

    els.drawerTitle.textContent = k.name;
    els.drawerSubtitle.textContent =
      (k.access_level === "restricted" ? "Спецдоступ" : "Обычный кабинет") + " · ID #" + k.id;
    clearNode(els.drawerBody);

    // Section 1: Status & Holder
    const statusSec = el("div", "drawer-section");
    statusSec.appendChild(el("div", "drawer-section-title", "Текущее состояние"));
    const statusRow = el("div", "drawer-actions-row");
    statusRow.appendChild(statusTagFor(k));
    if (k.access_level === "restricted") {
      statusRow.appendChild(el("span", "status-tag status-restricted", "Спецключ"));
    }
    if (k.issued_at) {
      statusRow.appendChild(el("span", "cell-sub mono", "Выдан: " + formatTs(k.issued_at)));
    }
    statusSec.appendChild(statusRow);

    if (k.holder_name) {
      const holderCard = el("div", "info-list");
      const pWrap = el("div", "person-cell");
      pWrap.appendChild(el("span", "avatar-initials", initials(k.holder_name)));
      const pInfo = el("div");
      pInfo.appendChild(el("div", "cell-primary", k.holder_name));
      const via = k.acquired_via === "transfer" ? "Получен по передаче" : "Взят самостоятельно / выдан админом";
      const tgInfo = k.holder_username ? "@" + k.holder_username : k.holder_telegram_id ? "Telegram подключён" : "Telegram не привязан";
      pInfo.appendChild(el("div", "cell-sub", `${via} · ${tgInfo}`));
      pWrap.appendChild(pInfo);
      holderCard.appendChild(pWrap);
      if (k.pending_transfer_to_name) {
        holderCard.appendChild(el("div", "cell-sub", "Ожидает подтверждения передачи → " + k.pending_transfer_to_name));
      }
      statusSec.appendChild(holderCard);
    } else {
      statusSec.appendChild(el("div", "cell-sub", "Ключ находится на месте и свободен для выдачи."));
    }
    els.drawerBody.appendChild(statusSec);

    // Section 2: Quick Actions
    const actSec = el("div", "drawer-section");
    actSec.appendChild(el("div", "drawer-section-title", "Быстрое управление"));

    if (k.status === "available") {
      const activeTeachers = state.dashboard.users.filter((u) => u.role === "teacher" && u.is_active);
      if (activeTeachers.length > 0) {
        const assignRow = el("div", "drawer-quick-assign");
        const sel = el("select", "input input-sm");
        sel.style.flex = "1";
        for (const u of activeTeachers) {
          const opt = el("option", "", u.full_name);
          opt.value = String(u.id);
          sel.appendChild(opt);
        }
        const assignBtn = makeButton("btn btn-primary btn-sm", "send", "Выдать");
        assignBtn.addEventListener("click", async () => {
          const userId = Number(sel.value);
          await withButtonLoading(assignBtn, async () => {
            try {
              const res = await apiFetch(`/api/keys/${k.id}/issue`, {
                method: "POST",
                body: JSON.stringify({ user_id: userId }),
              });
              showToast(`Ключ «${res.key_name}» выдан → ${res.holder_name}`);
              await loadDashboard();
            } catch (err) {
              showToast(err.message, true);
            }
          });
        });
        assignRow.appendChild(sel);
        assignRow.appendChild(assignBtn);
        actSec.appendChild(assignRow);
      } else {
        actSec.appendChild(el("div", "cell-sub", "Добавьте преподавателя во вкладке «Сотрудники», чтобы выдать ключ."));
      }
    } else if (k.status === "pending_return" && k.pending_return_id) {
      const row = el("div", "drawer-actions-row");
      const accBtn = makeButton("btn btn-primary btn-sm", "check", "Принять возврат");
      accBtn.addEventListener("click", () => handleReturnAction(k.pending_return_id, true, accBtn));
      const rejBtn = makeButton("btn btn-danger btn-sm", "x", "Отклонить");
      rejBtn.addEventListener("click", () => handleReturnAction(k.pending_return_id, false, rejBtn));
      row.appendChild(accBtn);
      row.appendChild(rejBtn);
      actSec.appendChild(row);
    } else if (k.status === "issued") {
      const row = el("div", "drawer-actions-row");
      const remBtn = makeButton("btn btn-secondary btn-sm", "bell", "Напомнить в Telegram");
      remBtn.addEventListener("click", () => handleRemindKey(k.id, remBtn));
      const forceBtn = makeButton("btn btn-secondary btn-sm", "rotate-ccw", "Закрыть выдачу");
      forceBtn.addEventListener("click", () => handleForceReturn(k.id, k.name));
      row.appendChild(remBtn);
      row.appendChild(forceBtn);
      actSec.appendChild(row);
    }

    const editRow = el("div", "drawer-actions-row");
    const editBtn = makeButton("btn btn-ghost btn-sm", "pencil", "Редактировать");
    editBtn.addEventListener("click", () => openKeyModal(k));
    editRow.appendChild(editBtn);
    if (k.status === "available") {
      const delBtn = makeButton("btn btn-danger btn-sm", "trash", "Удалить ключ");
      delBtn.addEventListener("click", () => handleDeleteKey(k.id, k.name));
      editRow.appendChild(delBtn);
    }
    actSec.appendChild(editRow);
    els.drawerBody.appendChild(actSec);

    // Section 3: Key History Timeline
    const histSec = el("div", "drawer-section");
    histSec.appendChild(el("div", "drawer-section-title", "Последние операции по ключу"));
    const keyLogs = (state.dashboard.audit_logs || [])
      .filter((item) => item.key_id === k.id || item.key_name_snapshot === k.name)
      .slice(0, 12);

    if (keyLogs.length === 0) {
      histSec.appendChild(el("div", "cell-sub", "Операций по этому ключу пока не зафиксировано."));
    } else {
      const list = el("div", "activity-list");
      list.style.maxHeight = "300px";
      for (const item of keyLogs) {
        const row = el("div", "activity-item");
        const top = el("div", "activity-top");
        top.appendChild(el("span", "activity-kind", ACTION_LABELS[item.action] || item.action));
        top.appendChild(el("span", "activity-time mono", formatTs(item.created_at)));
        row.appendChild(top);
        row.appendChild(el("div", "activity-details", item.details));
        list.appendChild(row);
      }
      histSec.appendChild(list);
    }
    els.drawerBody.appendChild(histSec);
  }

  async function copyBindCommand(code, btn) {
    const cmd = `/start ${code}`;
    try {
      await navigator.clipboard.writeText(cmd);
      showToast(`Команда «${cmd}» скопирована. Отправьте её преподавателю.`);
      if (btn) {
        btn.classList.add("btn-copied");
        const ic = btn.querySelector(".btn-icon");
        const txt = btn.querySelector("span:last-child");
        if (ic) {
          clearNode(ic);
          ic.appendChild(svgIcon("check", 13));
        }
        if (txt) txt.textContent = "Скопировано";
        setTimeout(() => {
          btn.classList.remove("btn-copied");
          if (ic) {
            clearNode(ic);
            ic.appendChild(svgIcon("copy", 13));
          }
          if (txt) txt.textContent = "Копировать /start";
        }, 1600);
      }
    } catch (_err) {
      showToast(`Команда привязки: ${cmd}`);
    }
  }

  async function handleReturnAction(returnId, confirm, btn) {
    await withButtonLoading(btn, async () => {
      try {
        const url = confirm ? `/api/returns/${returnId}/confirm` : `/api/returns/${returnId}/reject`;
        const res = await apiFetch(url, { method: "POST" });
        showToast(
          (confirm ? "Возврат подтверждён, преподаватель уведомлён в боте: " : "Возврат отклонён: ") + res.key_name
        );
        await loadDashboard();
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }

  function handleForceReturn(keyId, keyName) {
    openConfirmModal({
      title: "Закрыть выдачу ключа?",
      message: `Ключ «${keyName}» будет принудительно возвращён в базу, а текущий держатель получит уведомление в Telegram.`,
      confirmLabel: "Закрыть выдачу",
      danger: false,
      onConfirm: async () => {
        await apiFetch(`/api/keys/${keyId}/force-return`, { method: "POST" });
        showToast(`Выдача ключа «${keyName}» закрыта, преподаватель уведомлён в Telegram.`);
      },
    });
  }

  function handleCancelTransfer(txId, keyName) {
    openConfirmModal({
      title: "Отменить передачу ключа?",
      message: `Незавершённая передача ключа «${keyName}» будет отменена, и ключ останется у текущего держателя.`,
      confirmLabel: "Отменить передачу",
      danger: true,
      onConfirm: async () => {
        await apiFetch(`/api/transfers/${txId}/cancel`, { method: "POST" });
        showToast(`Передача ключа «${keyName}» отменена.`);
      },
    });
  }

  async function handleRemindKey(keyId, btn) {
    await withButtonLoading(btn, async () => {
      try {
        const res = await apiFetch(`/api/keys/${keyId}/remind`, { method: "POST" });
        const suffix = res.dm_sent
          ? " — сообщение отправлено в Telegram."
          : " — записано в журнал (Telegram не привязан или бот офлайн).";
        showToast(`Напоминание по ключу «${res.key_name}» (${res.holder_name})${suffix}`);
        await loadDashboard();
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }

  async function handleRemindUser(userId, btn) {
    await withButtonLoading(btn, async () => {
      try {
        const res = await apiFetch(`/api/users/${userId}/remind`, { method: "POST" });
        const suffix = res.dm_sent
          ? " — отправлено в Telegram."
          : " — записано в журнал (Telegram не привязан или бот офлайн).";
        showToast(`Напоминание для ${res.holder_name} (${res.keys_count} ключ.)${suffix}`);
        await loadDashboard();
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }

  function handleDeleteKey(keyId, keyName) {
    openConfirmModal({
      title: "Удалить ключ?",
      message: `Вы действительно хотите удалить ключ «${keyName}» из системы? Это действие нельзя отменить.`,
      confirmLabel: "Удалить ключ",
      danger: true,
      onConfirm: async () => {
        await apiFetch(`/api/keys/${keyId}`, { method: "DELETE" });
        if (state.drawerKeyId === keyId) closeDrawer();
        showToast(`Ключ «${keyName}» удалён.`);
      },
    });
  }

  function handleDeleteUser(user) {
    if (Number(user.held_keys_count || 0) > 0) {
      showToast(
        `Сначала закройте выдачу ключей (${user.held_key_name || user.held_keys_count}) у сотрудника ${user.full_name}.`,
        true
      );
      return;
    }
    openConfirmModal({
      title: "Удалить сотрудника?",
      message: `Сотрудник «${user.full_name}» будет удалён из базы и потеряет доступ к Telegram-боту.`,
      confirmLabel: "Удалить сотрудника",
      danger: true,
      onConfirm: async () => {
        const res = await apiFetch(`/api/users/${user.id}`, { method: "DELETE" });
        showToast(`Сотрудник «${res.full_name || user.full_name}» удалён.`);
      },
    });
  }

  function closeModal() {
    els.modalBackdrop.classList.add("hidden");
    els.modalError.classList.add("hidden");
    els.modalSubmit.textContent = "Сохранить";
    els.modalSubmit.className = "btn btn-primary";
    state.modalMode = null;
    state.modalTargetId = null;
    state.confirmCallback = null;
  }

  function openConfirmModal({ title, message, confirmLabel, danger = true, onConfirm }) {
    state.modalMode = "confirm";
    state.modalTargetId = null;
    state.confirmCallback = onConfirm;
    els.modalTitle.textContent = title;
    els.modalSubmit.textContent = confirmLabel || "Подтвердить";
    els.modalSubmit.className = danger ? "btn btn-danger-solid" : "btn btn-primary";
    clearNode(els.modalFields);

    const box = el("div", "confirm-box");
    box.appendChild(document.createTextNode(message));
    els.modalFields.appendChild(box);

    els.modalError.classList.add("hidden");
    els.modalBackdrop.classList.remove("hidden");
    els.modalSubmit.focus();
  }

  function makeField(labelText, inputEl) {
    const wrap = el("div", "form-row");
    const label = el("label", "field-label", labelText);
    wrap.appendChild(label);
    wrap.appendChild(inputEl);
    return wrap;
  }

  function openIssueModal(presetKeyId, presetUserId) {
    if (!state.dashboard) return;
    const availKeys = state.dashboard.keys.filter((k) => k.status === "available");
    const activeTeachers = state.dashboard.users.filter((u) => u.role === "teacher" && u.is_active);

    if (availKeys.length === 0) {
      showToast("Нет свободных ключей для выдачи.", true);
      return;
    }
    if (activeTeachers.length === 0) {
      showToast("Нет активных преподавателей.", true);
      return;
    }

    state.modalMode = "issue_key";
    state.modalTargetId = null;
    els.modalTitle.textContent = "Выдать ключ преподавателю";
    els.modalSubmit.textContent = "Выдать и уведомить в Telegram";
    els.modalSubmit.className = "btn btn-primary";
    clearNode(els.modalFields);

    const keySelect = el("select", "input");
    keySelect.name = "key_id";
    for (const k of availKeys) {
      const opt = el("option", "", k.access_level === "restricted" ? `${k.name} (спецдоступ)` : k.name);
      opt.value = String(k.id);
      keySelect.appendChild(opt);
    }
    if (presetKeyId) keySelect.value = String(presetKeyId);
    els.modalFields.appendChild(makeField("Свободный ключ", keySelect));

    const userSelect = el("select", "input");
    userSelect.name = "user_id";
    for (const u of activeTeachers) {
      const cnt = Number(u.held_keys_count || 0);
      const tg = u.telegram_id ? "TG подключён" : "TG не привязан";
      const label = `${u.full_name} (${cnt > 0 ? "ключей: " + cnt + ", " : ""}${tg})`;
      const opt = el("option", "", label);
      opt.value = String(u.id);
      userSelect.appendChild(opt);
    }
    if (presetUserId) userSelect.value = String(presetUserId);
    els.modalFields.appendChild(makeField("Преподаватель", userSelect));

    els.modalFields.appendChild(
      el(
        "div",
        "field-hint",
        "После выдачи преподаватель получит мгновенное сообщение в Telegram-боте, а ключ появится у него в меню /start."
      )
    );

    els.modalError.classList.add("hidden");
    els.modalBackdrop.classList.remove("hidden");
    keySelect.focus();
  }

  function openKeyModal(existing) {
    state.modalMode = existing ? "edit_key" : "create_key";
    state.modalTargetId = existing ? existing.id : null;
    els.modalTitle.textContent = existing ? "Редактировать ключ" : "Добавить ключ";
    els.modalSubmit.textContent = "Сохранить";
    els.modalSubmit.className = "btn btn-primary";
    clearNode(els.modalFields);

    const nameInput = el("input", "input");
    nameInput.name = "name";
    nameInput.required = true;
    nameInput.placeholder = "Например: 401 кабинет";
    nameInput.value = existing ? existing.name : "";
    els.modalFields.appendChild(makeField("Название ключа (определяет аудиторию)", nameInput));

    const levelSelect = el("select", "input");
    levelSelect.name = "access_level";
    const optStd = el("option", "", "Обычный (доступен всем преподавателям)");
    optStd.value = "standard";
    const optRest = el("option", "", "Спецдоступ (только по разрешению)");
    optRest.value = "restricted";
    levelSelect.appendChild(optStd);
    levelSelect.appendChild(optRest);
    levelSelect.value = existing ? existing.access_level : "standard";
    els.modalFields.appendChild(makeField("Уровень доступа", levelSelect));

    els.modalError.classList.add("hidden");
    els.modalBackdrop.classList.remove("hidden");
    nameInput.focus();
  }

  function openUserModal(existing) {
    state.modalMode = existing ? "edit_user" : "create_user";
    state.modalTargetId = existing ? existing.id : null;
    els.modalTitle.textContent = existing ? "Настройки сотрудника" : "Добавить сотрудника";
    els.modalSubmit.textContent = "Сохранить";
    els.modalSubmit.className = "btn btn-primary";
    clearNode(els.modalFields);

    const nameInput = el("input", "input");
    nameInput.name = "full_name";
    nameInput.required = true;
    nameInput.placeholder = "Фамилия Имя Отчество";
    nameInput.value = existing ? existing.full_name : "";
    els.modalFields.appendChild(makeField("ФИО", nameInput));

    const deptInput = el("input", "input");
    deptInput.name = "department";
    deptInput.placeholder = "Кафедра или подразделение";
    deptInput.value = existing ? existing.department || "" : "";
    els.modalFields.appendChild(makeField("Кафедра / подразделение", deptInput));

    const tgIdInput = el("input", "input");
    tgIdInput.name = "telegram_id";
    tgIdInput.type = "number";
    tgIdInput.placeholder = "Оставьте пустым для привязки по коду";
    tgIdInput.value = existing && existing.telegram_id ? String(existing.telegram_id) : "";
    els.modalFields.appendChild(makeField("Telegram ID (опционально)", tgIdInput));

    const tgUserInput = el("input", "input");
    tgUserInput.name = "telegram_username";
    tgUserInput.placeholder = "username без @";
    tgUserInput.value = existing ? existing.telegram_username || "" : "";
    els.modalFields.appendChild(makeField("Telegram @username (опционально)", tgUserInput));

    const roleSelect = el("select", "input");
    roleSelect.name = "role";
    const rT = el("option", "", "Преподаватель (работает через Telegram-бота)");
    rT.value = "teacher";
    const rA = el("option", "", "Администратор (управляет через веб-панель)");
    rA.value = "admin";
    roleSelect.appendChild(rT);
    roleSelect.appendChild(rA);
    roleSelect.value = existing ? existing.role : "teacher";
    els.modalFields.appendChild(makeField("Роль", roleSelect));

    const restLabel = el("label", "checkbox-row");
    const restCheck = el("input");
    restCheck.type = "checkbox";
    restCheck.name = "can_access_restricted";
    restCheck.checked = existing ? Boolean(existing.can_access_restricted) : false;
    restLabel.appendChild(restCheck);
    restLabel.appendChild(document.createTextNode("Доступ к спецключам (лаборатории, серверная)"));
    els.modalFields.appendChild(restLabel);

    if (existing) {
      const activeLabel = el("label", "checkbox-row");
      const activeCheck = el("input");
      activeCheck.type = "checkbox";
      activeCheck.name = "is_active";
      activeCheck.checked = Boolean(existing.is_active);
      activeLabel.appendChild(activeCheck);
      activeLabel.appendChild(document.createTextNode("Учётная запись активна"));
      els.modalFields.appendChild(activeLabel);

      const extraRow = el("div", "drawer-actions-row");
      const resetBtn = makeButton(
        "btn btn-secondary btn-sm",
        "rotate-ccw",
        "Сбросить привязку Telegram"
      );
      resetBtn.addEventListener("click", async () => {
        await withButtonLoading(resetBtn, async () => {
          try {
            const updated = await apiFetch(`/api/users/${existing.id}/regenerate-code`, { method: "POST" });
            closeModal();
            showToast(`Новый код привязки для ${updated.full_name}: ${updated.bind_code}`);
            await loadDashboard();
          } catch (err) {
            els.modalError.textContent = err.message;
            els.modalError.classList.remove("hidden");
          }
        });
      });
      extraRow.appendChild(resetBtn);

      const deleteBtn = makeButton("btn btn-danger btn-sm", "trash", "Удалить сотрудника");
      deleteBtn.addEventListener("click", () => handleDeleteUser(existing));
      extraRow.appendChild(deleteBtn);

      els.modalFields.appendChild(extraRow);
    }

    els.modalError.classList.add("hidden");
    els.modalBackdrop.classList.remove("hidden");
    nameInput.focus();
  }

  function switchTab(tab) {
    state.activeTab = tab;
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tab);
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      const active = panel.id === "tab-" + tab;
      panel.classList.toggle("hidden", !active);
      panel.classList.toggle("tab-active", active);
    });

    const meta = {
      keys: ["Оперативный пульт", "Добавить ключ", "plus"],
      users: ["Сотрудники и права", "Добавить сотрудника", "user-plus"],
      audit: ["История и отчёты", "Скачать CSV", "download"],
      notifications: ["Бот и расписание", "Напомнить всем", "bell"],
    };
    const [crumb, cta, iconName] = meta[tab];
    els.breadcrumb.textContent = crumb;
    els.primaryBtnLabel.textContent = cta;
    const btnIconSlot = els.primaryBtn.querySelector(".btn-icon");
    if (btnIconSlot) {
      clearNode(btnIconSlot);
      btnIconSlot.appendChild(svgIcon(iconName, 15));
    }
    els.sidebar.classList.remove("open");
  }

  // Keyboard shortcuts: `/` focuses active search, `Escape` closes modal or drawer
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (!els.modalBackdrop.classList.contains("hidden")) {
        closeModal();
        return;
      }
      if (!els.drawerBackdrop.classList.contains("hidden")) {
        closeDrawer();
        return;
      }
    }
    if (e.key === "/" && !e.metaKey && !e.ctrlKey && !e.altKey) {
      const tag = document.activeElement ? document.activeElement.tagName : "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (!state.token) return;
      e.preventDefault();
      if (state.activeTab === "keys") els.keysSearch.focus();
      else if (state.activeTab === "users") els.usersSearch.focus();
      else if (state.activeTab === "audit") els.auditSearch.focus();
    }
  });

  // Event bindings
  els.themeToggleBtn.addEventListener("click", () => {
    const isDark = document.documentElement.classList.contains("dark");
    applyTheme(!isDark);
  });

  els.toastClose.addEventListener("click", () => {
    els.toast.classList.add("hidden");
  });

  els.authForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.authError.classList.add("hidden");
    const password = els.authPassword.value;
    await withButtonLoading(els.authSubmit, async () => {
      try {
        const endpoint = authNeedsSetup ? "/api/auth/setup" : "/api/auth/login";
        const res = await apiFetch(endpoint, {
          method: "POST",
          body: JSON.stringify({ password }),
        });
        state.token = res.token;
        enterApp();
      } catch (err) {
        els.authError.textContent = err.message;
        els.authError.classList.remove("hidden");
      }
    });
  });

  els.logoutBtn.addEventListener("click", logout);
  els.mobileMenuBtn.addEventListener("click", () => els.sidebar.classList.toggle("open"));

  els.refreshBtn.addEventListener("click", async () => {
    els.refreshBtn.classList.add("is-spinning");
    try {
      await loadDashboard();
      showToast("Данные обновлены.");
    } finally {
      setTimeout(() => els.refreshBtn.classList.remove("is-spinning"), 420);
    }
  });

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  els.feedToAuditBtn.addEventListener("click", () => switchTab("audit"));
  els.quickIssueBtn.addEventListener("click", () => openIssueModal(null, null));
  els.addUserInlineBtn.addEventListener("click", () => openUserModal(null));

  els.primaryBtn.addEventListener("click", () => {
    if (state.activeTab === "keys") openKeyModal(null);
    else if (state.activeTab === "users") openUserModal(null);
    else if (state.activeTab === "audit") downloadCsv(els.primaryBtn);
    else if (state.activeTab === "notifications") triggerEod(els.primaryBtn);
  });

  document.querySelectorAll("[data-key-view]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.keyView = btn.dataset.keyView;
      document.querySelectorAll("[data-key-view]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderKeysTab();
    });
  });

  document.querySelectorAll("[data-key-filter]").forEach((btn) => {
    btn.addEventListener("click", () => setKeyFilter(btn.dataset.keyFilter));
  });

  document.querySelectorAll("[data-user-filter]").forEach((btn) => {
    btn.addEventListener("click", () => setUserFilter(btn.dataset.userFilter));
  });

  els.keysSearch.addEventListener("input", () => {
    state.keySearch = els.keysSearch.value;
    renderKeysTab();
  });

  els.usersSearch.addEventListener("input", () => {
    state.userSearch = els.usersSearch.value;
    renderUsersTab();
  });

  els.auditSearch.addEventListener("input", () => {
    state.auditSearch = els.auditSearch.value;
    renderAuditTab();
  });

  els.auditActionFilter.addEventListener("change", () => {
    state.auditAction = els.auditActionFilter.value;
    renderAuditTab();
  });

  async function downloadCsv(btn) {
    await withButtonLoading(btn, async () => {
      try {
        const resp = await fetch("/api/audit/csv", {
          headers: { Authorization: "Bearer " + state.token },
        });
        if (!resp.ok) throw new Error("Не удалось скачать отчёт.");
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "roomflow_audit.csv";
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }

  async function triggerEod(btn) {
    await withButtonLoading(btn, async () => {
      try {
        const res = await apiFetch("/api/reminders/trigger", { method: "POST" });
        showToast(`Проверка завершена: открытых ключей ${res.unreturned_count}, отправлено сообщений ${res.sent_dms}.`);
        await loadDashboard();
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }

  async function testAdminChat(btn) {
    await withButtonLoading(btn, async () => {
      try {
        const res = await apiFetch("/api/notifications/test", { method: "POST" });
        if (!res.bot_running) {
          showToast("Запись добавлена в журнал. Бот сейчас не подключён (проверьте TELEGRAM_BOT_TOKEN).", true);
        } else if (res.delivered_count > 0) {
          showToast(`Тестовое сообщение доставлено в Telegram (${res.delivered_count} чат.).`);
        } else {
          showToast("Бот активен, но получатели не найдены. Укажите ID админ-чата и сохраните.", true);
        }
        await loadDashboard();
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }

  els.downloadCsvBtn.addEventListener("click", () => downloadCsv(els.downloadCsvBtn));
  els.triggerEodBtn.addEventListener("click", () => triggerEod(els.triggerEodBtn));
  els.testAdminChatBtn.addEventListener("click", () => testAdminChat(els.testAdminChatBtn));

  els.settingsForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitBtn = els.settingsForm.querySelector('button[type="submit"]');
    await withButtonLoading(submitBtn, async () => {
      try {
        await apiFetch("/api/settings", {
          method: "PUT",
          body: JSON.stringify({
            admin_chat_id: els.settingAdminChat.value,
            eod_reminder_time: els.settingEodTime.value,
          }),
        });
        showToast("Настройки сохранены.");
        await loadDashboard();
      } catch (err) {
        showToast(err.message, true);
      }
    });
  });

  els.drawerClose.addEventListener("click", closeDrawer);
  els.drawerBackdrop.addEventListener("click", (e) => {
    if (e.target === els.drawerBackdrop) closeDrawer();
  });

  els.modalClose.addEventListener("click", closeModal);
  els.modalCancel.addEventListener("click", closeModal);
  els.modalBackdrop.addEventListener("click", (e) => {
    if (e.target === els.modalBackdrop) closeModal();
  });

  els.modalForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.modalError.classList.add("hidden");

    await withButtonLoading(els.modalSubmit, async () => {
      try {
        if (state.modalMode === "confirm") {
          if (typeof state.confirmCallback === "function") {
            await state.confirmCallback();
          }
          closeModal();
          await loadDashboard();
          return;
        }

        const fd = new FormData(els.modalForm);

        if (state.modalMode === "issue_key") {
          const keyId = Number(fd.get("key_id"));
          const userId = Number(fd.get("user_id"));
          const res = await apiFetch(`/api/keys/${keyId}/issue`, {
            method: "POST",
            body: JSON.stringify({ user_id: userId }),
          });
          const suffix = res.dm_sent ? " (уведомление отправлено в Telegram)" : "";
          showToast(`Ключ «${res.key_name}» выдан → ${res.holder_name}${suffix}`);
        } else if (state.modalMode === "create_key" || state.modalMode === "edit_key") {
          const body = {
            name: String(fd.get("name") || ""),
            access_level: String(fd.get("access_level") || "standard"),
          };
          if (state.modalMode === "create_key") {
            await apiFetch("/api/keys", { method: "POST", body: JSON.stringify(body) });
            showToast("Ключ добавлен.");
          } else {
            await apiFetch(`/api/keys/${state.modalTargetId}`, { method: "PUT", body: JSON.stringify(body) });
            showToast("Ключ обновлён.");
          }
        } else if (state.modalMode === "create_user" || state.modalMode === "edit_user") {
          const rawTgId = String(fd.get("telegram_id") || "").trim();
          const body = {
            full_name: String(fd.get("full_name") || ""),
            department: String(fd.get("department") || ""),
            telegram_id: rawTgId ? Number(rawTgId) : null,
            telegram_username: String(fd.get("telegram_username") || "").trim() || null,
            role: String(fd.get("role") || "teacher"),
            can_access_restricted: fd.get("can_access_restricted") === "on",
            is_active: state.modalMode === "edit_user" ? fd.get("is_active") === "on" : true,
          };
          if (state.modalMode === "create_user") {
            await apiFetch("/api/users", { method: "POST", body: JSON.stringify(body) });
            showToast("Сотрудник добавлен.");
          } else {
            await apiFetch(`/api/users/${state.modalTargetId}`, { method: "PUT", body: JSON.stringify(body) });
            showToast("Данные сотрудника обновлены.");
          }
        }
        closeModal();
        await loadDashboard();
      } catch (err) {
        els.modalError.textContent = err.message;
        els.modalError.classList.remove("hidden");
      }
    });
  });

  hydrateIcons();
  initTheme();
  checkAuthStatus();
})();
