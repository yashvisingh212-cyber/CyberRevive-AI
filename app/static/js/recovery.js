(() => {
  const generate = document.querySelector("#generate");
  if (generate) {
    generate.addEventListener("submit", () => {
      generate.querySelector("button").disabled = true;
      generate.querySelector("[role=status]").textContent = " Preparing your plan…";
    });
    window.addEventListener("pageshow", () => {
      generate.elements.consent.checked = false;
      generate.querySelector("button").disabled = false;
      generate.querySelector("[role=status]").textContent = "";
    });
  }
  const filters = document.querySelector(".recovery .filters");
  if (!filters) return;
  const selects = [...filters.querySelectorAll("select")];
  const tasks = [...document.querySelectorAll(".recovery .task")];
  function apply() {
    for (const task of tasks) {
      task.hidden = selects.some(s => s.value && s.value !== task.dataset[s.dataset.filter]);
    }
    const shown = tasks.filter(t => !t.hidden).length;
    document.querySelector("#matches").textContent = shown
      ? shown + " of " + tasks.length + " actions shown" : "No matching actions. Try clearing the filters.";
  }
  function clear() {
    selects.forEach(s => s.value = "");
    apply();
  }
  filters.hidden = false;
  filters.addEventListener("change", apply);
  document.querySelector("#reset").addEventListener("click", clear);
  document.querySelectorAll('.recovery a[href^="#task-"]').forEach(a => a.addEventListener("click", clear));
  apply();
})();
