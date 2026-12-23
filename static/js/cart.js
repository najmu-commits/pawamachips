/**
 * PAWA MACHIPS - Shopping Cart Management
 * LocalStorage sync, Dynamic Total/Subtotal calculations, Live UI Updates
 */

const Cart = {
  KEY: 'pawa_machips_cart_v1',

  // Retrieve current items from localStorage
  getItems() {
    try {
      const data = localStorage.getItem(this.KEY);
      return data ? JSON.parse(data) : [];
    } catch (e) {
      console.error('Error reading cart:', e);
      return [];
    }
  },

  // Save items to localStorage
  saveItems(items) {
    try {
      localStorage.setItem(this.KEY, JSON.stringify(items));
      this.updateBadge();
      this.renderCartPage();
    } catch (e) {
      console.error('Error saving cart:', e);
    }
  },

  // Add item to cart
  addItem(food, quantity = 1) {
    const qty = parseInt(quantity, 10) || 1;
    if (qty <= 0) return;

    let items = this.getItems();
    const existingIndex = items.findIndex(item => Number(item.id) === Number(food.id));

    if (existingIndex > -1) {
      items[existingIndex].quantity += qty;
    } else {
      items.push({
        id: Number(food.id),
        name: food.name,
        price: parseFloat(food.price),
        category: food.category || '',
        image: food.image || 'default_food.svg',
        quantity: qty
      });
    }

    this.saveItems(items);
    if (typeof showToast === 'function') {
      showToast(`${food.name} (x${qty}) added to cart!`, 'success');
    }
  },

  // Remove specific item
  removeItem(foodId) {
    let items = this.getItems().filter(item => Number(item.id) !== Number(foodId));
    this.saveItems(items);
    if (typeof showToast === 'function') {
      showToast('Item removed from cart', 'info');
    }
  },

  // Update item quantity
  updateQuantity(foodId, newQty) {
    const qty = parseInt(newQty, 10);
    let items = this.getItems();
    const item = items.find(i => Number(i.id) === Number(foodId));

    if (item) {
      if (qty <= 0) {
        this.removeItem(foodId);
      } else {
        item.quantity = qty;
        this.saveItems(items);
      }
    }
  },

  // Clear all items
  clear() {
    localStorage.removeItem(this.KEY);
    this.updateBadge();
    this.renderCartPage();
    if (typeof showToast === 'function') {
      showToast('Shopping cart cleared', 'info');
    }
  },

  // Calculate total price
  getTotal() {
    return this.getItems().reduce((sum, item) => sum + (item.price * item.quantity), 0);
  },

  // Calculate total item count
  getCount() {
    return this.getItems().reduce((sum, item) => sum + item.quantity, 0);
  },

  // Update Cart badge in navigation bar
  updateBadge() {
    const badge = document.getElementById('cart-nav-badge');
    if (badge) {
      const count = this.getCount();
      badge.textContent = count;
      badge.style.display = count > 0 ? 'flex' : 'none';
    }
  },

  // Render the Dedicated Cart Page (/cart)
  renderCartPage() {
    const container = document.getElementById('cart-page-content');
    if (!container) return;

    const items = this.getItems();
    if (items.length === 0) {
      container.innerHTML = `
        <div class="cart-card empty-state">
          <div class="empty-icon">🛒</div>
          <h2>Your Cart is Empty</h2>
          <p class="text-muted" style="margin: 0.5rem 0 1.5rem 0;">Looks like you haven't added any delicious Tanzanian food yet.</p>
          <a href="/menu" class="btn btn-primary">Browse Food Menu</a>
        </div>
      `;
      const summaryBox = document.getElementById('cart-summary-box');
      if (summaryBox) summaryBox.style.display = 'none';
      return;
    }

    const summaryBox = document.getElementById('cart-summary-box');
    if (summaryBox) summaryBox.style.display = 'block';

    const total = this.getTotal();

    let tableHtml = `
      <div class="cart-card">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:1.5rem;">
          <h2 style="font-size:1.4rem;">Your Selected Foods (${items.length})</h2>
          <button onclick="Cart.clear()" class="btn btn-outline btn-sm" style="color:var(--secondary);">Clear Cart</button>
        </div>
        <div class="table-responsive">
          <table class="cart-table">
            <thead>
              <tr>
                <th>Food Item</th>
                <th>Price</th>
                <th>Quantity</th>
                <th>Subtotal</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
    `;

    items.forEach(item => {
      const subtotal = item.price * item.quantity;
      tableHtml += `
        <tr>
          <td>
            <div class="cart-item-info">
              <img src="/static/images/${item.image}" alt="${item.name}" class="cart-item-thumb">
              <div>
                <div class="cart-item-name">${item.name}</div>
                <div class="cart-item-cat">${item.category}</div>
              </div>
            </div>
          </td>
          <td><strong>${formatTSh(item.price)}</strong></td>
          <td>
            <div class="qty-control">
              <button class="qty-btn" onclick="Cart.updateQuantity(${item.id}, ${item.quantity - 1})">-</button>
              <input type="text" class="qty-input" value="${item.quantity}" readonly>
              <button class="qty-btn" onclick="Cart.updateQuantity(${item.id}, ${item.quantity + 1})">+</button>
            </div>
          </td>
          <td><strong class="text-secondary">${formatTSh(subtotal)}</strong></td>
          <td>
            <button class="cart-remove-btn" title="Remove item" onclick="Cart.removeItem(${item.id})">✕</button>
          </td>
        </tr>
      `;
    });

    tableHtml += `
            </tbody>
          </table>
        </div>
        <div style="margin-top:1.5rem; display:flex; justify-content:space-between; align-items:center;">
          <a href="/menu" class="btn btn-outline">← Add More Food</a>
        </div>
      </div>
    `;

    container.innerHTML = tableHtml;

    // Update Summary Box
    const subtotalEl = document.getElementById('summary-subtotal');
    const totalEl = document.getElementById('summary-total');
    if (subtotalEl) subtotalEl.textContent = formatTSh(total);
    if (totalEl) totalEl.textContent = formatTSh(total);
  }
};

// Initialize Cart on page load
document.addEventListener('DOMContentLoaded', () => {
  Cart.updateBadge();
  Cart.renderCartPage();

  // Attach event delegation for dynamic "Add to Cart" and Quantity selectors
  document.addEventListener('click', (e) => {
    // Quantity increment/decrement buttons on food cards
    const qtyBtn = e.target.closest('[data-qty-action]');
    if (qtyBtn) {
      const action = qtyBtn.dataset.qtyAction;
      const targetId = qtyBtn.dataset.target;
      const input = document.getElementById(targetId);
      if (input) {
        let current = parseInt(input.value, 10) || 1;
        if (action === 'plus') input.value = current + 1;
        if (action === 'minus' && current > 1) input.value = current - 1;
      }
      return;
    }

    // Add to cart buttons
    const addBtn = e.target.closest('[data-add-cart]');
    if (addBtn) {
      const foodId = addBtn.dataset.id;
      const name = addBtn.dataset.name;
      const price = addBtn.dataset.price;
      const category = addBtn.dataset.category;
      const image = addBtn.dataset.image;
      
      const qtyInputId = addBtn.dataset.qtyInput;
      let qty = 1;
      if (qtyInputId) {
        const input = document.getElementById(qtyInputId);
        if (input) qty = parseInt(input.value, 10) || 1;
      }

      Cart.addItem({
        id: foodId,
        name: name,
        price: price,
        category: category,
        image: image
      }, qty);
    }
  });
});
