// ShopZen storefront cart.
// Keeps the cart in localStorage so it survives reloads and page changes.

(function () {
  'use strict';

  var STORAGE_KEY = 'shopzen_cart_v1';
  var memoryCart = [];
  var imageRequests = {};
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

  function readCart() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        return memoryCart.slice();
      }
      var parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) {
        return [];
      }
      return parsed.filter(function (item) {
        return (
          item &&
          (typeof item.id === 'string' || typeof item.id === 'number') &&
          typeof item.name === 'string' &&
          typeof item.price === 'number' &&
          Number(item.qty) > 0
        );
      }).map(function (item) {
        return {
          id: String(item.id),
          name: item.name,
          brand: item.brand || '',
          price: item.price,
          qty: Math.max(1, Math.floor(Number(item.qty))),
          image: typeof item.image === 'string' ? item.image : ''
        };
      });
    } catch (error) {
      return memoryCart.slice();
    }
  }

  function writeCart(items) {
    memoryCart = items.slice();
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch (error) {
      // Private mode or storage full: the in-memory cart still works.
    }
    render();
  }

  function cartCount(items) {
    return items.reduce(function (total, item) {
      return total + item.qty;
    }, 0);
  }

  function cartSubtotal(items) {
    return items.reduce(function (total, item) {
      return total + item.price * item.qty;
    }, 0);
  }

  function findProduct(button) {
    var explicitId = button.getAttribute('data-product-id');
    var variantSize = (button.getAttribute('data-variant-size') || '').trim();
    var variantColor = (button.getAttribute('data-variant-color') || '').trim();
    var explicitVariant = [variantSize, variantColor].filter(Boolean).join(' / ');

    var card =
      button.closest('.group') ||
      button.closest('.bg-surface-container-lowest');

    var nameEl = card ? card.querySelector('h3, h4') : null;
    var priceEl = card ? card.querySelector('.font-headline-md') : null;
    var name = nameEl ? nameEl.textContent.replace(/\s+/g, ' ').trim() : '';
    var priceText = priceEl ? priceEl.textContent.replace(/[^0-9.]/g, '') : '';
    var price = parseFloat(priceText);

    var brandEl = card
      ? (card.querySelector('.uppercase.text-primary') ||
         card.querySelector('.font-label-xs.text-on-surface-variant'))
      : null;
    var brand = brandEl ? brandEl.textContent.replace(/\s+/g, ' ').trim() : '';

    // Grab the product photo from the card so the cart drawer can show it.
    var image = '';
    var imageEl = card ? card.querySelector('img') : null;
    if (imageEl) {
      image = imageEl.getAttribute('src') || imageEl.currentSrc || '';
    }
    if (!image) {
      image = button.getAttribute('data-product-image') || '';
    }

    // Prefer the real database product id when the button exposes it.
    if (explicitId && name && isFinite(price)) {
      var explicitVariantId = explicitVariant ? String(explicitId) + ':' + explicitVariant : String(explicitId);
      var explicitVariantName = explicitVariant ? name + ' · ' + explicitVariant : name;
      return {
        id: explicitVariantId,
        name: explicitVariantName,
        brand: brand,
        price: price,
        image: image,
        size: variantSize,
        color: variantColor
      };
    }

    if (!card) {
      return null;
    }

    if (!nameEl || !priceEl) {
      return null;
    }

    if (!name || !isFinite(price)) {
      return null;
    }

    return {
      id: slugify(name),
      name: name,
      brand: brand,
      price: price,
      image: image
    };
  }

  function addItem(product, options) {
    options = options || {};
    var items = readCart();
    var existing = null;

    for (var i = 0; i < items.length; i += 1) {
      if (items[i].id === String(product.id)) {
        existing = items[i];
        break;
      }
    }

    if (existing) {
      existing.qty += 1;
      if (!existing.image && product.image) {
        existing.image = product.image;
      }
    } else {
      items.push({
        id: String(product.id),
        name: product.name,
        brand: product.brand,
        price: product.price,
        qty: 1,
        image: product.image || ''
      });
    }

    writeCart(items);
    if (!options.silent) {
      showToast(product.name + ' added to cart');
    }
    pulseCart();
    return true;
  }

  function changeQuantity(id, delta) {
    var items = readCart();

    for (var i = 0; i < items.length; i += 1) {
      if (items[i].id !== id) {
        continue;
      }
      items[i].qty += delta;
      if (items[i].qty < 1) {
        items.splice(i, 1);
      }
      break;
    }

    writeCart(items);
  }

  function removeItem(id) {
    writeCart(readCart().filter(function (item) {
      return item.id !== id;
    }));
  }

  function clearCart() {
    if (!readCart().length) {
      return;
    }
    writeCart([]);
    showToast('Cart cleared');
  }

  function render() {
    var items = readCart();
    var count = cartCount(items);
    var subtotal = cartSubtotal(items);

    document.querySelectorAll('[data-cart-count]').forEach(function (el) {
      el.textContent = String(count);
      if (el.hasAttribute('data-hide-empty')) {
        el.classList.toggle('hidden', count === 0);
      }
    });

    document.querySelectorAll('[data-cart-total]').forEach(function (el) {
      el.textContent = money(subtotal);
    });

    document.querySelectorAll('[data-cart-subtotal]').forEach(function (el) {
      el.textContent = money(subtotal);
    });

    document.querySelectorAll('[data-cart-drawer-count]').forEach(function (el) {
      el.textContent = String(count);
    });

    var opener = document.querySelector('[data-cart-open]');
    if (opener) {
      opener.setAttribute(
        'aria-label',
        'Open cart, ' + count + (count === 1 ? ' item' : ' items')
      );
    }

    renderItems(items);
    hydrateMissingImages(items);
  }

  function renderItems(items) {
    var container = document.getElementById('cart-items');
    if (!container) {
      return;
    }

    if (!items.length) {
      container.innerHTML =
        '<div class="flex flex-col items-center justify-center text-center h-full py-16">' +
          '<span class="material-symbols-outlined text-5xl text-on-surface-variant">shopping_cart</span>' +
          '<p class="mt-3 font-headline-sm text-headline-sm font-semibold text-on-surface">Your cart is empty</p>' +
          '<p class="mt-1 font-body-sm text-body-sm text-on-surface-variant">Add something you love to get started.</p>' +
          '<button type="button" class="mt-4 px-4 py-2 rounded-lg bg-primary text-on-primary font-label-md font-semibold hover:bg-primary-container transition-colors" data-cart-close>Start shopping</button>' +
        '</div>';
      return;
    }

    container.innerHTML = items.map(function (item) {
      var id = escapeHtml(item.id);
      var thumb = item.image
        ? '<div class="w-14 h-14 rounded-lg overflow-hidden bg-surface-container shrink-0">' +
            '<img src="' + escapeHtml(item.image) + '" alt="" class="w-full h-full object-cover" loading="lazy">' +
          '</div>'
        : '<div class="w-14 h-14 rounded-lg bg-surface-container text-primary flex items-center justify-center shrink-0">' +
            '<span class="material-symbols-outlined">checkroom</span>' +
          '</div>';
      return (
        '<div class="flex gap-3 py-4 border-b border-outline-variant/50 last:border-b-0">' +
          thumb +
          '<div class="flex-1 min-w-0">' +
            '<p class="font-label-sm text-label-sm font-semibold text-on-surface truncate">' + escapeHtml(item.name) + '</p>' +
            (item.brand
              ? '<p class="font-label-xs text-label-xs text-on-surface-variant truncate">' + escapeHtml(item.brand) + '</p>'
              : '') +
            '<div class="flex items-center gap-3 mt-2">' +
              '<div class="inline-flex items-center rounded-lg border border-outline-variant overflow-hidden">' +
                '<button type="button" class="w-7 h-7 flex items-center justify-center text-on-surface hover:bg-surface-container" data-cart-action="decrease" data-cart-id="' + id + '" aria-label="Decrease quantity">&minus;</button>' +
                '<span class="w-7 text-center font-label-sm text-label-sm">' + item.qty + '</span>' +
                '<button type="button" class="w-7 h-7 flex items-center justify-center text-on-surface hover:bg-surface-container" data-cart-action="increase" data-cart-id="' + id + '" aria-label="Increase quantity">+</button>' +
              '</div>' +
              '<button type="button" class="font-label-xs text-label-xs text-error hover:underline" data-cart-action="remove" data-cart-id="' + id + '">Remove</button>' +
            '</div>' +
          '</div>' +
          '<div class="font-label-md text-label-md font-bold text-on-surface shrink-0">' + money(item.price * item.qty) + '</div>' +
        '</div>'
      );
    }).join('');
  }

  // Older carts stored no image. Fetch it once from the product API so the
  // drawer can replace the placeholder icon without asking the user to re-add.
  function hydrateMissingImages(items) {
    items.forEach(function (item) {
      if (item.image || imageRequests[item.id]) {
        return;
      }
      if (!/^\d+$/.test(item.id)) {
        return;
      }
      imageRequests[item.id] = true;
      fetch('/api/products/' + encodeURIComponent(item.id) + '/', {
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
      })
        .then(function (response) {
          return response.ok ? response.json() : null;
        })
        .then(function (data) {
          var image = data && data.product_image ? data.product_image : '';
          if (!image) {
            return;
          }
          var current = readCart();
          var changed = false;
          current.forEach(function (entry) {
            if (entry.id === item.id && !entry.image) {
              entry.image = image;
              changed = true;
            }
          });
          if (!changed) {
            return;
          }
          memoryCart = current.slice();
          try {
            window.localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
          } catch (error) {
            // Keep working from memory if storage is unavailable.
          }
          renderItems(current);
        })
        .catch(function () {
          // Leave the placeholder icon if the product cannot be fetched.
        })
        .then(function () {
          delete imageRequests[item.id];
        });
    });
  }

  function showToast(message) {
    var toast = document.getElementById('cart-toast');
    if (!toast) {
      return;
    }
    var text = toast.querySelector('[data-cart-toast-text]');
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

  function pulseCart() {
    var opener = document.querySelector('[data-cart-open]');
    if (!opener) {
      return;
    }
    opener.classList.remove('cart-pulse');
    // Restart the animation when items are added quickly.
    void opener.offsetWidth;
    opener.classList.add('cart-pulse');
    window.setTimeout(function () {
      opener.classList.remove('cart-pulse');
    }, 600);
  }

  function closeWishlistDrawer() {
    var wishlist = document.getElementById('wishlist-drawer');
    if (!wishlist || !wishlist.classList.contains('is-open')) {
      return;
    }
    wishlist.classList.remove('is-open');
    wishlist.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('wishlist-open');
  }

  function openDrawer() {
    var drawer = document.getElementById('cart-drawer');
    if (!drawer) {
      return;
    }
    closeWishlistDrawer();
    lastFocused = document.activeElement;
    render();
    drawer.classList.add('is-open');
    drawer.setAttribute('aria-hidden', 'false');
    document.body.classList.add('cart-open');
    var closeButton = drawer.querySelector('[data-cart-close]');
    if (closeButton) {
      closeButton.focus();
    }
  }

  function closeDrawer() {
    var drawer = document.getElementById('cart-drawer');
    if (!drawer || !drawer.classList.contains('is-open')) {
      return;
    }
    drawer.classList.remove('is-open');
    drawer.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('cart-open');
    if (lastFocused && typeof lastFocused.focus === 'function') {
      lastFocused.focus();
    }
  }

  function bindEvents() {
    document.addEventListener('click', function (event) {
      var opener = event.target.closest('[data-cart-open]');
      if (opener) {
        event.preventDefault();
        openDrawer();
        return;
      }

      if (event.target.closest('[data-cart-close]')) {
        closeDrawer();
        return;
      }



      if (event.target.closest('[data-cart-clear]')) {
        clearCart();
      }
    });

    var itemsContainer = document.getElementById('cart-items');
    if (itemsContainer) {
      itemsContainer.addEventListener('click', function (event) {
        var button = event.target.closest('[data-cart-action]');
        if (!button) {
          return;
        }
        var id = button.getAttribute('data-cart-id');
        var action = button.getAttribute('data-cart-action');

        if (action === 'increase') {
          changeQuantity(id, 1);
        } else if (action === 'decrease') {
          changeQuantity(id, -1);
        } else if (action === 'remove') {
          removeItem(id);
        }
      });
    }

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') {
        closeDrawer();
      }
    });

    // The wishlist lets you move saved items into the cart.
    window.addEventListener('shopzen:cart-changed', function (event) {
      render();
      if (event.detail && event.detail.message) {
        showToast(event.detail.message);
        pulseCart();
      }
    });

    document.querySelectorAll('button').forEach(function (button) {
      var label = button.textContent.toLowerCase();
      var isBuyNow = button.hasAttribute('data-buy-now');
      if (
        !isBuyNow &&
        label.indexOf('add to cart') === -1 &&
        label.indexOf('add to bag') === -1
      ) {
        return;
      }

      button.addEventListener('click', function (event) {
        event.preventDefault();
        var product = findProduct(button);
        if (!product || addItem(product, { silent: isBuyNow }) !== true) {
          showToast('Sorry, this item could not be added.');
          return;
        }
        if (isBuyNow) {
          var redirectUrl = button.getAttribute('data-buy-now-redirect');
          if (redirectUrl) {
            window.location.href = redirectUrl;
            return;
          }
          openDrawer();
        }
      });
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
