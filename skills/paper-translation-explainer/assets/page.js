(() => {
  const root = document.documentElement, $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
  let mathErr = 0;
  addEventListener("error", () => report());

  // 公式
  const draw = (e) => {
    try {
      katex.render(e.textContent, e, { displayMode: !!e.dataset.display, throwOnError: true, strict: "ignore" });
    } catch (x) { mathErr++; e.style.color = "#c00"; e.title = x.message; }
  };
  $$(".math").forEach(draw);

  // 阅读模式，记住上次选择
  const store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch {} } };
  const mode = (k, v) => {
    root.dataset[k] = v; store.set("paper-" + k, v);
    $$(`[data-set^="${k}:"]`).forEach((b) => b.setAttribute("aria-pressed", b.dataset.set === `${k}:${v}`));
  };
  mode("lang", store.get("paper-lang") || "zh"); mode("notes", store.get("paper-notes") || "on");
  $$("[data-set]").forEach((b) => b.onclick = () => {
    // 切换后保持当前阅读位置
    const at = $$("main>*").find((e) => e.getBoundingClientRect().bottom > 80), y = at?.getBoundingClientRect().top;
    mode(...b.dataset.set.split(":"));
    if (at?.offsetParent) scrollBy({ top: at.getBoundingClientRect().top - y, behavior: "instant" });
  });

  // 基础课：从术语或链接跳进去，读完回到原处
  let from = null;
  const lesson = (id) => {
    const t = document.getElementById(id); if (!t) return;
    from = scrollY;
    if (root.dataset.notes === "off") mode("notes", "on");
    hide(); $("details", t).open = true; t.scrollIntoView({ block: "start" });
  };
  $$('a[href^="#lesson-"]').forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); lesson(decodeURIComponent(a.hash.slice(1))); }));
  $$(".lesson .back").forEach((b) => b.onclick = () => {
    const t = b.closest(".lesson"); $("details", t).open = false;
    if (from === null) t.scrollIntoView({ block: "start" }); else scrollTo({ top: from });
    from = null;
  });
  addEventListener("beforeprint", () => $$("details").forEach((d) => { d.open = true; }));

  // 浮层：术语解释、公式和图表引用预览
  const tip = $("#tip");
  const show = (e, node) => {
    tip.replaceChildren(node); tip.hidden = false;
    const r = e.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.max(8, Math.min(r.left, innerWidth - w - 12)) + scrollX + "px";
    tip.style.top = (r.bottom + h + 12 > innerHeight && r.top > h + 60 ? r.top - h - 6 : r.bottom + 6) + scrollY + "px";
  };
  const hide = () => { tip.hidden = true; };
  const termNode = (e) => {
    const c = $$("td", $("#g" + e.dataset.t)), d = document.createElement("div"), b = document.createElement("b"), i = document.createElement("i"), p = document.createElement("p");
    b.textContent = c[0].textContent; i.textContent = c[1].textContent; p.append(...[...c[2].cloneNode(true).childNodes]);
    d.append(b, i, p);
    if (e.dataset.l) { const m = document.createElement("p"); m.className = "more"; m.textContent = "点击这个词，看从零讲起的基础课"; d.append(m); }
    return d;
  };
  const refNode = (e) => {
    const t = document.getElementById(decodeURIComponent(e.hash.slice(1))), n = t && (t.matches("figure") ? $("figcaption .zh", t) : t);
    if (!n) return null;
    const c = n.cloneNode(true); c.removeAttribute("id"); return c;
  };
  $$(".term,.ref").forEach((e) => {
    const open = () => { const n = e.matches(".term") ? termNode(e) : refNode(e); if (n) show(e, n); };
    e.addEventListener("mouseenter", open); e.addEventListener("focus", open);
    e.addEventListener("mouseleave", hide); e.addEventListener("blur", hide);
    if (e.matches(".term")) {
      const go = () => e.dataset.l ? lesson(e.dataset.l) : open();
      e.addEventListener("click", go);
      e.addEventListener("keydown", (k) => { if (k.key === "Enter") go(); });
    }
  });
  addEventListener("keydown", (e) => { if (e.key === "Escape") hide(); });

  // 逐步推导
  $$(".derive").forEach((d) => {
    const li = $$("ol>li", d), [next, all] = $$(".ctl button", d), n = $(".ctl span", d);
    let k = 1;
    const upd = () => { li.forEach((x, i) => x.classList.toggle("wait", i >= k)); n.textContent = `${k} / ${li.length}`; next.disabled = all.disabled = k >= li.length; };
    next.onclick = () => { k++; upd(); }; all.onclick = () => { k = li.length; upd(); }; upd();
  });

  // 图片放大
  const box = $("#box");
  $$(".zoom").forEach((b) => b.onclick = () => { box.replaceChildren($("img", b).cloneNode()); box.showModal(); });
  box.onclick = () => box.close();

  // 目录
  const toc = $("#toc"), links = $$("a", toc);
  $("#menu").onclick = () => toc.classList.toggle("open");
  toc.onclick = () => toc.classList.remove("open");
  const heads = links.map((a) => document.getElementById(a.hash.slice(1)));
  let tick = false;
  const spy = () => {
    tick = false;
    let i = heads.findLastIndex((h) => h && h.getBoundingClientRect().top < 120); if (i < 0) i = 0;
    links.forEach((a, j) => a.classList.toggle("on", i === j));
  };
  addEventListener("scroll", () => { if (!tick) { tick = true; requestAnimationFrame(spy); } }, { passive: true }); spy();

  // 供 build.py 读取的自检结果
  const report = () => { root.dataset.check = `公式 ${$$(".math").length}，公式错误 ${mathErr}，脚本错误 ${window.__err}`; };
  report(); addEventListener("load", report);
})();
