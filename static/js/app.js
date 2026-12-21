/* ==========================================================================
   Novara Storefront Interactive JavaScript
   Handles CSRF, Toasts, Live Cart API, Wishlist API, Newsletter, Reviews
   ========================================================================== */

(function () {
  "use strict";

  function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(";") : [];
    for (let i = 0; i < cookies.length; i++) {
      const c = cookies[i].trim();
      if (c.startsWith(name + "=")) {
        return decodeURIComponent(c.substring(name.length + 1));
      }
    }
    return "";
  }

  function showToast(message, type = "info") {
    let container = document.getElementById("nv-toast-container");
    if (!container) {
      container = document.createElement("div");
      container.id = "nv-toast-container";
      container.className = "nv-toast-container";
      document.body.appendChild(container);
    }

    const iconMap = {
      success: "bi-check-circle-fill text-success",
      error: "bi-exclamation-circle-fill text-danger",
      info: "bi-info-circle-fill text-primary",
    };

    const toast = document.createElement("div");
    toast.className = `nv-toast ${type}`;
    toast.innerHTML = `
      <i class="bi ${iconMap[type] || iconMap.info} fs-5 mt-1"></i>
      <div class="flex-grow-1 small fw-medium text-dark">${escapeHtml(message)}</div>
      <button type="button" class="btn-close btn-close-sm ms-1" aria-label="Close"></button>
    `;
    toast.querySelector(".btn-close").addEventListener("click", () => toast.remove());
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateX(20px)";
      toast.style.transition = "all 0.2s ease";
      setTimeout(() => toast.remove(), 220);
    }, 3600);
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  function updateCartBadge(count) {
    document.querySelectorAll("[data-cart-count]").forEach((el) => {
      el.textContent = count;
      el.classList.toggle("d-none", Number(count) <= 0);
    });
  }

  function updateWishlistBadge(count) {
    document.querySelectorAll("[data-wishlist-count]").forEach((el) => {
      el.textContent = count;
      el.classList.toggle("d-none", Number(count) <= 0);
    });
  }

  function formatMoney(val) {
    const sym = window.NOVARA_CURRENCY || "₹";
    const num = Number(val || 0);
    return sym + num.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  }

  async function apiFetch(url, options = {}) {
    const headers = Object.assign(
      {
        "Content-Type": "application/json",
        "X-CSRFToken": getCookie("csrftoken"),
        Accept: "application/json",
      },
      options.headers || {}
    );
    const response = await fetch(url, Object.assign({}, options, { headers, credentials: "same-origin" }));
    let data = {};
    try {
      data = await response.json();
    } catch (_) {
      data = {};
    }
    return { ok: response.ok, status: response.status, data };
  }

  // ---------- Add to Cart Buttons ----------
  document.addEventListener("click", async (e) => {
    const addBtn = e.target.closest("[data-add-to-cart]");
    if (addBtn) {
      e.preventDefault();
      const productId = addBtn.getAttribute("data-add-to-cart");
      const qtyInputId = addBtn.getAttribute("data-qty-input");
      const buyNow = addBtn.hasAttribute("data-buy-now");
      let quantity = 1;
      if (qtyInputId) {
        const input = document.getElementById(qtyInputId);
        if (input) quantity = parseInt(input.value, 10) || 1;
      }

      const originalHtml = addBtn.innerHTML;
      addBtn.disabled = true;
      addBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-1"></span>Adding...`;

      const { ok, data } = await apiFetch("/api/cart/items/", {
        method: "POST",
        body: JSON.stringify({ product_id: productId, quantity }),
      });

      addBtn.disabled = false;
      addBtn.innerHTML = originalHtml;

      if (ok && data.success) {
        updateCartBadge(data.cart.totals.item_count);
        showToast(data.message || "Added to cart!", "success");
        if (buyNow) {
          window.location.href = "/orders/checkout/";
        }
      } else {
        showToast(data.message || "Could not add item to cart.", "error");
      }
      return;
    }

    // ---------- Wishlist Toggle Buttons ----------
    const wishBtn = e.target.closest("[data-wishlist-toggle]");
    if (wishBtn) {
      e.preventDefault();
      const productId = wishBtn.getAttribute("data-wishlist-toggle");
      const { ok, status, data } = await apiFetch(`/api/auth/wishlist/toggle/${productId}/`, {
        method: "POST",
      });
      if (status === 401 || status === 403) {
        showToast("Please sign in to save items to your wishlist.", "info");
        setTimeout(() => {
          window.location.href = `/accounts/login/?next=${encodeURIComponent(window.location.pathname)}`;
        }, 700);
        return;
      }
      if (ok && data.success) {
        wishBtn.classList.toggle("active", data.in_wishlist);
        const icon = wishBtn.querySelector("i");
        if (icon) {
          icon.className = data.in_wishlist ? "bi bi-heart-fill" : "bi bi-heart";
        }
        updateWishlistBadge(data.wishlist_count);
        showToast(data.message, data.in_wishlist ? "success" : "info");
      } else {
        showToast(data.message || "Could not update wishlist.", "error");
      }
    }
  });

  // ---------- Show / Hide Password Toggle ----------
  document.addEventListener("click", (e) => {
    const toggle = e.target.closest("[data-toggle-password]");
    if (!toggle) return;
    const targetId = toggle.getAttribute("data-toggle-password");
    const input = document.getElementById(targetId);
    if (!input) return;
    const isPw = input.type === "password";
    input.type = isPw ? "text" : "password";
    const icon = toggle.querySelector("i");
    if (icon) icon.className = isPw ? "bi bi-eye-slash" : "bi bi-eye";
  });

  // ---------- Product Detail Quantity Stepper ----------
  document.querySelectorAll("[data-qty-stepper]").forEach((stepper) => {
    const input = stepper.querySelector("input");
    const dec = stepper.querySelector("[data-qty-dec]");
    const inc = stepper.querySelector("[data-qty-inc]");
    const max = parseInt(input.getAttribute("max"), 10) || 99;

    function sync() {
      let val = parseInt(input.value, 10) || 1;
      if (val < 1) val = 1;
      if (val > max) val = max;
      input.value = val;
      dec.disabled = val <= 1;
      inc.disabled = val >= max;
    }

    dec?.addEventListener("click", () => {
      input.value = (parseInt(input.value, 10) || 1) - 1;
      sync();
    });
    inc?.addEventListener("click", () => {
      input.value = (parseInt(input.value, 10) || 1) + 1;
      sync();
    });
    input.addEventListener("change", sync);
    sync();
  });

  // ---------- Product Gallery Thumbnails ----------
  document.querySelectorAll("[data-gallery-thumb]").forEach((thumb) => {
    thumb.addEventListener("click", () => {
      const mainImg = document.getElementById("nv-main-product-img");
      if (mainImg) mainImg.src = thumb.getAttribute("data-gallery-thumb");
      document.querySelectorAll("[data-gallery-thumb]").forEach((t) => t.classList.remove("active"));
      thumb.classList.add("active");
    });
  });

  // ---------- Shopping Cart Dynamic Controls ----------
  function renderCartTotals(totals) {
    const set = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };
    set("cart-mrp-subtotal", formatMoney(totals.mrp_subtotal));
    set("cart-subtotal", formatMoney(totals.subtotal));
    set("cart-discount", "-" + formatMoney(totals.discount_amount));
    set("cart-delivery", Number(totals.delivery_charge) === 0 ? "FREE" : formatMoney(totals.delivery_charge));
    set("cart-tax", formatMoney(totals.tax_amount));
    set("cart-total", formatMoney(totals.total));
    set("cart-header-count", `${totals.item_count} item${totals.item_count === 1 ? "" : "s"}`);

    const freeMsg = document.getElementById("cart-free-shipping-msg");
    if (freeMsg) {
      if (Number(totals.subtotal) === 0) {
        freeMsg.innerHTML = "";
      } else if (Number(totals.free_shipping_remaining) <= 0) {
        freeMsg.innerHTML = `<i class="bi bi-check-circle-fill text-success me-1"></i>You unlocked <strong>FREE delivery</strong> on this order!`;
      } else {
        freeMsg.innerHTML = `<i class="bi bi-truck text-primary me-1"></i>Add <strong>${formatMoney(totals.free_shipping_remaining)}</strong> more for <strong>FREE delivery</strong>.`;
      }
    }
    updateCartBadge(totals.item_count);
  }

  document.addEventListener("click", async (e) => {
    const qtyBtn = e.target.closest("[data-cart-qty-btn]");
    if (qtyBtn) {
      const itemId = qtyBtn.getAttribute("data-item-id");
      const delta = parseInt(qtyBtn.getAttribute("data-delta"), 10);
      const input = document.getElementById(`cart-qty-${itemId}`);
      if (!input) return;
      const maxStock = parseInt(input.getAttribute("max"), 10) || 999;
      const nextQty = (parseInt(input.value, 10) || 1) + delta;
      if (nextQty > maxStock) {
        showToast(`Only ${maxStock} unit(s) available in stock.`, "error");
        return;
      }
      if (nextQty < 1) return;

      const { ok, data } = await apiFetch(`/api/cart/items/${itemId}/`, {
        method: "PATCH",
        body: JSON.stringify({ quantity: nextQty }),
      });
      if (ok && data.success) {
        input.value = nextQty;
        const updatedItem = data.cart.items.find((i) => String(i.id) === String(itemId));
        if (updatedItem) {
          const lineEl = document.getElementById(`cart-line-total-${itemId}`);
          if (lineEl) lineEl.textContent = formatMoney(updatedItem.line_total);
        }
        renderCartTotals(data.cart.totals);
        showToast("Cart updated", "success");
      } else {
        showToast(data.message || "Could not update quantity.", "error");
      }
      return;
    }

    const removeBtn = e.target.closest("[data-cart-remove]");
    if (removeBtn) {
      const itemId = removeBtn.getAttribute("data-cart-remove");
      const { ok, data } = await apiFetch(`/api/cart/items/${itemId}/`, { method: "DELETE" });
      if (ok && data.success) {
        const row = document.getElementById(`cart-item-row-${itemId}`);
        if (row) row.remove();
        renderCartTotals(data.cart.totals);
        showToast(data.message || "Item removed from cart.", "info");
        if (data.cart.items.length === 0) {
          window.location.reload();
        }
      } else {
        showToast(data.message || "Could not remove item.", "error");
      }
    }
  });

  // ---------- Newsletter Subscription ----------
  const newsletterForm = document.getElementById("nv-newsletter-form");
  if (newsletterForm) {
    newsletterForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const emailInput = newsletterForm.querySelector('input[type="email"]');
      const btn = newsletterForm.querySelector('button[type="submit"]');
      const email = emailInput.value.trim();
      if (!email) return;

      btn.disabled = true;
      const { ok, data } = await apiFetch("/api/auth/newsletter/", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      btn.disabled = false;

      if (ok && data.success) {
        showToast(data.message, "success");
        newsletterForm.reset();
      } else {
        showToast(data.message || "Please enter a valid email address.", "error");
      }
    });
  }

  // ---------- Review Form Submission ----------
  const reviewForm = document.getElementById("nv-review-form");
  if (reviewForm) {
    reviewForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const productId = reviewForm.getAttribute("data-product-id");
      const rating = parseInt(reviewForm.querySelector('input[name="rating"]:checked')?.value || "0", 10);
      const title = reviewForm.querySelector('input[name="title"]').value.trim();
      const reviewText = reviewForm.querySelector('textarea[name="review_text"]').value.trim();

      if (!rating) {
        showToast("Please select a star rating.", "error");
        return;
      }
      if (!reviewText) {
        showToast("Please write a short review.", "error");
        return;
      }

      const submitBtn = reviewForm.querySelector('button[type="submit"]');
      submitBtn.disabled = true;

      const { ok, status, data } = await apiFetch(`/api/reviews/product/${productId}/`, {
        method: "POST",
        body: JSON.stringify({ rating, title, review_text: reviewText }),
      });
      submitBtn.disabled = false;

      if (status === 401 || status === 403) {
        showToast("Please sign in to submit a review.", "info");
        return;
      }
      if (ok && data.success) {
        showToast(data.message, "success");
        setTimeout(() => window.location.reload(), 650);
      } else {
        showToast(data.message || "Could not submit review.", "error");
      }
    });
  }

  // ---------- Contact Form Feedback ----------
  const contactForm = document.getElementById("nv-contact-form");
  if (contactForm) {
    contactForm.addEventListener("submit", (e) => {
      e.preventDefault();
      showToast("Thanks for reaching out! Our support team will reply within 24 hours.", "success");
      contactForm.reset();
    });
  }

  // ---------- Admin Mobile Sidebar Toggle ----------
  const adminToggle = document.getElementById("nv-admin-menu-toggle");
  const adminSidebar = document.getElementById("nv-admin-sidebar");
  if (adminToggle && adminSidebar) {
    adminToggle.addEventListener("click", () => {
      adminSidebar.classList.toggle("open");
    });
  }

  // Expose helper globally for inline template messages
  window.nvShowToast = showToast;
})();
