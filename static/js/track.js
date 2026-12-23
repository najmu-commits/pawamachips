/**
 * PAWA MACHIPS - Order Tracking Client Module
 * Real-time order status lookup and visual stepper
 */

const ORDER_STEPS = ['Pending', 'Confirmed', 'Preparing', 'Ready', 'Out for Delivery', 'Completed'];

const STATUS_MESSAGES = {
  'Pending': 'Your order has been received and is awaiting confirmation from our Ubungo branch.',
  'Confirmed': 'Your order is confirmed! Our kitchen has accepted your meal request.',
  'Preparing': 'Chakula chako kinaandaliwa jikoni. Our chef is currently frying your crispy chips & grill.',
  'Ready': 'Your food is fresh, hot, and packed! Waiting for our delivery rider.',
  'Out for Delivery': 'Your order is on the way! Rider is en route to your delivery address.',
  'Completed': 'Order delivered! Asante sana for choosing PAWA MACHIPS. Karibu tena!',
  'Cancelled': 'This order was cancelled. Please contact our support if you have questions.'
};

document.addEventListener('DOMContentLoaded', () => {
  const trackForm = document.getElementById('order-tracking-form');
  const resultContainer = document.getElementById('tracking-result-container');
  const errorAlert = document.getElementById('track-error-alert');

  if (trackForm) {
    trackForm.addEventListener('submit', async (e) => {
      e.preventDefault();

      const orderNumber = document.getElementById('track_order_number').value.trim();
      const phone = document.getElementById('track_phone').value.trim();

      if (!orderNumber) {
        showTrackError('Please enter an order number (e.g. PM-20260903-001).');
        return;
      }

      fetchOrderStatus(orderNumber, phone);
    });
  }

  // If order number already present in URL, auto-fetch
  const currentUrl = new URL(window.location.href);
  const pathParts = window.location.pathname.split('/');
  if (pathParts.length >= 3 && pathParts[1] === 'track' && pathParts[2]) {
    const orderNum = decodeURIComponent(pathParts[2]);
    fetchOrderStatus(orderNum);
  }

  async function fetchOrderStatus(orderNumber, phone = '') {
    if (errorAlert) errorAlert.style.display = 'none';
    if (resultContainer) {
      resultContainer.innerHTML = `
        <div style="text-align: center; padding: 3rem 0;">
          <div class="spinner" style="font-size: 2rem; margin-bottom: 1rem;">⏳</div>
          <p>Checking status for order <strong>${orderNumber}</strong>...</p>
        </div>
      `;
    }

    try {
      let url = `/api/orders/${encodeURIComponent(orderNumber)}`;
      if (phone) url += `?phone=${encodeURIComponent(phone)}`;

      const res = await fetch(url);
      const data = await res.json();

      if (!res.ok || !data.success) {
        throw new Error(data.message || 'Order not found.');
      }

      renderTrackingDetails(data.data);

    } catch (err) {
      if (resultContainer) resultContainer.innerHTML = '';
      showTrackError(err.message);
    }
  }

  function showTrackError(msg) {
    if (errorAlert) {
      errorAlert.textContent = msg;
      errorAlert.style.display = 'block';
    } else if (typeof showToast === 'function') {
      showToast(msg, 'error');
    }
  }

  function renderTrackingDetails(order) {
    if (!resultContainer) return;

    const currentStatus = order.status;
    const isCancelled = currentStatus === 'Cancelled';
    const statusMsg = STATUS_MESSAGES[currentStatus] || 'Processing order';

    let stepperHtml = '<div class="stepper">';
    if (isCancelled) {
      stepperHtml += `
        <div class="step cancelled active" style="width: 100%;">
          <div class="step-circle" style="background: var(--secondary); color: #fff; border-color: var(--secondary);">✕</div>
          <div class="step-label" style="color: var(--secondary); font-size: 1rem;">Order Cancelled</div>
        </div>
      `;
    } else {
      const currentIndex = ORDER_STEPS.indexOf(currentStatus);

      ORDER_STEPS.forEach((stepName, idx) => {
        let stateClass = '';
        let iconContent = idx + 1;

        if (idx < currentIndex) {
          stateClass = 'completed';
          iconContent = '✓';
        } else if (idx === currentIndex) {
          stateClass = 'active';
        }

        stepperHtml += `
          <div class="step ${stateClass}">
            <div class="step-circle">${iconContent}</div>
            <div class="step-label">${stepName}</div>
          </div>
        `;
      });
    }
    stepperHtml += '</div>';

    let itemsListHtml = '';
    if (order.items && order.items.length > 0) {
      itemsListHtml = `
        <div style="margin-top: 2rem; border-top: 1px solid var(--border); padding-top: 1.5rem;">
          <h4 style="margin-bottom: 1rem;">Ordered Items</h4>
          <table style="width: 100%; border-collapse: collapse; font-size: 0.95rem;">
            <thead>
              <tr style="border-bottom: 2px solid var(--border); text-align: left; color: var(--text-muted);">
                <th style="padding: 0.5rem 0;">Food Item</th>
                <th style="padding: 0.5rem; text-align: center;">Qty</th>
                <th style="padding: 0.5rem 0; text-align: right;">Subtotal</th>
              </tr>
            </thead>
            <tbody>
      `;
      order.items.forEach(item => {
        itemsListHtml += `
          <tr style="border-bottom: 1px solid var(--border);">
            <td style="padding: 0.6rem 0; font-weight: 600;">${item.food_name}</td>
            <td style="padding: 0.6rem; text-align: center;">x${item.quantity}</td>
            <td style="padding: 0.6rem 0; text-align: right; color: var(--secondary); font-weight: 700;">${formatTSh(item.subtotal)}</td>
          </tr>
        `;
      });
      itemsListHtml += `
            </tbody>
          </table>
        </div>
      `;
    }

    resultContainer.innerHTML = `
      <div class="tracking-card">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1rem; border-bottom: 1px solid var(--border); padding-bottom: 1.25rem;">
          <div>
            <span style="font-size: 0.85rem; color: var(--text-muted); text-transform: uppercase;">Tracking Order</span>
            <h3 style="font-family: monospace; font-size: 1.5rem; color: var(--primary-hover); margin-top: 0.2rem;">${order.order_number}</h3>
          </div>
          <div>
            <span class="badge ${isCancelled ? 'badge-cancelled' : 'badge-preparing'}" style="font-size: 0.95rem; padding: 0.4rem 1rem;">
              ${order.status}
            </span>
          </div>
        </div>

        ${stepperHtml}

        <div style="background: var(--bg-main); border-radius: var(--radius-md); padding: 1.25rem; border-left: 4px solid var(--primary); margin: 1.5rem 0;">
          <div style="font-weight: 700; margin-bottom: 0.3rem;">Status Update:</div>
          <p style="color: var(--text-main); margin: 0;">${statusMsg}</p>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; font-size: 0.9rem; margin-top: 1.5rem;">
          <div>
            <strong style="color: var(--text-muted); display: block;">Customer Name:</strong>
            <span>${order.customer_name}</span>
          </div>
          <div>
            <strong style="color: var(--text-muted); display: block;">Phone Number:</strong>
            <span>${order.customer_phone}</span>
          </div>
          <div style="grid-column: 1 / -1;">
            <strong style="color: var(--text-muted); display: block;">Delivery Address:</strong>
            <span>${order.customer_address}</span>
          </div>
          ${order.notes ? `
            <div style="grid-column: 1 / -1;">
              <strong style="color: var(--text-muted); display: block;">Order Notes:</strong>
              <em>"${order.notes}"</em>
            </div>
          ` : ''}
          <div style="grid-column: 1 / -1; display: flex; justify-content: space-between; align-items: center; padding-top: 1rem; border-top: 1px dashed var(--border);">
            <strong style="font-size: 1.1rem;">Total Amount:</strong>
            <strong style="font-size: 1.3rem; color: var(--secondary);">${formatTSh(order.total_amount)}</strong>
          </div>
        </div>

        ${itemsListHtml}
      </div>
    `;
  }
});
