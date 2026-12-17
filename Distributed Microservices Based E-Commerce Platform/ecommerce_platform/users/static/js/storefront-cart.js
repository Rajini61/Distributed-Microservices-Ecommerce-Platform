// ShopZen storefront cart for the listing and product detail pages.
// Shares the same localStorage cart as the home page drawer.

(function () {
  'use strict';

  var STORAGE_KEY = 'shopzen_cart_v1';
  var toastTimer = null;

  function readCart() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        return [];
      }
      var parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch (error) {
      return [];
    }
  }

  function writeCart(items) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    } catch (error) {
      // Private mode or storage full: nothing else we can do here.
    }
    renderBadges();
  }

  function cartCount(items) {
    return items.reduce(function (total, item) {
      return total + Math.max(0, Number(item.qty) || 0);
    }, 0);
  }

  function ensureToast() {
    var toast = document.getElementById('cart-toast');
    if (!toast) {
      toast = document.createElement('div');
      toast.id = 'cart-toast';
      toast.className = 'storefront-toast';
      toast.setAttribute('role', 'status');
      toast.setAttribute('aria-live', 'polite');
      document.body.appendChild(toast);
    }
    return toast;
  }

  function showToast(message) {
    var toast = ensureToast();
    toast.textContent = message;
    toast.classList.add('is-visible');
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      toast.classList.remove('is-visible');
    }, 2400);
  }

  function renderBadges() {
    var count = cartCount(readCart());
    document.querySelectorAll('[data-cart-count], #cartBadge').forEach(function (el) {
      el.textContent = String(count);
    });

    var opener = document.querySelector('[data-cart-open]');
    if (opener) {
      opener.setAttribute(
        'aria-label',
        'Open cart, ' + count + (count === 1 ? ' item' : ' items')
      );
    }
  }

  function addFromButton(button) {
    var id = button.getAttribute('data-product-id');
    var name = button.getAttribute('data-product-name');
    var brand = button.getAttribute('data-product-brand') || '';
    var price = parseFloat(button.getAttribute('data-product-price'));
    var variantSize = (button.getAttribute('data-variant-size') || '').trim();
    var variantColor = (button.getAttribute('data-variant-color') || '').trim();
    var variant = [variantSize, variantColor].filter(Boolean).join(' / ');

    if (!id || !name || !isFinite(price)) {
      showToast('Sorry, this item could not be added.');
      return;
    }

    var qty = 1;
    var qtySelector = button.getAttribute('data-qty-input');
    if (qtySelector) {
      var qtyInput = document.querySelector(qtySelector);
      if (qtyInput) {
        qty = Math.max(1, parseInt(qtyInput.value, 10) || 1);
      }
    }

    var maxQtyAttr = button.getAttribute('data-stock');
    if (maxQtyAttr !== null) {
      var stock = parseInt(maxQtyAttr, 10);
      if (isFinite(stock) && qty > stock) {
        qty = Math.max(1, stock);
        var stockMsg = qty > 0 ? 'Only ' + stock + ' left in stock.' : 'Out of stock.';
        showToast(stockMsg);
        if (qty < 1) {
          return;
        }
      }
    }

    var itemId = variant ? String(id) + ':' + variant : String(id);
    var itemName = variant ? name + ' · ' + variant : name;

    var items = readCart();
    var existing = null;

    for (var i = 0; i < items.length; i += 1) {
      if (String(items[i].id) === itemId) {
        existing = items[i];
        break;
      }
    }

    if (existing) {
      existing.qty = Math.max(0, Number(existing.qty) || 0) + qty;
    } else {
      items.push({
        id: itemId,
        name: itemName,
        brand: brand,
        price: price,
        qty: qty,
        size: variantSize || '',
        color: variantColor || ''
      });
    }

    writeCart(items);
    showToast(itemName + ' added to cart');
  }

  function stepQuantity(step) {
    var target = document.querySelector(step.getAttribute('data-qty-target'));
    if (!target) {
      return;
    }

    var current = parseInt(target.value, 10) || 1;
    var delta = parseInt(step.getAttribute('data-qty-step'), 10) || 0;
    var min = parseInt(target.min, 10) || 1;
    var max = parseInt(target.max, 10) || 9999;
    target.value = Math.min(Math.max(current + delta, min), max);
  }

  document.addEventListener('click', function (event) {
    var step = event.target.closest('[data-qty-step]');
    if (step) {
      event.preventDefault();
      stepQuantity(step);
      return;
    }

    var button = event.target.closest('[data-add-to-cart]');
    if (!button || button.disabled) {
      return;
    }
    event.preventDefault();
    addFromButton(button);
  });

  window.addEventListener('storage', renderBadges);

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', renderBadges);
  } else {
    renderBadges();
  }
})();
