// ShopZen admin dashboard interactions.

(function () {
  'use strict';

  var sidebar = document.getElementById('admin-sidebar');
  var overlay = document.getElementById('admin-sidebar-overlay');
  var toggle = document.getElementById('admin-menu-toggle');
  var mainSearch = document.getElementById('admin-search');

  function setSidebar(open) {
    if (!sidebar || !overlay) {
      return;
    }
    sidebar.classList.toggle('is-open', open);
    overlay.classList.toggle('is-visible', open);
    document.body.classList.toggle('menu-open', open);
    if (toggle) {
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
  }

  if (toggle) {
    toggle.addEventListener('click', function () {
      setSidebar(!sidebar.classList.contains('is-open'));
    });
  }

  if (overlay) {
    overlay.addEventListener('click', function () {
      setSidebar(false);
    });
  }

  document.querySelectorAll('#admin-sidebar a[href^="#"]').forEach(function (link) {
    link.addEventListener('click', function () {
      setSidebar(false);
    });
  });

  // Keep the search box as a normal server-side form; ⌘K / Ctrl+K focuses it.

  document.addEventListener('keydown', function (event) {
    var isShortcut = (event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k';
    if (isShortcut && mainSearch) {
      event.preventDefault();
      mainSearch.focus();
      mainSearch.select();
      return;
    }
    if (event.key === 'Escape') {
      setSidebar(false);
      if (mainSearch && document.activeElement === mainSearch) {
        mainSearch.blur();
      }
    }
  });
})();
