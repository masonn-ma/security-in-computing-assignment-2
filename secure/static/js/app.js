const menuToggle = document.querySelector(".menu-toggle");
const sidebar = document.querySelector(".sidebar");

if (menuToggle && sidebar) {
    menuToggle.addEventListener("click", () => {
        const isOpen = sidebar.classList.toggle("sidebar-open");
        menuToggle.setAttribute("aria-expanded", String(isOpen));
    });
}
