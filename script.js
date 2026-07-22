// Script to load product values into the edit form when the user clicks Edit.
function loadProductFromButton(el) {
    const id = el.dataset.id;
    const name = el.dataset.name;
    const qty = el.dataset.qty;
    const price = el.dataset.price;
    const category = el.dataset.category;
    const supplier = el.dataset.supplier;
    document.getElementById('edit_product_id').value = id;
    document.getElementById('edit_product_name').value = name;
    document.getElementById('edit_quantity').value = qty;
    document.getElementById('edit_price').value = price;
    if (document.getElementById('edit_category')) document.getElementById('edit_category').value = category || '';
    if (document.getElementById('edit_supplier')) document.getElementById('edit_supplier').value = supplier || '';
    window.scrollTo({ top: document.querySelector('.edit-form-card').offsetTop - 24, behavior: 'smooth' });
}

// Toggle sidebar visibility
function toggleSidebar() {
    const sb = document.getElementById('sidebar');
    if (!sb) return;
    sb.classList.toggle('open');
}

// Sorting helper: updates query params and reloads
function sortTable(column) {
    const url = new URL(window.location.href);
    const current = url.searchParams.get('sort_by') || 'id';
    const currentOrder = url.searchParams.get('sort_order') || 'asc';
    let newOrder = 'asc';
    if (current === column && currentOrder === 'asc') newOrder = 'desc';
    url.searchParams.set('sort_by', column);
    url.searchParams.set('sort_order', newOrder);
    url.searchParams.set('page', '1');
    window.location = url.toString();
}

// Loading overlay controls
function showLoading() {
    const el = document.getElementById('loadingOverlay');
    if (el) el.style.display = 'flex';
}
function hideLoading() {
    const el = document.getElementById('loadingOverlay');
    if (el) el.style.display = 'none';
}

// Toast notifications
function showToast(message, type='success', timeout=4000) {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const t = document.createElement('div');
    t.className = 'toast ' + type;
    t.textContent = message;
    container.appendChild(t);
    setTimeout(()=>{ t.style.opacity = 0; setTimeout(()=> t.remove(), 350); }, timeout);
}

// Attach behavior to export buttons to show loading
document.addEventListener('DOMContentLoaded', function() {
    // Highlight active sidebar link
    try {
        const path = window.location.pathname;
        document.querySelectorAll('.sidebar a').forEach(a => {
            if (a.getAttribute('href') === path) a.classList.add('active');
        });
    } catch(e){}

    // Convert server-rendered flash alerts into toasts
    try {
        document.querySelectorAll('.alert-box .alert').forEach(a => {
            const cls = a.className.split(' ').slice(1).join(' ') || 'success';
            showToast(a.textContent.trim(), cls);
            a.remove();
        });
    } catch(e){}

    const exportProducts = document.getElementById('exportProductsXlsx');
    if (exportProducts) {
        exportProducts.addEventListener('click', function(){ showLoading(); });
    }
    const exportLow = document.querySelector('a[href="/reports/export/low_stock.xlsx"]');
    if (exportLow) exportLow.addEventListener('click', function(){ showLoading(); });
    const exportInv = document.querySelector('a[href="/reports/export/inventory_value.xlsx"]');
    if (exportInv) exportInv.addEventListener('click', function(){ showLoading(); });
});
