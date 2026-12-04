/* =========================================================
   Student Performance Portal - small UI helpers
========================================================= */

document.addEventListener("DOMContentLoaded", function () {

    /* ---------- live clock in the top bar ---------- */
    var timeElement = document.getElementById("liveTime");

    function updateTime() {
        if (!timeElement) { return; }
        timeElement.textContent = new Date().toLocaleString("en-IN", {
            weekday: "short", day: "2-digit", month: "short", year: "numeric",
            hour: "2-digit", minute: "2-digit", second: "2-digit"
        });
    }
    updateTime();
    setInterval(updateTime, 1000);


    /* ---------- mobile menu ---------- */
    var navToggle = document.getElementById("navToggle");
    var navLinks = document.getElementById("navLinks");

    if (navToggle && navLinks) {
        navToggle.addEventListener("click", function () {
            var open = navLinks.classList.toggle("open");
            navToggle.setAttribute("aria-expanded", open ? "true" : "false");
        });
    }


    /* ---------- flash messages: close button + auto-hide ---------- */
    document.querySelectorAll(".alert").forEach(function (alertBox) {
        var closeButton = alertBox.querySelector(".alert-close");
        if (closeButton) {
            closeButton.addEventListener("click", function () { alertBox.remove(); });
        }
        if (alertBox.classList.contains("alert-success")) {
            setTimeout(function () { alertBox.remove(); }, 6000);
        }
    });


    /* ---------- home page slideshow ---------- */
    var slides = document.querySelectorAll(".slide");
    var dots = document.querySelectorAll(".dot");
    var currentSlide = 0;

    function showSlide(index) {
        if (!slides.length) { return; }
        currentSlide = (index + slides.length) % slides.length;
        slides.forEach(function (s, i) { s.classList.toggle("active", i === currentSlide); });
        dots.forEach(function (d, i) { d.classList.toggle("active", i === currentSlide); });
    }

    document.querySelectorAll("[data-slide]").forEach(function (button) {
        button.addEventListener("click", function () {
            showSlide(currentSlide + parseInt(button.dataset.slide, 10));
        });
    });
    dots.forEach(function (dot) {
        dot.addEventListener("click", function () {
            showSlide(parseInt(dot.dataset.goto, 10));
        });
    });
    if (slides.length) {
        setInterval(function () { showSlide(currentSlide + 1); }, 5000);
    }


    /* ---------- image upload: checks + live preview ---------- */
    var MAX_BYTES = 2 * 1024 * 1024;
    var ALLOWED = ["image/jpeg", "image/png", "image/webp"];

    document.querySelectorAll("input[type=file][data-preview]").forEach(function (input) {
        var preview = document.getElementById(input.dataset.preview);
        var initials = document.getElementById("imageInitials");

        var error = document.createElement("small");
        error.className = "field-error";
        input.parentNode.appendChild(error);

        input.addEventListener("change", function () {
            error.textContent = "";
            var file = input.files[0];
            if (!file) { return; }

            if (ALLOWED.indexOf(file.type) === -1) {
                error.textContent = "Please choose a JPG, PNG or WebP image.";
                input.value = "";
                return;
            }
            if (file.size > MAX_BYTES) {
                error.textContent = "The image is larger than 2 MB. Please choose a smaller one.";
                input.value = "";
                return;
            }
            if (preview) {
                preview.src = URL.createObjectURL(file);
                preview.hidden = false;
                if (initials) { initials.hidden = true; initials.style.display = "none"; }
            }
        });
    });


    /* ---------- marks/attendance fields: keep values within 0-100 ---------- */
    document.querySelectorAll("input[type=number][max='100']").forEach(function (field) {
        field.addEventListener("blur", function () {
            if (field.value === "") { return; }
            var value = Math.round(Number(field.value));
            field.value = Math.min(100, Math.max(0, isNaN(value) ? 0 : value));
        });
    });
});
