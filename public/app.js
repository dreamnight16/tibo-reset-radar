/* Tibo Reset Radar — DNDL 2.0 renderer.
   The API contract is unchanged: /api/view returns prediction, status, stats,
   timeline, latest_post, events, alerts and health. This file only changes how
   those objects are expressed and adds in-place event detail. */

(function () {
  "use strict";

  var API = "/api/view";
  var CLIENT_REFRESH_MS = 60000;
  var EVENT_PAGE = 14;
  var visibleEvents = EVENT_PAGE;
  var currentView = null;
  var lastSuccessAt = null;

  function $(id) { return document.getElementById(id); }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function pad(n) { return (n < 10 ? "0" : "") + n; }

  function fmtDateTime(iso) {
    if (!iso) return "—";
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "—";
    return (d.getMonth() + 1) + "月" + d.getDate() + "日 " + pad(d.getHours()) + ":" + pad(d.getMinutes());
  }

  function fmtClock(iso) {
    if (!iso) return "—";
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "—";
    return pad(d.getHours()) + ":" + pad(d.getMinutes()) + ":" + pad(d.getSeconds());
  }

  function fmtDays(v) {
    if (v == null) return "—";
    return (Math.round(v * 10) / 10) + " 天";
  }

  function fmtNum(v) {
    if (v == null || v === "") return "—";
    return String(v);
  }

  function pct(v) {
    if (v == null) return "—";
    return Math.round(v * 100) + "%";
  }

  function agoText(iso) {
    if (!iso) return "—";
    var d = new Date(iso);
    if (isNaN(d.getTime())) return "—";
    var s = Math.max(0, (Date.now() - d.getTime()) / 1000);
    if (s < 60) return Math.round(s) + " 秒前";
    if (s < 3600) return Math.round(s / 60) + " 分钟前";
    if (s < 86400) return Math.round(s / 3600) + " 小时前";
    return Math.round(s / 86400) + " 天前";
  }

  function safeUrl(value) {
    if (typeof value !== "string") return null;
    return /^https?:\/\//i.test(value) ? value : null;
  }

  var TYPE_LABEL = {
    quota_reset: "额度重置",
    confirmed: "重置确认",
    reset_card: "重置卡",
    inferred_reset: "推算重置",
    inferred_card: "推算发卡"
  };
  var TYPE_ORDER = ["quota_reset", "confirmed", "reset_card", "inferred_reset", "inferred_card"];
  var CONFIDENCE_LABEL = { high: "高", medium: "中", low: "低" };

  function sortTypes(types) {
    return (types || []).slice().sort(function (a, b) {
      var ia = TYPE_ORDER.indexOf(a);
      var ib = TYPE_ORDER.indexOf(b);
      return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
    });
  }

  function setLive(health) {
    var live = $("live-indicator");
    var state = (health && health.state) || "loading";
    if (!health || !health.poll_count || !health.last_success) {
      state = "loading";
    }
    live.setAttribute("data-state", state);
    $("live-text").textContent =
      state === "ok" ? "实时监控中"
      : state === "degraded" ? "数据延迟"
      : state === "down" ? "数据源异常"
      : health && health.poll_count ? "连接中" : "等待首次采集";
  }

  function setConnectionError() {
    var live = $("live-indicator");
    live.setAttribute("data-state", "down");
    $("live-text").textContent = "无法连接本地服务";
    $("last-updated").textContent = lastSuccessAt
      ? "连接失败 · 上次成功 " + fmtClock(new Date(lastSuccessAt).toISOString())
      : "连接失败";
    $("connection-note").hidden = false;
    document.documentElement.setAttribute("data-rr-error", "1");
  }

  function setText(id, text) {
    var node = $(id);
    if (node) node.textContent = text;
  }

  // A failed request must not leave the previous response on screen: the page
  // says it does not substitute stale data, so every data panel is cleared.
  function renderConnectionError() {
    currentView = null;
    setConnectionError();

    var panel = $("predict-panel");
    panel.setAttribute("data-mode", "error");
    setText("predict-phase", "阶段 · —");
    setText("predict-confidence", "置信 · —");
    $("predict-confidence").title = "连接失败，没有可用于本次页面的预测。";
    setText("predict-window", "暂时无法读取预测");
    setText("predict-sub", "本地服务不可达；未显示缓存或旧数据。");
    setText("predict-note", "未连接数据源；不展示上次结果，避免把旧数据当作本次预测。");
    var probs = $("prob-list");
    probs.textContent = "";
    probs.appendChild(el("p", "rr-prob-empty", "连接恢复后重新计算；当前没有可用概率。"));

    $("status-panel").setAttribute("data-state", "unknown");
    setText("status-headline", "状态暂时不可用");
    setText("status-detail", "本地服务不可达；未使用旧数据填充。");
    ["fact-elapsed", "fact-last", "stat-resets", "stat-cards", "stat-median", "stat-samples",
     "model-samples", "model-median", "model-mean", "model-std", "events-count"].forEach(function (id) {
      setText(id, "—");
    });

    var timeline = $("timeline");
    timeline.textContent = "";
    timeline.appendChild(el("li", "rr-empty", "连接失败，暂无时间线。"));

    var feed = $("latest-post");
    feed.textContent = "";
    feed.appendChild(el("p", "rr-empty", "连接失败，未展示上次动态。"));

    var dist = $("model-dist");
    dist.textContent = "";
    dist.appendChild(el("li", "rr-dist-empty", "连接失败，暂无样本"));

    var notes = $("model-notes");
    notes.textContent = "";
    notes.appendChild(el("li", null, "未连接数据源，未展示旧样本。"));

    var events = $("events");
    events.textContent = "";
    events.appendChild(el("li", "rr-empty", "连接失败，暂无事件记录。"));
    $("events-more").hidden = true;
    $("alerts-panel").hidden = true;
    $("alerts").textContent = "";

    setText("source-line", "数据源：—");
    setText("health-line", "—");
    document.documentElement.removeAttribute("data-rr-ready");
  }

  function renderForecast(pred) {
    var panel = $("predict-panel");
    var announced = pred.mode === "announced";
    var sample = pred.sample_size;
    var intervals = pred.intervals || [];
    var insufficient = !announced && (sample == null || sample < 3 || !pred.probabilities);
    var mode = announced ? "announced" : insufficient ? "insufficient" : "model";

    panel.setAttribute("data-mode", mode);
    $("predict-confidence").textContent = announced
      ? "置信 · 已宣布"
      : insufficient ? "置信 · 样本不足" : "置信 · " + (CONFIDENCE_LABEL[pred.confidence] || "—") + "（启发式）";
    $("predict-confidence").title = announced
      ? "Tibo 已公布窗口；这不是模型概率。"
      : "启发式标签：仅由样本量与间隔离散度决定，不是校准概率。";

    $("predict-phase").textContent = announced
      ? "阶段 · 已宣布"
      : "阶段 · " + (pred.phase || (insufficient ? "未知" : "—"));

    if (insufficient) {
      $("predict-window").textContent = "样本不足，暂不给出窗口";
      $("predict-sub").textContent = "已有 " + (sample == null ? 0 : sample) + " 次确认重置；至少 3 次才给出概率。";
    } else if (announced) {
      $("predict-window").textContent = pred.window_label || "已公布窗口";
      $("predict-sub").textContent = "Tibo 已公布" +
        (pred.scope ? "（" + pred.scope + "）" : "") + "；直接采用其窗口，不叠加历史概率。";
    } else {
      $("predict-window").textContent = pred.window_label || "暂无法预测";
      $("predict-sub").textContent =
        "中位剩余约 " + (pred.median_residual_hours != null ? Math.round(pred.median_residual_hours) + " 小时" : "—") +
        " · 距上次 " + fmtDays(pred.elapsed_days) + " · 样本 " + fmtNum(sample) + " 次";
    }

    $("predict-note").textContent = announced
      ? "数据源标为等待生效；直接采用 Tibo 公布的窗口，不是模型预测。"
      : insufficient
        ? "历史样本不足，暂不给出可靠预测。概率与窗口都不会在样本不足时显示。"
        : "经验推断，非 OpenAI 官方承诺；置信度标签不是校准概率。";

    var probList = $("prob-list");
    probList.textContent = "";
    if (announced) {
      probList.appendChild(el("p", "rr-prob-empty", "已公布窗口；这里不显示历史概率，避免把公告误读成模型输出。"));
    } else if (insufficient) {
      probList.appendChild(el("p", "rr-prob-empty", "没有足够样本，未来 24/48/72 小时与 7 天概率留空。"));
    } else {
      var probs = pred.probabilities || {};
      [["24h", probs.h24], ["48h", probs.h48], ["72h", probs.h72], ["7 天", probs.d7]].forEach(function (row) {
        var item = el("div", "rr-prob");
        item.appendChild(el("span", "rr-prob-label", row[0]));
        var track = el("div", "rr-prob-track");
        var fill = el("div", "rr-prob-fill");
        track.appendChild(fill);
        item.appendChild(track);
        item.appendChild(el("span", "rr-prob-value", pct(row[1])));
        probList.appendChild(item);
        requestAnimationFrame(function () {
          fill.style.width = (row[1] != null ? Math.max(0, Math.min(1, row[1])) * 100 : 0) + "%";
        });
      });
    }
  }

  function renderStatus(view) {
    var pred = view.prediction || {};
    var status = view.status || {};
    var stats = view.stats || {};
    var panel = $("status-panel");

    if (status.pending) {
      panel.setAttribute("data-state", "pending");
      $("status-headline").textContent = "有等待生效的重置";
      $("status-detail").textContent = status.window_through || status.record_title || "Tibo 已宣布，等待生效";
    } else if (status.record_title || status.card_title || pred.sample_size > 0 || pred.mode === "announced") {
      panel.setAttribute("data-state", "idle");
      $("status-headline").textContent = "当前无等待中的重置";
      $("status-detail").textContent = status.card_title
        ? "上一次额度重置：" + status.card_title
        : "以 Tibo 的公开发言为准";
    } else {
      panel.setAttribute("data-state", "unknown");
      $("status-headline").textContent = "状态尚未确定";
      $("status-detail").textContent = "等待首次采集；不使用推测值填充。";
    }

    $("fact-elapsed").textContent = fmtDays(pred.elapsed_days);
    $("fact-last").textContent = pred.last_reset
      ? pred.last_reset.slice(5).replace("-", "/")
      : (stats.last_reset_label || "—");
  }

  function renderStats(view) {
    var pred = view.prediction || {};
    var stats = view.stats || {};
    $("stat-resets").textContent = stats.resets_90d != null ? Math.round(stats.resets_90d) : "—";
    $("stat-cards").textContent = stats.cards_90d != null ? Math.round(stats.cards_90d) : "—";
    $("stat-median").textContent = stats.median_interval_days != null ? stats.median_interval_days + "天" : "—";
    $("stat-samples").textContent = pred.sample_size != null ? pred.sample_size : "—";
  }

  function renderTimeline(view) {
    var tl = $("timeline");
    tl.textContent = "";
    (view.timeline || []).forEach(function (day) {
      var li = el("li", "rr-day");
      var types = sortTypes(day.types);
      li.setAttribute("data-new", day.is_new ? "1" : "0");
      li.setAttribute("aria-label", day.date + (types.length
        ? "：" + types.map(function (t) { return TYPE_LABEL[t] || t; }).join("、")
        : "：无记录事件"));

      var bar = el("div", "rr-day-bar");
      types.forEach(function (type) {
        var count = (day.types || []).filter(function (t) { return t === type; }).length;
        var seg = el("span", "rr-seg rr-seg--" + type);
        seg.style.flex = String(Math.max(1, count));
        seg.title = TYPE_LABEL[type] || type;
        bar.appendChild(seg);
      });
      li.appendChild(bar);
      li.appendChild(el("span", "rr-day-tick", day.date.slice(8)));
      li.title = day.date + (types.length
        ? "：" + types.map(function (t) { return TYPE_LABEL[t] || t; }).join("、")
        : "：无记录事件");
      tl.appendChild(li);
    });
  }

  function renderLatestPost(view) {
    var feed = $("latest-post");
    feed.textContent = "";
    var post = view.latest_post;
    if (!post) {
      feed.appendChild(el("p", "rr-empty", "暂无抓取到的最新动态。"));
      return;
    }
    var article = el("article", "rr-post");
    if (post.badge) article.appendChild(el("p", "rr-post-badge", post.badge));
    article.appendChild(el("p", "rr-post-text", post.text || "（无正文）"));
    if (post.quoted) article.appendChild(el("p", "rr-post-quote", "引用：" + post.quoted));
    var meta = el("div", "rr-post-meta");
    if (post.time) meta.appendChild(el("span", null, post.time));
    var url = safeUrl(post.url);
    if (url) {
      var link = el("a", null, "在 X 查看 ↗");
      link.href = url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      meta.appendChild(link);
    }
    if (meta.children.length) article.appendChild(meta);
    feed.appendChild(article);
  }

  function renderEvidence(pred) {
    $("model-samples").textContent = pred.sample_size != null ? pred.sample_size + " 次" : "—";
    $("model-median").textContent = pred.median_interval_days != null ? pred.median_interval_days + " 天" : "—";
    $("model-mean").textContent = pred.mean_interval_days != null ? pred.mean_interval_days + " 天" : "—";
    $("model-std").textContent = pred.std_interval_days != null ? "±" + pred.std_interval_days + " 天" : "—";

    var dist = $("model-dist");
    dist.textContent = "";
    var intervals = (pred.intervals || []).slice().sort(function (a, b) { return a - b; });
    if (!intervals.length) {
      dist.appendChild(el("li", "rr-dist-empty", "暂无确认间隔样本"));
    } else {
      var maxInterval = Math.max.apply(null, intervals);
      intervals.forEach(function (days) {
        var bar = el("li", null, "");
        bar.style.height = Math.max(4, (days / maxInterval) * 100) + "px";
        if (days >= 8) bar.setAttribute("data-outlier", "1");
        bar.title = days + " 天";
        dist.appendChild(bar);
      });
    }

    var notes = $("model-notes");
    notes.textContent = "";
    (pred.notes || []).forEach(function (note) {
      notes.appendChild(el("li", null, note));
    });
  }

  function eventPosts(posts) {
    if (!posts || !posts.length) return null;
    var list = el("ul", "rr-detail-posts");
    posts.slice(0, 6).forEach(function (p) {
      var li = el("li");
      if (typeof p === "string") {
        li.textContent = p;
      } else {
        var text = p && (p.text || p.title || p.summary || "");
        var url = p && safeUrl(p.url);
        if (url) {
          var a = el("a", null, text || url);
          a.href = url;
          a.target = "_blank";
          a.rel = "noopener noreferrer";
          li.appendChild(a);
        } else {
          li.textContent = text || "（无正文）";
        }
      }
      list.appendChild(li);
    });
    return list;
  }

  function bindEventRow(btn, detail) {
    btn.addEventListener("click", function () {
      var open = btn.getAttribute("aria-expanded") !== "true";
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      detail.setAttribute("aria-hidden", open ? "false" : "true");
      if (window.DNDL && DNDL.motion) {
        DNDL.motion.expand(detail, open);
      } else {
        detail.style.height = open ? "auto" : "0px";
      }
    });
    btn.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && btn.getAttribute("aria-expanded") === "true") {
        btn.setAttribute("aria-expanded", "false");
        detail.setAttribute("aria-hidden", "true");
        if (window.DNDL && DNDL.motion) DNDL.motion.expand(detail, false);
        btn.focus();
      }
    });
  }

  function renderEvents(view) {
    var events = view.events || [];
    var list = $("events");
    list.textContent = "";
    $("events-count").textContent = events.length ? "共 " + events.length + " 条" : "—";

    if (!events.length) {
      list.appendChild(el("li", "rr-empty", "暂无事件记录。"));
      $("events-more").hidden = true;
      return;
    }

    events.slice(0, visibleEvents).forEach(function (event) {
      var li = el("li", "rr-event");
      var detailId = "event-detail-" + event.date.replace(/-/g, "");
      var btn = el("button", "rr-event-row");
      btn.type = "button";
      btn.setAttribute("aria-expanded", "false");
      btn.setAttribute("aria-controls", detailId);
      btn.appendChild(el("span", "rr-event-date", event.date.slice(5).replace("-", "/")));

      var types = el("span", "rr-event-types");
      sortTypes(event.types).forEach(function (type) {
        types.appendChild(el("span", "rr-tag rr-tag--" + type, TYPE_LABEL[type] || type));
      });
      if (event.is_new) types.appendChild(el("span", "rr-tag rr-tag--new", "NEW"));
      btn.appendChild(types);
      btn.appendChild(el("span", "rr-event-chevron", "+"));

      var detail = el("div", "rr-event-detail");
      detail.id = detailId;
      detail.setAttribute("aria-hidden", "true");
      detail.style.height = "0px";
      var inner = el("div", "rr-event-detail-inner");
      var grid = el("dl", "rr-detail-grid");

      function field(label, value) {
        var wrap = el("div");
        wrap.appendChild(el("dt", null, label));
        wrap.appendChild(el("dd", null, value || "—"));
        grid.appendChild(wrap);
      }
      field("日期", event.date);
      field("首次记录", event.first_seen ? fmtDateTime(event.first_seen) : "—");
      field("类型", sortTypes(event.types).map(function (t) { return TYPE_LABEL[t] || t; }).join("、") || "—");
      field("状态", event.is_new ? "48 小时内新增" : "已归档");
      inner.appendChild(grid);
      var posts = eventPosts(event.posts);
      if (posts) inner.appendChild(posts);
      detail.appendChild(inner);
      li.appendChild(btn);
      li.appendChild(detail);
      bindEventRow(btn, detail);
      list.appendChild(li);
    });

    var more = $("events-more");
    if (events.length > visibleEvents) {
      more.hidden = false;
      more.textContent = "显示更多事件（剩余 " + (events.length - visibleEvents) + " 条）";
    } else {
      more.hidden = true;
    }
  }

  function renderAlerts(view) {
    var alerts = view.alerts || [];
    var panel = $("alerts-panel");
    panel.hidden = alerts.length === 0;
    var list = $("alerts");
    list.textContent = "";
    alerts.slice(0, 10).forEach(function (alert) {
      var li = el("li", "rr-alert");
      li.appendChild(el("span", "rr-alert-time", alert.at ? agoText(alert.at) : "—"));
      var body = el("div");
      body.appendChild(el("div", "rr-alert-title", alert.title || ""));
      if (alert.detail) body.appendChild(el("p", "rr-alert-detail", alert.detail));
      var url = safeUrl(alert.link);
      if (url) {
        var link = el("a", null, "查看来源 ↗");
        link.href = url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        var p = el("p", "rr-alert-detail");
        p.appendChild(link);
        body.appendChild(p);
      }
      li.appendChild(body);
      list.appendChild(li);
    });
  }

  function renderFooter(view) {
    var health = view.health || {};
    var source = view.source || {};
    var config = view.config || {};
    $("source-line").textContent = "数据源：" + (source.name || "—") + (source.url ? " · " + source.url : "");
    $("health-line").textContent =
      "轮询 " + (health.poll_count || 0) + " 次" +
      " · 上次成功 " + (health.last_success ? agoText(health.last_success) : "尚未成功") +
      (health.consecutive_failures ? " · 连续失败 " + health.consecutive_failures + " 次" : "") +
      (config.poll_interval_seconds ? " · 服务端间隔 " + config.poll_interval_seconds + "s" : "");
  }

  function render(view) {
    currentView = view;
    var pred = view.prediction || {};
    var health = view.health || {};

    setLive(health);
    $("last-updated").textContent = "更新于 " + fmtClock(view.generated_at);
    $("connection-note").hidden = true;
    document.documentElement.removeAttribute("data-rr-error");

    renderForecast(pred);
    renderStatus(view);
    renderStats(view);
    renderTimeline(view);
    renderLatestPost(view);
    renderEvidence(pred);
    renderEvents(view);
    renderAlerts(view);
    renderFooter(view);

    document.documentElement.setAttribute("data-rr-ready", "1");
  }

  function load() {
    return fetch(API, { cache: "no-store" })
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      })
      .then(function (view) {
        lastSuccessAt = Date.now();
        render(view);
      })
      .catch(function () {
        renderConnectionError();
      });
  }

  function refresh() {
    var btn = $("refresh-btn");
    if (btn.disabled) return;
    btn.disabled = true;
    fetch("/api/refresh", { method: "POST" })
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return new Promise(function (resolve) { setTimeout(resolve, 2500); });
      })
      .then(load)
      .catch(function () {
        renderConnectionError();
      })
      .finally(function () {
        btn.disabled = false;
      });
  }

  $("refresh-btn").addEventListener("click", refresh);
  $("retry-inline").addEventListener("click", load);
  $("events-more").addEventListener("click", function () {
    visibleEvents += EVENT_PAGE;
    if (currentView) renderEvents(currentView);
  });

  load();
  setInterval(load, CLIENT_REFRESH_MS);
})();
