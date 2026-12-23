/**
 * PAWA MACHIPS - Admin Portal Interactive JavaScript
 * Order Status Updating, Food Management Modal CRUD, Availability Toggles
 */

document.addEventListener('DOMContentLoaded', () => {

  // 1. Order Status Quick Dropdown Handler
  document.querySelectorAll('.order-status-dropdown').forEach(select => {
    select.addEventListener('change', async (e) => {
      const orderId = select.dataset.orderId;
      const newStatus = select.value;
      const originalValue = select.dataset.originalStatus || newStatus;

      try {
        const res = await fetch(`/api/admin/orders/${orderId}/status`, {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          },
          body: JSON.stringify({ status: newStatus })
        });

        const data = await res.json();
        if (!res.ok || !data.success) {
          throw new Error(data.message || 'Failed to update order status.');
        }

        select.dataset.originalStatus = newStatus;
        if (typeof showToast === 'function') {
          showToast(`Order #${orderId} set to "${newStatus}"`, 'success');
        }

        // Update any nearby badge if present
        const badge = document.getElementById(`status-badge-${orderId}`);
        if (badge) {
          badge.textContent = newStatus;
          badge.className = `badge badge-${newStatus.toLowerCase().replace(/\s+/g, '-')}`;
        }

      } catch (err) {
        alert(err.message);
        select.value = originalValue;
      }
    });
  });

  // 2. Food Availability Toggle Handler
  document.querySelectorAll('.food-toggle-switch').forEach(switchInput => {
    switchInput.addEventListener('change', async (e) => {
      const foodId = switchInput.dataset.foodId;
      const isChecked = switchInput.checked;

      try {
        const res = await fetch(`/api/admin/foods/${foodId}/toggle`, {
          method: 'PATCH',
          headers: { 'Accept': 'application/json' }
        });

        const data = await res.json();
        if (!res.ok || !data.success) {
          throw new Error(data.message || 'Failed to toggle availability.');
        }

        const label = document.getElementById(`avail-label-${foodId}`);
        if (label) {
          label.textContent = data.available === 1 ? 'Available' : 'Unavailable';
          label.className = `badge ${data.available === 1 ? 'badge-available' : 'badge-unavailable'}`;
        }

        if (typeof showToast === 'function') {
          showToast(`Food #${foodId} is now ${data.available === 1 ? 'Available' : 'Unavailable'}`, 'info');
        }

      } catch (err) {
        alert(err.message);
        switchInput.checked = !isChecked; // revert
      }
    });
  });

  // 3. Delete Food Handler
  document.querySelectorAll('.delete-food-btn').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      const foodId = btn.dataset.foodId;
      const foodName = btn.dataset.foodName;

      if (!confirm(`Are you sure you want to delete "${foodName}"?`)) {
        return;
      }

      try {
        const res = await fetch(`/api/admin/foods/${foodId}`, {
          method: 'DELETE',
          headers: { 'Accept': 'application/json' }
        });

        const data = await res.json();
        if (!res.ok || !data.success) {
          throw new Error(data.message || 'Failed to delete food.');
        }

        alert(data.message);
        window.location.reload();

      } catch (err) {
        alert(err.message);
      }
    });
  });

  // 4. Modal Open/Close Management
  const modalAddFood = document.getElementById('modal-add-food');
  const modalEditFood = document.getElementById('modal-edit-food');

  const openAddFoodBtn = document.getElementById('open-add-food-btn');
  if (openAddFoodBtn && modalAddFood) {
    openAddFoodBtn.addEventListener('click', () => {
      modalAddFood.classList.add('active');
    });
  }

  // Close modals on [data-close-modal]
  document.querySelectorAll('[data-close-modal]').forEach(btn => {
    btn.addEventListener('click', () => {
      if (modalAddFood) modalAddFood.classList.remove('active');
      if (modalEditFood) modalEditFood.classList.remove('active');
    });
  });

  // Edit Food Modal Launcher
  document.querySelectorAll('.edit-food-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const id = btn.dataset.id;
      const name = btn.dataset.name;
      const price = btn.dataset.price;
      const category = btn.dataset.category;
      const desc = btn.dataset.description;
      const image = btn.dataset.image;
      const available = btn.dataset.available;

      if (modalEditFood) {
        document.getElementById('edit_food_id').value = id;
        document.getElementById('edit_food_name').value = name;
        document.getElementById('edit_food_price').value = price;
        document.getElementById('edit_food_category').value = category;
        document.getElementById('edit_food_desc').value = desc || '';
        document.getElementById('edit_food_image').value = image || 'default_food.svg';
        document.getElementById('edit_food_available').value = available;

        modalEditFood.classList.add('active');
      }
    });
  });

  // Form Submit for Add Food
  const formAddFood = document.getElementById('form-add-food');
  if (formAddFood) {
    formAddFood.addEventListener('submit', async (e) => {
      e.preventDefault();

      const payload = {
        name: document.getElementById('add_food_name').value.trim(),
        price: parseFloat(document.getElementById('add_food_price').value),
        category: document.getElementById('add_food_category').value.trim(),
        description: document.getElementById('add_food_desc').value.trim(),
        image: document.getElementById('add_food_image').value.trim() || 'default_food.svg',
        available: parseInt(document.getElementById('add_food_available').value, 10)
      };

      try {
        const res = await fetch('/api/admin/foods', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          },
          body: JSON.stringify(payload)
        });

        const data = await res.json();
        if (!res.ok || !data.success) {
          throw new Error(data.message || 'Failed to add food item.');
        }

        alert(data.message);
        window.location.reload();

      } catch (err) {
        alert(err.message);
      }
    });
  }

  // Form Submit for Edit Food
  const formEditFood = document.getElementById('form-edit-food');
  if (formEditFood) {
    formEditFood.addEventListener('submit', async (e) => {
      e.preventDefault();

      const foodId = document.getElementById('edit_food_id').value;
      const payload = {
        name: document.getElementById('edit_food_name').value.trim(),
        price: parseFloat(document.getElementById('edit_food_price').value),
        category: document.getElementById('edit_food_category').value.trim(),
        description: document.getElementById('edit_food_desc').value.trim(),
        image: document.getElementById('edit_food_image').value.trim(),
        available: parseInt(document.getElementById('edit_food_available').value, 10)
      };

      try {
        const res = await fetch(`/api/admin/foods/${foodId}`, {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          },
          body: JSON.stringify(payload)
        });

        const data = await res.json();
        if (!res.ok || !data.success) {
          throw new Error(data.message || 'Failed to update food item.');
        }

        alert(data.message);
        window.location.reload();

      } catch (err) {
        alert(err.message);
      }
    });
  }

  // 6. Admin Payment Status Quick Updater
  document.querySelectorAll('.update-payment-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      const orderId = btn.dataset.orderId;
      const status = btn.dataset.status;

      try {
        const res = await fetch(`/api/admin/orders/${orderId}/payment`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          },
          body: JSON.stringify({ payment_status: status })
        });

        const data = await res.json();
        if (!res.ok || !data.success) {
          throw new Error(data.message || 'Failed to update payment status.');
        }

        const badge = document.getElementById('payment-status-badge');
        if (badge) {
          badge.textContent = status;
          badge.className = status === 'Paid' ? 'badge badge-completed' : 'badge badge-pending';
        }

        if (typeof showToast === 'function') {
          showToast(`Payment status updated to "${status}"`, 'success');
        } else {
          alert(`Payment status set to "${status}"`);
        }
      } catch (err) {
        alert(err.message);
      }
    });
  });

});
