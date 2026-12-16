/* Interview Platform - vanilla JS helpers (no frontend framework). */
(function () {
  "use strict";

  document.addEventListener("DOMContentLoaded", function () {
    // Auto-dismiss success/info flash messages after a few seconds.
    var autoDismiss = document.querySelectorAll(
      ".messages .alert-success, .messages .alert-info"
    );
    autoDismiss.forEach(function (alert) {
      window.setTimeout(function () {
        alert.classList.remove("show");
        window.setTimeout(function () {
          alert.remove();
        }, 300);
      }, 6000);
    });

    // Prevent double submission of any form.
    document.querySelectorAll("form").forEach(function (form) {
      form.addEventListener("submit", function () {
        var button = form.querySelector('button[type="submit"]');
        if (button) {
          button.disabled = true;
          window.setTimeout(function () {
            button.disabled = false;
          }, 4000);
        }
      });
    });
  });
})();
