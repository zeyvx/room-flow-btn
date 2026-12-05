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
    repeat: [
      { tag: "path", attrs: { d: "m17 2 4 4-4 4" } },
      { tag: "path", attrs: { d: "M3 11v-1a4 4 0 0 1 4-4h14" } },
      { tag: "path", attrs: { d: "m7 22-4-4 4-4" } },
      { tag: "path", attrs: { d: "M21 13v1a4 4 0 0 1-4 4H3" } },
    ],
    "chevron-down": [{ tag: "path", attrs: { d: "m6 9 6 6 6-6" } }],
    "chevron-up": [{ tag: "path", attrs: { d: "m18 15-6-6-6 6" } }],
    "door-open": [
      { tag: "path", attrs: { d: "M6 20V5a2 2 0 0 1 2-2h7v17H6Z" }, duotone: true },
      { tag: "path", attrs: { d: "M13 4h3a2 2 0 0 1 2 2v14" } },
      { tag: "path", attrs: { d: "M2 20h3" } },
      { tag: "path", attrs: { d: "M13 20h9" } },
      { tag: "path", attrs: { d: "M10 12v.01" } },
      { tag: "path", attrs: { d: "M13 4.562v16.157a1 1 0 0 1-1.242.97L5 20V5.562a2 2 0 0 1 1.515-1.94l4-1A2 2 0 0 1 13 4.561Z" } },
    ],
    inbox: [
      { tag: "path", attrs: { d: "M5 5h14l2 7v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7l2-7Z" }, duotone: true },
      { tag: "polyline", attrs: { points: "22 12 16 12 14 15 10 15 8 12 2 12" } },
      { tag: "path", attrs: { d: "M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z" } },
    ],
    "arrow-left-right": [
      { tag: "path", attrs: { d: "M8 3 4 7l4 4" } },
      { tag: "path", attrs: { d: "M4 7h16" } },
      { tag: "path", attrs: { d: "m16 21 4-4-4-4" } },
      { tag: "path", attrs: { d: "M20 17H4" } },
    ],
    activity: [{ tag: "path", attrs: { d: "M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2" } }],
    "calendar-clock": [
      { tag: "rect", attrs: { width: "18", height: "14", x: "3", y: "6", rx: "2" }, duotone: true },
      { tag: "path", attrs: { d: "M21 7.5V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h3.5" } },
      { tag: "path", attrs: { d: "M16 2v4" } },
      { tag: "path", attrs: { d: "M8 2v4" } },
      { tag: "path", attrs: { d: "M3 10h5" } },
      { tag: "path", attrs: { d: "M17.5 17.5 16 16.3V14" } },
      { tag: "circle", attrs: { cx: "16", cy: "16", r: "6" } },
    ],
    "check-check": [
      { tag: "path", attrs: { d: "M18 6 7 17l-5-5" } },
      { tag: "path", attrs: { d: "m22 10-7.5 7.5L13 16" } },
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
    svg.setAttribute("stroke-width", "1.9");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");

    const shapes = ICON_PATHS[name] || [];
    for (const s of shapes) {
      const node = document.createElementNS(svgNS, s.tag);
      for (const [k, v] of Object.entries(s.attrs)) {
        node.setAttribute(k, v);
      }
      if (s.duotone) {
        node.setAttribute("fill", "currentColor");
        node.setAttribute("fill-opacity", "0.14");
        node.setAttribute("stroke", "none");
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
      sp.dataset.icon = iconName;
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

  let savedKeyView = "grid";
  try {
    const v = localStorage.getItem("rf_key_view");
    if (v === "grid" || v === "table") savedKeyView = v;
  } catch (_err) {}

  const state = {
    token: null,
    activeTab: "keys",
    keyView: savedKeyView,
    keyFilter: "all",
    keySort: "default",
    keySearch: "",
    userFilter: "all",
    userSearch: "",
    auditMode: "cycles",
    auditPeriod: "",
    auditCycleStatus: "",
    auditPerson: "",
    auditKey: "",
    auditAction: "",
    auditSearch: "",
    expandedCycles: new Set(),
    notifDelivery: "all",
    notifType: "",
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
    confirmAllReturnsBtn: document.getElementById("confirm-all-returns-btn"),
    pendingReturnsTbody: document.getElementById("pending-returns-tbody"),
    unverifiedReturnsSection: document.getElementById("unverified-returns-section"),
    unverifiedReturnsTbody: document.getElementById("unverified-returns-tbody"),
    pendingTransfersSection: document.getElementById("pending-transfers-section"),
    pendingTransfersTbody: document.getElementById("pending-transfers-tbody"),
    keysOccupancyWrap: document.getElementById("keys-occupancy-wrap"),
    keysOccupancySummary: document.getElementById("keys-occupancy-summary"),
    occAvail: document.getElementById("occ-avail"),
    occIssued: document.getElementById("occ-issued"),
    occPending: document.getElementById("occ-pending"),
    keysOccupancyLegend: document.getElementById("keys-occupancy-legend"),
    keysGrid: document.getElementById("keys-grid"),
    keysTableWrap: document.getElementById("keys-table-wrap"),
    keysTbody: document.getElementById("keys-tbody"),
    keysEmpty: document.getElementById("keys-empty"),
    keysResetBtn: document.getElementById("keys-reset-btn"),
    keysSearch: document.getElementById("keys-search"),
    keysSort: document.getElementById("keys-sort"),
    liveActivityList: document.getElementById("live-activity-list"),
    feedToAuditBtn: document.getElementById("feed-to-audit-btn"),
    usersKpiStrip: document.getElementById("users-kpi-strip"),
    usersTbody: document.getElementById("users-tbody"),
    usersSearch: document.getElementById("users-search"),
    usersEmpty: document.getElementById("users-empty"),
    usersResetBtn: document.getElementById("users-reset-btn"),
    addUserInlineBtn: document.getElementById("add-user-inline-btn"),
    auditKpiStrip: document.getElementById("audit-kpi-strip"),
    auditCyclesWrap: document.getElementById("audit-cycles-wrap"),
    auditCyclesTbody: document.getElementById("audit-cycles-tbody"),
    auditEventsWrap: document.getElementById("audit-events-wrap"),
    auditTbody: document.getElementById("audit-tbody"),
    auditEmpty: document.getElementById("audit-empty"),
    auditEmptyText: document.getElementById("audit-empty-text"),
    auditResetBtn: document.getElementById("audit-reset-btn"),
    auditSearch: document.getElementById("audit-search"),
    auditPersonFilter: document.getElementById("audit-person-filter"),
    auditKeyFilter: document.getElementById("audit-key-filter"),
    auditCycleFilter: document.getElementById("audit-cycle-filter"),
    auditActionFilter: document.getElementById("audit-action-filter"),
    auditExpandAllBtn: document.getElementById("audit-expand-all-btn"),
    auditExpandAllLabel: document.getElementById("audit-expand-all-label"),
    auditActiveChips: document.getElementById("audit-active-chips"),
    downloadCsvBtn: document.getElementById("download-csv-btn"),
    botKpiStrip: document.getElementById("bot-kpi-strip"),
    botBeacon: document.getElementById("bot-beacon"),
    botHeroTitle: document.getElementById("bot-hero-title"),
    botHeroBadge: document.getElementById("bot-hero-badge"),
    botHeroSub: document.getElementById("bot-hero-sub"),
    botCopyLinkBtn: document.getElementById("bot-copy-link-btn"),
    botCoverageText: document.getElementById("bot-coverage-text"),
    botCoverageFill: document.getElementById("bot-coverage-fill"),
    botRecipientsList: document.getElementById("bot-recipients-list"),
    settingsForm: document.getElementById("settings-form"),
    settingAdminChat: document.getElementById("setting-admin-chat"),
    copyMyidBtn: document.getElementById("copy-myid-btn"),
    adminChatChips: document.getElementById("admin-chat-chips"),
    settingEodTime: document.getElementById("setting-eod-time"),
    settingRequireReturnConfirm: document.getElementById("setting-require-return-confirm"),
    schedulePreviewBox: document.getElementById("schedule-preview-box"),
    testAdminChatBtn: document.getElementById("test-admin-chat-btn"),
    triggerEodBtn: document.getElementById("trigger-eod-btn"),
    triggerEodLabel: document.getElementById("trigger-eod-label"),
    notifTypeFilter: document.getElementById("notif-type-filter"),
    notificationsFeed: document.getElementById("notifications-feed"),
    notificationsEmpty: document.getElementById("notifications-empty"),
    notifResetBtn: document.getElementById("notif-reset-btn"),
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
    if (!node) return;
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

  function makeAvatar(fullName) {
    let hash = 0;
    const str = fullName || "";
    for (let i = 0; i < str.length; i++) {
      hash = (hash * 31 + str.charCodeAt(i)) | 0;
    }
    const tone = Math.abs(hash) % 6;
    return el("span", `avatar-initials avatar-tone-${tone}`, initials(fullName));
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
    document.querySelectorAll("[data-key-view]").forEach((b) => {
      b.classList.toggle("active", b.dataset.keyView === state.keyView);
    });
    try {
      const savedTab = localStorage.getItem("rf_tab");
      if (savedTab && ["keys", "users", "audit", "notifications"].includes(savedTab)) {
        switchTab(savedTab);
      }
    } catch (_err) {}
    loadDashboard();
    connectWebSocket();
  }

  function logout() {
    state.token = null;
    closeDrawer(true);
    closeModal(true);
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

    const safeRun = (fn) => {
      try {
        fn();
      } catch (err) {
        console.error("Render section error:", err);
      }
    };
    safeRun(renderKeysTab);
    safeRun(renderUsersTab);
    safeRun(renderAuditTab);
    safeRun(renderNotificationsTab);

    if (state.drawerKeyId !== null && els.drawerBackdrop && !els.drawerBackdrop.classList.contains("hidden")) {
      safeRun(renderKeyDrawer);
    }
  }

  const ACTION_META = {
    pickup: { label: "Взятие в боте", icon: "key", tone: "amber" },
    pickup_confirm: { label: "Взятие отмечено", icon: "check-check", tone: "green" },
    admin_issue: { label: "Выдача из панели", icon: "send", tone: "amber" },
    transfer_request: { label: "Запрос передачи", icon: "arrow-left-right", tone: "blue" },
    transfer_accept: { label: "Передача завершена", icon: "check-circle", tone: "blue" },
    transfer_decline: { label: "Передача отклонена", icon: "x", tone: "red" },
    transfer_cancel: { label: "Передача отменена", icon: "x", tone: "neutral" },
    return_request: { label: "Запрос возврата", icon: "inbox", tone: "blue" },
    return_self: { label: "Возврат (свободный)", icon: "check-circle", tone: "green" },
    return_confirm: { label: "Возврат подтверждён", icon: "check-circle", tone: "green" },
    return_reject: { label: "Возврат отклонён", icon: "alert-circle", tone: "red" },
    admin_force_return: { label: "Закрыто админом", icon: "rotate-ccw", tone: "green" },
    reminder: { label: "Напоминание", icon: "bell", tone: "amber" },
    user_deleted: { label: "Удаление сотрудника", icon: "trash", tone: "red" },
  };

  const RETURN_PLACE_LABELS = {
    admin: "Передан администратору",
    guard: "На вахте / у охраны",
    keybox: "В ключнице (никого нет)",
  };

  function makePlaceBadge(item) {
    const place = (item && item.return_place) || "admin";
    const text = (item && item.return_place_label) || RETURN_PLACE_LABELS[place] || RETURN_PLACE_LABELS.admin;
    const iconName = place === "guard" ? "shield" : place === "keybox" ? "key" : "user-check";
    const badge = el("span", "place-badge");
    badge.appendChild(svgIcon(iconName, 13));
    badge.appendChild(document.createTextNode(text));
    return badge;
  }

  function actionLabel(action) {
    return (ACTION_META[action] && ACTION_META[action].label) || action;
  }

  function formatElapsedTime(ts) {
    if (!ts) return "";
    const parsed = new Date(ts.replace(" ", "T"));
    if (Number.isNaN(parsed.getTime())) return formatShortTime(ts);
    const diffMin = Math.max(0, Math.floor((Date.now() - parsed.getTime()) / 60000));
    if (diffMin < 2) return "только что";
    if (diffMin < 60) return `${diffMin} мин`;
    const hrs = Math.floor(diffMin / 60);
    const mins = diffMin % 60;
    if (hrs < 24) return mins > 0 ? `${hrs} ч ${mins} мин` : `${hrs} ч`;
    const days = Math.floor(hrs / 24);
    const remHrs = hrs % 24;
    return remHrs > 0 ? `${days} д ${remHrs} ч` : `${days} д`;
  }

  function openKeyDrawerByName(keyName) {
    if (!state.dashboard || !keyName) return;
    const found = state.dashboard.keys.find((k) => k.name === keyName);
    if (found) openKeyDrawer(found.id);
  }

  function makeRoomChip(keyName, keyId) {
    const chip = el("button", "room-chip", keyName);
    chip.type = "button";
    chip.title = "Открыть карточку ключа";
    chip.addEventListener("click", (e) => {
      e.stopPropagation();
      if (keyId) openKeyDrawer(keyId);
      else openKeyDrawerByName(keyName);
    });
    return chip;
  }

  function buildKpiCard(kpiKey, label, val, sub, icon, isActive, onClick, opts = {}) {
    const tone = opts.tone || "primary";
    const pct = typeof opts.pct === "number" ? Math.max(0, Math.min(100, opts.pct)) : null;
    const idx = opts.idx || 0;

    const card = el("button", "kpi-card");
    card.type = "button";
    card.style.animationDelay = Math.min(idx * 35, 140) + "ms";
    if (isActive) card.classList.add("kpi-active");
    card.addEventListener("click", onClick);

    const top = el("div", "kpi-top");
    top.appendChild(el("span", "kpi-label", label));
    const ic = el("span", `kpi-icon-badge tone-${tone}`);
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

    const foot = el("div", "kpi-foot");
    foot.appendChild(el("div", "kpi-sub", sub));
    if (pct !== null) {
      const track = el("div", "kpi-bar-track");
      const fill = el("div", `kpi-bar-fill tone-${tone}`);
      fill.style.width = pct + "%";
      track.appendChild(fill);
      foot.appendChild(track);
    }
    card.appendChild(foot);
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
    const {
      keys,
      pending_returns = [],
      unverified_returns = [],
      pending_transfers = [],
      audit_logs,
    } = state.dashboard;
    const total = keys.length;
    const avail = keys.filter((k) => k.status === "available").length;
    const issued = keys.filter((k) => k.status === "issued").length;
    const pend = keys.filter((k) => k.status === "pending_return").length;

    clearNode(els.kpiStrip);
    const pctOf = (n) => (total > 0 ? Math.round((n / total) * 100) : 0);
    const metrics = [
      { filter: "all", label: "Всего ключей", val: total, sub: "Полный фонд аудиторий", icon: "door-open", tone: "primary", pct: total > 0 ? 100 : 0 },
      { filter: "available", label: "Свободны", val: avail, sub: `${pctOf(avail)}% готовы к выдаче`, icon: "check-circle", tone: "green", pct: pctOf(avail) },
      { filter: "issued", label: "На руках", val: issued, sub: `${pctOf(issued)}% у преподавателей`, icon: "key", tone: "amber", pct: pctOf(issued) },
      { filter: "pending_return", label: "На возврате", val: pend, sub: pend > 0 ? "Ждут подтверждения" : "Очередь пуста", icon: "inbox", tone: "blue", pct: pctOf(pend) },
    ];
    metrics.forEach((m, idx) => {
      els.kpiStrip.appendChild(
        buildKpiCard(
          "keys_" + m.filter,
          m.label,
          m.val,
          m.sub,
          m.icon,
          state.keyFilter === m.filter,
          () => setKeyFilter(m.filter),
          { tone: m.tone, pct: m.pct, idx }
        )
      );
    });

    // Occupancy stacked progress bar + clickable legend
    if (total > 0) {
      els.keysOccupancyWrap.classList.remove("hidden");
      els.occAvail.style.width = ((avail / total) * 100).toFixed(1) + "%";
      els.occIssued.style.width = ((issued / total) * 100).toFixed(1) + "%";
      els.occPending.style.width = ((pend / total) * 100).toFixed(1) + "%";
      const pctBusy = Math.round(((issued + pend) / total) * 100);
      els.keysOccupancySummary.textContent = `Свободно ${avail} · Занято ${issued + pend} (${pctBusy}%)`;

      clearNode(els.keysOccupancyLegend);
      const legendItems = [
        { flt: "available", label: `Свободны (${avail})`, color: "#16a34a" },
        { flt: "issued", label: `На руках (${issued})`, color: "#d97706" },
        { flt: "pending_return", label: `На возврате (${pend})`, color: "#2563eb" },
      ];
      for (const item of legendItems) {
        const lBtn = el("button", "occ-legend-btn");
        lBtn.type = "button";
        if (state.keyFilter === item.flt) lBtn.classList.add("active");
        const sw = el("span", "occ-legend-swatch");
        sw.style.background = item.color;
        lBtn.appendChild(sw);
        lBtn.appendChild(document.createTextNode(item.label));
        lBtn.addEventListener("click", () => {
          setKeyFilter(state.keyFilter === item.flt ? "all" : item.flt);
        });
        els.keysOccupancyLegend.appendChild(lBtn);
      }
    } else {
      els.keysOccupancyWrap.classList.add("hidden");
    }

    // Pending returns
    clearNode(els.pendingReturnsTbody);
    if (pending_returns.length > 0) {
      els.pendingReturnsSection.classList.remove("hidden");
      els.confirmAllReturnsBtn.classList.toggle("hidden", pending_returns.length < 2);
      for (const rr of pending_returns) {
        const tr = el("tr");
        const tdKey = el("td");
        tdKey.appendChild(makeRoomChip(rr.key_name, rr.key_id));
        tr.appendChild(tdKey);

        const tdUser = el("td");
        const pWrap = el("div", "person-cell");
        pWrap.appendChild(makeAvatar(rr.holder_name));
        const pInfo = el("div");
        pInfo.appendChild(el("div", "cell-primary", rr.holder_name));
        if (rr.holder_username) {
          pInfo.appendChild(el("div", "cell-sub mono", "@" + rr.holder_username));
        }
        pWrap.appendChild(pInfo);
        tdUser.appendChild(pWrap);
        tr.appendChild(tdUser);

        const tdPlace = el("td");
        tdPlace.appendChild(makePlaceBadge(rr));
        tr.appendChild(tdPlace);

        tr.appendChild(el("td", "mono", `${formatTs(rr.created_at)} (${formatElapsedTime(rr.created_at)})`));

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
      els.confirmAllReturnsBtn.classList.add("hidden");
    }

    // Unverified returns (free-return mode queue)
    clearNode(els.unverifiedReturnsTbody);
    if (unverified_returns.length > 0) {
      els.unverifiedReturnsSection.classList.remove("hidden");
      for (const ur of unverified_returns) {
        const tr = el("tr");
        const tdKey = el("td");
        tdKey.appendChild(makeRoomChip(ur.key_name, ur.key_id));
        tr.appendChild(tdKey);

        const tdUser = el("td");
        const pWrap = el("div", "person-cell");
        pWrap.appendChild(makeAvatar(ur.holder_name));
        const pInfo = el("div");
        pInfo.appendChild(el("div", "cell-primary", ur.holder_name));
        if (ur.holder_username) {
          pInfo.appendChild(el("div", "cell-sub mono", "@" + ur.holder_username));
        }
        pWrap.appendChild(pInfo);
        tdUser.appendChild(pWrap);
        tr.appendChild(tdUser);

        const tdPlace = el("td");
        tdPlace.appendChild(makePlaceBadge(ur));
        tr.appendChild(tdPlace);

        tr.appendChild(el("td", "mono", `${formatTs(ur.created_at)} (${formatElapsedTime(ur.created_at)})`));

        const tdAct = el("td", "col-right");
        const verifyBtn = makeButton("btn btn-secondary btn-sm", "check-check", "Проверено");
        verifyBtn.addEventListener("click", () => handleVerifyReturn(ur.id, verifyBtn));
        tdAct.appendChild(verifyBtn);
        tr.appendChild(tdAct);
        els.unverifiedReturnsTbody.appendChild(tr);
      }
    } else {
      els.unverifiedReturnsSection.classList.add("hidden");
    }

    // Active transfers & key requests
    clearNode(els.pendingTransfersTbody);
    if (pending_transfers.length > 0) {
      els.pendingTransfersSection.classList.remove("hidden");
      for (const tx of pending_transfers) {
        const isAsk = tx.initiated_by === "recipient";
        const tr = el("tr");
        const tdKey = el("td");
        tdKey.appendChild(makeRoomChip(tx.key_name, tx.key_id));
        const kindWrap = el("div", "tx-kind-wrap");
        kindWrap.appendChild(
          el(
            "span",
            isAsk ? "status-tag status-pending" : "status-tag status-issued",
            isAsk ? "Запрос ключа" : "Передача"
          )
        );
        tdKey.appendChild(kindWrap);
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
        const cancelBtn = makeButton(
          "btn btn-secondary btn-sm",
          "x",
          isAsk ? "Отменить запрос" : "Отменить передачу"
        );
        cancelBtn.addEventListener("click", () => handleCancelTransfer(tx.id, tx.key_name));
        tdAct.appendChild(cancelBtn);
        tr.appendChild(tdAct);
        els.pendingTransfersTbody.appendChild(tr);
      }
    } else {
      els.pendingTransfersSection.classList.add("hidden");
    }

    // Filter & sort keys
    const query = state.keySearch.trim().toLowerCase();
    const filtered = keys.filter((k) => {
      if (state.keyFilter !== "all" && k.status !== state.keyFilter) return false;
      if (!query) return true;
      return (
        k.name.toLowerCase().includes(query) ||
        (k.holder_name && k.holder_name.toLowerCase().includes(query))
      );
    });

    if (state.keySort === "name") {
      filtered.sort((a, b) => a.name.localeCompare(b.name, "ru", { numeric: true }));
    } else if (state.keySort === "busy_first") {
      const rank = { pending_return: 0, issued: 1, available: 2 };
      filtered.sort((a, b) => (rank[a.status] ?? 9) - (rank[b.status] ?? 9) || a.name.localeCompare(b.name, "ru", { numeric: true }));
    } else if (state.keySort === "free_first") {
      const rank = { available: 0, pending_return: 1, issued: 2 };
      filtered.sort((a, b) => (rank[a.status] ?? 9) - (rank[b.status] ?? 9) || a.name.localeCompare(b.name, "ru", { numeric: true }));
    }

    clearNode(els.keysGrid);
    clearNode(els.keysTbody);

    if (filtered.length === 0) {
      els.keysEmpty.classList.remove("hidden");
      const emptyP = els.keysEmpty.querySelector("p");
      if (emptyP) {
        emptyP.textContent =
          keys.length === 0
            ? "Ключей пока нет — добавьте первый кабинет или лабораторию кнопкой «Добавить ключ»."
            : "Ключи по выбранному фильтру не найдены.";
      }
      els.keysResetBtn.classList.toggle("hidden", keys.length === 0);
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

    // Visual Connected Live Timeline
    clearNode(els.liveActivityList);
    const recent = (audit_logs || []).slice(0, 16);
    if (recent.length === 0) {
      const empty = el("div", "empty-state", "Операции появятся здесь в реальном времени.");
      els.liveActivityList.appendChild(empty);
    } else {
      recent.forEach((item, idx) => {
        const meta = ACTION_META[item.action] || { label: item.action, icon: "activity", tone: "neutral" };
        const row = el("div", "timeline-item");
        row.style.animationDelay = Math.min(idx * 22, 180) + "ms";
        if (state.flashKeyName && item.key_name_snapshot === state.flashKeyName) {
          row.classList.add("row-flash");
        }

        const rail = el("div", "timeline-rail");
        const node = el("span", `timeline-node tone-${meta.tone}`);
        node.appendChild(svgIcon(meta.icon, 14));
        rail.appendChild(node);
        row.appendChild(rail);

        const body = el("div", "timeline-body");
        const top = el("div", "activity-top");
        const kindWrap = el("span", "activity-kind");
        kindWrap.appendChild(document.createTextNode(meta.label));
        if (item.key_name_snapshot) {
          kindWrap.appendChild(makeRoomChip(item.key_name_snapshot, item.key_id));
        }
        top.appendChild(kindWrap);
        top.appendChild(el("span", "activity-time mono", formatShortTime(item.created_at)));
        body.appendChild(top);
        body.appendChild(el("div", "activity-details", item.details));
        row.appendChild(body);
        els.liveActivityList.appendChild(row);
      });
    }
  }

  function renderKeysGrid(filtered) {
    filtered.forEach((k, idx) => {
      const statusClass =
        k.status === "available" ? "tile-available" : k.status === "pending_return" ? "tile-pending" : "tile-issued";
      const tone = k.status === "available" ? "green" : k.status === "pending_return" ? "blue" : "amber";
      const emblemIcon = k.status === "available" ? "door-open" : k.status === "pending_return" ? "inbox" : "key";

      const tile = el("div", `key-tile ${statusClass}`);
      tile.style.animationDelay = Math.min(idx * 24, 220) + "ms";
      if (state.flashKeyName && state.flashKeyName === k.name) {
        tile.classList.add("row-flash");
      }

      tile.addEventListener("click", (e) => {
        if (e.target.closest("button, a")) return;
        openKeyDrawer(k.id);
      });

      const top = el("div", "key-tile-top");
      const idRow = el("div", "key-tile-idrow");
      const emblem = el("span", `key-emblem tone-${tone}`);
      emblem.appendChild(svgIcon(emblemIcon, 17));
      idRow.appendChild(emblem);

      const titleWrap = el("div");
      titleWrap.appendChild(el("div", "key-tile-name", k.name));
      const metaEl = el("div", k.access_level === "restricted" ? "key-tile-meta is-restricted" : "key-tile-meta");
      if (k.access_level === "restricted") {
        metaEl.appendChild(svgIcon("lock", 11));
        metaEl.appendChild(document.createTextNode("Спецдоступ"));
      } else {
        metaEl.appendChild(document.createTextNode("Обычный кабинет"));
      }
      titleWrap.appendChild(metaEl);
      idRow.appendChild(titleWrap);
      top.appendChild(idRow);
      top.appendChild(statusTagFor(k));
      tile.appendChild(top);

      if (k.holder_name) {
        const holder = el("div", "key-tile-holder");
        holder.appendChild(makeAvatar(k.holder_name));
        const hInfo = el("div");
        hInfo.appendChild(el("div", "cell-primary", k.holder_name));
        const via = k.acquired_via === "transfer" ? "передан" : "на руках";
        const elapsed = formatElapsedTime(k.issued_at);
        const subParts = [via, elapsed];
        if (k.status === "issued" && Number(k.pickup_confirmed) === 0) {
          subParts.push("не отмечено");
        }
        if (k.pending_transfer_to_name) {
          subParts.push(
            k.pending_transfer_initiated_by === "recipient"
              ? "запрос от " + k.pending_transfer_to_name
              : "→ " + k.pending_transfer_to_name
          );
        }
        hInfo.appendChild(el("div", "cell-sub mono", subParts.join(" · ")));
        holder.appendChild(hInfo);
        tile.appendChild(holder);
      } else {
        const freeSlot = el("div", "key-tile-free");
        freeSlot.appendChild(svgIcon("check-circle", 14));
        freeSlot.appendChild(document.createTextNode("В ключнице · готов к выдаче"));
        tile.appendChild(freeSlot);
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
        if (Number(k.pickup_confirmed) === 0) {
          const ackBtn = makeButton("btn btn-secondary btn-xs", "check-check", "Отметить", "Необязательно: подтвердить взятие ключа");
          ackBtn.addEventListener("click", () => handleConfirmPickup(k.id, ackBtn));
          leftActs.appendChild(ackBtn);
        }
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
      tdName.appendChild(makeRoomChip(k.name, k.id));
      if (k.access_level === "restricted") {
        tdName.appendChild(el("div", "cell-sub", "Спецдоступ"));
      }
      tr.appendChild(tdName);

      const tdStatus = el("td");
      tdStatus.appendChild(statusTagFor(k));
      if (k.status === "issued" && Number(k.pickup_confirmed) === 0) {
        tdStatus.appendChild(el("div", "cell-sub", "взятие не отмечено"));
      }
      tr.appendChild(tdStatus);

      const tdHolder = el("td");
      if (k.holder_name) {
        const wrap = el("div", "person-cell");
        wrap.appendChild(makeAvatar(k.holder_name));
        const info = el("div");
        info.appendChild(el("div", "cell-primary", k.holder_name));
        const via = k.acquired_via === "transfer" ? "по передаче" : "взял сам";
        const tgNote = k.holder_telegram_id ? (k.holder_username ? "@" + k.holder_username : "Telegram привязан") : "без Telegram";
        info.appendChild(el("div", "cell-sub", `${via} · ${tgNote}`));
        if (k.pending_transfer_to_name) {
          info.appendChild(
            el(
              "div",
              "cell-sub",
              (k.pending_transfer_initiated_by === "recipient" ? "Запрос от " : "Передаётся → ") +
                k.pending_transfer_to_name
            )
          );
        }
        wrap.appendChild(info);
        tdHolder.appendChild(wrap);
      } else {
        tdHolder.textContent = "—";
      }
      tr.appendChild(tdHolder);

      tr.appendChild(el("td", "mono", k.issued_at ? `${formatTs(k.issued_at)} (${formatElapsedTime(k.issued_at)})` : "—"));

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
        if (Number(k.pickup_confirmed) === 0) {
          const ackBtn = makeButton("btn btn-secondary btn-sm", "check-check", "Отметить", "Необязательно: подтвердить взятие ключа");
          ackBtn.addEventListener("click", () => handleConfirmPickup(k.id, ackBtn));
          wrap.appendChild(ackBtn);
        }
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
    const pctU = (n) => (totalUsers > 0 ? Math.round((n / totalUsers) * 100) : 0);
    const staffMetrics = [
      {
        filter: "all",
        label: "Всего сотрудников",
        val: totalUsers,
        sub: `Активных: ${users.filter((u) => u.is_active).length}`,
        icon: "users",
        tone: "primary",
        pct: totalUsers > 0 ? 100 : 0,
      },
      {
        filter: "bound",
        label: "Подключены к Telegram",
        val: boundUsers,
        sub: unboundUsers > 0 ? `Без привязки: ${unboundUsers}` : "Все сотрудники в боте",
        icon: "user-check",
        tone: "green",
        pct: pctU(boundUsers),
      },
      {
        filter: "holding",
        label: "С ключами на руках",
        val: holdingUsers,
        sub: "Фильтр по текущим держателям",
        icon: "key",
        tone: "amber",
        pct: pctU(holdingUsers),
      },
    ];
    staffMetrics.forEach((sm, idx) => {
      els.usersKpiStrip.appendChild(
        buildKpiCard(
          "users_" + sm.filter,
          sm.label,
          sm.val,
          sm.sub,
          sm.icon,
          state.userFilter === sm.filter,
          () => setUserFilter(sm.filter),
          { tone: sm.tone, pct: sm.pct, idx }
        )
      );
    });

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
      const emptyP = els.usersEmpty.querySelector("p");
      if (emptyP) {
        emptyP.textContent =
          users.length === 0
            ? "Сотрудников пока нет — добавьте преподавателей и администраторов кнопкой «Добавить сотрудника»."
            : "Сотрудники по выбранному фильтру не найдены.";
      }
      els.usersResetBtn.classList.toggle("hidden", users.length === 0);
      return;
    }
    els.usersEmpty.classList.add("hidden");

    for (const u of filtered) {
      const tr = el("tr");

      const tdName = el("td");
      const pWrap = el("div", "person-cell");
      pWrap.appendChild(makeAvatar(u.full_name));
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
      const userKeys = (state.dashboard.keys || []).filter((k) => k.current_holder_id === u.id);
      if (userKeys.length > 0) {
        const chipsWrap = el("div", "key-chips-inline");
        for (const uk of userKeys) {
          chipsWrap.appendChild(makeRoomChip(uk.name, uk.id));
        }
        tdKey.appendChild(chipsWrap);
      } else if (u.held_key_name) {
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

  function setAuditCycleFilter(statusVal) {
    state.auditMode = "cycles";
    state.auditCycleStatus = statusVal;
    document.querySelectorAll("[data-audit-mode]").forEach((b) => {
      b.classList.toggle("active", b.dataset.auditMode === "cycles");
    });
    if (els.auditCycleFilter) {
      els.auditCycleFilter.value = statusVal;
    }
    renderAuditTab();
  }

  function setAuditPeriod(periodVal) {
    state.auditPeriod = periodVal || "";
    document.querySelectorAll("[data-audit-period]").forEach((b) => {
      b.classList.toggle("active", (b.dataset.auditPeriod || "") === state.auditPeriod);
    });
    renderAuditTab();
  }

  function resetAuditFilters() {
    state.auditSearch = "";
    state.auditPerson = "";
    state.auditKey = "";
    state.auditCycleStatus = "";
    state.auditAction = "";
    state.auditPeriod = "";
    if (els.auditSearch) els.auditSearch.value = "";
    if (els.auditPersonFilter) els.auditPersonFilter.value = "";
    if (els.auditKeyFilter) els.auditKeyFilter.value = "";
    if (els.auditCycleFilter) els.auditCycleFilter.value = "";
    if (els.auditActionFilter) els.auditActionFilter.value = "";
    document.querySelectorAll("[data-audit-period]").forEach((b) => {
      b.classList.toggle("active", (b.dataset.auditPeriod || "") === "");
    });
    renderAuditTab();
  }

  function filterAuditByPerson(personName) {
    if (!personName) return;
    state.auditPerson = state.auditPerson === personName ? "" : personName;
    if (els.auditPersonFilter) {
      els.auditPersonFilter.value = state.auditPerson;
    }
    renderAuditTab();
  }

  function makePersonFilterBtn(personName) {
    const clean = personName || "—";
    if (clean === "—") {
      return el("span", "cell-primary", "—");
    }
    const btn = el("button", "person-link-btn", clean);
    btn.type = "button";
    btn.title = state.auditPerson === clean ? "Снять фильтр по сотруднику" : "Показать все операции: " + clean;
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      filterAuditByPerson(clean);
    });
    return btn;
  }

  function getServerTodayParts() {
    try {
      const ymd = new Intl.DateTimeFormat("en-CA", {
        timeZone: "Asia/Tashkent",
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
      }).format(new Date());
      const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(ymd);
      if (m) return { y: Number(m[1]), m: Number(m[2]), d: Number(m[3]) };
    } catch (_err) {}
    const now = new Date();
    return { y: now.getFullYear(), m: now.getMonth() + 1, d: now.getDate() };
  }

  function matchesAuditPeriodClient(isoTs, period) {
    if (!period || period === "all") return true;
    if (!isoTs) return false;
    const datePart = String(isoTs).split(" ")[0];
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(datePart);
    if (!m) return true;
    const dUtc = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    const tp = getServerTodayParts();
    const todayUtc = Date.UTC(tp.y, tp.m - 1, tp.d);
    const diffDays = Math.round((todayUtc - dUtc) / 86400000);
    if (period === "today") return diffDays === 0;
    if (period === "7d") return diffDays >= 0 && diffDays <= 6;
    return true;
  }

  function cycleNeedsAttention(c) {
    return (
      c.status === "pending_return" ||
      (c.status === "returned_self" && !c.verified_by_admin) ||
      (c.status === "active" && !c.pickup_confirmed)
    );
  }

  function makeCycleStatusTag(c) {
    if (c.status === "active") {
      const tag = el("span", "status-tag status-issued");
      tag.appendChild(el("span", "live-pulse-dot"));
      tag.appendChild(document.createTextNode("На руках"));
      return tag;
    }
    if (c.status === "pending_return") {
      const tag = el("span", "status-tag status-pending");
      tag.appendChild(el("span", "live-pulse-dot"));
      tag.appendChild(document.createTextNode("Ожидает возврата"));
      return tag;
    }
    if (c.status === "returned") {
      return el("span", "status-tag status-available", "Сдан");
    }
    if (c.status === "returned_self") {
      return el("span", "status-tag status-available", c.verified_by_admin ? "Сдан · проверен" : "Сдан (на проверке)");
    }
    return el("span", "status-tag status-unconfirmed", "Закрыт админом");
  }

  function syncAuditPersonOptions(cycles, users) {
    if (!els.auditPersonFilter) return;
    const prev = state.auditPerson;
    const namesSet = new Set();
    (users || []).forEach((u) => {
      if (u.full_name) namesSet.add(u.full_name);
    });
    (cycles || []).forEach((c) => {
      (c.participants || []).forEach((p) => {
        if (p) namesSet.add(p);
      });
    });
    const sortedNames = Array.from(namesSet).sort((a, b) => a.localeCompare(b, "ru"));
    clearNode(els.auditPersonFilter);
    const allOpt = el("option", "", "Все сотрудники");
    allOpt.value = "";
    els.auditPersonFilter.appendChild(allOpt);
    for (const name of sortedNames) {
      const opt = el("option", "", name);
      opt.value = name;
      els.auditPersonFilter.appendChild(opt);
    }
    if (prev && sortedNames.includes(prev)) {
      els.auditPersonFilter.value = prev;
    } else {
      state.auditPerson = "";
      els.auditPersonFilter.value = "";
    }
  }

  function syncAuditKeyOptions(cycles, keys) {
    if (!els.auditKeyFilter) return;
    const prev = state.auditKey;
    const keysSet = new Set();
    (keys || []).forEach((k) => {
      if (k.name) keysSet.add(k.name);
    });
    (cycles || []).forEach((c) => {
      if (c.key_name && c.key_name !== "—") keysSet.add(c.key_name);
    });
    const sortedKeys = Array.from(keysSet).sort((a, b) => a.localeCompare(b, "ru", { numeric: true }));
    clearNode(els.auditKeyFilter);
    const allOpt = el("option", "", "Все ключи");
    allOpt.value = "";
    els.auditKeyFilter.appendChild(allOpt);
    for (const keyName of sortedKeys) {
      const opt = el("option", "", keyName);
      opt.value = keyName;
      els.auditKeyFilter.appendChild(opt);
    }
    if (prev && sortedKeys.includes(prev)) {
      els.auditKeyFilter.value = prev;
    } else {
      state.auditKey = "";
      els.auditKeyFilter.value = "";
    }
  }

  function renderAuditActiveChips() {
    if (!els.auditActiveChips) return;
    clearNode(els.auditActiveChips);
    const chips = [];
    const periodLabels = { today: "Сегодня", "7d": "За 7 дней" };
    const statusLabels = {
      active: "Сейчас на руках",
      attention: "Требуют внимания",
      transferred: "С передачей коллегам",
      pending_return: "Ожидают возврата",
      returned: "Завершённые сдачи",
      force_returned: "Закрыты админом",
    };

    if (state.auditPeriod) {
      chips.push({
        label: "Период: " + (periodLabels[state.auditPeriod] || state.auditPeriod),
        onClear: () => setAuditPeriod(""),
      });
    }
    if (state.auditPerson) {
      chips.push({
        label: "Сотрудник: " + state.auditPerson,
        onClear: () => {
          state.auditPerson = "";
          if (els.auditPersonFilter) els.auditPersonFilter.value = "";
          renderAuditTab();
        },
      });
    }
    if (state.auditKey) {
      chips.push({
        label: "Ключ: " + state.auditKey,
        onClear: () => {
          state.auditKey = "";
          if (els.auditKeyFilter) els.auditKeyFilter.value = "";
          renderAuditTab();
        },
      });
    }
    if (state.auditMode === "cycles" && state.auditCycleStatus) {
      chips.push({
        label: "Статус: " + (statusLabels[state.auditCycleStatus] || state.auditCycleStatus),
        onClear: () => setAuditCycleFilter(""),
      });
    }
    if (state.auditMode === "events" && state.auditAction) {
      chips.push({
        label: "Операция: " + actionLabel(state.auditAction),
        onClear: () => {
          state.auditAction = "";
          if (els.auditActionFilter) els.auditActionFilter.value = "";
          renderAuditTab();
        },
      });
    }
    if (state.auditSearch.trim()) {
      chips.push({
        label: "Поиск: «" + state.auditSearch.trim() + "»",
        onClear: () => {
          state.auditSearch = "";
          if (els.auditSearch) els.auditSearch.value = "";
          renderAuditTab();
        },
      });
    }

    if (chips.length === 0) {
      els.auditActiveChips.classList.add("hidden");
      return;
    }

    els.auditActiveChips.classList.remove("hidden");
    for (const ch of chips) {
      const chipEl = el("span", "active-filter-chip");
      chipEl.appendChild(document.createTextNode(ch.label));
      const clr = el("button", "filter-chip-clear");
      clr.type = "button";
      clr.title = "Убрать фильтр";
      clr.appendChild(svgIcon("x", 12));
      clr.addEventListener("click", ch.onClear);
      chipEl.appendChild(clr);
      els.auditActiveChips.appendChild(chipEl);
    }

    if (chips.length > 1) {
      const resetAll = makeButton("btn btn-ghost btn-xs filter-chips-reset", "rotate-ccw", "Сбросить всё");
      resetAll.addEventListener("click", resetAuditFilters);
      els.auditActiveChips.appendChild(resetAll);
    }
  }

  function getFilteredAuditCycles(cycles) {
    const query = state.auditSearch.trim().toLowerCase();
    const sf = state.auditCycleStatus;
    const pf = state.auditPerson.toLowerCase();
    const kf = state.auditKey.toLowerCase();
    const per = state.auditPeriod;
    return (cycles || []).filter((c) => {
      if (per && !matchesAuditPeriodClient(c.taken_at, per) && !matchesAuditPeriodClient(c.last_activity_at, per)) {
        return false;
      }
      if (sf === "active" && c.status !== "active" && c.status !== "pending_return") return false;
      if (sf === "attention" && !cycleNeedsAttention(c)) return false;
      if (sf === "transferred" && Number(c.transfer_count || 0) === 0) return false;
      if (sf === "returned" && !["returned", "returned_self", "force_returned"].includes(c.status)) return false;
      if (sf === "pending_return" && c.status !== "pending_return") return false;
      if (sf === "force_returned" && c.status !== "force_returned") return false;
      if (kf && (c.key_name || "").toLowerCase() !== kf) return false;
      if (pf && !(c.participants || []).some((p) => p.toLowerCase() === pf)) return false;
      if (!query) return true;
      const hay = [
        c.key_name,
        c.taken_by,
        c.returned_by,
        c.current_holder,
        c.pending_transfer_to,
        c.return_place_label,
        ...(c.transfers || []).map((t) => `${t.from_name} ${t.to_name}`),
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return hay.includes(query);
    });
  }

  function renderAuditTab() {
    if (!state.dashboard) return;
    const logs = state.dashboard.audit_logs || [];
    const cycles = state.dashboard.audit_cycles || [];
    const users = state.dashboard.users || [];
    const keys = state.dashboard.keys || [];

    syncAuditPersonOptions(cycles, users);
    syncAuditKeyOptions(cycles, keys);

    // KPI Summary Strip
    const totalCycles = cycles.length;
    const activeCycles = cycles.filter((c) => c.status === "active" || c.status === "pending_return").length;
    const attentionCycles = cycles.filter(cycleNeedsAttention).length;
    const completedCycles = cycles.filter((c) =>
      ["returned", "returned_self", "force_returned"].includes(c.status)
    ).length;

    clearNode(els.auditKpiStrip);
    const pctC = (n) => (totalCycles > 0 ? Math.round((n / totalCycles) * 100) : 0);
    const auditMetrics = [
      {
        flt: "",
        label: "Всего выдач ключей",
        val: totalCycles,
        sub: "Полные циклы от взятия до сдачи",
        icon: "history",
        tone: "primary",
        pct: totalCycles > 0 ? 100 : 0,
      },
      {
        flt: "active",
        label: "Сейчас на руках",
        val: activeCycles,
        sub: activeCycles > 0 ? "Активные незакрытые выдачи" : "Все ключи в базе",
        icon: "key",
        tone: "amber",
        pct: pctC(activeCycles),
      },
      {
        flt: "attention",
        label: "Требуют внимания",
        val: attentionCycles,
        sub: attentionCycles > 0 ? "Возвраты, проверки и отметки" : "Всё подтверждено",
        icon: "alert-circle",
        tone: attentionCycles > 0 ? "blue" : "green",
        pct: pctC(attentionCycles),
      },
      {
        flt: "returned",
        label: "Завершённые сдачи",
        val: completedCycles,
        sub: `${pctC(completedCycles)}% успешно возвращено`,
        icon: "check-circle",
        tone: "green",
        pct: pctC(completedCycles),
      },
    ];
    auditMetrics.forEach((m, idx) => {
      const isSelected = state.auditMode === "cycles" && state.auditCycleStatus === m.flt;
      els.auditKpiStrip.appendChild(
        buildKpiCard(
          "audit_" + (m.flt || "all"),
          m.label,
          m.val,
          m.sub,
          m.icon,
          isSelected,
          () => setAuditCycleFilter(m.flt),
          { tone: m.tone, pct: m.pct, idx }
        )
      );
    });

    const isCycles = state.auditMode === "cycles";
    if (els.auditCyclesWrap) els.auditCyclesWrap.classList.toggle("hidden", !isCycles);
    if (els.auditEventsWrap) els.auditEventsWrap.classList.toggle("hidden", isCycles);
    if (els.auditCycleFilter) els.auditCycleFilter.classList.toggle("hidden", !isCycles);
    if (els.auditActionFilter) els.auditActionFilter.classList.toggle("hidden", isCycles);
    if (els.auditPersonFilter) els.auditPersonFilter.classList.remove("hidden");
    if (els.auditKeyFilter) els.auditKeyFilter.classList.remove("hidden");
    if (els.auditExpandAllBtn) els.auditExpandAllBtn.classList.toggle("hidden", !isCycles);

    renderAuditActiveChips();

    const query = state.auditSearch.trim().toLowerCase();

    if (isCycles) {
      const filteredCycles = getFilteredAuditCycles(cycles);
      const hasFilters = Boolean(query || state.auditCycleStatus || state.auditPerson || state.auditKey || state.auditPeriod);

      if (els.auditExpandAllBtn) {
        const allExpanded =
          filteredCycles.length > 0 && filteredCycles.every((c) => state.expandedCycles.has(c.cycle_id));
        els.auditExpandAllBtn.disabled = filteredCycles.length === 0;
        const ic = els.auditExpandAllBtn.querySelector(".btn-icon");
        const lbl = els.auditExpandAllLabel || els.auditExpandAllBtn.querySelector("span:not(.btn-icon):not(.btn-ripple)");
        if (ic) {
          clearNode(ic);
          ic.appendChild(svgIcon(allExpanded ? "chevron-up" : "chevron-down", 14));
        }
        if (lbl) lbl.textContent = allExpanded ? "Свернуть все" : "Развернуть все";
      }

      clearNode(els.auditCyclesTbody);
      if (filteredCycles.length === 0) {
        if (els.auditEmpty) els.auditEmpty.classList.remove("hidden");
        if (els.auditEmptyText) {
          els.auditEmptyText.textContent =
            totalCycles === 0
              ? "История выдачи пока пуста — здесь появятся цепочки: кто взял, кому передал и кто сдал ключ."
              : "По выбранным фильтрам записи не найдены.";
        }
        if (els.auditResetBtn) els.auditResetBtn.classList.toggle("hidden", !hasFilters);
        return;
      }
      if (els.auditEmpty) els.auditEmpty.classList.add("hidden");

      const toggleRowExpand = (cycleId) => {
        if (state.expandedCycles.has(cycleId)) {
          state.expandedCycles.delete(cycleId);
        } else {
          state.expandedCycles.add(cycleId);
        }
        renderAuditTab();
      };

      filteredCycles.forEach((c, idx) => {
        const isExpanded = state.expandedCycles.has(c.cycle_id);
        const tr = el("tr", "cycle-row is-clickable" + (isExpanded ? " is-expanded" : ""));
        tr.style.animationDelay = Math.min(idx * 22, 180) + "ms";
        if (state.flashKeyName && state.flashKeyName === c.key_name) {
          tr.classList.add("row-flash");
        }
        tr.addEventListener("click", (e) => {
          if (e.target.closest("button, a, input, select")) return;
          toggleRowExpand(c.cycle_id);
        });

        // Col 1: Key, Status, Duration
        const tdKey = el("td");
        const keyCol = el("div", "cycle-key-col");
        keyCol.appendChild(makeRoomChip(c.key_name, c.key_id));
        const metaRow = el("div", "cycle-meta-row");
        metaRow.appendChild(makeCycleStatusTag(c));
        const durChip = el("span", "duration-chip");
        durChip.appendChild(svgIcon("clock", 11));
        durChip.appendChild(document.createTextNode(c.duration_label || "—"));
        metaRow.appendChild(durChip);
        keyCol.appendChild(metaRow);
        if (c.status === "active" && !c.pickup_confirmed) {
          keyCol.appendChild(el("div", "cell-sub", "Взятие ещё не отмечено"));
        }
        tdKey.appendChild(keyCol);
        tr.appendChild(tdKey);

        // Col 2: Who took & when
        const tdTaken = el("td");
        const takenPerson = el("div", "person-cell");
        takenPerson.appendChild(makeAvatar(c.taken_by));
        const takenInfo = el("div");
        const takenPrimary = el("div", "cell-primary");
        takenPrimary.appendChild(makePersonFilterBtn(c.taken_by));
        takenInfo.appendChild(takenPrimary);
        const takenMeta = el("div", "cycle-stage-meta");
        takenMeta.appendChild(el("span", "cell-sub mono", formatTs(c.taken_at)));
        takenMeta.appendChild(el("span", "cycle-via-tag", c.taken_via_label || "Выдача"));
        takenInfo.appendChild(takenMeta);
        takenPerson.appendChild(takenInfo);
        tdTaken.appendChild(takenPerson);
        tr.appendChild(tdTaken);

        // Col 3: Transfers (to whom & when)
        const tdTx = el("td");
        const transfers = c.transfers || [];
        if (transfers.length > 0 || c.pending_transfer_to) {
          const chain = el("div", "cycle-transfer-chain");
          for (const tx of transfers) {
            const hop = el("div", "cycle-hop-item");
            const route = el("div", "cycle-hop-route");
            route.appendChild(makePersonFilterBtn(tx.from_name));
            const arr = el("span", "cycle-hop-arrow");
            arr.appendChild(svgIcon("arrow-right", 12));
            route.appendChild(arr);
            route.appendChild(makePersonFilterBtn(tx.to_name));
            hop.appendChild(route);
            hop.appendChild(el("div", "cycle-hop-time mono", formatTs(tx.at)));
            chain.appendChild(hop);
          }
          if (c.pending_transfer_to) {
            const pendHop = el("div", "cycle-hop-item");
            const route = el("div", "cycle-hop-route");
            const prefix = c.pending_transfer_kind === "ask" ? "Запрос ключа от " : "Ожидает приёма → ";
            route.appendChild(document.createTextNode(prefix));
            route.appendChild(makePersonFilterBtn(c.pending_transfer_to));
            pendHop.appendChild(route);
            chain.appendChild(pendHop);
          }
          tdTx.appendChild(chain);
        } else {
          const dash = el("span", "cycle-empty-dash", "Без передач");
          tdTx.appendChild(dash);
        }
        tr.appendChild(tdTx);

        // Col 4: Who returned & when
        const tdRet = el("td");
        if (c.returned_by && c.returned_at) {
          const retPerson = el("div", "person-cell");
          retPerson.appendChild(makeAvatar(c.returned_by));
          const retInfo = el("div");
          const retPrimary = el("div", "cell-primary");
          retPrimary.appendChild(makePersonFilterBtn(c.returned_by));
          retInfo.appendChild(retPrimary);
          retInfo.appendChild(el("div", "cell-sub mono", formatTs(c.returned_at)));
          const retMeta = el("div", "cycle-stage-meta");
          retMeta.appendChild(makePlaceBadge({ return_place: c.return_place, return_place_label: c.return_place_label }));
          retInfo.appendChild(retMeta);
          retPerson.appendChild(retInfo);
          tdRet.appendChild(retPerson);
        } else if (c.status === "pending_return") {
          const retPerson = el("div", "person-cell");
          retPerson.appendChild(makeAvatar(c.current_holder));
          const retInfo = el("div");
          const retPrimary = el("div", "cell-primary");
          retPrimary.appendChild(makePersonFilterBtn(c.current_holder || "—"));
          retInfo.appendChild(retPrimary);
          retInfo.appendChild(el("div", "cell-sub mono", "Запрос: " + formatTs(c.return_requested_at)));
          const retMeta = el("div", "cycle-stage-meta");
          retMeta.appendChild(makePlaceBadge({ return_place: c.return_place, return_place_label: c.return_place_label }));
          retInfo.appendChild(retMeta);
          retPerson.appendChild(retInfo);
          tdRet.appendChild(retPerson);
        } else {
          const holdWrap = el("div", "person-cell");
          holdWrap.appendChild(makeAvatar(c.current_holder));
          const holdInfo = el("div");
          const holdPrimary = el("div", "cell-primary");
          holdPrimary.appendChild(makePersonFilterBtn(c.current_holder || "—"));
          holdInfo.appendChild(holdPrimary);
          holdInfo.appendChild(el("div", "cell-sub", "Ключ ещё не сдан"));
          holdWrap.appendChild(holdInfo);
          tdRet.appendChild(holdWrap);
        }
        tr.appendChild(tdRet);

        // Col 5: Quick admin actions + expand details
        const tdRoute = el("td", "col-right");
        const rowActs = el("div", "cycle-row-actions");

        if (c.pending_return_id) {
          const accBtn = makeButton("btn btn-primary btn-xs", "check", "Принять");
          accBtn.addEventListener("click", () => handleReturnAction(c.pending_return_id, true, accBtn));
          rowActs.appendChild(accBtn);
        } else if (c.unverified_return_id) {
          const verBtn = makeButton("btn btn-secondary btn-xs", "check-check", "Проверить");
          verBtn.addEventListener("click", () => handleVerifyReturn(c.unverified_return_id, verBtn));
          rowActs.appendChild(verBtn);
        } else if (c.status === "active" && c.key_id) {
          const remBtn = makeButton("btn btn-secondary btn-xs", "bell", "Напомнить", "Напомнить держателю в Telegram");
          remBtn.addEventListener("click", () => handleRemindKey(c.key_id, remBtn));
          rowActs.appendChild(remBtn);

          const clsBtn = makeButton("btn btn-ghost btn-xs", "rotate-ccw", "Закрыть", "Закрыть выдачу принудительно");
          clsBtn.addEventListener("click", () => handleForceReturn(c.key_id, c.key_name));
          rowActs.appendChild(clsBtn);
        }

        const toggleBtn = makeButton(
          "btn btn-ghost btn-xs",
          isExpanded ? "chevron-up" : "chevron-down",
          isExpanded ? "Скрыть" : `Этапы (${(c.events || []).length})`
        );
        toggleBtn.addEventListener("click", () => toggleRowExpand(c.cycle_id));
        rowActs.appendChild(toggleBtn);

        tdRoute.appendChild(rowActs);
        tr.appendChild(tdRoute);
        els.auditCyclesTbody.appendChild(tr);

        if (isExpanded) {
          const dTr = el("tr", "cycle-detail-row");
          const dTd = el("td");
          dTd.colSpan = 5;
          const wrap = el("div", "cycle-timeline-wrap");
          const head = el("div", "cycle-timeline-head");
          head.appendChild(svgIcon("history", 13));
          head.appendChild(document.createTextNode(`Хронология этапов ключа «${c.key_name}» (${c.duration_label})`));
          wrap.appendChild(head);

          const steps = el("div", "cycle-timeline-steps");
          for (const ev of c.events || []) {
            const meta = ACTION_META[ev.action] || { label: ev.action, icon: "activity", tone: "neutral" };
            const step = el("div", "cycle-step");
            const badge = el("span", `cycle-step-badge tone-${meta.tone}`);
            badge.appendChild(svgIcon(meta.icon, 12));
            step.appendChild(badge);

            const main = el("div", "cycle-step-main");
            main.appendChild(el("span", "cycle-step-text", ev.details || meta.label));
            main.appendChild(el("span", "cycle-step-time mono", formatTs(ev.at)));
            step.appendChild(main);
            steps.appendChild(step);
          }
          wrap.appendChild(steps);
          dTd.appendChild(wrap);
          dTr.appendChild(dTd);
          els.auditCyclesTbody.appendChild(dTr);
        }
      });
      return;
    }

    // Raw chronological events mode
    const pfRaw = state.auditPerson.toLowerCase();
    const kfRaw = state.auditKey.toLowerCase();
    const filtered = logs.filter((item) => {
      if (state.auditPeriod && !matchesAuditPeriodClient(item.created_at, state.auditPeriod)) return false;
      if (state.auditAction && item.action !== state.auditAction) return false;
      if (kfRaw && (item.key_name_snapshot || "").toLowerCase() !== kfRaw) return false;
      if (pfRaw) {
        const matchPerson =
          (item.actor_name && item.actor_name.toLowerCase() === pfRaw) ||
          (item.target_name && item.target_name.toLowerCase() === pfRaw) ||
          (item.details && item.details.toLowerCase().includes(pfRaw));
        if (!matchPerson) return false;
      }
      if (!query) return true;
      return (
        (item.key_name_snapshot && item.key_name_snapshot.toLowerCase().includes(query)) ||
        (item.details && item.details.toLowerCase().includes(query))
      );
    });

    clearNode(els.auditTbody);
    const hasEventFilter = Boolean(query || state.auditAction || state.auditPerson || state.auditKey || state.auditPeriod);
    if (filtered.length === 0) {
      if (els.auditEmpty) els.auditEmpty.classList.remove("hidden");
      if (els.auditEmptyText) {
        els.auditEmptyText.textContent =
          logs.length === 0
            ? "Журнал событий пока пуст."
            : "Операции по заданному фильтру отсутствуют.";
      }
      if (els.auditResetBtn) els.auditResetBtn.classList.toggle("hidden", !hasEventFilter);
      return;
    }
    if (els.auditEmpty) els.auditEmpty.classList.add("hidden");

    for (const item of filtered) {
      const tr = el("tr");
      tr.appendChild(el("td", "mono", formatTs(item.created_at)));

      const tdOp = el("td");
      const meta = ACTION_META[item.action] || { label: item.action, icon: "activity", tone: "neutral" };
      const opBadge = el("span", `op-badge tone-${meta.tone}`);
      opBadge.appendChild(svgIcon(meta.icon, 13));
      opBadge.appendChild(document.createTextNode(meta.label));
      tdOp.appendChild(opBadge);
      tr.appendChild(tdOp);

      const tdKey = el("td");
      if (item.key_name_snapshot) {
        tdKey.appendChild(makeRoomChip(item.key_name_snapshot, item.key_id));
      } else {
        tdKey.textContent = "—";
      }
      tr.appendChild(tdKey);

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

  function parseAdminNotification(n) {
    const parser = new DOMParser();
    const doc = parser.parseFromString(n.html_body || "", "text/html");
    const plain = (doc.body.textContent || "").replace(/\r/g, "");
    const rawLines = plain
      .split("\n")
      .map((s) => s.trim())
      .filter((s) => s && !/^[━─\-]+$/.test(s));

    const metaByType = {
      pickup: { icon: "key", tone: "amber", label: "Выдача ключа" },
      transfer_accept: { icon: "repeat", tone: "blue", label: "Передача завершена" },
      return_request: { icon: "clock", tone: "blue", label: "Запрос на возврат" },
      return_confirm: { icon: "check-circle", tone: "green", label: "Возврат подтверждён" },
      return_reject: { icon: "alert-circle", tone: "red", label: "Возврат отклонён" },
      reminder: { icon: "bell", tone: "amber", label: "Вечернее напоминание" },
      test: { icon: "send", tone: "blue", label: "Проверка связи" },
    };
    const visual = metaByType[n.event_type] || { icon: "bell", tone: "blue", label: n.title };

    const kvPairs = [];
    const notes = [];
    // Skip the first line if it's the uppercase emoji banner
    rawLines.forEach((line, idx) => {
      if (idx === 0 && /^[🔑🤝📥✅❌🔔⏰🌙]/.test(line)) {
        return;
      }
      const colonIdx = line.indexOf(":");
      if (colonIdx > 0 && colonIdx < 24) {
        const lbl = line.slice(0, colonIdx).trim();
        const val = line.slice(colonIdx + 1).trim();
        if (lbl && val) {
          kvPairs.push({ label: lbl, value: val });
          return;
        }
      }
      notes.push(line);
    });

    return { visual, kvPairs, notes, rawLines };
  }

  function renderAdminChatChips() {
    if (!els.adminChatChips) return;
    clearNode(els.adminChatChips);
    const raw = (els.settingAdminChat.value || "").trim();
    const ids = raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    for (const id of ids) {
      const chip = el("span", "target-chip mono");
      chip.appendChild(el("span", "target-chip-dot"));
      chip.appendChild(document.createTextNode("Chat " + id));
      els.adminChatChips.appendChild(chip);
    }
  }

  function formatCountdownToTime(hhmm) {
    const m = /^(\d{2}):(\d{2})$/.exec(hhmm || "");
    if (!m) return "";
    const now = new Date();
    const target = new Date(now);
    target.setHours(Number(m[1]), Number(m[2]), 0, 0);
    let labelPrefix = "Сегодня";
    if (target <= now) {
      target.setDate(target.getDate() + 1);
      labelPrefix = "Завтра";
    }
    const diffMin = Math.max(1, Math.round((target.getTime() - now.getTime()) / 60000));
    const hrs = Math.floor(diffMin / 60);
    const mins = diffMin % 60;
    const rel = hrs > 0 ? `${hrs} ч ${mins} мин` : `${mins} мин`;
    return `${labelPrefix} в ${hhmm} (через ${rel})`;
  }

  function syncScheduleControls() {
    const val = (els.settingEodTime.value || "19:00").trim();
    document.querySelectorAll("[data-eod-preset]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.eodPreset === val);
    });
    if (!els.schedulePreviewBox || !state.dashboard) return;
    const heldCount = state.dashboard.keys.filter((k) => k.status !== "available").length;
    const holdersSet = new Set(
      state.dashboard.keys.filter((k) => k.current_holder_id).map((k) => k.current_holder_id)
    );
    clearNode(els.schedulePreviewBox);
    const ic = el("span", "schedule-preview-icon");
    ic.appendChild(svgIcon("calendar-clock", 17));
    els.schedulePreviewBox.appendChild(ic);

    const txtWrap = el("div");
    const lastDate = (state.dashboard.settings && state.dashboard.settings.last_reminder_date) || "";
    const nextRun = formatCountdownToTime(val || "19:00");
    const statusLine = [
      nextRun ? `Следующая проверка: ${nextRun}` : "",
      lastDate ? `Последняя рассылка: ${lastDate}` : "Сегодня авто-рассылка ещё не запускалась",
    ]
      .filter(Boolean)
      .join(" · ");
    txtWrap.appendChild(
      el(
        "div",
        "",
        `Ежедневно в ${val || "19:00"} бот проверит открытые ключи (сейчас на руках: ${heldCount} у ${holdersSet.size} преп.) и отправит им кнопки сдачи прямо в Telegram.`
      )
    );
    txtWrap.appendChild(el("div", "cell-sub", statusLine));
    els.schedulePreviewBox.appendChild(txtWrap);

    if (els.triggerEodLabel) {
      els.triggerEodLabel.textContent =
        heldCount > 0 ? `Напомнить сейчас (${heldCount} ключ.)` : "Проверить и отправить сводку";
    }
  }

  function renderNotificationsTab() {
    const { bot, settings, notifications, users, keys, ws_clients = 0 } = state.dashboard;

    const teachers = users.filter((u) => u.role === "teacher" && u.is_active);
    const boundTeachers = teachers.filter((u) => Boolean(u.telegram_id));
    const deliveredTg = notifications.filter((n) => n.delivered_telegram).length;
    const eodTime = (settings && settings.eod_reminder_time) || "19:00";

    // 1. Bot KPI Strip
    clearNode(els.botKpiStrip);
    const botStatusVal = bot.running ? "Активен" : bot.configured ? "Ошибка" : "Выключен";
    const botStatusSub = bot.running ? `@${bot.username || "bot"} · WS: ${ws_clients}` : "Проверьте TELEGRAM_BOT_TOKEN";
    const covPctKpi = teachers.length > 0 ? Math.round((boundTeachers.length / teachers.length) * 100) : 0;
    els.botKpiStrip.appendChild(
      buildKpiCard("bot_status", "Telegram-бот", botStatusVal, botStatusSub, "bot", false, () =>
        testAdminChat(els.testAdminChatBtn),
        { tone: bot.running ? "green" : "amber", pct: bot.running ? 100 : 20, idx: 0 }
      )
    );
    els.botKpiStrip.appendChild(
      buildKpiCard(
        "bot_eod",
        "Автонапоминание",
        eodTime,
        `На руках: ${keys.filter((k) => k.status !== "available").length} ключ.`,
        "calendar-clock",
        false,
        () => els.settingEodTime.focus(),
        { tone: "primary", idx: 1 }
      )
    );
    els.botKpiStrip.appendChild(
      buildKpiCard(
        "bot_cov",
        "Охват преподавателей",
        `${boundTeachers.length} / ${teachers.length}`,
        boundTeachers.length === teachers.length ? "Все подключены к боту" : "Нажмите для списка без TG",
        "user-check",
        false,
        () => {
          switchTab("users");
          setUserFilter(boundTeachers.length < teachers.length ? "unbound" : "all");
        },
        { tone: "blue", pct: covPctKpi, idx: 2 }
      )
    );
    els.botKpiStrip.appendChild(
      buildKpiCard(
        "bot_notifs",
        "Уведомления",
        notifications.length,
        `В Telegram: ${deliveredTg} · В журнале: ${notifications.length - deliveredTg}`,
        "bell",
        false,
        () => {
          state.notifDelivery = "all";
          state.notifType = "";
          els.notifTypeFilter.value = "";
          document.querySelectorAll("[data-notif-delivery]").forEach((b) => {
            b.classList.toggle("active", b.dataset.notifDelivery === "all");
          });
          renderNotificationsTab();
        },
        { tone: "amber", pct: notifications.length > 0 ? Math.round((deliveredTg / notifications.length) * 100) : 0, idx: 3 }
      )
    );

    // 2. Hero Connection Card
    els.botBeacon.classList.remove("is-online", "is-error");
    els.botHeroBadge.className = "status-tag";
    if (bot.running) {
      els.botBeacon.classList.add("is-online");
      els.botHeroTitle.textContent = "@" + (bot.username || "bot");
      els.botHeroBadge.classList.add("status-available");
      els.botHeroBadge.textContent = "Подключён";
      els.botHeroSub.textContent = `Aiogram 3 polling активен · WebSocket-клиентов: ${ws_clients}`;
      els.botCopyLinkBtn.classList.remove("hidden");
    } else if (bot.configured) {
      els.botBeacon.classList.add("is-error");
      els.botHeroTitle.textContent = "Ошибка Telegram-бота";
      els.botHeroBadge.classList.add("status-restricted");
      els.botHeroBadge.textContent = "Ошибка";
      els.botHeroSub.textContent = bot.error || "Проверьте токен TELEGRAM_BOT_TOKEN";
      els.botCopyLinkBtn.classList.add("hidden");
    } else {
      els.botHeroTitle.textContent = "Telegram-бот не настроен";
      els.botHeroBadge.classList.add("status-issued");
      els.botHeroBadge.textContent = "Локальный режим";
      els.botHeroSub.textContent = "Задайте TELEGRAM_BOT_TOKEN в переменных окружения сервера";
      els.botCopyLinkBtn.classList.add("hidden");
    }

    const covPct = teachers.length > 0 ? Math.round((boundTeachers.length / teachers.length) * 100) : 0;
    els.botCoverageText.textContent = `${boundTeachers.length} из ${teachers.length} (${covPct}%)`;
    els.botCoverageFill.style.width = covPct + "%";

    // Recipients chips (linked admins + configured admin chats)
    clearNode(els.botRecipientsList);
    const adminTgUsers = users.filter((u) => u.role === "admin" && u.is_active && u.telegram_id);
    const chatIds = ((settings && settings.admin_chat_id) || "")
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    for (const adm of adminTgUsers) {
      const chip = el("span", "target-chip");
      chip.appendChild(el("span", "target-chip-dot"));
      chip.appendChild(document.createTextNode(`${adm.full_name}${adm.telegram_username ? " (@" + adm.telegram_username + ")" : ""}`));
      els.botRecipientsList.appendChild(chip);
    }
    for (const cid of chatIds) {
      const chip = el("span", "target-chip mono");
      chip.appendChild(el("span", "target-chip-dot"));
      chip.appendChild(document.createTextNode("Чат " + cid));
      els.botRecipientsList.appendChild(chip);
    }
    if (adminTgUsers.length === 0 && chatIds.length === 0) {
      els.botRecipientsList.appendChild(
        el("span", "cell-sub", "Получатели не настроены — укажите ID админ-чата ниже или привяжите Telegram администратора.")
      );
    }

    if (document.activeElement !== els.settingAdminChat) {
      els.settingAdminChat.value = (settings && settings.admin_chat_id) || "";
    }
    if (document.activeElement !== els.settingEodTime) {
      els.settingEodTime.value = eodTime;
    }
    if (els.settingRequireReturnConfirm && document.activeElement !== els.settingRequireReturnConfirm) {
      els.settingRequireReturnConfirm.checked = (settings && settings.require_return_confirm) !== "0";
    }
    renderAdminChatChips();
    syncScheduleControls();

    // 3. Structured Notification Center
    const filtered = notifications.filter((n) => {
      if (state.notifDelivery === "tg" && !n.delivered_telegram) return false;
      if (state.notifDelivery === "local" && n.delivered_telegram) return false;
      if (state.notifType === "pickup" && n.event_type !== "pickup") return false;
      if (state.notifType === "return" && !n.event_type.startsWith("return")) return false;
      if (state.notifType === "transfer" && !n.event_type.startsWith("transfer")) return false;
      if (state.notifType === "reminder" && n.event_type !== "reminder" && n.event_type !== "test") return false;
      return true;
    });

    clearNode(els.notificationsFeed);
    if (filtered.length === 0) {
      els.notificationsEmpty.classList.remove("hidden");
      return;
    }
    els.notificationsEmpty.classList.add("hidden");

    filtered.forEach((n, idx) => {
      const { visual, kvPairs, notes } = parseAdminNotification(n);
      const card = el("div", "notif-card");
      card.style.animationDelay = Math.min(idx * 25, 180) + "ms";

      const head = el("div", "notif-card-head");
      const left = el("div", "notif-card-left");
      const iconBox = el("span", `notif-icon-badge tone-${visual.tone}`);
      iconBox.appendChild(svgIcon(visual.icon, 16));
      left.appendChild(iconBox);

      const titleWrap = el("div");
      titleWrap.appendChild(el("div", "notif-card-title", n.title || visual.label));
      titleWrap.appendChild(el("div", "notif-card-time mono", formatTs(n.created_at)));
      left.appendChild(titleWrap);
      head.appendChild(left);

      const deliveryTag = el(
        "span",
        n.delivered_telegram ? "status-tag status-available" : "status-tag",
        n.delivered_telegram ? "В Telegram" : "Журнал"
      );
      head.appendChild(deliveryTag);
      card.appendChild(head);

      if (kvPairs.length > 0) {
        const kvGrid = el("div", "notif-kv-grid");
        for (const pair of kvPairs) {
          const kv = el("div", "notif-kv");
          kv.appendChild(el("span", "notif-kv-label", pair.label));
          kv.appendChild(el("span", "notif-kv-val", pair.value));
          kvGrid.appendChild(kv);
        }
        card.appendChild(kvGrid);
      }

      if (notes.length > 0) {
        card.appendChild(el("div", "cell-sub", notes.join(" ")));
      }

      const foot = el("div", "notif-card-foot");
      foot.appendChild(el("span", "cell-sub", visual.label));
      const toggleBtn = makeButton("btn btn-ghost btn-xs", "chevron-down", "Текст в Telegram");
      const rawBox = el("div", "notif-raw-box hidden");
      renderSafeTelegramHtml(rawBox, n.html_body);

      toggleBtn.addEventListener("click", () => {
        const isOpen = !rawBox.classList.contains("hidden");
        rawBox.classList.toggle("hidden", isOpen);
        const ic = toggleBtn.querySelector(".btn-icon");
        const txt = toggleBtn.querySelector("span:last-child");
        if (ic) {
          clearNode(ic);
          ic.appendChild(svgIcon(isOpen ? "chevron-down" : "chevron-up", 13));
        }
        if (txt) txt.textContent = isOpen ? "Текст в Telegram" : "Скрыть текст";
      });
      foot.appendChild(toggleBtn);
      card.appendChild(foot);
      card.appendChild(rawBox);

      els.notificationsFeed.appendChild(card);
    });
  }

  /* Slide-Over Key Inspector Drawer */
  let drawerCloseTimer = null;
  function openKeyDrawer(keyId) {
    if (!state.dashboard) return;
    if (drawerCloseTimer) {
      clearTimeout(drawerCloseTimer);
      drawerCloseTimer = null;
    }
    state.drawerKeyId = keyId;
    renderKeyDrawer();
    els.drawerBackdrop.classList.remove("is-closing", "hidden");
  }

  function closeDrawer(immediate = false) {
    state.drawerKeyId = null;
    if (immediate || els.drawerBackdrop.classList.contains("hidden")) {
      els.drawerBackdrop.classList.remove("is-closing");
      els.drawerBackdrop.classList.add("hidden");
      return;
    }
    els.drawerBackdrop.classList.add("is-closing");
    if (drawerCloseTimer) clearTimeout(drawerCloseTimer);
    drawerCloseTimer = setTimeout(() => {
      els.drawerBackdrop.classList.add("hidden");
      els.drawerBackdrop.classList.remove("is-closing");
    }, 155);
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
    if (k.status === "issued" && Number(k.pickup_confirmed) === 0) {
      statusRow.appendChild(el("span", "status-tag status-unconfirmed", "Взятие не отмечено"));
    } else if (k.status === "issued" && k.pickup_confirmed_at) {
      statusRow.appendChild(el("span", "cell-sub mono", "Отмечено: " + formatTs(k.pickup_confirmed_at)));
    }
    if (k.issued_at) {
      statusRow.appendChild(el("span", "cell-sub mono", "Выдан: " + formatTs(k.issued_at)));
    }
    statusSec.appendChild(statusRow);

    if (k.holder_name) {
      const holderCard = el("div", "info-list");
      const pWrap = el("div", "person-cell");
      pWrap.appendChild(makeAvatar(k.holder_name));
      const pInfo = el("div");
      pInfo.appendChild(el("div", "cell-primary", k.holder_name));
      const via = k.acquired_via === "transfer" ? "Получен по передаче" : "Взят самостоятельно / выдан админом";
      const tgInfo = k.holder_username ? "@" + k.holder_username : k.holder_telegram_id ? "Telegram подключён" : "Telegram не привязан";
      pInfo.appendChild(el("div", "cell-sub", `${via} · ${tgInfo}`));
      pWrap.appendChild(pInfo);
      holderCard.appendChild(pWrap);
      if (k.pending_transfer_to_name) {
        const prefix =
          k.pending_transfer_initiated_by === "recipient"
            ? "Запрос ключа от "
            : "Ожидает подтверждения передачи → ";
        holderCard.appendChild(el("div", "cell-sub", prefix + k.pending_transfer_to_name));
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
      if (Number(k.pickup_confirmed) === 0) {
        const ackBtn = makeButton("btn btn-primary btn-sm", "check-check", "Подтвердить взятие");
        ackBtn.addEventListener("click", () => handleConfirmPickup(k.id, ackBtn));
        row.appendChild(ackBtn);
      }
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
      const list = el("div", "activity-list timeline-list");
      list.style.maxHeight = "300px";
      for (const item of keyLogs) {
        const meta = ACTION_META[item.action] || { label: item.action, icon: "activity", tone: "neutral" };
        const row = el("div", "timeline-item");
        const rail = el("div", "timeline-rail");
        const node = el("span", `timeline-node tone-${meta.tone}`);
        node.appendChild(svgIcon(meta.icon, 13));
        rail.appendChild(node);
        row.appendChild(rail);

        const body = el("div", "timeline-body");
        const top = el("div", "activity-top");
        top.appendChild(el("span", "activity-kind", meta.label));
        top.appendChild(el("span", "activity-time mono", formatTs(item.created_at)));
        body.appendChild(top);
        body.appendChild(el("div", "activity-details", item.details));
        row.appendChild(body);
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

  async function handleConfirmPickup(keyId, btn) {
    await withButtonLoading(btn, async () => {
      try {
        const res = await apiFetch(`/api/keys/${keyId}/confirm-pickup`, { method: "POST" });
        showToast(`Взятие ключа «${res.key_name}» отмечено.`);
        await loadDashboard();
      } catch (err) {
        showToast(err.message, true);
      }
    });
  }

  async function handleVerifyReturn(returnId, btn) {
    await withButtonLoading(btn, async () => {
      try {
        const res = await apiFetch(`/api/returns/${returnId}/verify`, { method: "POST" });
        showToast(`Возврат ключа «${res.key_name}» отмечен как проверенный.`);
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

  let modalCloseTimer = null;
  function showModal() {
    if (modalCloseTimer) {
      clearTimeout(modalCloseTimer);
      modalCloseTimer = null;
    }
    els.modalBackdrop.classList.remove("is-closing", "hidden");
  }

  function closeModal(immediate = false) {
    els.modalError.classList.add("hidden");
    state.modalMode = null;
    state.modalTargetId = null;
    state.confirmCallback = null;
    if (immediate || els.modalBackdrop.classList.contains("hidden")) {
      els.modalBackdrop.classList.remove("is-closing");
      els.modalBackdrop.classList.add("hidden");
      els.modalSubmit.textContent = "Сохранить";
      els.modalSubmit.className = "btn btn-primary";
      return;
    }
    els.modalBackdrop.classList.add("is-closing");
    if (modalCloseTimer) clearTimeout(modalCloseTimer);
    modalCloseTimer = setTimeout(() => {
      els.modalBackdrop.classList.add("hidden");
      els.modalBackdrop.classList.remove("is-closing");
      els.modalSubmit.textContent = "Сохранить";
      els.modalSubmit.className = "btn btn-primary";
    }, 145);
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
    showModal();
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
    const sortedTeachers = [...activeTeachers].sort((a, b) => {
      const tgDiff = (b.telegram_id ? 1 : 0) - (a.telegram_id ? 1 : 0);
      if (tgDiff !== 0) return tgDiff;
      return Number(a.held_keys_count || 0) - Number(b.held_keys_count || 0) || a.full_name.localeCompare(b.full_name, "ru");
    });
    for (const u of sortedTeachers) {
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
        "Администратор может выдать любой ключ (включая спецкомнаты) любому преподавателю. После выдачи сотрудник получит уведомление в боте; передать спецключ он сможет только коллеге с допуском или вернуть админу."
      )
    );

    els.modalError.classList.add("hidden");
    showModal();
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
    showModal();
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
    showModal();
    nameInput.focus();
  }

  function switchTab(tab) {
    state.activeTab = tab;
    try {
      localStorage.setItem("rf_tab", tab);
    } catch (_err) {}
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
    const [crumb, cta, iconName] = meta[tab] || meta.keys;
    if (els.breadcrumb) els.breadcrumb.textContent = crumb;
    if (els.primaryBtnLabel) els.primaryBtnLabel.textContent = cta;
    const btnIconSlot = els.primaryBtn ? els.primaryBtn.querySelector(".btn-icon") : null;
    if (btnIconSlot) {
      clearNode(btnIconSlot);
      btnIconSlot.dataset.icon = iconName;
      btnIconSlot.appendChild(svgIcon(iconName, 15));
    }
    if (els.sidebar) els.sidebar.classList.remove("open");

    if (state.token && !state.dashboard) {
      loadDashboard();
    } else if (tab === "audit" && state.dashboard) {
      renderAuditTab();
    }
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
      try {
        localStorage.setItem("rf_key_view", state.keyView);
      } catch (_err) {}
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

  els.keysSort.addEventListener("change", () => {
    state.keySort = els.keysSort.value;
    renderKeysTab();
  });

  els.confirmAllReturnsBtn.addEventListener("click", async () => {
    if (!state.dashboard || !state.dashboard.pending_returns.length) return;
    const list = [...state.dashboard.pending_returns];
    await withButtonLoading(els.confirmAllReturnsBtn, async () => {
      let okCount = 0;
      for (const rr of list) {
        try {
          await apiFetch(`/api/returns/${rr.id}/confirm`, { method: "POST" });
          okCount += 1;
        } catch (_err) {}
      }
      showToast(`Подтверждено возвратов: ${okCount} из ${list.length}.`);
      await loadDashboard();
    });
  });

  els.usersSearch.addEventListener("input", () => {
    state.userSearch = els.usersSearch.value;
    renderUsersTab();
  });

  document.querySelectorAll("[data-audit-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.auditMode = btn.dataset.auditMode || "cycles";
      document.querySelectorAll("[data-audit-mode]").forEach((b) => {
        b.classList.toggle("active", b.dataset.auditMode === state.auditMode);
      });
      renderAuditTab();
    });
  });

  document.querySelectorAll("[data-audit-period]").forEach((btn) => {
    btn.addEventListener("click", () => setAuditPeriod(btn.dataset.auditPeriod || ""));
  });

  if (els.auditSearch) {
    els.auditSearch.addEventListener("input", () => {
      state.auditSearch = els.auditSearch.value;
      renderAuditTab();
    });
  }

  if (els.auditPersonFilter) {
    els.auditPersonFilter.addEventListener("change", () => {
      state.auditPerson = els.auditPersonFilter.value;
      renderAuditTab();
    });
  }

  if (els.auditKeyFilter) {
    els.auditKeyFilter.addEventListener("change", () => {
      state.auditKey = els.auditKeyFilter.value;
      renderAuditTab();
    });
  }

  if (els.auditCycleFilter) {
    els.auditCycleFilter.addEventListener("change", () => {
      state.auditCycleStatus = els.auditCycleFilter.value;
      renderAuditTab();
    });
  }

  if (els.auditActionFilter) {
    els.auditActionFilter.addEventListener("change", () => {
      state.auditAction = els.auditActionFilter.value;
      renderAuditTab();
    });
  }

  if (els.auditExpandAllBtn) {
    els.auditExpandAllBtn.addEventListener("click", () => {
      if (!state.dashboard) return;
      const visible = getFilteredAuditCycles(state.dashboard.audit_cycles || []);
      if (visible.length === 0) return;
      const allExpanded = visible.every((c) => state.expandedCycles.has(c.cycle_id));
      if (allExpanded) {
        for (const c of visible) state.expandedCycles.delete(c.cycle_id);
      } else {
        for (const c of visible) state.expandedCycles.add(c.cycle_id);
      }
      renderAuditTab();
    });
  }

  if (els.auditResetBtn) {
    els.auditResetBtn.addEventListener("click", resetAuditFilters);
  }

  if (els.keysResetBtn) {
    els.keysResetBtn.addEventListener("click", () => {
      state.keySearch = "";
      state.keySort = "default";
      if (els.keysSearch) els.keysSearch.value = "";
      if (els.keysSort) els.keysSort.value = "default";
      setKeyFilter("all");
    });
  }

  if (els.usersResetBtn) {
    els.usersResetBtn.addEventListener("click", () => {
      state.userSearch = "";
      if (els.usersSearch) els.usersSearch.value = "";
      setUserFilter("all");
    });
  }

  if (els.notifResetBtn) {
    els.notifResetBtn.addEventListener("click", () => {
      state.notifDelivery = "all";
      state.notifType = "";
      if (els.notifTypeFilter) els.notifTypeFilter.value = "";
      document.querySelectorAll("[data-notif-delivery]").forEach((b) => {
        b.classList.toggle("active", b.dataset.notifDelivery === "all");
      });
      renderNotificationsTab();
    });
  }

  document.querySelectorAll("[data-notif-delivery]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.notifDelivery = btn.dataset.notifDelivery;
      document.querySelectorAll("[data-notif-delivery]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderNotificationsTab();
    });
  });

  els.notifTypeFilter.addEventListener("change", () => {
    state.notifType = els.notifTypeFilter.value;
    renderNotificationsTab();
  });

  document.querySelectorAll("[data-eod-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      els.settingEodTime.value = btn.dataset.eodPreset;
      syncScheduleControls();
    });
  });

  els.settingEodTime.addEventListener("input", syncScheduleControls);
  els.settingAdminChat.addEventListener("input", renderAdminChatChips);

  els.copyMyidBtn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText("/myid");
      showToast("Команда «/myid» скопирована. Отправьте её в чат с ботом.");
    } catch (_err) {
      showToast("Команда: /myid");
    }
  });

  els.botCopyLinkBtn.addEventListener("click", async () => {
    const uname = state.dashboard && state.dashboard.bot && state.dashboard.bot.username;
    if (!uname) return;
    const url = `https://t.me/${uname}`;
    try {
      await navigator.clipboard.writeText(url);
      showToast(`Ссылка ${url} скопирована.`);
    } catch (_err) {
      showToast(url);
    }
  });

  async function downloadCsv(btn) {
    await withButtonLoading(btn, async () => {
      try {
        const mode = state.auditMode === "events" ? "events" : "cycles";
        const qs = new URLSearchParams({ mode });
        if (state.auditSearch.trim()) qs.set("search", state.auditSearch.trim());
        if (state.auditCycleStatus) qs.set("status", state.auditCycleStatus);
        if (state.auditPerson) qs.set("person", state.auditPerson);
        if (state.auditKey) qs.set("key", state.auditKey);
        if (state.auditPeriod) qs.set("period", state.auditPeriod);
        if (state.auditAction) qs.set("action", state.auditAction);
        const resp = await fetch(`/api/audit/csv?${qs.toString()}`, {
          headers: { Authorization: "Bearer " + state.token },
        });
        if (!resp.ok) throw new Error("Не удалось скачать отчёт.");
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = mode === "events" ? "roomflow_audit_events.csv" : "roomflow_history_cycles.csv";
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

  if (els.downloadCsvBtn) {
    els.downloadCsvBtn.addEventListener("click", () => downloadCsv(els.downloadCsvBtn));
  }
  if (els.triggerEodBtn) {
    els.triggerEodBtn.addEventListener("click", () => triggerEod(els.triggerEodBtn));
  }
  if (els.testAdminChatBtn) {
    els.testAdminChatBtn.addEventListener("click", () => testAdminChat(els.testAdminChatBtn));
  }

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
            require_return_confirm: els.settingRequireReturnConfirm ? Boolean(els.settingRequireReturnConfirm.checked) : true,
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
