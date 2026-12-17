document.addEventListener("DOMContentLoaded", function () {
  // Show / hide password (login, register and reset forms)
  document.querySelectorAll(".toggle-pw").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var input = document.getElementById(btn.dataset.toggle);
      if (!input) return;

      var icon = btn.querySelector(".material-symbols-outlined");
      var show = input.type === "password";
      input.type = show ? "text" : "password";
      input.toggleAttribute("data-revealed", show);
      if (icon) icon.textContent = show ? "visibility_off" : "visibility";
      btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
    });
  });

  // Tab switching on the sign-in / create-account card
  var card = document.getElementById("authCard");
  // The standalone sign-in page has no register tab; leave its title and URL alone.
  if (card && document.getElementById("panel-register")) {
    var tabs = document.querySelectorAll(".tab");
    var panels = {
      login: document.getElementById("panel-login"),
      register: document.getElementById("panel-register")
    };
    var titles = { login: "Sign in – ShopZen", register: "Create account – ShopZen" };

    var showTab = function (name, focusFirst) {
      if (!panels[name]) name = "login";
      Object.keys(panels).forEach(function (key) {
        // Some pages (for example the standalone sign-in page) only have a
        // login panel, so skip panels that are not present in the DOM.
        if (panels[key]) panels[key].hidden = key !== name;
      });
      tabs.forEach(function (tab) {
        var on = tab.dataset.tab === name;
        tab.setAttribute("aria-selected", on ? "true" : "false");
        tab.tabIndex = on ? 0 : -1;
      });
      document.title = titles[name];
      history.replaceState(null, "", "#" + name);
      if (focusFirst) {
        var first = panels[name].querySelector("input, select");
        if (first) first.focus();
      }
    };

    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () { showTab(tab.dataset.tab, true); });
    });
    document.querySelectorAll("[data-tab-link]").forEach(function (link) {
      link.addEventListener("click", function (e) {
        e.preventDefault();
        showTab(link.dataset.tabLink, true);
      });
    });

    // Server value (after a failed POST) wins; otherwise use the URL hash
    var hash = location.hash.replace("#", "");
    var initial = card.dataset.active;
    if (!initial || (initial === "login" && (hash === "register" || hash === "login"))) {
      initial = hash || "login";
    }
    showTab(initial, false);
  }

  // Confirm-password check (register and password-reset forms)
  var pw = document.getElementById("regPassword") || document.getElementById("newPassword");
  var confirmPw = document.getElementById("confirmPassword");
  var error = document.getElementById("pwError");

  if (pw && confirmPw && error) {
    var checkMatch = function () {
      var bad = confirmPw.value !== "" && pw.value !== confirmPw.value;
      error.hidden = !bad;
      confirmPw.classList.toggle("is-invalid", bad);
      return !bad;
    };
    pw.addEventListener("input", checkMatch);
    confirmPw.addEventListener("input", checkMatch);

    var matchForm = pw.closest("form");
    if (matchForm) {
      matchForm.addEventListener("submit", function (e) {
        if (pw.value !== confirmPw.value) {
          e.preventDefault();
          checkMatch();
          confirmPw.focus();
        }
      });
    }
  }

  // Validate + prevent double submit on all forms
  document.querySelectorAll("form").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      if (e.defaultPrevented) return;
      if (!form.checkValidity()) { e.preventDefault(); form.reportValidity(); return; }
      var btn = form.querySelector(".btn-primary");
      if (!btn) return;
      btn.disabled = true;
      var label = btn.querySelector(".btn-text");
      if (label) label.textContent = "Please wait…";
    });
  });
});
