// ShopZen home – Tailwind config + interactions
// Load in <head> right after the Tailwind CDN script.

/* ---------- Tailwind theme config ---------- */
tailwind.config = {
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        "on-secondary-container": "#5c6274",
        "secondary-fixed": "#dce2f7",
        "surface-container-highest": "#d3e4fe",
        "surface-container-low": "#eff4ff",
        "primary-container": "#2563eb",
        "background": "#f8f9ff",
        "outline": "#777587",
        "tertiary-fixed": "#ffddb8",
        "tertiary-container": "#885500",
        "primary-fixed": "#dbeafe",
        "surface-container-high": "#dce9ff",
        "surface-variant": "#d3e4fe",
        "tertiary": "#684000",
        "on-secondary-fixed": "#141b2b",
        "tertiary-fixed-dim": "#ffb95f",
        "surface-bright": "#f8f9ff",
        "inverse-surface": "#213145",
        "on-secondary-fixed-variant": "#404758",
        "primary": "#1d4ed8",
        "primary-fixed-dim": "#bfdbfe",
        "secondary-fixed-dim": "#c0c6db",
        "on-primary-fixed": "#172554",
        "on-secondary": "#ffffff",
        "on-primary-fixed-variant": "#1e40af",
        "on-tertiary-fixed-variant": "#653e00",
        "on-surface-variant": "#464555",
        "on-tertiary-fixed": "#2a1700",
        "on-tertiary": "#ffffff",
        "error": "#ba1a1a",
        "surface-container": "#e5eeff",
        "inverse-primary": "#bfdbfe",
        "surface-dim": "#cbdbf5",
        "on-primary": "#ffffff",
        "secondary": "#575e70",
        "on-tertiary-container": "#ffd4a4",
        "surface-container-lowest": "#ffffff",
        "on-background": "#0b1c30",
        "on-surface": "#0b1c30",
        "surface": "#f8f9ff",
        "secondary-container": "#d9dff5",
        "on-error-container": "#93000a",
        "inverse-on-surface": "#eaf1ff",
        "on-primary-container": "#dbeafe",
        "on-error": "#ffffff",
        "surface-tint": "#2563eb",
        "outline-variant": "#c7c4d8",
        "error-container": "#ffdad6"
      },
      borderRadius: {
        "DEFAULT": "0.25rem",
        "lg": "0.5rem",
        "xl": "0.75rem",
        "full": "9999px"
      },
      spacing: {
        "gutter-mobile": "1rem",
        "space-xl": "2rem",
        "space-sm": "0.5rem",
        "space-lg": "1.5rem",
        "space-md": "1rem",
        "margin": "2rem",
        "margin-mobile": "1rem",
        "gutter": "1.5rem",
        "space-xs": "0.25rem"
      },
      fontFamily: {
        "headline-md": ["Inter"],
        "body-sm": ["Inter"],
        "display-hero-mobile": ["Inter"],
        "label-xs": ["Inter"],
        "body-md": ["Inter"],
        "headline-lg": ["Inter"],
        "metric-display": ["Inter"],
        "headline-xl": ["Inter"],
        "headline-xl-mobile": ["Inter"],
        "label-sm": ["Inter"],
        "headline-sm": ["Inter"],
        "body-lg": ["Inter"],
        "label-md": ["Inter"],
        "display-hero": ["Inter"]
      },
      fontSize: {
        "headline-md": ["20px", { lineHeight: "28px", letterSpacing: "-0.01em", fontWeight: "600" }],
        "body-sm": ["12px", { lineHeight: "16px", fontWeight: "400" }],
        "display-hero-mobile": ["32px", { lineHeight: "40px", letterSpacing: "-0.02em", fontWeight: "700" }],
        "label-xs": ["11px", { lineHeight: "14px", letterSpacing: "0.02em", fontWeight: "600" }],
        "body-md": ["14px", { lineHeight: "20px", fontWeight: "400" }],
        "headline-lg": ["24px", { lineHeight: "32px", letterSpacing: "-0.015em", fontWeight: "600" }],
        "metric-display": ["28px", { lineHeight: "32px", letterSpacing: "-0.02em", fontWeight: "700" }],
        "headline-xl": ["36px", { lineHeight: "44px", letterSpacing: "-0.02em", fontWeight: "700" }],
        "headline-xl-mobile": ["28px", { lineHeight: "36px", letterSpacing: "-0.015em", fontWeight: "600" }],
        "label-sm": ["12px", { lineHeight: "16px", fontWeight: "500" }],
        "headline-sm": ["16px", { lineHeight: "24px", letterSpacing: "-0.005em", fontWeight: "600" }],
        "body-lg": ["18px", { lineHeight: "28px", fontWeight: "400" }],
        "label-md": ["14px", { lineHeight: "20px", fontWeight: "500" }],
        "display-hero": ["48px", { lineHeight: "56px", letterSpacing: "-0.025em", fontWeight: "700" }]
      }
    }
  }
};

/* ---------- Hero countdown ticker ---------- */
function initCountdown() {
  let totalSeconds = 8 * 3600 + 24 * 60 + 15;
  const timerElem = document.getElementById('hero-countdown');
  if (!timerElem) return;

  setInterval(() => {
    if (totalSeconds > 0) {
      totalSeconds--;
      const h = String(Math.floor(totalSeconds / 3600)).padStart(2, '0');
      const m = String(Math.floor((totalSeconds % 3600) / 60)).padStart(2, '0');
      const s = String(totalSeconds % 60).padStart(2, '0');
      timerElem.textContent = `${h}h : ${m}m : ${s}s`;
    }
  }, 1000);
}

/* ---------- Best-seller carousel controls ---------- */
function initCarousel() {
  const track = document.getElementById('best-seller-track');
  const prevBtn = document.getElementById('carousel-prev');
  const nextBtn = document.getElementById('carousel-next');
  if (!track || !prevBtn || !nextBtn) return;

  let index = 0;
  const cards = track.children;
  const totalCards = cards.length;

  nextBtn.addEventListener('click', () => {
    index = (index + 1) % totalCards;
    cards[index].scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'start' });
  });

  prevBtn.addEventListener('click', () => {
    index = (index - 1 + totalCards) % totalCards;
    cards[index].scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'start' });
  });
}

/* ---------- Init once the DOM is ready ---------- */
document.addEventListener('DOMContentLoaded', () => {
  initCountdown();
  initCarousel();
  initMegaMenus();
});

/* ---------- Myntra-style Mega Menus ---------- */
function initMegaMenus() {
  const menTrigger = document.getElementById('men-trigger');
  const womenTrigger = document.getElementById('women-trigger');
  const menMega = document.querySelector('.men-mega');
  const womenMega = document.querySelector('.women-mega');

  if (!menTrigger || !menMega || !womenTrigger || !womenMega) return;

  function toggleMenu(menu, show) {
    if (show) {
      menu.style.display = 'block';
      menu.style.visibility = 'visible';
    } else {
      menu.style.display = 'none';
      menu.style.visibility = 'hidden';
    }
  }

  function closeMegaMenus(excludeTrigger = null) {
    if (menMega && menMega !== excludeToggle) {
      menMega.style.display = 'none';
      menMega.style.visibility = 'hidden';
    }
    if (womenMega && womenMega !== excludeToggle) {
      womenMega.style.display = 'none';
      womenMega.style.visibility = 'hidden';
    }
  }

  // Men hover/click handlers
  let menTimeout = null;
  menTrigger.addEventListener('mouseenter', () => {
    toggleMenu(menMega, true);
  });
  menTrigger.addEventListener('mouseleave', () => {
    menTimeout = setTimeout(() => toggleMenu(menMega, false), 300);
  });
  menMega.addEventListener('mouseenter', () => {
    clearTimeout(menTimeout);
    toggleMenu(menMega, true);
  });
  menMega.addEventListener('mouseleave', () => {
    toggleMenu(menMega, false);
  });

  // Women hover/click handlers
  let womenTimeout = null;
  womenTrigger.addEventListener('mouseenter', () => {
    toggleMenu(womenMega, true);
  });
  womenTrigger.addEventListener('mouseleave', () => {
    womenTimeout = setTimeout(() => toggleMenu(womenMega, false), 300);
  });
  womenMega.addEventListener('mouseenter', () => {
    clearTimeout(womenTimeout);
    toggleMenu(womenMega, true);
  });
  womenMega.addEventListener('mouseleave', () => {
    toggleMenu(womenMega, false);
  });

  // Close on click outside
  document.addEventListener('click', (e) => {
    const menInside = menMega && menMega.contains(e.target);
    const womenInside = womenMega && womenMega.contains(e.target);
    const menTriggerClicked = e.target === menTrigger || menTrigger.contains(e.target);
    const womenTriggerClicked = e.target === womenTrigger || womenTrigger.contains(e.target);

    if (!menInside && !menTriggerClicked) {
      toggleMenu(menMega, false);
    }
    if (!womenInside && !womenTriggerClicked) {
      toggleMenu(womenMega, false);
    }
  });

  function toggleMenMega(event) {
    event.preventDefault();
    const menu = document.querySelector('.men-mega');
    if (menu) {
      menu.style.display = 'block';
      menu.style.visibility = 'visible';
      // Update URL without navigating
      history.pushState({}, 'Men', '/product-listing/?category=men');
    }
    return false;
  }

  function toggleWomenMega(event) {
    event.preventDefault();
    const menu = document.querySelector('.women-mega');
    if (menu) {
      menu.style.display = 'block';
      menu.style.visibility = 'visible';
      // Update URL without navigating
      history.pushState({}, 'Women', '/product-listing/?category=women');
    }
    return false;
  };
}