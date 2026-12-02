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
    pollTimer: null,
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
    primaryBtn: document.getElementById("primary-action-btn"),
    navReturnsCount: document.getElementById("nav-returns-count"),
    botSummary: document.getElementById("bot-connection-summary"),
    toast: document.getElementById("toast-banner"),
    kpiStrip: document.getElementById("keys-kpi-strip"),
    pendingReturnsSection: document.getElementById("pending-returns-section"),
    pendingReturnsTbody: document.getElementById("pending-returns-tbody"),
    keysTbody: document.getElementById("keys-tbody"),
    keysEmpty: document.getElementById("keys-empty"),
    keysSearch: document.getElementById("keys-search"),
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
    triggerEodBtn: document.getElementById("trigger-eod-btn"),
    notificationsFeed: document.getElementById("notifications-feed"),
    modalBackdrop: document.getElementById("modal-backdrop"),
    modalTitle: document.getElementById("modal-title"),
    modalForm: document.getElementById("modal-form"),
    modalFields: document.getElementById("modal-fields"),
    modalError: document.getElementById("modal-error"),
    modalClose: document.getElementById("modal-close"),
    modalCancel: document.getElementById("modal-cancel"),
  };

  let authNeedsSetup = false;

  function showToast(message, isError = false) {
    els.toast.textContent = message;
    els.toast.className = "toast " + (isError ? "toast-error" : "toast-ok");
    setTimeout(() => {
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
          "Задайте пароль администратора для защиты веб-панели (или укажите ADMIN_PASSCODE в переменных окружения).";
        els.authLabel.textContent = "Новый пароль (минимум 4 символа)";
        els.authSubmit.textContent = "Создать пароль и войти";
      } else {
        els.authTitle.textContent = "Вход в панель администратора";
        els.authSubtitle.textContent = "Управление ключами, подтверждение возвратов и контроль доступа.";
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
    if (state.pollTimer) clearInterval(state.pollTimer);
    state.pollTimer = setInterval(loadDashboard, 5000);
  }

  function logout() {
    state.token = null;
    if (state.pollTimer) {
      clearInterval(state.pollTimer);
      state.pollTimer = null;
    }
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
      els.botSummary.textContent = "Telegram-бот: ошибка запуска";
    } else {
      els.botSummary.textContent = "Telegram-бот: токен не задан";
    }

    renderKeysTab();
    renderUsersTab();
    renderAuditTab();
    renderNotificationsTab();
  }

  function renderKeysTab() {
    const { keys, pending_returns } = state.dashboard;
    const total = keys.length;
    const avail = keys.filter((k) => k.status === "available").length;
    const issued = keys.filter((k) => k.status === "issued").length;
    const pend = keys.filter((k) => k.status === "pending_return").length;

    clearNode(els.kpiStrip);
    const metrics = [
      ["Всего ключей", total],
      ["Доступно", avail],
      ["Выдано преподавателям", issued],
      ["Ожидают подтверждения возврата", pend],
    ];
    for (const [label, val] of metrics) {
      const card = el("div", "kpi-card");
      card.appendChild(el("div", "kpi-label", label));
      card.appendChild(el("div", "kpi-value", val));
      els.kpiStrip.appendChild(card);
    }

    // Pending returns table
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
      return;
    }
    els.keysEmpty.classList.add("hidden");

    for (const k of filtered) {
      const tr = el("tr");

      const tdName = el("td");
      tdName.appendChild(el("span", "cell-primary mono", k.name));
      tr.appendChild(tdName);

      const tdAccess = el("td");
      tdAccess.textContent = k.access_level === "restricted" ? "Спецдоступ" : "Обычный";
      tr.appendChild(tdAccess);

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
        if (k.pending_transfer_to_name) {
          tdHolder.appendChild(el("div", "cell-sub", "Передача → " + k.pending_transfer_to_name));
        }
      } else {
        tdHolder.textContent = "—";
      }
      tr.appendChild(tdHolder);

      tr.appendChild(el("td", "mono", formatTs(k.issued_at)));

      const tdActions = el("td", "col-right");
      const wrap = el("div", "row-actions");

      if (k.status === "pending_return" && k.pending_return_id) {
        const confirmBtn = el("button", "btn btn-primary btn-sm", "Принять");
        confirmBtn.type = "button";
        confirmBtn.addEventListener("click", () => handleReturnAction(k.pending_return_id, true));
        wrap.appendChild(confirmBtn);
      } else if (k.status === "issued") {
        const forceBtn = el("button", "btn btn-secondary btn-sm", "Закрыть выдачу");
        forceBtn.type = "button";
        forceBtn.addEventListener("click", () => handleForceReturn(k.id, k.name));
        wrap.appendChild(forceBtn);
      }

      const editBtn = el("button", "btn btn-ghost btn-sm", "Изменить");
      editBtn.type = "button";
      editBtn.addEventListener("click", () => openKeyModal(k));
      wrap.appendChild(editBtn);

      if (k.status === "available") {
        const delBtn = el("button", "btn btn-danger btn-sm", "Удалить");
        delBtn.type = "button";
        delBtn.addEventListener("click", () => handleDeleteKey(k.id, k.name));
        wrap.appendChild(delBtn);
      }

      tdActions.appendChild(wrap);
      tr.appendChild(tdActions);
      els.keysTbody.appendChild(tr);
    }
  }

  function renderUsersTab() {
    const users = state.dashboard.users;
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
        tdTg.appendChild(el("div", "mono", String(u.telegram_id)));
      } else {
        tdTg.appendChild(el("div", "cell-sub", "Не привязан"));
      }
      if (u.telegram_username) {
        tdTg.appendChild(el("div", "cell-sub mono", "@" + u.telegram_username));
      }
      tr.appendChild(tdTg);

      tr.appendChild(el("td", "mono", u.bind_code || "—"));

      const tdRole = el("td");
      tdRole.appendChild(
        el("span", u.role === "admin" ? "status-tag status-pending" : "status-tag status-available", u.role === "admin" ? "Администратор" : "Преподаватель")
      );
      tr.appendChild(tdRole);

      tr.appendChild(el("td", "", u.can_access_restricted || u.role === "admin" ? "Разрешён" : "Нет"));

      const tdKey = el("td", "mono", u.held_key_name || "—");
      tr.appendChild(tdKey);

      const tdAct = el("td", "col-right");
      const editBtn = el("button", "btn btn-secondary btn-sm", "Настроить");
      editBtn.type = "button";
      editBtn.addEventListener("click", () => openUserModal(u));
      tdAct.appendChild(editBtn);
      tr.appendChild(tdAct);

      els.usersTbody.appendChild(tr);
    }
  }

  const ACTION_LABELS = {
    pickup: "Выдача",
    transfer_request: "Запрос передачи",
    transfer_accept: "Передача подтверждена",
    transfer_decline: "Передача отклонена",
    transfer_cancel: "Передача отменена",
    return_request: "Запрос возврата",
    return_confirm: "Возврат подтверждён",
    return_reject: "Возврат отклонён",
    admin_force_return: "Закрыто админом",
    reminder: "Напоминание",
  };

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
    // Convert Telegram HTML tags (<b>, <code>, <i>) cleanly without unsafe raw HTML injection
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
    const { bot, settings, notifications } = state.dashboard;

    clearNode(els.botStatusBox);
    const statusLine = el("div");
    if (bot.running) {
      statusLine.textContent = "Статус поллинга Aiogram 3: подключён (@" + (bot.username || "bot") + ")";
    } else if (bot.configured) {
      statusLine.textContent = "Статус поллинга Aiogram 3: ошибка (" + (bot.error || "проверьте токен") + ")";
    } else {
      statusLine.textContent =
        "Статус поллинга Aiogram 3: токен TELEGRAM_BOT_TOKEN не задан в переменных окружения сервера.";
    }
    els.botStatusBox.appendChild(statusLine);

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
      meta.appendChild(el("span", "", n.title));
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

  async function handleReturnAction(returnId, confirm) {
    try {
      const url = confirm ? `/api/returns/${returnId}/confirm` : `/api/returns/${returnId}/reject`;
      const res = await apiFetch(url, { method: "POST" });
      showToast((confirm ? "Возврат подтверждён: " : "Возврат отклонён: ") + res.key_name);
      await loadDashboard();
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function handleForceReturn(keyId, keyName) {
    try {
      await apiFetch(`/api/keys/${keyId}/force-return`, { method: "POST" });
      showToast("Выдача ключа «" + keyName + "» закрыта администратором.");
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

  function openKeyModal(existing) {
    state.modalMode = existing ? "edit_key" : "create_key";
    state.modalTargetId = existing ? existing.id : null;
    els.modalTitle.textContent = existing ? "Редактировать ключ" : "Добавить ключ";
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
    const rT = el("option", "", "Преподаватель");
    rT.value = "teacher";
    const rA = el("option", "", "Администратор (видит статус всех ключей и подтверждает возвраты)");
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
      keys: ["RoomFlow / Ключи и возвраты", "+ Добавить ключ"],
      users: ["RoomFlow / Преподаватели и права", "+ Добавить преподавателя"],
      audit: ["RoomFlow / История и отчёты", "Скачать CSV"],
      notifications: ["RoomFlow / Уведомления и бот", "Напомнить о возврате"],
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

  els.downloadCsvBtn.addEventListener("click", downloadCsv);
  els.triggerEodBtn.addEventListener("click", triggerEod);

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
      if (state.modalMode === "create_key" || state.modalMode === "edit_key") {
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
