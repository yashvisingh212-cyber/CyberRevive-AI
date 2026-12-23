(() => {
  const byId = id => document.getElementById(id);
  const form = byId("edit");
  const submit = form.querySelector("button");
  form.addEventListener("submit", () => {
    submit.disabled = true;
    byId("loading").textContent = " Assessing exposure and saving your map…";
  });
  window.addEventListener("pageshow", () => {
    submit.disabled = false;
    byId("loading").textContent = "";
    form.elements.consent.checked = false;
  });
  if (!byId("graph")) return;

  const {nodes, edges} = JSON.parse(byId("graph").textContent);
  const colors = JSON.parse(byId("colors").textContent);
  const select = byId("inspect");
  const viewer = byId("viewer");
  const canvas = byId("canvas");
  let cy;
  function inspect(id) {
    select.value = id;
    const n = nodes.find(item => item.id === id);
    byId("explanation").textContent = [
      [n.risk, n.state, n.label].join(" · "), n.reason, n.evidence.join(" · ")
    ].join("\n");
    if (cy) {
      cy.nodes().unselect();
      cy.getElementById(id).select();
    }
  }
  select.onchange = () => {
    inspect(select.value);
    if (cy) cy.center(cy.getElementById(select.value));
  };
  inspect("incident");
  if (!window.cytoscape) return;
  canvas.textContent = "";
  const shapes = {incident: "hexagon", exposure: "round-rectangle", asset: "rectangle", consequence: "ellipse"};
  cy = cytoscape({
    container: canvas, minZoom: 0.08, maxZoom: 3, layout: {name: "preset"},
    elements: [...nodes.map(n => ({data: {...n, color: colors[n.risk], shape: shapes[n.kind]}})),
               ...edges.map(data => ({data}))],
    style: [
      {selector: "node", style: {
        "label": "data(label)", "shape": "data(shape)", "background-color": "#122440",
        "border-width": 2, "border-color": "data(color)", "color": "#f4faff",
        "text-wrap": "wrap", "text-max-width": 148, "text-valign": "center",
        "font-size": 18, "font-weight": 600, "width": 190, "height": 84
      }},
      {selector: "node:selected", style: {"background-color": "#245078", "border-width": 5}},
      {selector: "edge", style: {
        "curve-style": "bezier", "target-arrow-shape": "triangle", "width": 2,
        "line-color": "#67e6ff", "target-arrow-color": "#67e6ff", "arrow-scale": 1.4
      }},
      {selector: 'edge[relation = "possible"]', style: {
        "line-style": "dashed", "line-color": "#a9bad2", "target-arrow-color": "#a9bad2"
      }}
    ]
  });
  // Lay out each depth separately, with the incident centered above its branches.
  function reset() {
    cy.resize();
    const vertical = canvas.clientWidth < 640;
    const levels = new Map();
    const rows = [];
    for (const node of nodes) {
      const parents = edges.filter(e => e.target === node.id);
      const depth = Math.max(0, ...parents.map(e => levels.get(e.source) + 1));
      levels.set(node.id, depth);
      (rows[depth] ||= []).push(node.id);
    }
    rows.forEach((row, level) => row.forEach((id, i) => {
      const offset = i - (row.length - 1) / 2;
      cy.getElementById(id).position(vertical
        ? {x: offset * 225, y: level * 130}
        : {x: level * 250, y: offset * 126});
    }));
    cy.fit(undefined, 22);
    if (cy.zoom() > 1.25) cy.zoom(1.25).center();
  }
  cy.on("tap", "node", event => inspect(event.target.id()));
  inspect("incident");
  byId("tools").hidden = false;
  byId("reset").onclick = reset;
  for (const [id, factor] of [["plus", 1.3], ["minus", 1 / 1.3]]) {
    byId(id).onclick = () => cy.zoom({
      level: cy.zoom() * factor, renderedPosition: {x: cy.width() / 2, y: cy.height() / 2}
    });
  }
  const expand = byId("expand");
  function syncSize() {
    expand.textContent = document.fullscreenElement || viewer.classList.contains("wide") ? "Exit" : "Fullscreen";
    requestAnimationFrame(reset);
  }
  expand.onclick = async () => {
    if (document.fullscreenElement) return document.exitFullscreen();
    if (viewer.classList.contains("wide")) viewer.classList.remove("wide");
    else {
      try { await viewer.requestFullscreen(); }
      catch { viewer.classList.add("wide"); }
    }
    syncSize();
  };
  document.addEventListener("fullscreenchange", syncSize);
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      viewer.classList.remove("wide");
      syncSize();
    }
  });
  new ResizeObserver(reset).observe(canvas);
  reset();
})();
