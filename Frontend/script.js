/* ============================================================
   FOODIE EXPRESS — Frontend JavaScript (Fetch API)
   ============================================================ */

const API_BASE = '';

// ─── Toast Notification System ───
function showToast(message, type = 'success') {
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }
    const icons = { success: 'fa-check-circle', error: 'fa-exclamation-circle', info: 'fa-info-circle' };
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<i class="fas ${icons[type] || icons.info}"></i><span>${message}</span>`;
    container.appendChild(toast);
    setTimeout(() => {
        toast.classList.add('removing');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ─── Fetch Wrapper ───
async function apiCall(endpoint, options = {}) {
    try {
        const url = `${API_BASE}${endpoint}`;
        const config = { headers: { 'Content-Type': 'application/json' }, ...options };
        if (config.body && typeof config.body === 'object') config.body = JSON.stringify(config.body);
        const response = await fetch(url, config);
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'API Error');
        return data;
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// ─── Session Management ───
function getLoggedInCustomer() {
    try {
        const data = sessionStorage.getItem('foodie_customer');
        return data ? JSON.parse(data) : null;
    } catch (e) {
        console.error('Error parsing customer data from sessionStorage:', e);
        sessionStorage.removeItem('foodie_customer');
        return null;
    }
}

function setLoggedInCustomer(customer) {
    sessionStorage.setItem('foodie_customer', JSON.stringify(customer));
}

async function logoutCustomer() {
    const customer = getLoggedInCustomer();
    if (customer) {
        try {
            const cartItems = await apiCall(`/cart/?customer=${encodeURIComponent(customer.full_name)}`);
            if (cartItems && cartItems.length > 0) {
                await Promise.all(cartItems.map(item => 
                    apiCall(`/cart/delete/${item._id}/`, { method: 'DELETE' }).catch(() => {})
                ));
            }
        } catch (e) {
            console.error('Error clearing cart on logout:', e);
        }
    }
    sessionStorage.removeItem('foodie_customer');
    updateNavUser();
    showToast('Logged out successfully', 'info');
    setTimeout(() => {
        window.location.href = 'login.html';
    }, 500);
}

// ─── Update Nav User Display ───
function updateNavUser() {
    const userEl = document.getElementById('nav-user');
    if (!userEl) return;
    const customer = getLoggedInCustomer();
    if (customer) {
        userEl.innerHTML = `<i class="fas fa-user"></i> ${customer.full_name.split(' ')[0]}`;
        userEl.onclick = () => {
            if (confirm('Do you want to logout?')) logoutCustomer();
        };
    } else {
        userEl.innerHTML = `<i class="fas fa-user"></i> Login`;
        userEl.onclick = () => window.location.href = 'login.html';
    }
}

// ─── Update Cart Badge ───
function updateCartBadge() {
    const badge = document.getElementById('cart-badge');
    if (!badge) return;
    const customer = getLoggedInCustomer();
    if (!customer) { badge.textContent = '0'; return; }
    apiCall(`/cart/?customer=${encodeURIComponent(customer.full_name)}`)
        .then(items => { badge.textContent = items.length || 0; })
        .catch(() => { badge.textContent = '0'; });
}

// ─── Navbar Scroll Effect ───
window.addEventListener('scroll', () => {
    const navbar = document.querySelector('.navbar');
    if (navbar) navbar.classList.toggle('scrolled', window.scrollY > 50);
});

// ─── Mobile Menu ───
function toggleMobileMenu() {
    const links = document.querySelector('.nav-links');
    if (links) links.classList.toggle('open');
}

// ============================================================
// PAGE INITIALIZATION
// ============================================================

document.addEventListener('DOMContentLoaded', () => {
    updateNavUser();
    updateCartBadge();

    const page = document.body.dataset.page;
    switch (page) {
        case 'home': initHomePage(); break;
        case 'register': initRegisterPage(); break;
        case 'login': initLoginPage(); break;
        case 'restaurants': initRestaurantsPage(); break;
        case 'menu': initMenuPage(); break;
        case 'cart': initCartPage(); break;
        case 'orders': initOrdersPage(); break;
        case 'dashboard': initDashboardPage(); break;
    }
});

// ============================================================
// HOME PAGE
// ============================================================

async function initHomePage() {
    loadFeaturedRestaurants();
    loadPopularFoods();

    const searchBtn = document.getElementById('hero-search-btn');
    const searchInput = document.getElementById('hero-search-input');
    if (searchBtn) {
        searchBtn.addEventListener('click', () => {
            const q = searchInput.value.trim();
            if (q) window.location.href = `restaurants.html?search=${encodeURIComponent(q)}`;
        });
    }
    if (searchInput) {
        searchInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                const q = searchInput.value.trim();
                if (q) window.location.href = `restaurants.html?search=${encodeURIComponent(q)}`;
            }
        });
    }
}

async function loadFeaturedRestaurants() {
    const grid = document.getElementById('featured-restaurants');
    if (!grid) return;
    try {
        const restaurants = await apiCall('/restaurants/');
        grid.innerHTML = restaurants.slice(0, 6).map(r => createRestaurantCard(r)).join('');
    } catch (e) {
        grid.innerHTML = '<p class="empty-state"><i class="fas fa-exclamation-triangle"></i><br>Could not load restaurants. Make sure the backend is running.</p>';
    }
}

async function loadPopularFoods() {
    const grid = document.getElementById('popular-foods');
    if (!grid) return;
    try {
        const foods = await apiCall('/foods/');
        const shuffled = foods.sort(() => 0.5 - Math.random());
        grid.innerHTML = shuffled.slice(0, 8).map(f => createFoodCard(f)).join('');
    } catch (e) {
        grid.innerHTML = '<p class="empty-state"><i class="fas fa-exclamation-triangle"></i><br>Could not load food items.</p>';
    }
}

// ============================================================
// REGISTER PAGE
// ============================================================

function initRegisterPage() {
    const form = document.getElementById('register-form');
    if (!form) return;
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = {
            full_name: document.getElementById('reg-name').value,
            email: document.getElementById('reg-email').value,
            phone: document.getElementById('reg-phone').value,
            address: document.getElementById('reg-address').value,
            city: document.getElementById('reg-city').value,
            password: document.getElementById('reg-password').value,
        };
        try {
            const result = await apiCall('/customers/add/', { method: 'POST', body: data });
            showToast('Registration successful! Please login.', 'success');
            setTimeout(() => window.location.href = 'login.html', 1500);
        } catch (err) {
            showToast(err.message || 'Registration failed', 'error');
        }
    });
}

// ============================================================
// LOGIN PAGE
// ============================================================

function initLoginPage() {
    const form = document.getElementById('login-form');
    if (!form) return;
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = {
            email: document.getElementById('login-email').value,
            password: document.getElementById('login-password').value,
        };
        try {
            const result = await apiCall('/customers/login/', { method: 'POST', body: data });
            setLoggedInCustomer(result.customer);
            showToast(`Welcome back, ${result.customer.full_name}!`, 'success');
            setTimeout(() => window.location.href = 'index.html', 1000);
        } catch (err) {
            showToast(err.message || 'Login failed', 'error');
        }
    });
}

// ============================================================
// RESTAURANTS PAGE
// ============================================================

async function initRestaurantsPage() {
    const params = new URLSearchParams(window.location.search);
    const initialSearch = params.get('search') || '';
    const searchInput = document.getElementById('restaurant-search');
    const cuisineFilter = document.getElementById('cuisine-filter');
    const locationFilter = document.getElementById('location-filter');

    if (searchInput && initialSearch) searchInput.value = initialSearch;

    await loadRestaurants(initialSearch);

    if (searchInput) {
        searchInput.addEventListener('input', debounce(() => loadRestaurants(searchInput.value, cuisineFilter?.value, locationFilter?.value), 300));
    }
    if (cuisineFilter) cuisineFilter.addEventListener('change', () => loadRestaurants(searchInput?.value, cuisineFilter.value, locationFilter?.value));
    if (locationFilter) locationFilter.addEventListener('change', () => loadRestaurants(searchInput?.value, cuisineFilter?.value, locationFilter.value));
}

async function loadRestaurants(search = '', cuisine = '', location = '') {
    const grid = document.getElementById('restaurants-grid');
    if (!grid) return;
    grid.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';
    try {
        let url = '/restaurants/?';
        if (search) url += `search=${encodeURIComponent(search)}&`;
        if (cuisine) url += `cuisine=${encodeURIComponent(cuisine)}&`;
        if (location) url += `location=${encodeURIComponent(location)}&`;
        const restaurants = await apiCall(url);
        if (restaurants.length === 0) {
            grid.innerHTML = '<div class="empty-state"><i class="fas fa-store-slash"></i><h3>No restaurants found</h3><p>Try a different search term</p></div>';
            return;
        }
        grid.innerHTML = restaurants.map(r => createRestaurantCard(r)).join('');
    } catch (e) {
        grid.innerHTML = '<div class="empty-state"><i class="fas fa-exclamation-triangle"></i><h3>Error loading restaurants</h3><p>Make sure the backend server is running</p></div>';
    }
}

// ============================================================
// MENU PAGE
// ============================================================

async function initMenuPage() {
    const params = new URLSearchParams(window.location.search);
    const restaurantName = params.get('restaurant');
    if (!restaurantName) {
        showToast('No restaurant selected', 'error');
        return;
    }

    // Load restaurant info
    try {
        const restaurants = await apiCall(`/restaurants/?search=${encodeURIComponent(restaurantName)}`);
        const restaurant = restaurants.find(r => r.restaurant_name === restaurantName) || restaurants[0];
        if (restaurant) renderRestaurantHeader(restaurant);
    } catch (e) { console.error(e); }

    // Load food items
    try {
        const foods = await apiCall(`/foods/?restaurant=${encodeURIComponent(restaurantName)}`);
        renderMenuItems(foods);
    } catch (e) {
        document.getElementById('menu-grid').innerHTML = '<div class="empty-state"><i class="fas fa-utensils"></i><h3>No items found</h3></div>';
    }
}

function renderRestaurantHeader(r) {
    const container = document.getElementById('restaurant-detail');
    if (!container) return;
    container.innerHTML = `
        <img src="${r.image_url || 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=1200&h=400&fit=crop'}" alt="${r.restaurant_name}" class="restaurant-banner">
        <div class="restaurant-info">
            <div class="info-left">
                <h1>${r.restaurant_name}</h1>
                <div class="info-meta">
                    <span><i class="fas fa-utensils"></i> ${r.cuisine}</span>
                    <span><i class="fas fa-map-marker-alt"></i> ${r.location}</span>
                    <span><i class="fas fa-user"></i> ${r.owner_name}</span>
                </div>
            </div>
            <div class="info-right">
                <div class="rating-badge"><i class="fas fa-star"></i> ${r.rating}</div>
            </div>
        </div>
    `;
}

function renderMenuItems(foods) {
    // Build category tabs
    const categories = ['All', ...new Set(foods.map(f => f.category))];
    const tabsEl = document.getElementById('category-tabs');
    if (tabsEl) {
        tabsEl.innerHTML = categories.map((c, i) =>
            `<button class="category-tab ${i === 0 ? 'active' : ''}" data-category="${c}" onclick="filterMenuCategory('${c}')">${c}</button>`
        ).join('');
    }

    window._menuFoods = foods;
    renderFoodGrid(foods);
}

function filterMenuCategory(category) {
    document.querySelectorAll('.category-tab').forEach(t => t.classList.remove('active'));
    document.querySelector(`.category-tab[data-category="${category}"]`)?.classList.add('active');
    const foods = window._menuFoods || [];
    const filtered = category === 'All' ? foods : foods.filter(f => f.category === category);
    renderFoodGrid(filtered);
}

function renderFoodGrid(foods) {
    const grid = document.getElementById('menu-grid');
    if (!grid) return;
    if (foods.length === 0) {
        grid.innerHTML = '<div class="empty-state"><i class="fas fa-hamburger"></i><h3>No items in this category</h3></div>';
        return;
    }
    grid.innerHTML = foods.map(f => createFoodCard(f, true)).join('');
}

// ============================================================
// CART PAGE
// ============================================================

async function initCartPage() {
    await loadCartItems();
}

async function loadCartItems() {
    const container = document.getElementById('cart-items');
    const summaryEl = document.getElementById('cart-summary-content');
    const customer = getLoggedInCustomer();

    if (!customer) {
        container.innerHTML = '<div class="empty-cart"><i class="fas fa-shopping-cart"></i><h3>Please login to view cart</h3><p>Login to add items to your cart</p><a href="login.html" class="btn btn-primary">Login Now</a></div>';
        if (summaryEl) summaryEl.style.display = 'none';
        return;
    }

    try {
        const items = await apiCall(`/cart/?customer=${encodeURIComponent(customer.full_name)}`);
        if (items.length === 0) {
            container.innerHTML = '<div class="empty-cart"><i class="fas fa-shopping-cart"></i><h3>Your cart is empty</h3><p>Browse restaurants and add delicious items!</p><a href="restaurants.html" class="btn btn-primary">Browse Restaurants</a></div>';
            if (summaryEl) summaryEl.style.display = 'none';
            return;
        }

        container.innerHTML = items.map(item => `
            <div class="cart-item" data-id="${item._id}">
                <div class="cart-item-image">
                    <img src="${item.image_url || 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=200&h=160&fit=crop'}" alt="${item.food_name}">
                </div>
                <div class="cart-item-details">
                    <h3>${item.food_name}</h3>
                    <p class="cart-restaurant"><i class="fas fa-store"></i> ${item.restaurant_name || ''}</p>
                    <div class="cart-item-actions">
                        <div class="quantity-control">
                            <button onclick="updateCartQty('${item._id}', ${item.quantity - 1}, ${item.price})"><i class="fas fa-minus"></i></button>
                            <span class="qty-value">${item.quantity}</span>
                            <button onclick="updateCartQty('${item._id}', ${item.quantity + 1}, ${item.price})"><i class="fas fa-plus"></i></button>
                        </div>
                        <span class="item-price">₹${item.total_price}</span>
                        <button class="remove-btn" onclick="removeCartItem('${item._id}')"><i class="fas fa-trash-alt"></i></button>
                    </div>
                </div>
            </div>
        `).join('');

        // Update summary
        const subtotal = items.reduce((sum, i) => sum + (i.total_price || 0), 0);
        const delivery = subtotal > 500 ? 0 : 49;
        const tax = Math.round(subtotal * 0.05);
        const total = subtotal + delivery + tax;

        if (summaryEl) {
            summaryEl.style.display = 'block';
            summaryEl.innerHTML = `
                <h3>Order Summary</h3>
                <div class="summary-row"><span class="label">Subtotal</span><span class="value">₹${subtotal}</span></div>
                <div class="summary-row"><span class="label">Delivery Fee</span><span class="value">${delivery === 0 ? '<span style="color:var(--success)">FREE</span>' : '₹' + delivery}</span></div>
                <div class="summary-row"><span class="label">Tax (5%)</span><span class="value">₹${tax}</span></div>
                <div class="summary-row total"><span class="label">Total</span><span class="value">₹${total}</span></div>
                <button class="checkout-btn" onclick="checkout(${total})"><i class="fas fa-lock"></i> Place Order — ₹${total}</button>
            `;
        }
        updateCartBadge();
    } catch (e) {
        container.innerHTML = '<div class="empty-state"><i class="fas fa-exclamation-triangle"></i><h3>Error loading cart</h3><p>Make sure the backend server is running</p></div>';
    }
}

async function updateCartQty(id, newQty, price) {
    if (newQty < 1) { removeCartItem(id); return; }
    try {
        await apiCall(`/cart/update/${id}/`, { method: 'PUT', body: { quantity: newQty, price: price } });
        loadCartItems();
    } catch (e) { showToast('Error updating cart', 'error'); }
}

async function removeCartItem(id) {
    try {
        await apiCall(`/cart/delete/${id}/`, { method: 'DELETE' });
        showToast('Item removed from cart', 'info');
        loadCartItems();
    } catch (e) { showToast('Error removing item', 'error'); }
}

async function checkout(total) {
    const customer = getLoggedInCustomer();
    if (!customer) { showToast('Please login first', 'error'); return; }

    try {
        const cartItems = await apiCall(`/cart/?customer=${encodeURIComponent(customer.full_name)}`);
        if (cartItems.length === 0) { showToast('Cart is empty', 'error'); return; }

        // Group items by restaurant
        const grouped = {};
        cartItems.forEach(item => {
            const rn = item.restaurant_name || 'Unknown';
            if (!grouped[rn]) grouped[rn] = [];
            grouped[rn].push(item);
        });

        // Create orders per restaurant
        for (const [restaurant, items] of Object.entries(grouped)) {
            const orderItems = items.map(i => `${i.food_name} x${i.quantity}`).join(', ');
            const orderTotal = items.reduce((s, i) => s + (i.total_price || 0), 0);
            await apiCall('/orders/add/', {
                method: 'POST',
                body: {
                    customer_name: customer.full_name,
                    restaurant_name: restaurant,
                    order_items: orderItems,
                    total_amount: orderTotal,
                    payment_status: 'Paid',
                    delivery_status: 'Preparing'
                }
            });
        }

        // Clear cart
        for (const item of cartItems) {
            await apiCall(`/cart/delete/${item._id}/`, { method: 'DELETE' });
        }

        showToast('Order placed successfully! 🎉', 'success');
        updateCartBadge();
        setTimeout(() => window.location.href = 'orders.html', 1500);
    } catch (e) {
        showToast('Error placing order', 'error');
    }
}

// ============================================================
// ORDERS PAGE
// ============================================================

async function initOrdersPage() {
    await loadOrders();
}

async function loadOrders() {
    const container = document.getElementById('orders-list');
    if (!container) return;
    const customer = getLoggedInCustomer();

    if (!customer) {
        container.innerHTML = '<div class="empty-state"><i class="fas fa-receipt"></i><h3>Please login to view orders</h3><a href="login.html" class="btn btn-primary" style="margin-top:1rem">Login Now</a></div>';
        return;
    }

    try {
        const orders = await apiCall(`/orders/?customer=${encodeURIComponent(customer.full_name)}`);
        if (orders.length === 0) {
            container.innerHTML = '<div class="empty-state"><i class="fas fa-receipt"></i><h3>No orders yet</h3><p>Start ordering delicious food!</p><a href="restaurants.html" class="btn btn-primary" style="margin-top:1rem">Browse Restaurants</a></div>';
            return;
        }
        container.innerHTML = orders.reverse().map(o => createOrderCard(o)).join('');
    } catch (e) {
        container.innerHTML = '<div class="empty-state"><i class="fas fa-exclamation-triangle"></i><h3>Error loading orders</h3></div>';
    }
}

function createOrderCard(o) {
    const statusClass = (o.delivery_status || '').toLowerCase().replace(/\s+/g, '-');
    const payClass = (o.payment_status || '').toLowerCase();
    const steps = ['Preparing', 'Out for Delivery', 'Delivered'];
    const currentStep = steps.map(s => s.toLowerCase()).indexOf((o.delivery_status || '').toLowerCase());

    return `
        <div class="order-card">
            <div class="order-header">
                <span class="order-id">Order #${o._id}</span>
                <span class="status-badge ${statusClass}">${o.delivery_status}</span>
            </div>
            <div class="order-body">
                <div class="order-info">
                    <h3>${o.order_items}</h3>
                    <p class="order-restaurant"><i class="fas fa-store"></i> ${o.restaurant_name}</p>
                </div>
                <div class="order-amount">
                    <div class="amount">₹${o.total_amount}</div>
                    <span class="status-badge ${payClass}">${o.payment_status}</span>
                </div>
            </div>
            ${o.delivery_status !== 'Cancelled' ? `
            <div class="delivery-tracker">
                ${steps.map((step, i) => `
                    <div class="tracker-step ${i < currentStep ? 'completed' : ''} ${i === currentStep ? 'active' : ''}">
                        <div class="step-icon"><i class="fas ${i === 0 ? 'fa-fire-burner' : i === 1 ? 'fa-motorcycle' : 'fa-check'}"></i></div>
                        <span class="step-label">${step}</span>
                    </div>
                `).join('')}
            </div>
            ` : ''}
        </div>
    `;
}

// ============================================================
// ADMIN DASHBOARD
// ============================================================

let dashboardData = { customers: [], restaurants: [], foods: [], orders: [] };

async function initDashboardPage() {
    await loadDashboardData();
    setupDashboardTabs();
}

async function loadDashboardData() {
    try {
        const [customers, restaurants, foods, orders] = await Promise.all([
            apiCall('/customers/'),
            apiCall('/restaurants/'),
            apiCall('/foods/'),
            apiCall('/orders/')
        ]);
        dashboardData = { customers, restaurants, foods, orders };
        updateDashboardStats();
        renderDashboardTable('customers');
    } catch (e) {
        showToast('Error loading dashboard data', 'error');
    }
}

function updateDashboardStats() {
    const el = (id) => document.getElementById(id);
    if (el('stat-customers')) el('stat-customers').textContent = dashboardData.customers.length;
    if (el('stat-restaurants')) el('stat-restaurants').textContent = dashboardData.restaurants.length;
    if (el('stat-foods')) el('stat-foods').textContent = dashboardData.foods.length;
    if (el('stat-orders')) el('stat-orders').textContent = dashboardData.orders.length;
}

function setupDashboardTabs() {
    document.querySelectorAll('.dashboard-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.dashboard-tab').forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            renderDashboardTable(tab.dataset.tab);
        });
    });
}

function renderDashboardTable(type) {
    const wrapper = document.getElementById('table-content');
    if (!wrapper) return;

    const configs = {
        customers: {
            title: 'Customers',
            headers: ['ID', 'Name', 'Email', 'Phone', 'City', 'Actions'],
            rows: dashboardData.customers.map(c => `
                <tr>
                    <td>${c._id}</td>
                    <td>${c.full_name}</td>
                    <td>${c.email}</td>
                    <td>${c.phone}</td>
                    <td>${c.city}</td>
                    <td><div class="table-actions">
                        <button onclick="editItem('customers', '${c._id}')" title="Edit"><i class="fas fa-edit"></i></button>
                        <button class="delete-btn" onclick="deleteItem('customers', '${c._id}')" title="Delete"><i class="fas fa-trash"></i></button>
                    </div></td>
                </tr>
            `)
        },
        restaurants: {
            title: 'Restaurants',
            headers: ['ID', 'Name', 'Owner', 'Location', 'Cuisine', 'Rating', 'Actions'],
            rows: dashboardData.restaurants.map(r => `
                <tr>
                    <td>${r._id}</td>
                    <td>${r.restaurant_name}</td>
                    <td>${r.owner_name}</td>
                    <td>${r.location}</td>
                    <td>${r.cuisine}</td>
                    <td><span style="color:#ffc107"><i class="fas fa-star"></i></span> ${r.rating}</td>
                    <td><div class="table-actions">
                        <button onclick="editItem('restaurants', '${r._id}')" title="Edit"><i class="fas fa-edit"></i></button>
                        <button class="delete-btn" onclick="deleteItem('restaurants', '${r._id}')" title="Delete"><i class="fas fa-trash"></i></button>
                    </div></td>
                </tr>
            `)
        },
        foods: {
            title: 'Food Items',
            headers: ['ID', 'Name', 'Restaurant', 'Category', 'Price', 'Status', 'Actions'],
            rows: dashboardData.foods.map(f => `
                <tr>
                    <td>${f._id}</td>
                    <td>${f.food_name}</td>
                    <td>${f.restaurant_name}</td>
                    <td>${f.category}</td>
                    <td>₹${f.price}</td>
                    <td><span class="status-badge ${f.availability === 'Available' ? 'delivered' : 'cancelled'}">${f.availability}</span></td>
                    <td><div class="table-actions">
                        <button onclick="editItem('foods', '${f._id}')" title="Edit"><i class="fas fa-edit"></i></button>
                        <button class="delete-btn" onclick="deleteItem('foods', '${f._id}')" title="Delete"><i class="fas fa-trash"></i></button>
                    </div></td>
                </tr>
            `)
        },
        orders: {
            title: 'Orders',
            headers: ['ID', 'Customer', 'Restaurant', 'Items', 'Amount', 'Payment', 'Delivery', 'Actions'],
            rows: dashboardData.orders.map(o => `
                <tr>
                    <td>${o._id}</td>
                    <td>${o.customer_name}</td>
                    <td>${o.restaurant_name}</td>
                    <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${o.order_items}</td>
                    <td>₹${o.total_amount}</td>
                    <td><span class="status-badge ${(o.payment_status||'').toLowerCase()}">${o.payment_status}</span></td>
                    <td><span class="status-badge ${(o.delivery_status||'').toLowerCase().replace(/\s+/g,'-')}">${o.delivery_status}</span></td>
                    <td><div class="table-actions">
                        <button onclick="editItem('orders', '${o._id}')" title="Edit"><i class="fas fa-edit"></i></button>
                        <button class="delete-btn" onclick="deleteItem('orders', '${o._id}')" title="Delete"><i class="fas fa-trash"></i></button>
                    </div></td>
                </tr>
            `)
        }
    };

    const config = configs[type];
    wrapper.innerHTML = `
        <div class="data-table-wrapper">
            <div class="table-header">
                <h3>${config.title} (${config.rows.length})</h3>
                <button class="btn btn-primary btn-sm" onclick="showAddModal('${type}')"><i class="fas fa-plus"></i> Add ${config.title.slice(0, -1)}</button>
            </div>
            <table class="data-table">
                <thead><tr>${config.headers.map(h => `<th>${h}</th>`).join('')}</tr></thead>
                <tbody>${config.rows.join('') || '<tr><td colspan="99" class="empty-state">No data found</td></tr>'}</tbody>
            </table>
        </div>
    `;
}

// ─── Dashboard CRUD ───
async function deleteItem(type, id) {
    if (!confirm('Are you sure you want to delete this item?')) return;
    const endpoints = { customers: 'customers', restaurants: 'restaurants', foods: 'foods', orders: 'orders' };
    try {
        await apiCall(`/${endpoints[type]}/delete/${id}/`, { method: 'DELETE' });
        showToast('Deleted successfully', 'success');
        await loadDashboardData();
        renderDashboardTable(type);
    } catch (e) {
        showToast('Error deleting item', 'error');
    }
}

function editItem(type, id) {
    const item = dashboardData[type].find(i => i._id === id);
    if (!item) return;
    showAddModal(type, item);
}

function showAddModal(type, editItem = null) {
    const overlay = document.getElementById('modal-overlay');
    const modalBody = document.getElementById('modal-body');
    const modalTitle = document.getElementById('modal-title');
    if (!overlay || !modalBody) return;

    const isEdit = !!editItem;
    modalTitle.textContent = isEdit ? `Edit ${type.slice(0, -1)}` : `Add ${type.slice(0, -1)}`;

    const fields = {
        customers: [
            { name: 'full_name', label: 'Full Name', value: editItem?.full_name || '' },
            { name: 'email', label: 'Email', type: 'email', value: editItem?.email || '' },
            { name: 'phone', label: 'Phone', value: editItem?.phone || '' },
            { name: 'address', label: 'Address', value: editItem?.address || '' },
            { name: 'city', label: 'City', value: editItem?.city || '' },
            { name: 'password', label: 'Password', type: 'password', value: editItem?.password || '' },
        ],
        restaurants: [
            { name: 'restaurant_name', label: 'Restaurant Name', value: editItem?.restaurant_name || '' },
            { name: 'owner_name', label: 'Owner Name', value: editItem?.owner_name || '' },
            { name: 'location', label: 'Location', value: editItem?.location || '' },
            { name: 'cuisine', label: 'Cuisine', value: editItem?.cuisine || '' },
            { name: 'rating', label: 'Rating', type: 'number', value: editItem?.rating || '' },
            { name: 'image_url', label: 'Image URL', value: editItem?.image_url || '' },
        ],
        foods: [
            { name: 'food_name', label: 'Food Name', value: editItem?.food_name || '' },
            { name: 'restaurant_name', label: 'Restaurant Name', value: editItem?.restaurant_name || '' },
            { name: 'category', label: 'Category', value: editItem?.category || '' },
            { name: 'price', label: 'Price', type: 'number', value: editItem?.price || '' },
            { name: 'availability', label: 'Availability', type: 'select', options: ['Available', 'Out of Stock'], value: editItem?.availability || 'Available' },
            { name: 'image_url', label: 'Image URL', value: editItem?.image_url || '' },
        ],
        orders: [
            { name: 'customer_name', label: 'Customer Name', value: editItem?.customer_name || '' },
            { name: 'restaurant_name', label: 'Restaurant Name', value: editItem?.restaurant_name || '' },
            { name: 'order_items', label: 'Order Items', value: editItem?.order_items || '' },
            { name: 'total_amount', label: 'Total Amount', type: 'number', value: editItem?.total_amount || '' },
            { name: 'payment_status', label: 'Payment Status', type: 'select', options: ['Pending', 'Paid'], value: editItem?.payment_status || 'Pending' },
            { name: 'delivery_status', label: 'Delivery Status', type: 'select', options: ['Preparing', 'Out for Delivery', 'Delivered', 'Cancelled'], value: editItem?.delivery_status || 'Preparing' },
        ]
    };

    modalBody.innerHTML = `
        <form id="modal-form">
            ${fields[type].map(f => {
                if (f.type === 'select') {
                    return `<div class="form-group"><label>${f.label}</label><select class="form-control" name="${f.name}">${f.options.map(o => `<option value="${o}" ${o === f.value ? 'selected' : ''}>${o}</option>`).join('')}</select></div>`;
                }
                return `<div class="form-group"><label>${f.label}</label><input class="form-control" type="${f.type || 'text'}" name="${f.name}" value="${f.value}" placeholder="${f.label}" ${f.type === 'number' ? 'step="0.1"' : ''} required></div>`;
            }).join('')}
            <button type="submit" class="btn btn-primary btn-block">${isEdit ? 'Update' : 'Add'} ${type.slice(0, -1)}</button>
        </form>
    `;

    overlay.classList.add('active');

    document.getElementById('modal-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData);

        const endpoints = { customers: 'customers', restaurants: 'restaurants', foods: 'foods', orders: 'orders' };
        try {
            if (isEdit) {
                await apiCall(`/${endpoints[type]}/update/${editItem._id}/`, { method: 'PUT', body: data });
                showToast('Updated successfully', 'success');
            } else {
                await apiCall(`/${endpoints[type]}/add/`, { method: 'POST', body: data });
                showToast('Added successfully', 'success');
            }
            closeModal();
            await loadDashboardData();
            renderDashboardTable(type);
        } catch (err) {
            showToast(err.message || 'Operation failed', 'error');
        }
    });
}

function closeModal() {
    const overlay = document.getElementById('modal-overlay');
    if (overlay) overlay.classList.remove('active');
}

// ============================================================
// SHARED CARD COMPONENTS
// ============================================================

function createRestaurantCard(r) {
    const deliveryTimes = ['25-35 min', '30-40 min', '20-30 min', '35-45 min', '15-25 min'];
    const deliveryTime = deliveryTimes[Math.floor(Math.random() * deliveryTimes.length)];
    return `
        <div class="restaurant-card" onclick="window.location.href='menu.html?restaurant=${encodeURIComponent(r.restaurant_name)}'">
            <div class="card-image">
                <img src="${r.image_url || 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?w=800&h=500&fit=crop'}" alt="${r.restaurant_name}" loading="lazy">
                <span class="card-badge"><i class="fas fa-star"></i> ${r.rating}</span>
                <span class="card-location"><i class="fas fa-map-marker-alt"></i> ${r.location}</span>
            </div>
            <div class="card-body">
                <h3>${r.restaurant_name}</h3>
                <p class="card-cuisine">${r.cuisine}</p>
                <div class="card-footer-info">
                    <span class="delivery-time"><i class="fas fa-clock"></i> ${deliveryTime}</span>
                    <button class="card-view-btn">View Menu</button>
                </div>
            </div>
        </div>
    `;
}

function createFoodCard(f, showRestaurant = false) {
    const isAvailable = f.availability === 'Available';
    return `
        <div class="food-card">
            <div class="food-image">
                <img src="${f.image_url || 'https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400&h=300&fit=crop'}" alt="${f.food_name}" loading="lazy">
                <span class="availability-badge ${isAvailable ? 'available' : 'out-of-stock'}">${f.availability}</span>
            </div>
            <div class="food-body">
                ${showRestaurant ? '' : `<p class="food-restaurant">${f.restaurant_name}</p>`}
                <h3>${f.food_name}</h3>
                <p class="food-category">${f.category}</p>
                <div class="food-bottom">
                    <span class="food-price"><span>₹</span>${f.price}</span>
                    ${isAvailable ? `<button class="btn-add-cart" onclick="addToCart(event, '${f.food_name}', ${f.price}, '${f.image_url || ''}', '${f.restaurant_name}')"><i class="fas fa-plus"></i> Add</button>` : '<span style="font-size:0.8rem;color:var(--text-muted)">Unavailable</span>'}
                </div>
            </div>
        </div>
    `;
}

// ─── Add to Cart ───
async function addToCart(event, foodName, price, imageUrl, restaurantName) {
    event.stopPropagation();
    const customer = getLoggedInCustomer();
    if (!customer) {
        showToast('Please login to add items to cart', 'error');
        setTimeout(() => window.location.href = 'login.html', 1000);
        return;
    }

    const btn = event.currentTarget;
    btn.innerHTML = '<i class="fas fa-check"></i> Added';
    btn.classList.add('added');

    try {
        await apiCall('/cart/add/', {
            method: 'POST',
            body: {
                customer_name: customer.full_name,
                food_name: foodName,
                quantity: 1,
                price: price,
                image_url: imageUrl,
                restaurant_name: restaurantName
            }
        });
        showToast(`${foodName} added to cart!`, 'success');
        updateCartBadge();
    } catch (e) {
        showToast('Error adding to cart', 'error');
    }

    setTimeout(() => {
        btn.innerHTML = '<i class="fas fa-plus"></i> Add';
        btn.classList.remove('added');
    }, 1500);
}

// ─── Utility: Debounce ───
function debounce(fn, delay) {
    let timer;
    return function (...args) {
        clearTimeout(timer);
        timer = setTimeout(() => fn.apply(this, args), delay);
    };
}
