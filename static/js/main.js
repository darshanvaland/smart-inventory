(function () {
  'use strict';

  const API = '/api/v1';
  const isAuthenticated = document.body.dataset.authenticated === 'true';
  const loginUrl = document.body.dataset.loginUrl || '/accounts/login/';

  function getCookie(name) {
    const match = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
    return match ? decodeURIComponent(match.pop()) : '';
  }

  async function apiFetch(url, options = {}) {
    const headers = Object.assign(
      { 'Content-Type': 'application/json', 'X-CSRFToken': getCookie('csrftoken') },
      options.headers || {},
    );
    const res = await fetch(API + url, Object.assign({ credentials: 'same-origin' }, options, { headers }));
    if (res.status === 401 || res.status === 403) {
      const err = new Error('auth-required');
      err.authRequired = true;
      throw err;
    }
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || JSON.stringify(data) || 'Something went wrong');
    }
    if (res.status === 204) return null;
    return res.json();
  }

  // ---------------- Toasts ----------------
  function toast(message) {
    let stack = document.querySelector('.toast-stack');
    if (!stack) {
      stack = document.createElement('div');
      stack.className = 'toast-stack';
      document.body.appendChild(stack);
    }
    const el = document.createElement('div');
    el.className = 'toast';
    el.textContent = message;
    stack.appendChild(el);
    requestAnimationFrame(() => el.classList.add('show'));
    setTimeout(() => {
      el.classList.remove('show');
      setTimeout(() => el.remove(), 250);
    }, 2600);
  }

  function requireAuth() {
    toast('Please log in to continue');
    setTimeout(() => {
      window.location.href = loginUrl + '?next=' + encodeURIComponent(window.location.pathname + window.location.search);
    }, 500);
  }

  // ---------------- Dropdown panels ----------------
  function closeAllDropdowns(except) {
    document.querySelectorAll('.dropdown-panel.open').forEach((panel) => {
      if (panel !== except) panel.classList.remove('open');
    });
  }

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.dropdown-wrap')) closeAllDropdowns();
  });

  function setBadge(selector, count) {
    document.querySelectorAll(selector).forEach((el) => {
      el.textContent = count;
      el.style.display = count > 0 ? 'flex' : 'none';
    });
  }

  // ---------------- Cart ----------------
  function renderCart(cart) {
    setBadge('.cart-badge', cart.total_items || 0);
    const panel = document.querySelector('#cart-panel');
    if (!panel) return;
    if (!cart.items || cart.items.length === 0) {
      panel.innerHTML = '<div class="dropdown-title">Your Cart</div><div class="dropdown-empty">Your cart is empty.</div>';
      return;
    }
    const itemsHtml = cart.items.map((item) => `
      <div class="mini-item" data-item-id="${item.id}">
        <img src="${item.product_image || ''}" alt="${item.product_name}" onerror="this.style.visibility='hidden'">
        <div class="mini-item-info">
          <div class="mini-item-name">${item.product_name}</div>
          <div class="mini-item-meta">₹${item.unit_price} x ${item.quantity}</div>
          <div class="mini-qty">
            <button type="button" data-action="dec">-</button>
            <span>${item.quantity}</span>
            <button type="button" data-action="inc">+</button>
          </div>
        </div>
        <button type="button" class="mini-item-remove" data-action="remove" title="Remove">&times;</button>
      </div>`).join('');
    panel.innerHTML = `
      <div class="dropdown-title">Your Cart</div>
      ${itemsHtml}
      <div class="dropdown-footer"><span>Subtotal</span><span>₹${cart.subtotal}</span></div>`;
  }

  async function loadCart() {
    try {
      const cart = await apiFetch('/cart/');
      renderCart(cart);
    } catch (err) { /* guest with no cart yet - fine */ }
  }

  async function addToCart(productId, quantity) {
    try {
      const cart = await apiFetch('/cart/', { method: 'POST', body: JSON.stringify({ product_id: productId, quantity: quantity || 1 }) });
      renderCart(cart);
      toast('Added to cart');
    } catch (err) {
      toast(err.message || 'Could not add to cart');
    }
  }

  document.querySelector('#cart-panel')?.addEventListener('click', async (e) => {
    const row = e.target.closest('.mini-item');
    if (!row) return;
    const itemId = row.dataset.itemId;
    const action = e.target.dataset.action;
    try {
      let cart;
      if (action === 'remove') {
        cart = await apiFetch(`/cart/items/${itemId}/`, { method: 'DELETE' });
      } else if (action === 'inc' || action === 'dec') {
        const qtySpan = row.querySelector('.mini-qty span');
        let qty = parseInt(qtySpan.textContent, 10);
        qty = action === 'inc' ? qty + 1 : qty - 1;
        cart = await apiFetch(`/cart/items/${itemId}/`, { method: 'PATCH', body: JSON.stringify({ quantity: qty }) });
      }
      if (cart) renderCart(cart);
    } catch (err) {
      toast(err.message || 'Could not update cart');
    }
  });

  // ---------------- Wishlist ----------------
  function renderWishlist(items) {
    setBadge('.wishlist-badge', items.length);
    document.querySelectorAll('.wishlist-toggle').forEach((btn) => {
      const match = items.some((i) => String(i.product_id) === btn.dataset.productId);
      btn.classList.toggle('active', match);
    });
    const panel = document.querySelector('#wishlist-panel');
    if (!panel) return;
    if (!items.length) {
      panel.innerHTML = '<div class="dropdown-title">Your Wishlist</div><div class="dropdown-empty">No items saved yet.</div>';
      return;
    }
    panel.innerHTML = `
      <div class="dropdown-title">Your Wishlist</div>
      ${items.map((item) => `
        <div class="mini-item" data-item-id="${item.id}">
          <img src="${item.product_image || ''}" alt="${item.product_name}" onerror="this.style.visibility='hidden'">
          <div class="mini-item-info">
            <div class="mini-item-name">${item.product_name}</div>
            <div class="mini-item-meta">₹${item.product_price}</div>
          </div>
          <button type="button" class="mini-item-remove" data-action="remove" title="Remove">&times;</button>
        </div>`).join('')}`;
  }

  async function loadWishlist() {
    if (!isAuthenticated) return;
    try {
      const data = await apiFetch('/wishlist/');
      renderWishlist(data.results || data);
    } catch (err) { /* ignore */ }
  }

  async function toggleWishlist(productId, btn) {
    if (!isAuthenticated) return requireAuth();
    try {
      const result = await apiFetch('/wishlist/toggle/', { method: 'POST', body: JSON.stringify({ product_id: productId }) });
      btn.classList.toggle('active', result.wishlisted);
      toast(result.wishlisted ? 'Added to wishlist' : 'Removed from wishlist');
      loadWishlist();
    } catch (err) {
      if (err.authRequired) return requireAuth();
      toast(err.message || 'Could not update wishlist');
    }
  }

  document.querySelector('#wishlist-panel')?.addEventListener('click', async (e) => {
    const row = e.target.closest('.mini-item');
    if (!row || e.target.dataset.action !== 'remove') return;
    try {
      await apiFetch(`/wishlist/${row.dataset.itemId}/`, { method: 'DELETE' });
      loadWishlist();
    } catch (err) {
      toast(err.message || 'Could not remove item');
    }
  });

  // ---------------- Scroll-reveal ----------------
  function initReveal() {
    const targets = document.querySelectorAll('.reveal, .reveal-stagger');
    if (!targets.length) return;
    if (!('IntersectionObserver' in window)) {
      targets.forEach((el) => el.classList.add('in-view'));
      return;
    }
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('in-view');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.15 });
    targets.forEach((el) => observer.observe(el));
  }

  // ---------------- Animated stat counters ----------------
  function initCounters() {
    const counters = document.querySelectorAll('[data-count]');
    if (!counters.length || !('IntersectionObserver' in window)) return;
    const animate = (el) => {
      const target = parseInt(el.dataset.count, 10) || 0;
      const duration = 1200;
      const start = performance.now();
      function tick(now) {
        const progress = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.floor(eased * target).toLocaleString('en-IN');
        if (progress < 1) requestAnimationFrame(tick);
        else el.textContent = target.toLocaleString('en-IN') + (el.dataset.suffix || '');
      }
      requestAnimationFrame(tick);
    };
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          animate(entry.target);
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.4 });
    counters.forEach((el) => observer.observe(el));
  }

  // ---------------- Product sliders (auto-advancing) ----------------
  const AUTOPLAY_INTERVAL = 3500;
  const prefersReducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function initSliders() {
    document.querySelectorAll('.product-slider-wrap').forEach((wrap) => {
      const track = wrap.querySelector('.product-slider');
      const prev = wrap.querySelector('.slider-arrow-prev');
      const next = wrap.querySelector('.slider-arrow-next');
      if (!track) return;

      const step = () => (track.querySelector('.product-card')?.offsetWidth || 230) + 20;
      const atEnd = () => track.scrollLeft >= track.scrollWidth - track.clientWidth - 4;
      const atStart = () => track.scrollLeft <= 4;

      function scrollNext() {
        if (atEnd()) track.scrollTo({ left: 0, behavior: 'smooth' });
        else track.scrollBy({ left: step(), behavior: 'smooth' });
      }
      function scrollPrev() {
        if (atStart()) track.scrollTo({ left: track.scrollWidth, behavior: 'smooth' });
        else track.scrollBy({ left: -step(), behavior: 'smooth' });
      }

      let timer = null;
      function stopAutoplay() {
        if (timer) { clearInterval(timer); timer = null; }
      }
      function startAutoplay() {
        if (prefersReducedMotion) return;
        if (track.scrollWidth <= track.clientWidth + 10) return;
        stopAutoplay();
        timer = setInterval(scrollNext, AUTOPLAY_INTERVAL);
      }

      prev?.addEventListener('click', () => { scrollPrev(); startAutoplay(); });
      next?.addEventListener('click', () => { scrollNext(); startAutoplay(); });
      wrap.addEventListener('mouseenter', stopAutoplay);
      wrap.addEventListener('mouseleave', startAutoplay);
      wrap.addEventListener('touchstart', stopAutoplay, { passive: true });
      wrap.addEventListener('touchend', startAutoplay, { passive: true });

      // Mouse click-and-drag scrolling (touch keeps its native swipe/scroll).
      let isDragging = false;
      let didDrag = false;
      let dragStartX = 0;
      let dragStartScroll = 0;

      track.addEventListener('pointerdown', (e) => {
        if (e.pointerType !== 'mouse') return;
        isDragging = true;
        didDrag = false;
        dragStartX = e.clientX;
        dragStartScroll = track.scrollLeft;
        track.classList.add('dragging');
        track.setPointerCapture(e.pointerId);
        stopAutoplay();
      });
      track.addEventListener('pointermove', (e) => {
        if (!isDragging) return;
        const dx = e.clientX - dragStartX;
        if (Math.abs(dx) > 4) didDrag = true;
        track.scrollLeft = dragStartScroll - dx;
      });
      function endDrag() {
        if (!isDragging) return;
        isDragging = false;
        track.classList.remove('dragging');
        startAutoplay();
      }
      track.addEventListener('pointerup', endDrag);
      track.addEventListener('pointercancel', endDrag);
      track.addEventListener('click', (e) => {
        if (didDrag) {
          e.preventDefault();
          e.stopPropagation();
          didDrag = false;
        }
      }, true);

      startAutoplay();
    });
  }

  // ---------------- Product detail page ----------------
  function initProductDetail() {
    const mainImg = document.querySelector('#pdp-main-image');
    if (mainImg) {
      document.querySelectorAll('.pdp-thumb').forEach((thumb) => {
        thumb.addEventListener('click', () => {
          mainImg.src = thumb.dataset.fullImage;
          document.querySelectorAll('.pdp-thumb').forEach((t) => t.classList.remove('active'));
          thumb.classList.add('active');
        });
      });
    }

    const addBtn = document.querySelector('#pdp-add-to-cart');
    if (addBtn) {
      addBtn.addEventListener('click', () => {
        const qtyInput = document.querySelector('#pdp-qty');
        const qty = Math.max(1, parseInt(qtyInput?.value, 10) || 1);
        addToCart(addBtn.dataset.productId, qty);
      });
    }
  }

  // ---------------- Flash-deal countdown (resets nightly at midnight) ----------------
  function initCountdown() {
    const el = document.querySelector('#deal-countdown');
    if (!el) return;
    function render() {
      const now = new Date();
      const midnight = new Date(now);
      midnight.setHours(24, 0, 0, 0);
      const diff = Math.max(0, midnight - now);
      const h = String(Math.floor(diff / 3600000)).padStart(2, '0');
      const m = String(Math.floor((diff % 3600000) / 60000)).padStart(2, '0');
      const s = String(Math.floor((diff % 60000) / 1000)).padStart(2, '0');
      el.innerHTML = `<span class="countdown-pill">${h}</span><span class="countdown-pill">${m}</span><span class="countdown-pill">${s}</span>`;
    }
    render();
    setInterval(render, 1000);
  }

  // ---------------- Page wiring ----------------
  document.addEventListener('DOMContentLoaded', () => {
    initReveal();
    initCounters();
    initCountdown();
    initSliders();
    initProductDetail();

    document.querySelectorAll('.dropdown-trigger').forEach((trigger) => {
      trigger.addEventListener('click', (e) => {
        e.stopPropagation();
        const panel = document.querySelector(trigger.dataset.target);
        const isOpen = panel.classList.contains('open');
        closeAllDropdowns();
        panel.classList.toggle('open', !isOpen);
      });
    });

    document.querySelectorAll('[data-add-to-cart]').forEach((btn) => {
      btn.addEventListener('click', () => addToCart(btn.dataset.addToCart, 1));
    });

    document.querySelectorAll('.wishlist-toggle').forEach((btn) => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        toggleWishlist(btn.dataset.productId, btn);
      });
    });

    loadCart();
    loadWishlist();
  });
})();
