const menu = document.querySelector(".menu-button");
const navigation = document.querySelector("#top-nav");

if (menu && navigation) {
  menu.hidden = false;
  navigation.dataset.enhanced = "true";

  function closeMenu() {
    menu.setAttribute("aria-expanded", "false");
    navigation.classList.remove("open");
  }

  menu.addEventListener("click", () => {
    const opening = menu.getAttribute("aria-expanded") === "false";
    menu.setAttribute("aria-expanded", String(opening));
    navigation.classList.toggle("open", opening);
  });
  navigation.addEventListener("click", (event) => {
    if (event.target.closest("a")) closeMenu();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
      closeMenu();
      menu.focus();
    }
  });
}

for (const form of document.querySelectorAll("[data-scan-form]")) {
  const status = form.querySelector("[data-scan-status]");
  const submit = form.querySelector('button[type="submit"]');
  form.addEventListener("submit", () => {
    submit.disabled = true;
    status.hidden = false;
  });
  window.addEventListener("pageshow", () => {
    submit.disabled = false;
    status.hidden = true;
  });
}

for (const form of document.querySelectorAll("[data-evidence-form]")) {
  const status = form.querySelector("[data-scan-status]");
  const buttons = form.querySelectorAll('button[type="submit"]');
  form.addEventListener("submit", () => {
    status.hidden = false;
    // Keep the clicked button's name/value in the submitted form.
    window.setTimeout(() => buttons.forEach(button => { button.disabled = true; }), 0);
  });
  window.addEventListener("pageshow", () => {
    status.hidden = true;
    buttons.forEach(button => { button.disabled = false; });
  });
}
