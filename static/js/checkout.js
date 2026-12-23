/**
 * PAWA MACHIPS - Checkout & Online Payment Management
 * Validates customer details, verifies cart, processes online payments (M-Pesa, Tigo, Airtel, Card),
 * and submits order with automatic SMS dispatch.
 */

document.addEventListener('DOMContentLoaded', () => {
  const checkoutForm = document.getElementById('checkout-form');
  const itemsContainer = document.getElementById('checkout-items-list');
  const totalAmountEl = document.getElementById('checkout-total-amount');
  const submitBtn = document.getElementById('place-order-btn');
  const errorAlert = document.getElementById('checkout-error-alert');
  const customerPhoneInput = document.getElementById('customer_phone');
  const paymentPhoneInput = document.getElementById('payment_phone');

  if (!checkoutForm) return;

  const cartItems = Cart.getItems();

  // If cart is empty, show empty state and disable checkout
  if (!cartItems || cartItems.length === 0) {
    if (itemsContainer) {
      itemsContainer.innerHTML = `
        <div class="empty-state" style="padding: 2rem 0;">
          <div class="empty-icon">🛒</div>
          <p>Your cart is empty. Please select food before checkout.</p>
          <a href="/menu" class="btn btn-primary btn-sm" style="margin-top: 1rem;">Go to Menu</a>
        </div>
      `;
    }
    if (submitBtn) submitBtn.disabled = true;
    return;
  }

  // Calculate order total
  let total = 0;
  let itemsHtml = '<ul style="margin: 0; padding: 0; list-style: none;">';
  
  cartItems.forEach(item => {
    const subtotal = item.price * item.quantity;
    total += subtotal;
    itemsHtml += `
      <li style="display: flex; justify-content: space-between; align-items: center; padding: 0.75rem 0; border-bottom: 1px solid var(--border);">
        <div>
          <div style="font-weight: 700; font-size: 0.95rem;">${item.name}</div>
          <div style="font-size: 0.8rem; color: var(--text-muted);">Qty: ${item.quantity} × ${formatTSh(item.price)}</div>
        </div>
        <div style="font-weight: 700; color: var(--secondary);">${formatTSh(subtotal)}</div>
      </li>
    `;
  });
  itemsHtml += '</ul>';

  if (itemsContainer) itemsContainer.innerHTML = itemsHtml;
  if (totalAmountEl) totalAmountEl.textContent = formatTSh(total);

  // Auto-sync customer delivery phone to payment phone
  if (customerPhoneInput && paymentPhoneInput) {
    customerPhoneInput.addEventListener('input', () => {
      if (!paymentPhoneInput.dataset.manuallyEdited) {
        paymentPhoneInput.value = customerPhoneInput.value;
      }
    });
    paymentPhoneInput.addEventListener('input', () => {
      paymentPhoneInput.dataset.manuallyEdited = "true";
    });
  }

  // Payment Option Selector Tabs
  let selectedMethod = "M-Pesa";
  const optionCards = document.querySelectorAll('.payment-option-card');
  const momoView = document.getElementById('momo-view');
  const cardView = document.getElementById('card-view');
  const cashView = document.getElementById('cash-view');
  const momoProviderName = document.getElementById('momo-provider-name');

  optionCards.forEach(card => {
    card.addEventListener('click', () => {
      optionCards.forEach(c => c.classList.remove('selected'));
      card.classList.add('selected');
      const radio = card.querySelector('input[type="radio"]');
      if (radio) radio.checked = true;

      selectedMethod = card.dataset.method;

      if (['M-Pesa', 'Tigo Pesa', 'Airtel Money'].includes(selectedMethod)) {
        if (momoView) momoView.style.display = 'block';
        if (cardView) cardView.style.display = 'none';
        if (cashView) cashView.style.display = 'none';
        if (momoProviderName) {
          if (selectedMethod === 'M-Pesa') momoProviderName.textContent = 'Vodacom M-Pesa';
          else if (selectedMethod === 'Tigo Pesa') momoProviderName.textContent = 'Tigo Pesa (Mixx by Yas)';
          else momoProviderName.textContent = 'Airtel Money';
        }
        if (submitBtn) submitBtn.innerHTML = `🔥 Pay via ${selectedMethod} & Place Order`;
      } else if (selectedMethod === 'Card') {
        if (momoView) momoView.style.display = 'none';
        if (cardView) cardView.style.display = 'block';
        if (cashView) cashView.style.display = 'none';
        if (submitBtn) submitBtn.innerHTML = `🔥 Pay via Card & Place Order`;
      } else {
        // Cash
        if (momoView) momoView.style.display = 'none';
        if (cardView) cardView.style.display = 'none';
        if (cashView) cashView.style.display = 'block';
        if (submitBtn) submitBtn.innerHTML = `🔥 Place Order (Pay on Delivery)`;
      }
    });
  });

  // Form submission handler
  checkoutForm.addEventListener('submit', async (e) => {
    e.preventDefault();

    if (errorAlert) {
      errorAlert.style.display = 'none';
      errorAlert.textContent = '';
    }

    const name = document.getElementById('customer_name').value.trim();
    const phone = document.getElementById('customer_phone').value.trim();
    const address = document.getElementById('customer_address').value.trim();
    const email = document.getElementById('customer_email') ? document.getElementById('customer_email').value.trim() : '';
    const notes = document.getElementById('order_notes') ? document.getElementById('order_notes').value.trim() : '';

    // Customer validation
    if (!name || name.length < 2) {
      showError('Please enter your full name.');
      return;
    }

    const cleanPhone = phone.replace(/[\s\-\(\)]/g, '');
    const tzPhonePattern = /^(\+?255|0)[67]\d{8}$/;
    if (!tzPhonePattern.test(cleanPhone)) {
      showError('Please enter a valid Tanzanian mobile phone number (e.g. 0712345678 or +255754123456).');
      return;
    }

    if (!address || address.length < 3) {
      showError('Please enter a specific delivery address or landmark.');
      return;
    }

    // Button loading state
    const originalBtnText = submitBtn.innerHTML;
    submitBtn.disabled = true;

    try {
      let paymentStatus = "Pending";
      let transactionId = null;

      // Online Transaction Processing
      if (['M-Pesa', 'Tigo Pesa', 'Airtel Money', 'Card'].includes(selectedMethod)) {
        submitBtn.innerHTML = `<span>⏳ Processing ${selectedMethod} payment...</span>`;

        const payPhone = (paymentPhoneInput && paymentPhoneInput.value.trim()) ? paymentPhoneInput.value.trim() : phone;

        const payResponse = await fetch('/api/payments/process', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          },
          body: JSON.stringify({
            payment_method: selectedMethod,
            phone: payPhone,
            amount: total
          })
        });

        const payData = await payResponse.json();
        if (!payResponse.ok || !payData.success) {
          throw new Error(payData.message || 'Payment processing failed. Please try again.');
        }

        paymentStatus = payData.payment_status || "Paid";
        transactionId = payData.transaction_id;

        submitBtn.innerHTML = `<span>✓ Payment Verified! Submitting order...</span>`;
      } else {
        submitBtn.innerHTML = `<span>Placing Order...</span>`;
      }

      // Order payload
      const orderPayload = {
        customer: {
          name: name,
          phone: phone,
          address: address,
          email: email
        },
        notes: notes,
        payment_method: selectedMethod,
        payment_status: paymentStatus,
        transaction_id: transactionId,
        items: cartItems.map(item => ({
          food_id: item.id,
          quantity: item.quantity
        }))
      };

      const response = await fetch('/api/orders', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify(orderPayload)
      });

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.message || 'Failed to place order. Please try again.');
      }

      // Order created successfully!
      // Clear localStorage cart
      localStorage.removeItem(Cart.KEY);
      Cart.updateBadge();

      // Show toast and redirect to confirmation
      showToast('Order placed successfully! SMS sent to your phone.', 'success');
      const orderNumber = data.order.order_number;
      setTimeout(() => {
        window.location.href = `/order-confirmation/${encodeURIComponent(orderNumber)}`;
      }, 500);

    } catch (err) {
      showError(err.message);
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalBtnText;
    }
  });

  function showError(msg) {
    if (errorAlert) {
      errorAlert.textContent = msg;
      errorAlert.style.display = 'block';
      errorAlert.scrollIntoView({ behavior: 'smooth', block: 'center' });
    } else {
      showToast(msg, 'error');
    }
  }
});
