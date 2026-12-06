/* Tibo 重置雷达 · 前端逻辑
   轮询 /api/view 并渲染。遵循 DNDL：刷新不重播整页入场动画，状态变化用最小动效表达。 */

(function () {
  "use strict";

  var API = "/api/view";
  var CLIENT_REFRESH_MS = 60000; // 客户端每 60s 拉取一次
  var firstRender = true;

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

  var TYPE_LABEL = { quota_reset: "额度重置", confirmed: "重置确认", reset_card: "重置卡", inferred_reset: "推算重置", inferred_card: "推算发卡" };
  var TYPE_ORDER = ["quota_reset", "confirmed", "reset_card", "inferred_reset", "inferred_card"];

  function render(view) {
    var pred = view.prediction || {};
    var stats = view.stats || {};
    var status = view.status || {};
    var health = view.health || {};

    // ---- 顶部状态 ----
    var live = $("live-indicator");
    var stateMap = { ok: "ok", degraded: "degraded", down: "down" };
    live.setAttribute("data-state", stateMap[health.state] || "loading");
    $("live-text").textContent =
      health.state === "ok" ? "实时监控中"
      : health.state === "degraded" ? "数据延迟"
      : health.state === "down" ? "数据源异常"
      : "连接中";
    $("last-updated").textContent = "更新于 " + fmtClock(view.generated_at);

    // ---- 预测 ----
    var announced = pred.mode === "announced";
    if (pred.sample_size === 0 && !announced) {
      $("predict-window").textContent = "数据加载中…";
      $("predict-sub").textContent = "首次采集可能需要数十秒";
    } else {
      $("predict-window").textContent = pred.window_label || "暂无法预测";
      if (announced) {
        $("predict-sub").textContent = "Tibo 已公布" + (pred.scope ? "（" + pred.scope + "）" : "") + "，直接采用其窗口";
      } else {
        $("predict-sub").textContent =
          "中位剩余约 " + (pred.median_residual_hours != null ? Math.round(pred.median_residual_hours) + " 小时" : "—") +
          " · 已过 " + fmtDays(pred.elapsed_days);
      }
    }
    $("predict-phase").textContent = announced ? "已宣布" : ("阶段 · " + (pred.phase || "未知"));
    $("predict-phase").hidden = !pred.phase && !announced;

    // 概率条
    var probList = $("prob-list");
    probList.textContent = "";
    var probs = pred.probabilities || {};
    var rows = [["24h", probs.h24], ["48h", probs.h48], ["72h", probs.h72], ["7 天", probs.d7]];
    if (!announced) {
      rows.forEach(function (r) {
        var row = el("div", "prob");
        row.appendChild(el("span", "prob__label", r[0]));
        var track = el("div", "prob__track");
        var fill = el("div", "prob__fill");
        track.appendChild(fill);
        row.appendChild(track);
        row.appendChild(el("span", "prob__val", pct(r[1])));
        probList.appendChild(row);
        requestAnimationFrame(function () { fill.style.width = (r[1] != null ? r[1] * 100 : 0) + "%"; });
      });
    }

    // ---- 状态块 ----
    var statusPanel = $("status-panel");
    if (status.pending) {
      statusPanel.setAttribute("data-state", "pending");
      $("status-headline").textContent = "有等待生效的重置";
      $("status-detail").textContent = status.window_through || status.record_title || "Tibo 已宣布，等待生效";
    } else {
      statusPanel.setAttribute("data-state", "idle");
      $("status-headline").textContent = "当前无等待中的重置";
      $("status-detail").textContent = status.card_title
        ? "上一次额度重置：" + status.card_title
        : "以 Tibo 的公开发言为准";
    }
    $("fact-elapsed").textContent = fmtDays(pred.elapsed_days);
    $("fact-last").textContent = pred.last_reset ? pred.last_reset.slice(5).replace("-", "/") : (stats.last_reset_label || "—");

    // ---- 统计 ----
    $("stat-resets").textContent = stats.resets_90d != null ? Math.round(stats.resets_90d) : "—";
    $("stat-cards").textContent = stats.cards_90d != null ? Math.round(stats.cards_90d) : "—";
    $("stat-median").textContent = stats.median_interval_days != null ? stats.median_interval_days + "天" : "—";
    $("stat-samples").textContent = pred.sample_size != null ? pred.sample_size : "—";

    // ---- 时间轴 ----
    var tl = $("timeline");
    tl.textContent = "";
    (view.timeline || []).forEach(function (d, i) {
      var li = el("li", "timeline__day");
      var bar = el("div", "timeline__bar");
      var has = d.types && d.types.length;
      bar.setAttribute("data-has", has ? "1" : "0");
      bar.setAttribute("data-types", (d.types || []).join(" "));
      bar.setAttribute("data-new", d.is_new ? "1" : "0");
      bar.title = d.date + (has ? "：" + d.types.map(function (t) { return TYPE_LABEL[t] || t; }).join("、") : "：无事件");
      var tick = el("div", "timeline__tick", d.date.slice(8));
      li.appendChild(bar);
      li.appendChild(tick);
      tl.appendChild(li);
      if (firstRender) {
        li.classList.add("dn-enter");
        li.style.setProperty("--dn-enter-index", String(i % 12));
      }
    });

    // ---- 最新动态 ----
    var feed = $("latest-post");
    feed.textContent = "";
    var post = view.latest_post;
    if (post) {
      var p = el("article", "post");
      if (post.badge) p.appendChild(el("p", "post__badge", post.badge));
      p.appendChild(el("p", "post__text", post.text || ""));
      if (post.quoted) p.appendChild(el("p", "post__quote", "引用：" + post.quoted));
      var meta = el("div", "post__meta");
      if (post.time) meta.appendChild(el("span", null, post.time));
      if (post.url) {
        var a = el("a", null, "在 X 查看 ↗");
        a.href = post.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        meta.appendChild(a);
      }
      p.appendChild(meta);
      feed.appendChild(p);
    } else {
      feed.appendChild(el("p", "empty", "暂无抓取到的最新动态。"));
    }

    // ---- 事件记录 ----
    var ev = $("events");
    ev.textContent = "";
    var events = (view.events || []).slice(0, 40);
    if (!events.length) {
      ev.appendChild(el("p", "empty", "暂无事件记录。"));
    } else {
      events.forEach(function (e) {
        var li = el("li", "event");
        li.appendChild(el("span", "event__date", e.date.slice(5).replace("-", "/")));
        var types = el("div", "event__types");
        var list = (e.types && e.types.length) ? e.types : [];
        list.sort(function (a, b) { return TYPE_ORDER.indexOf(a) - TYPE_ORDER.indexOf(b); });
        list.forEach(function (t) { types.appendChild(el("span", "tag tag--" + t, TYPE_LABEL[t] || t)); });
        if (e.is_new) types.appendChild(el("span", "tag tag--new", "NEW"));
        li.appendChild(types);
        ev.appendChild(li);
      });
    }

    // ---- 告警 ----
    var alerts = view.alerts || [];
    var panel = $("alerts-panel");
    panel.hidden = alerts.length === 0;
    var al = $("alerts");
    al.textContent = "";
    alerts.slice(0, 10).forEach(function (a) {
      var li = el("li", "alert");
      li.setAttribute("data-level", a.level || "info");
      li.appendChild(el("span", "alert__time", a.at ? agoText(a.at) : "—"));
      var body = el("div");
      body.appendChild(el("div", "alert__title", a.title || ""));
      if (a.detail) body.appendChild(el("div", "alert__detail", a.detail));
      if (a.link) {
        var la = el("a", "alert__detail", "查看来源 ↗");
        la.href = a.link; la.target = "_blank"; la.rel = "noopener noreferrer";
        body.appendChild(la);
      }
      li.appendChild(body);
      al.appendChild(li);
    });

    // ---- 预测依据 ----
    $("model-samples").textContent = pred.sample_size != null ? pred.sample_size + " 次" : "—";
    $("model-median").textContent = pred.median_interval_days != null ? pred.median_interval_days + " 天" : "—";
    $("model-mean").textContent = pred.mean_interval_days != null ? pred.mean_interval_days + " 天" : "—";
    $("model-std").textContent = pred.std_interval_days != null ? "±" + pred.std_interval_days + " 天" : "—";

    var dist = $("model-dist");
    dist.textContent = "";
    var iv = (pred.intervals || []).slice().sort(function (a, b) { return a - b; });
    var maxIv = iv.length ? Math.max.apply(null, iv) : 1;
    iv.forEach(function (v) {
      var li = el("li", "dist__item");
      li.style.height = Math.max(4, (v / maxIv) * 72) + "px";
      if (v >= 8) li.setAttribute("data-outlier", "1");
      li.title = v + " 天";
      dist.appendChild(li);
    });

    var notes = $("model-notes");
    notes.textContent = "";
    (pred.notes || []).forEach(function (n) { notes.appendChild(el("li", null, n)); });

    // ---- 页脚 ----
    var src = view.source || {};
    $("source-line").textContent = "数据源：" + (src.name || "—") + (src.url ? " · " + src.url : "");
    $("health-line").textContent =
      "轮询次数 " + (health.poll_count || 0) +
      " · 上次成功 " + agoText(health.last_success) +
      (health.consecutive_failures ? " · 连续失败 " + health.consecutive_failures + " 次" : "") +
      (view.config && view.config.poll_interval_seconds ? " · 服务端间隔 " + view.config.poll_interval_seconds + "s" : "");

    firstRender = false;
  }

  function load() {
    return fetch(API, { cache: "no-store" })
      .then(function (r) { return r.json(); })
      .then(render)
      .catch(function () {
        var live = $("live-indicator");
        live.setAttribute("data-state", "down");
        $("live-text").textContent = "无法连接本地服务";
      });
  }

  var btn = $("refresh-btn");
  btn.addEventListener("click", function () {
    btn.setAttribute("aria-disabled", "true");
    btn.textContent = "刷新中…";
    fetch("/api/refresh", { method: "POST" })
      .then(function () { return new Promise(function (res) { setTimeout(res, 2500); }); })
      .then(load)
      .finally(function () {
        btn.removeAttribute("aria-disabled");
        btn.textContent = "立即刷新";
      });
  });

  load();
  setInterval(load, CLIENT_REFRESH_MS);
})();
