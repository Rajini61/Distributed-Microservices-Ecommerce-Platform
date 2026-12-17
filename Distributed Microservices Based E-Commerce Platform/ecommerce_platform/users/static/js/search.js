// ShopZen storefront search.
// Filters product cards in place and keeps the URL shareable.

(function () {
  'use strict';

  var form = document.getElementById('product-search-form');
  var input = document.getElementById('product-search-input');
  var emptyState = document.getElementById('products');
  var emptyTerm = document.getElementById('search-empty-term');
  var statusBar = document.getElementById('search-status');
  var statusCount = document.getElementById('search-visible-count');
  var statusQuery = document.getElementById('search-query');
  var cards = Array.from(document.querySelectorAll('[data-product-card]'));
  var timer = null;

  if (!form || !input || !cards.length) {
    return;
  }

  function normalize(value) {
    return String(value || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  }

  function cardMatches(card, term) {
    return normalize(card.textContent).indexOf(term) !== -1;
  }

  function updateSummary(visibleCount, term) {
    if (emptyState) {
      emptyState.classList.toggle('hidden', !term || visibleCount !== 0);
    }
    if (statusBar) {
      statusBar.hidden = !term;
      if (statusCount) {
        statusCount.textContent = String(visibleCount);
      }
      if (statusQuery) {
        statusQuery.textContent = input.value.trim();
      }
    }
    if (emptyTerm) {
      emptyTerm.textContent = input.value.trim();
    }
  }

  function updateUrl(term) {
    try {
      var url = new URL(window.location.href);
      if (term) {
        url.searchParams.set('q', input.value.trim());
        url.hash = 'products';
      } else {
        url.searchParams.delete('q');
        url.hash = '';
      }
      if (category && category.value) {
        url.searchParams.set('category', category.value);
      } else {
        url.searchParams.delete('category');
      }
      window.history.replaceState({}, '', url.pathname + url.search + url.hash);
    } catch (error) {
      // Older browsers can still use the in-page filter.
    }
  }

  function applyFilter() {
    var rawTerm = input.value.trim();
    var term = normalize(rawTerm);
    var visible = 0;

    var sectionVisibility = new Map();

    cards.forEach(function (card) {
      var matches = !term || cardMatches(card, term);
      card.classList.toggle('hidden', !matches);

      if (matches) {
        visible += 1;
      }

      var section = card.closest('section');
      if (section) {
        sectionVisibility.set(section, (sectionVisibility.get(section) || 0) + (matches ? 1 : 0));
      }
    });

    sectionVisibility.forEach(function (count, section) {
      section.classList.toggle('hidden', !!term && count === 0);
    });

    updateSummary(visible, term);
    updateUrl(term);
  }
  function scheduleFilter() {
    window.clearTimeout(timer);
    timer = window.setTimeout(applyFilter, 150);
  }

  function resetSearch() {
    input.value = '';
    cards.forEach(function (card) {
      card.classList.remove('hidden');
    });
    document.querySelectorAll('[data-product-card]').forEach(function (card) {
      var section = card.closest('section');
      if (section) {
        section.classList.remove('hidden');
      }
    });
    if (emptyState) {
      emptyState.classList.add('hidden');
    }
    if (statusBar) {
      statusBar.hidden = true;
    }
    updateUrl('');
    input.focus();
  }

  var category = document.getElementById('search-category');
  var categoryTargets = {
    '': 'trending-fashion',
    sale: 'deals-of-the-day',
    'new-arrivals': 'new-arrivals'
  };

  function scrollToCategory() {
    if (!category) {
      return;
    }
    var targetId = categoryTargets[category.value];
    var target = targetId ? document.getElementById(targetId) : null;
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      target.classList.remove('hidden');
    }
  }

  // Live typing still filters the home page instantly, but submitting the
  // search must search the whole catalogue, not only the cards on this page.
  form.addEventListener('submit', function () {
    input.value = input.value.trim();
  });

  input.addEventListener('input', scheduleFilter);
  if (category) {
    category.addEventListener('change', scrollToCategory);
  }

  document.addEventListener('click', function (event) {
    if (event.target.closest('[data-clear-search]')) {
      resetSearch();
    }
  });

  document.addEventListener('keydown', function (event) {
    var isShortcut = (event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k';
    if (!isShortcut) {
      return;
    }
    event.preventDefault();
    input.focus();
    input.select();
  });

  // Restore a search from a shared link.
  try {
    var query = new URLSearchParams(window.location.search).get('q');
    if (query) {
      input.value = query;
      applyFilter();
    }
  } catch (error) {
    // The in-page search still works without URL parsing.
  }
})();
