// ShopZen storefront wishlist.
// Saves items in localStorage and keeps every heart button in sync.

(function () {
  'use strict';

  var STORAGE_KEY = 'shopzen_wishlist_v1';
  var CART_KEY = 'shopzen_cart_v1';
  var memoryWishlist = [];
  var toastTimer = null;
  var lastFocused = null;

  function money(value) {
    return '₹' + Number(value || 0).toFixed(2);
  }

  function escapeHtml(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function slugify(value) {
    return String(value)
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '');
  }

  // Fetch product details from the server
  async function fetchProductDetails(productId) {
    try {
      const response = await fetch('/api/products/' + productId + '/', {
        headers: {
          'X-Requested-With': 'XMLHttpRequest'
        }
      });
      if (response.ok) {
        const data = await response.json();
        return {
          id: data.id,
          name: data.product_name,
          price: data.price,
          size: data.size || '',
          brand: data.brand || '',
          quantity: data.quantity || 0,
          product_image: data.product_image || ''
        };
      }
    } catch (error) {
      console.error('Failed to fetch product details:', error);
    }
    return null;
  }

  // Older wishlist entries were saved with a text slug (e.g. "saree") instead
  // of the real product id. Find the matching product so its photo can load.
  async function resolveProductByName(item) {
    var target = slugify(item.name);
    var url = '/api/products/';

    for (var page = 0; page < 10 && url; page += 1) {
      try {
        var response = await fetch(url, {
          headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        if (!response.ok) {
          return null;
        }
        var data = await response.json();
        var results = Array.isArray(data) ? data : (data.results || []);
        var matches = results.filter(function (product) {
          return slugify(product.product_name) === target;
        });

        if (matches.length) {
          var price = Number(item.price);
          var exact = matches.filter(function (product) {
            return parseFloat(product.price) === price;
          })[0];
          var product = exact || matches[0];
          return {
            id: product.id,
            name: product.product_name,
            price: product.price,
            size: product.size || '',
            brand: product.brand || '',
            quantity: product.quantity || 0,
            product_image: product.product_image || ''
          };
        }

        // DRF pages the product list; keep looking on the next page.
        url = Array.isArray(data) ? null : data.next;
      } catch (error) {
        return null;
      }
    }

    return null;
  }

  function migrateItem(oldItem, merged) {
    var items = readWishlist();
    var duplicate = items.some(function (entry) {
      return sameId(entry.id, merged.id) && !sameId(entry.id, oldItem.id);
    });

    if (duplicate) {
      items = items.filter(function (entry) {
        return !sameId(entry.id, oldItem.id);
      });
    } else {
      items = items.map(function (entry) {
        if (!sameId(entry.id, oldItem.id) || entry.name !== oldItem.name) {
          return entry;
        }
        return {
          id: merged.id,
          name: merged.name,
          brand: merged.brand || entry.brand || '',
          price: Number(merged.price) || entry.price,
          image: merged.product_image || entry.image || ''
        };
      });
    }

    memoryWishlist = items.slice();
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch (error) {
      // Keep working from memory if storage is unavailable.
    }
  }

  function sameId(a, b) {
    return a != null && b != null && String(a) === String(b);
  }

  function numericId(value) {
    return value != null && /^\d+$/.test(String(value)) ? Number(value) : null;
  }

  function readWishlist() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        return memoryWishlist.slice();
      }
      var parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) {
        return [];
      }
      return parsed
        .filter(function (item) {
          return (
            item &&
            typeof item.id !== 'undefined' &&
            typeof item.name === 'string' &&
            item.price != null
          );
        })
        .map(function (item) {
          return {
            id: numericId(item.id) || item.id,
            name: item.name,
            brand: typeof item.brand === 'string' ? item.brand : '',
            price: Number(item.price) || 0,
            image: typeof item.image === 'string' ? item.image : ''
          };
        });
    } catch (error) {
      return memoryWishlist.slice();
    }
  }

  function writeWishlist(items) {
    memoryWishlist = items.slice();
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch (error) {
      // Private mode or storage full: the in-memory wishlist still works.
    }
    render();
  }

  function isSaved(id) {
    return readWishlist().some(function (item) {
      return sameId(item.id, id);
    });
  }

  function cardImage(card) {
    var imageEl = card ? card.querySelector('img') : null;
    if (!imageEl) {
      return '';
    }
    return imageEl.getAttribute('src') || imageEl.currentSrc || '';
  }

  function findProduct(button) {
    var data = button.dataset || {};

    // Prefer the real database product id stored on the card/button so the
    // wishlist can load the correct photo and details from the API.
    var rawId = data.productId;
    var id = rawId && /^\d+$/.test(String(rawId)) ? Number(rawId) : null;

    if (data.productName && data.productPrice) {
      var dp = parseFloat(data.productPrice);
      if (!isFinite(dp)) {
        return null;
      }
      var dataCard =
        button.closest('.group') ||
        button.closest('.bg-surface-container-lowest') ||
        button.closest('[data-product-card]');
      return {
        id: id || slugify(data.productName),
        name: data.productName,
        brand: data.productBrand || '',
        price: dp,
        image: cardImage(dataCard) || data.productImage || ''
      };
    }

    var card =
      button.closest('.group') ||
      button.closest('.bg-surface-container-lowest') ||
      button.closest('[data-product-card]');
    if (!card) {
      return null;
    }

    var nameEl = card.querySelector('h3, h4');
    var priceEl = card.querySelector('.font-headline-md');
    if (!nameEl || !priceEl) {
      return null;
    }

    var brandEl =
      card.querySelector('.uppercase.text-primary') ||
      card.querySelector('.font-label-xs.text-on-surface-variant');

    var name = nameEl.textContent.replace(/\s+/g, ' ').trim();
    var price = parseFloat(priceEl.textContent.replace(/[^0-9.]/g, ''));

    if (!name || !isFinite(price)) {
      return null;
    }

    return {
      id: id || slugify(name),
      name: name,
      brand: brandEl ? brandEl.textContent.replace(/\s+/g, ' ').trim() : '',
      price: price,
      image: cardImage(card)
    };
  }

  function toggle(product) {
    var items = readWishlist();
    var index = -1;

    for (var i = 0; i < items.length; i += 1) {
      if (sameId(items[i].id, product.id)) {
        index = i;
        break;
      }
    }

    var added;
    if (index === -1) {
      items.push({
        id: product.id,
        name: product.name,
        brand: product.brand || '',
        price: product.price,
        image: product.image || ''
      });
      added = true;
    } else {
      items.splice(index, 1);
      added = false;
    }

    writeWishlist(items);
    showToast(added ? 'Saved to wishlist' : 'Removed from wishlist');
    return added;
  }

  function removeItem(id) {
    writeWishlist(readWishlist().filter(function (item) {
      return !sameId(item.id, id);
    }));
  }

  function clearWishlist() {
    if (!readWishlist().length) {
      return;
    }
    writeWishlist([]);
    showToast('Wishlist cleared');
  }

  function addToCart(item) {
    var cart;
    try {
      cart = JSON.parse(window.localStorage.getItem(CART_KEY) || '[]');
    } catch (error) {
      cart = [];
    }
    if (!Array.isArray(cart)) {
      cart = [];
    }

    var existing = null;
    for (var i = 0; i < cart.length; i += 1) {
      if (cart[i] && sameId(cart[i].id, item.id)) {
        existing = cart[i];
        break;
      }
    }

    if (existing) {
      existing.qty = Math.max(1, Math.floor(Number(existing.qty) || 1)) + 1;
      if (!existing.image && item.image) {
        existing.image = item.image;
      }
    } else {
      cart.push({
        id: item.id,
        name: item.name,
        brand: item.brand || '',
        price: item.price,
        qty: 1,
        image: item.image || ''
      });
    }

    try {
      window.localStorage.setItem(CART_KEY, JSON.stringify(cart));
    } catch (error) {
      // The cart script keeps its own copy; the event below still refreshes it.
    }

    window.dispatchEvent(new CustomEvent('shopzen:cart-changed', {
      detail: { message: item.name + ' added to cart' }
    }));
  }

  function render() {
    var items = readWishlist();
    var count = items.length;

    document.querySelectorAll('[data-wishlist-count]').forEach(function (el) {
      el.textContent = String(count);
      if (el.hasAttribute('data-hide-empty')) {
        el.classList.toggle('hidden', count === 0);
      }
    });

    var opener = document.querySelector('[data-wishlist-open]');
    if (opener) {
      opener.setAttribute(
        'aria-label',
        'Open wishlist, ' + count + (count === 1 ? ' item' : ' items')
      );
    }

    syncButtons(items);
    renderItems(items);
  }

  function syncButtons(items) {
    document.querySelectorAll('[data-wishlist-toggle]').forEach(function (button) {
      var product = findProduct(button);
      if (!product) {
        return;
      }

      var saved = items.some(function (item) {
        return sameId(item.id, product.id);
      });

      button.classList.toggle('is-saved', saved);
      button.setAttribute('aria-pressed', saved ? 'true' : 'false');
      button.setAttribute(
        'aria-label',
        saved ? 'Remove ' + product.name + ' from wishlist' : 'Add ' + product.name + ' to wishlist'
      );
    });
  }

  function updateStoredItem(oldItem, details) {
    var items = readWishlist();
    var changed = false;

    items = items.map(function (entry) {
      if (!sameId(entry.id, oldItem.id) || entry.name !== oldItem.name) {
        return entry;
      }
      var next = {
        id: entry.id,
        name: details.name || entry.name,
        brand: details.brand || entry.brand || '',
        price: Number(details.price) || entry.price,
        image: details.product_image || entry.image || ''
      };
      if (
        next.name !== entry.name ||
        next.brand !== entry.brand ||
        next.price !== entry.price ||
        next.image !== entry.image
      ) {
        changed = true;
      }
      return next;
    });

    if (!changed) {
      return;
    }

    memoryWishlist = items.slice();
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch (error) {
      // Keep working from memory if storage is unavailable.
    }
  }

  var renderToken = 0;

  function renderItems(items) {
    var container = document.getElementById('wishlist-items');
    if (!container) {
      return;
    }

    // Invalidate any earlier async render before showing the empty state, so a
    // pending product lookup cannot repopulate a wishlist that was just cleared.
    var token = ++renderToken;

    if (!items.length) {
      container.innerHTML =
        '<div class="flex flex-col items-center justify-center text-center h-full py-16">' +
          '<span class="material-symbols-outlined text-5xl text-on-surface-variant">favorite</span>' +
          '<p class="mt-3 font-headline-sm text-headline-sm font-semibold text-on-surface">Your wishlist is empty</p>' +
          '<p class="mt-1 font-body-sm text-body-sm text-on-surface-variant">Tap the heart on any product to save it here.</p>' +
          '<button type="button" class="mt-4 px-4 py-2 rounded-lg bg-primary text-on-primary font-label-md font-semibold hover:bg-primary-container transition-colors" data-wishlist-close>Start shopping</button>' +
        '</div>';
      return;
    }

    // Load the real product record for every entry. Numeric ids hit the API
    // directly; older slug-style ids are matched by name and then migrated to
    // the numeric id so their photo and price are correct.
    var productPromises = items.map(function (item) {
      var lookup = numericId(item.id)
        ? fetchProductDetails(item.id)
        : resolveProductByName(item);

      return lookup.then(function (details) {
        if (!details) {
          return {
            id: item.id,
            name: item.name,
            price: item.price,
            size: item.size || '',
            brand: item.brand || '',
            quantity: 0,
            image: item.image || ''
          };
        }

        if (!sameId(details.id, item.id)) {
          migrateItem(item, details);
        } else {
          updateStoredItem(item, details);
        }

        return {
          id: details.id,
          name: details.name || item.name,
          price: Number(details.price) || item.price,
          size: details.size || item.size || '',
          brand: details.brand || item.brand || '',
          quantity: details.quantity || 0,
          image: details.product_image || item.image || ''
        };
      });
    });

    Promise.all(productPromises).then(function (detailedItems) {
      if (token !== renderToken) {
        return;
      }

      container.innerHTML = detailedItems.map(function (item) {
        var id = escapeHtml(item.id);
        var thumb = item.image
          ? '<img src="' + escapeHtml(item.image) + '" alt="' + escapeHtml(item.name) + '" class="product-wishlist-img w-full h-full object-contain" loading="lazy">'
          : '<span class="material-symbols-outlined text-3xl text-on-surface-variant">checkroom</span>';

        return (
          '<div class="flex gap-3 py-4 border-b border-outline-variant/50 last:border-b-0">' +
            '<div class="w-24 h-32 rounded-lg bg-surface-container flex items-center justify-center overflow-hidden shrink-0">' +
              thumb +
            '</div>' +
            '<div class="flex-1 min-w-0">' +
              '<p class="font-bold text-text text-on-surface font-semibold text-truncate">' + escapeHtml(item.name) + '</p>' +
              (item.brand ? '<p class="font-xs text-on-surface-variant text-truncate">' + escapeHtml(item.brand) + '</p>' : '') +
              (item.size ? '<p class="font-xs text-on-surface-variant text-truncate">Size: ' + escapeHtml(item.size) + '</p>' : '') +
              '<div class="flex items-center gap-3 mt-2">' +
                '<span class="font-md text-bold text-on-surface">' + money(item.price) + '</span>' +
                '<button type="button" class="px-3 py-1 rounded-lg bg-primary text-on-primary font-xs text-xs font-semibold hover:bg-primary-container transition-colors" data-wishlist-action="cart" data-wishlist-id="' + id + '">Add to cart</button>' +
              '</div>' +
            '</div>' +
            '<button type="button" class="w-8 h-8 rounded-full shrink-0 flex items-center justify-center text-on-surface-variant hover:text-error hover:bg-surface-container transition-colors" data-wishlist-action="remove" data-wishlist-id="' + id + '" aria-label="Remove ' + escapeHtml(item.name) + ' from wishlist">' +
              '<span class="material-symbols-outlined text-base">delete</span>' +
            '</button>' +
          '</div>'
        );
      }).join('');
    });
  }

  function showToast(message) {
    var toast = document.getElementById('wishlist-toast');
    if (!toast) {
      return;
    }
    var text = toast.querySelector('[data-wishlist-toast-text]');
    if (text) {
      text.textContent = message;
    }
    toast.classList.remove('opacity-0', 'pointer-events-none');
    toast.classList.add('opacity-100');
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      toast.classList.add('opacity-0', 'pointer-events-none');
      toast.classList.remove('opacity-100');
    }, 2400);
  }

  function popButton(button) {
    button.classList.remove('wishlist-pop');
    void button.offsetWidth;
    button.classList.add('wishlist-pop');
    window.setTimeout(function () {
      button.classList.remove('wishlist-pop');
    }, 360);
  }

  function closeCartDrawer() {
    var cart = document.getElementById('cart-drawer');
    if (!cart || !cart.classList.contains('is-open')) {
      return;
    }
    cart.classList.remove('is-open');
    cart.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('cart-open');
  }

  function openDrawer() {
    var drawer = document.getElementById('wishlist-drawer');
    if (!drawer) {
      return;
    }
    closeCartDrawer();
    lastFocused = document.activeElement;
    render();
    drawer.classList.add('is-open');
    drawer.setAttribute('aria-hidden', 'false');
    document.body.classList.add('wishlist-open');
    var closeButton = drawer.querySelector('[data-wishlist-close]');
    if (closeButton) {
      closeButton.focus();
    }
  }

  function closeDrawer() {
    var drawer = document.getElementById('wishlist-drawer');
    if (!drawer || !drawer.classList.contains('is-open')) {
      return;
    }
    drawer.classList.remove('is-open');
    drawer.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('wishlist-open');
    if (lastFocused && typeof lastFocused.focus === 'function') {
      lastFocused.focus();
    }
  }

  function bindEvents() {
    document.addEventListener('click', function (event) {
      var closeTarget = event.target.closest('[data-wishlist-close]');
      if (event.target.closest('[data-wishlist-open]')) {
        event.preventDefault();
        openDrawer();
        return;
      }

      if (closeTarget) {
        closeDrawer();
        return;
      }

      if (event.target.closest('[data-wishlist-clear]')) {
        clearWishlist();
        return;
      }

      var heart = event.target.closest('[data-wishlist-toggle]');
      if (heart) {
        event.preventDefault();
        var product = findProduct(heart);
        if (!product) {
          showToast('Sorry, this item could not be saved.');
          return;
        }
        toggle(product);
        popButton(heart);
      }
    });

    var itemsContainer = document.getElementById('wishlist-items');
    if (itemsContainer) {
      itemsContainer.addEventListener('click', function (event) {
        var button = event.target.closest('[data-wishlist-action]');
        if (!button) {
          return;
        }

        var id = button.getAttribute('data-wishlist-id');
        var item = readWishlist().filter(function (entry) {
          return sameId(entry.id, id);
        })[0];

        if (!item) {
          render();
          return;
        }

        if (button.getAttribute('data-wishlist-action') === 'cart') {
          addToCart(item);
        } else {
          removeItem(id);
          showToast('Removed from wishlist');
        }
      });
    }

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') {
        closeDrawer();
      }
    });
  }

  function init() {
    render();
    bindEvents();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();