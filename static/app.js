(function () {
  "use strict";

  const state = {
    token: null,
    activeTab: "keys",
    keyFilter: "all",
    keySearch: "",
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
    modalMode: null,
    modalTargetId: null,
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
    logoutBtn: document.getElementById("logout-btn"),
    breadcrumb: document.getElementById("topbar-breadcrumb"),
    wsIndicator: document.getElementById("ws-status-indicator"),
    wsStatusText: document.getElementById("ws-status-text"),
    quickIssueBtn: document.getElementById("quick-issue-btn"),
    primaryBtn: document.getElementById("primary-action-btn"),
    navReturnsCount: document.getElementById("nav-returns-count"),
    botSummary: document.getElementById("bot-connection-summary"),
    toast: document.getElementById("toast-banner"),
    kpiStrip: document.getElementById("keys-kpi-strip"),
    pendingReturnsSection: document.getElementById("pending-returns-section"),
    pendingReturnsTbody: document.getElementById("pending-returns-tbody"),
    pendingTransfersSection: document.getElementById("pending-transfers-section"),
    pendingTransfersTbody: document.getElementById("pending-transfers-tbody"),
    keysTbody: document.getElementById("keys-tbody"),
    keysEmpty: document.getElementById("keys-empty"),
    keysSearch: document.getElementById("keys-search"),
    liveActivityList: document.getElementById("live-activity-list"),
    feedToAuditBtn: document.getElementById("feed-to-audit-btn"),
    usersTbody: document.getElementById("users-tbody"),
    usersSearch: document.getElementById("users-search"),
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

  function showToast(message, isError = false) {
    els.toast.textContent = message;
    els.toast.className = "toast " + (isError ? "toast-error" : "toast-ok");
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      els.toast.classList.add("hidden");
    }, 4500);
  }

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
    setWsUi(false, "Подключение...");

    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${proto}//${window.location.host}/ws?token=${encodeURIComponent(state.token)}`;
    const ws = new WebSocket(wsUrl);
    state.ws = ws;

    ws.onopen = () => {
      state.wsRetryDelay = 1500;
      setWsUi(true, "Live · синхронизация");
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
      setWsUi(false, "Переподключение...");
      state.wsReconnectTimer = setTimeout(() => {
        state.wsRetryDelay = Math.min(5000, state.wsRetryDelay + 1000);
        connectWebSocket();
      }, state.wsRetryDelay);
    };

    ws.onerror = () => {
      setWsUi(false, "Переподключение...");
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
        els.authSubtitle.textContent = "Управление ключами, подтверждение возвратов и взаимодействие с ботом.";
        els.authLabel.textContent = "Пароль администратора";
        els.authSubmit.textContent = "Войти";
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
  };

  function renderKeysTab() {
    const { keys, pending_returns, pending_transfers = [], audit_logs } = state.dashboard;
    const total = keys.length;
    const avail = keys.filter((k) => k.status === "available").length;
    const issued = keys.filter((k) => k.status === "issued").length;
    const pend = keys.filter((k) => k.status === "pending_return").length;

    clearNode(els.kpiStrip);
    const metrics = [
      ["Всего ключей", total],
      ["Доступно", avail],
      ["На руках у преподавателей", issued],
      ["Заявок на возврат", pend],
    ];
    for (const [label, val] of metrics) {
      const card = el("div", "kpi-card");
      card.appendChild(el("div", "kpi-label", label));
      card.appendChild(el("div", "kpi-value", val));
      els.kpiStrip.appendChild(card);
    }

    // Pending returns
    clearNode(els.pendingReturnsTbody);
    if (pending_returns.length > 0) {
      els.pendingReturnsSection.classList.remove("hidden");
      for (const rr of pending_returns) {
        const tr = el("tr");
        const tdKey = el("td");
        tdKey.appendChild(el("span", "cell-primary mono", rr.key_name));
        tr.appendChild(tdKey);

        const tdUser = el("td");
        tdUser.appendChild(el("div", "cell-primary", rr.holder_name));
        if (rr.holder_username) {
          tdUser.appendChild(el("div", "cell-sub mono", "@" + rr.holder_username));
        }
        tr.appendChild(tdUser);

        tr.appendChild(el("td", "mono", formatTs(rr.created_at)));

        const tdAct = el("td", "col-right");
        const wrap = el("div", "row-actions");
        const btnConfirm = el("button", "btn btn-primary btn-sm", "Подтвердить возврат");
        btnConfirm.type = "button";
        btnConfirm.addEventListener("click", () => handleReturnAction(rr.id, true));

        const btnReject = el("button", "btn btn-danger btn-sm", "Отклонить");
        btnReject.type = "button";
        btnReject.addEventListener("click", () => handleReturnAction(rr.id, false));

        wrap.appendChild(btnConfirm);
        wrap.appendChild(btnReject);
        tdAct.appendChild(wrap);
        tr.appendChild(tdAct);
        els.pendingReturnsTbody.appendChild(tr);
      }
    } else {
      els.pendingReturnsSection.classList.add("hidden");
    }

    // Active transfers (A -> B awaiting confirmation in Telegram)
    clearNode(els.pendingTransfersTbody);
    if (pending_transfers.length > 0) {
      els.pendingTransfersSection.classList.remove("hidden");
      for (const tx of pending_transfers) {
        const tr = el("tr");
        const tdKey = el("td");
        tdKey.appendChild(el("span", "cell-primary mono", tx.key_name));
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
        const cancelBtn = el("button", "btn btn-secondary btn-sm", "Отменить передачу");
        cancelBtn.type = "button";
        cancelBtn.addEventListener("click", () => handleCancelTransfer(tx.id, tx.key_name));
        tdAct.appendChild(cancelBtn);
        tr.appendChild(tdAct);
        els.pendingTransfersTbody.appendChild(tr);
      }
    } else {
      els.pendingTransfersSection.classList.add("hidden");
    }

    // All keys table
    const query = state.keySearch.trim().toLowerCase();
    const filtered = keys.filter((k) => {
      if (state.keyFilter !== "all" && k.status !== state.keyFilter) return false;
      if (!query) return true;
      return (
        k.name.toLowerCase().includes(query) ||
        (k.holder_name && k.holder_name.toLowerCase().includes(query))
      );
    });

    clearNode(els.keysTbody);
    if (filtered.length === 0) {
      els.keysEmpty.classList.remove("hidden");
    } else {
      els.keysEmpty.classList.add("hidden");
      for (const k of filtered) {
        const tr = el("tr");
        if (state.flashKeyName && state.flashKeyName === k.name) {
          tr.classList.add("row-flash");
        }

        const tdName = el("td");
        tdName.appendChild(el("div", "cell-primary mono", k.name));
        if (k.access_level === "restricted") {
          tdName.appendChild(el("div", "cell-sub", "Спецдоступ"));
        }
        tr.appendChild(tdName);

        const tdStatus = el("td");
        if (k.status === "available") {
          tdStatus.appendChild(el("span", "status-tag status-available", "Доступно"));
        } else if (k.status === "pending_return") {
          tdStatus.appendChild(el("span", "status-tag status-pending", "Ожидает возврата"));
        } else {
          tdStatus.appendChild(el("span", "status-tag status-issued", "Выдано"));
        }
        tr.appendChild(tdStatus);

        const tdHolder = el("td");
        if (k.holder_name) {
          tdHolder.appendChild(el("div", "cell-primary", k.holder_name));
          const via = k.acquired_via === "transfer" ? "по передаче" : "взял сам";
          const tgNote = k.holder_telegram_id ? (k.holder_username ? "@" + k.holder_username : "Telegram привязан") : "без Telegram";
          tdHolder.appendChild(el("div", "cell-sub", `${via} · ${tgNote}`));
          if (k.pending_transfer_to_name) {
            tdHolder.appendChild(el("div", "cell-sub", "Передаётся → " + k.pending_transfer_to_name));
          }
        } else {
          tdHolder.textContent = "—";
        }
        tr.appendChild(tdHolder);

        tr.appendChild(el("td", "mono", formatTs(k.issued_at)));

        const tdActions = el("td", "col-right");
        const wrap = el("div", "row-actions");

        if (k.status === "available") {
          const issueBtn = el("button", "btn btn-primary btn-sm", "Выдать");
          issueBtn.type = "button";
          issueBtn.addEventListener("click", () => openIssueModal(k.id, null));
          wrap.appendChild(issueBtn);
        } else if (k.status === "pending_return" && k.pending_return_id) {
          const confirmBtn = el("button", "btn btn-primary btn-sm", "Принять");
          confirmBtn.type = "button";
          confirmBtn.addEventListener("click", () => handleReturnAction(k.pending_return_id, true));
          wrap.appendChild(confirmBtn);

          const rejBtn = el("button", "btn btn-danger btn-sm", "Откл.");
          rejBtn.type = "button";
          rejBtn.addEventListener("click", () => handleReturnAction(k.pending_return_id, false));
          wrap.appendChild(rejBtn);
        } else if (k.status === "issued") {
          const remindBtn = el("button", "btn btn-secondary btn-sm", "Напомнить");
          remindBtn.type = "button";
          remindBtn.title = "Отправить напоминание держателю в Telegram";
          remindBtn.addEventListener("click", () => handleRemindKey(k.id));
          wrap.appendChild(remindBtn);

          const forceBtn = el("button", "btn btn-secondary btn-sm", "Закрыть");
          forceBtn.type = "button";
          forceBtn.title = "Принудительно вернуть ключ в базу";
          forceBtn.addEventListener("click", () => handleForceReturn(k.id, k.name));
          wrap.appendChild(forceBtn);
        }

        const editBtn = el("button", "btn btn-ghost btn-sm", "Изм.");
        editBtn.type = "button";
        editBtn.addEventListener("click", () => openKeyModal(k));
        wrap.appendChild(editBtn);

        if (k.status === "available") {
          const delBtn = el("button", "btn btn-danger btn-sm", "Удал.");
          delBtn.type = "button";
          delBtn.addEventListener("click", () => handleDeleteKey(k.id, k.name));
          wrap.appendChild(delBtn);
        }

        tdActions.appendChild(wrap);
        tr.appendChild(tdActions);
        els.keysTbody.appendChild(tr);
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

  function renderUsersTab() {
    const { users, bot } = state.dashboard;
    const botUsername = bot && bot.running && bot.username ? bot.username : null;
    const query = state.userSearch.trim().toLowerCase();
    const filtered = users.filter((u) => {
      if (!query) return true;
      return (
        u.full_name.toLowerCase().includes(query) ||
        (u.department && u.department.toLowerCase().includes(query)) ||
        (u.telegram_username && u.telegram_username.toLowerCase().includes(query))
      );
    });

    clearNode(els.usersTbody);
    for (const u of filtered) {
      const tr = el("tr");

      const tdName = el("td");
      tdName.appendChild(el("div", "cell-primary", u.full_name));
      const meta = [u.department || "Без кафедры", u.is_active ? "Активен" : "Отключён"].join(" · ");
      tdName.appendChild(el("div", "cell-sub", meta));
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
        const copyBtn = el("button", "btn btn-secondary btn-xs", "Копировать /start");
        copyBtn.type = "button";
        copyBtn.addEventListener("click", () => copyBindCommand(u.bind_code));
        bindActions.appendChild(copyBtn);

        if (botUsername && !u.telegram_id && u.role === "teacher") {
          const tgLink = el("a", "btn btn-ghost btn-xs", "Открыть в боте");
          tgLink.href = `https://t.me/${encodeURIComponent(botUsername)}?start=${encodeURIComponent(u.bind_code)}`;
          tgLink.target = "_blank";
          tgLink.rel = "noopener noreferrer";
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
        const remBtn = el("button", "btn btn-secondary btn-sm", "Напомнить в TG");
        remBtn.type = "button";
        remBtn.addEventListener("click", () => handleRemindUser(u.id));
        actWrap.appendChild(remBtn);
      }
      if (u.role === "teacher" && u.is_active) {
        const giveBtn = el("button", "btn btn-secondary btn-sm", "Выдать ключ");
        giveBtn.type = "button";
        giveBtn.addEventListener("click", () => openIssueModal(null, u.id));
        actWrap.appendChild(giveBtn);
      }

      const editBtn = el("button", "btn btn-ghost btn-sm", "Настроить");
      editBtn.type = "button";
      editBtn.addEventListener("click", () => openUserModal(u));
      actWrap.appendChild(editBtn);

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
    els.botStatusBox.appendChild(
      el("div", "cell-sub", `Активных WebSocket-сессий панели: ${ws_clients}`)
    );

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

  async function copyBindCommand(code) {
    const cmd = `/start ${code}`;
    try {
      await navigator.clipboard.writeText(cmd);
      showToast(`Команда «${cmd}» скопирована. Отправьте её преподавателю.`);
    } catch (_err) {
      showToast(`Команда привязки: ${cmd}`);
    }
  }

  async function handleReturnAction(returnId, confirm) {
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
  }

  async function handleForceReturn(keyId, keyName) {
    try {
      await apiFetch(`/api/keys/${keyId}/force-return`, { method: "POST" });
      showToast("Выдача ключа «" + keyName + "» закрыта, преподаватель уведомлён в Telegram.");
      await loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function handleCancelTransfer(txId, keyName) {
    try {
      await apiFetch(`/api/transfers/${txId}/cancel`, { method: "POST" });
      showToast("Передача ключа «" + keyName + "» отменена.");
      await loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function handleRemindKey(keyId) {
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
  }

  async function handleRemindUser(userId) {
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
  }

  async function handleDeleteKey(keyId, keyName) {
    try {
      await apiFetch(`/api/keys/${keyId}`, { method: "DELETE" });
      showToast("Ключ «" + keyName + "» удалён.");
      await loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function closeModal() {
    els.modalBackdrop.classList.add("hidden");
    els.modalError.classList.add("hidden");
    els.modalSubmit.textContent = "Сохранить";
    state.modalMode = null;
    state.modalTargetId = null;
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
    els.modalTitle.textContent = existing ? "Настройки преподавателя" : "Добавить преподавателя";
    els.modalSubmit.textContent = "Сохранить";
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

      const resetBtn = el("button", "btn btn-secondary btn-sm", "Сбросить привязку Telegram и обновить код");
      resetBtn.type = "button";
      resetBtn.addEventListener("click", async () => {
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
      els.modalFields.appendChild(resetBtn);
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
      panel.classList.toggle("hidden", panel.id !== "tab-" + tab);
    });

    const titles = {
      keys: ["RoomFlow / Оперативный пульт", "+ Добавить ключ"],
      users: ["RoomFlow / Преподаватели и права", "+ Добавить преподавателя"],
      audit: ["RoomFlow / История и отчёты", "Скачать CSV"],
      notifications: ["RoomFlow / Бот и уведомления", "Напомнить всем"],
    };
    const [crumb, cta] = titles[tab];
    els.breadcrumb.textContent = crumb;
    els.primaryBtn.textContent = cta;
    els.sidebar.classList.remove("open");
  }

  // Event bindings
  els.authForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.authError.classList.add("hidden");
    const password = els.authPassword.value;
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

  els.logoutBtn.addEventListener("click", logout);
  els.mobileMenuBtn.addEventListener("click", () => els.sidebar.classList.toggle("open"));

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  els.feedToAuditBtn.addEventListener("click", () => switchTab("audit"));
  els.quickIssueBtn.addEventListener("click", () => openIssueModal(null, null));

  els.primaryBtn.addEventListener("click", () => {
    if (state.activeTab === "keys") openKeyModal(null);
    else if (state.activeTab === "users") openUserModal(null);
    else if (state.activeTab === "audit") downloadCsv();
    else if (state.activeTab === "notifications") triggerEod();
  });

  document.querySelectorAll("[data-key-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.keyFilter = btn.dataset.keyFilter;
      document.querySelectorAll("[data-key-filter]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderKeysTab();
    });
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

  async function downloadCsv() {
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
  }

  async function triggerEod() {
    try {
      const res = await apiFetch("/api/reminders/trigger", { method: "POST" });
      showToast(`Проверка завершена: открытых ключей ${res.unreturned_count}, отправлено сообщений ${res.sent_dms}.`);
      await loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function testAdminChat() {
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
  }

  els.downloadCsvBtn.addEventListener("click", downloadCsv);
  els.triggerEodBtn.addEventListener("click", triggerEod);
  els.testAdminChatBtn.addEventListener("click", testAdminChat);

  els.settingsForm.addEventListener("submit", async (e) => {
    e.preventDefault();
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

  els.modalClose.addEventListener("click", closeModal);
  els.modalCancel.addEventListener("click", closeModal);
  els.modalBackdrop.addEventListener("click", (e) => {
    if (e.target === els.modalBackdrop) closeModal();
  });

  els.modalForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.modalError.classList.add("hidden");
    const fd = new FormData(els.modalForm);

    try {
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
          showToast("Преподаватель добавлен.");
        } else {
          await apiFetch(`/api/users/${state.modalTargetId}`, { method: "PUT", body: JSON.stringify(body) });
          showToast("Данные преподавателя обновлены.");
        }
      }
      closeModal();
      await loadDashboard();
    } catch (err) {
      els.modalError.textContent = err.message;
      els.modalError.classList.remove("hidden");
    }
  });

  checkAuthStatus();
})();
