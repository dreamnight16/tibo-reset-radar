/* DNDL 4.0 runtime — progressive enhancement only. Every page works without it. */
(function () {
  "use strict";

  const qs = (sel, root = document) => root.querySelector(sel);
  const qsa = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  /* Toasts ---------------------------------------------------------------- */
  function toastRegion() {
    let region = document.getElementById("dndl-toasts");
    if (!region) {
      region = document.createElement("div");
      region.id = "dndl-toasts";
      region.className = "dndl-toasts";
      region.setAttribute("role", "status");
      region.setAttribute("aria-live", "polite");
      document.body.appendChild(region);
    }
    return region;
  }
  function toast({ title, message = "", type = "" } = {}) {
    const item = document.createElement("div");
    item.className = "dndl-toast" + (type ? " dndl-toast--" + type : "");
    const body = document.createElement("div");
    if (title) {
      const strong = document.createElement("strong");
      strong.textContent = title;
      body.appendChild(strong);
    }
    if (message) {
      const span = document.createElement("span");
      span.textContent = message;
      body.appendChild(span);
    }
    item.appendChild(body);
    toastRegion().appendChild(item);
    const ttl = type === "error" ? 5200 : 3200;
    window.setTimeout(() => item.remove(), ttl);
  }

  /* Dialogs & drawers ----------------------------------------------------- */
  function openDialog(target, opener) {
    const dialog = typeof target === "string" ? qs(target) : target;
    if (dialog && typeof dialog.showModal === "function" && !dialog.open) {
      dialog._returnTo = opener || document.activeElement;
      dialog.showModal();
    }
  }
  function closeDialog(target) {
    const dialog = typeof target === "string" ? qs(target) : target;
    if (dialog && dialog.open) dialog.close();
  }
  function bindDialogs() {
    document.addEventListener("click", (event) => {
      const opener = event.target.closest("[data-dndl-dialog-open]");
      if (opener) {
        openDialog(opener.getAttribute("data-dndl-dialog-open"), opener);
        return;
      }
      const closer = event.target.closest("[data-dndl-dialog-close]");
      if (closer) {
        const dialog = closer.closest("dialog");
        if (dialog) closeDialog(dialog);
      }
    });
    qsa("dialog.dndl-dialog, dialog.dndl-drawer").forEach((dialog) => {
      dialog.addEventListener("click", (event) => {
        if (event.target === dialog) closeDialog(dialog);
      });
      dialog.addEventListener("close", () => {
        const returnTo = dialog._returnTo || (dialog.getAttribute("data-return") && qs(dialog.getAttribute("data-return")));
        if (returnTo && typeof returnTo.focus === "function" && document.contains(returnTo)) returnTo.focus();
      });
      qsa("a[href]", dialog).forEach((a) => {
        a.addEventListener("click", () => closeDialog(dialog));
      });
    });
    qsa("[data-dndl-drawer-open]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const dialog = qs(btn.getAttribute("data-dndl-drawer-open"));
        if (dialog) openDialog(dialog, btn);
      });
    });
  }

  /* Menus ----------------------------------------------------------------- */
  function closeMenus(except) {
    qsa("[data-dndl-menu]").forEach((menu) => {
      if (menu !== except) {
        menu.hidden = true;
        const toggle = qs('[data-dndl-menu-toggle="' + menu.id + '"]');
        if (toggle) toggle.setAttribute("aria-expanded", "false");
      }
    });
  }
  function bindMenus() {
    qsa("[data-dndl-menu-toggle]").forEach((toggle) => {
      const menu = document.getElementById(toggle.getAttribute("data-dndl-menu-toggle"));
      if (!menu) return;
      toggle.setAttribute("aria-controls", menu.id);
      toggle.setAttribute("aria-expanded", "false");
      menu.hidden = true;
      toggle.addEventListener("click", (event) => {
        event.stopPropagation();
        const willOpen = menu.hidden;
        closeMenus(menu);
        menu.hidden = !willOpen;
        toggle.setAttribute("aria-expanded", String(willOpen));
        if (willOpen) {
          const first = menu.querySelector(".dndl-menu__item");
          if (first) first.focus();
        }
      });
      menu.addEventListener("keydown", (event) => {
        const items = qsa(".dndl-menu__item", menu);
        const index = items.indexOf(document.activeElement);
        if (event.key === "ArrowDown") {
          event.preventDefault();
          items[(index + 1) % items.length]?.focus();
        } else if (event.key === "ArrowUp") {
          event.preventDefault();
          items[(index - 1 + items.length) % items.length]?.focus();
        } else if (event.key === "Escape") {
          event.preventDefault();
          menu.hidden = true;
          toggle.setAttribute("aria-expanded", "false");
          toggle.focus();
        }
      });
      menu.addEventListener("click", (event) => {
        if (event.target.closest(".dndl-menu__item")) {
          menu.hidden = true;
          toggle.setAttribute("aria-expanded", "false");
        }
      });
    });
    document.addEventListener("click", (event) => {
      if (!event.target.closest(".dndl-menu-wrap")) closeMenus();
    });
  }

  /* Tabs ------------------------------------------------------------------ */
  function bindTabs() {
    qsa("[data-dndl-tabs]").forEach((root) => {
      const tabs = qsa('[role="tab"]', root);
      const panels = tabs.map((tab) => document.getElementById(tab.getAttribute("aria-controls"))).filter(Boolean);
      if (!tabs.length) return;
      function select(tab, focus) {
        tabs.forEach((t) => {
          const active = t === tab;
          t.setAttribute("aria-selected", String(active));
          t.tabIndex = active ? 0 : -1;
          const panel = document.getElementById(t.getAttribute("aria-controls"));
          if (panel) panel.hidden = !active;
        });
        if (focus) tab.focus();
      }
      tabs.forEach((tab, index) => {
        tab.addEventListener("click", () => select(tab, false));
        tab.addEventListener("keydown", (event) => {
          let next = null;
          if (event.key === "ArrowRight") next = tabs[(index + 1) % tabs.length];
          else if (event.key === "ArrowLeft") next = tabs[(index - 1 + tabs.length) % tabs.length];
          else if (event.key === "Home") next = tabs[0];
          else if (event.key === "End") next = tabs[tabs.length - 1];
          if (next) {
            event.preventDefault();
            select(next, true);
          }
        });
      });
      const initial = tabs.find((t) => t.getAttribute("aria-selected") === "true") || tabs[0];
      panels.forEach((p) => (p.hidden = p.id !== initial.getAttribute("aria-controls")));
      select(initial, false);
    });
  }

  /* Segmented controls ---------------------------------------------------- */
  function bindSegments() {
    qsa("[data-dndl-seg]").forEach((root) => {
      const buttons = qsa("button", root);
      buttons.forEach((button) => {
        button.addEventListener("click", () => {
          buttons.forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
          root.dispatchEvent(new CustomEvent("dndl:segment", { bubbles: true, detail: { value: button.dataset.value || button.textContent.trim() } }));
        });
      });
    });
  }

  /* Copy ------------------------------------------------------------------ */
  async function copyText(text) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch (_) { /* fall through to legacy path */ }
    const helper = document.createElement("textarea");
    helper.value = text;
    helper.setAttribute("readonly", "");
    helper.style.position = "fixed";
    helper.style.opacity = "0";
    document.body.appendChild(helper);
    helper.select();
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (_) { ok = false; }
    helper.remove();
    return ok;
  }
  function bindCopy() {
    document.addEventListener("click", async (event) => {
      const button = event.target.closest("[data-dndl-copy]");
      if (!button) return;
      const selector = button.getAttribute("data-dndl-copy");
      const source = selector ? qs(selector) : null;
      const text = source ? source.textContent : button.getAttribute("data-copy-text") || "";
      const ok = await copyText(text);
      const label = button.getAttribute("data-copy-label") || "复制";
      if (ok) {
        button.setAttribute("data-copied", "true");
        toast({ title: "已复制", message: button.getAttribute("data-copy-subject") || label, type: "success" });
        window.setTimeout(() => button.removeAttribute("data-copied"), 1600);
      } else {
        toast({ title: "复制失败", message: "当前浏览器不允许访问剪贴板，请手动选择文本。", type: "error" });
      }
    });
  }

  /* Catalog filter -------------------------------------------------------- */
  function bindFilters() {
    const catButtons = qsa("[data-filter-cat]");
    let activeCat = "all";
    let applyAll = null;
    qsa("[data-dndl-filter]").forEach((input) => {
      const scope = input.getAttribute("data-dndl-filter") ? qs(input.getAttribute("data-dndl-filter")) : document;
      const items = scope ? qsa("[data-filter-item]", scope) : [];
      const count = qs("[data-filter-count]");
      const empty = qs("[data-filter-empty]");
      if (!items.length) return;
      function apply() {
        const query = input.value.trim().toLowerCase();
        let shown = 0;
        items.forEach((item) => {
          const haystack = (item.getAttribute("data-filter-text") || item.textContent || "").toLowerCase();
          const cats = (item.getAttribute("data-cat") || "").split(/\s+/).filter(Boolean);
          const queryOk = !query || query.split(/\s+/).every((part) => haystack.includes(part));
          const catOk = activeCat === "all" || cats.includes(activeCat);
          const match = queryOk && catOk;
          item.hidden = !match;
          if (match) shown += 1;
        });
        if (count) count.textContent = String(shown);
        if (empty) empty.hidden = shown !== 0;
      }
      input.addEventListener("input", apply);
      applyAll = apply;
      apply();
    });
    if (catButtons.length && applyAll) {
      catButtons.forEach((button) => {
        button.addEventListener("click", () => {
          catButtons.forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
          activeCat = button.getAttribute("data-filter-cat") || "all";
          applyAll();
        });
      });
    }
  }

  /* Toast triggers and demo forms ---------------------------------------- */
  function bindToastTriggers() {
    document.addEventListener("click", (event) => {
      const trigger = event.target.closest("[data-dndl-toast]");
      if (!trigger) return;
      event.preventDefault();
      toast({
        title: trigger.getAttribute("data-toast-title") || "提示",
        message: trigger.getAttribute("data-toast-message") || "",
        type: trigger.getAttribute("data-toast-type") || ""
      });
    });
  }
  function bindDemoForms() {
    qsa("form[data-dndl-demo-form]").forEach((form) => {
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        if (!form.checkValidity()) {
          form.reportValidity();
          return;
        }
        toast({ title: "已提交", message: "本地演示表单，未发送任何数据。", type: "success" });
      });
    });
  }


  /* Live form summary ----------------------------------------------------- */
  function bindFormReview() {
    qsa("form[data-dndl-review]").forEach((form) => {
      const scopeSel = form.getAttribute("data-dndl-review");
      const scope = (scopeSel && scopeSel !== "true" && qs(scopeSel)) || form;
      const syncFieldState = (field) => {
        const describedBy = field.getAttribute("aria-describedby");
        if (!describedBy) return;
        const errorEl = document.getElementById(describedBy.split(/\s+/)[0]);
        if (!errorEl || !errorEl.classList.contains("dndl-field__error")) return;
        const valid = field.checkValidity();
        if (valid) {
          field.removeAttribute("aria-invalid");
          errorEl.hidden = true;
        } else {
          field.setAttribute("aria-invalid", "true");
          errorEl.hidden = false;
        }
      };
      const apply = () => {
        qsa("[data-review-field]", scope).forEach((out) => {
          const field = form.elements[out.getAttribute("data-review-field")];
          if (!field) return;
          const value = field.tagName === "SELECT" ? field.options[field.selectedIndex]?.textContent : field.value;
          out.textContent = value && value.trim() ? value : "未填写";
        });
        qsa("input, select, textarea", form).forEach(syncFieldState);
      };
      form.addEventListener("input", apply);
      form.addEventListener("change", apply);
      form.addEventListener("reset", () => window.setTimeout(apply, 0));
      apply();
    });
  }

  /* Document nav highlight ------------------------------------------------ */
  function bindDocNav() {
    const nav = qs(".doc-nav, .dndl-doc-nav");
    if (!nav) return;
    const links = qsa('a[href^="#"]', nav);
    const targets = links.map((a) => document.getElementById(a.getAttribute("href").slice(1))).filter(Boolean);
    if (!targets.length) return;
    const update = () => {
      const line = Math.min(200, window.innerHeight * 0.3);
      let current = null;
      targets.forEach((target) => {
        const rect = target.getBoundingClientRect();
        if (rect.top <= line && rect.bottom > line) current = target;
      });
      if (!current && window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) {
        current = targets[targets.length - 1];
      }
      links.forEach((a) => {
        if (current && a.getAttribute("href") === "#" + current.id) a.setAttribute("aria-current", "true");
        else a.removeAttribute("aria-current");
      });
    };
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  /* Refresh buttons ------------------------------------------------------- */
  function bindRefresh() {
    qsa("[data-dndl-refresh]").forEach((button) => {
      button.addEventListener("click", () => {
        const label = button.querySelector("[data-refresh-label]");
        const previous = label ? label.textContent : "";
        button.disabled = true;
        button.classList.add("is-loading");
        window.setTimeout(() => {
          button.disabled = false;
          button.classList.remove("is-loading");
          if (label) label.textContent = "已更新";
          toast({ title: "数据已刷新", message: "本地演示未连接数据源，状态为模拟反馈。", type: "success" });
          window.setTimeout(() => { if (label) label.textContent = previous; }, 1800);
        }, 700);
      });
    });
  }

  function init() {
    bindDialogs();
    bindMenus();
    bindTabs();
    bindSegments();
    bindCopy();
    bindFilters();
    bindDocNav();
    bindRefresh();
    bindToastTriggers();
    bindDemoForms();
    bindFormReview();
  }

  window.DNDL = { toast, openDialog, closeDialog, copy: copyText };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
