
document.addEventListener("DOMContentLoaded", function () {

    const sideMenu = document.getElementById("sideMenu");
    const menuOverlay = document.getElementById("menuOverlay");
    const openMenu = document.getElementById("openMenu");
    const closeMenu = document.getElementById("closeMenu");

    // Buka Side Menu
    function showSideMenu() {
        sideMenu.classList.add("open");
        menuOverlay.classList.add("show");
    }

    // Tutup Side Menu
    function hideSideMenu() {
        sideMenu.classList.remove("open");
        menuOverlay.classList.remove("show");
    }

    // Klik butang menu
    if (openMenu) {
        openMenu.addEventListener("click", showSideMenu);
    }

    // Klik butang tutup
    if (closeMenu) {
        closeMenu.addEventListener("click", hideSideMenu);
    }

    // Klik kawasan luar menu
    if (menuOverlay) {
        menuOverlay.addEventListener("click", hideSideMenu);
    }

    // Tutup menggunakan butang Escape
    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            hideSideMenu();
        }
    });

});
