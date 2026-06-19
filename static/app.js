document.addEventListener('DOMContentLoaded', () => {
    // State
    let groceryList = [];
    let currentItemIndex = 0;
    let selectedAddressId = null;
    let pendingCart = [];

    // Elements
    const statusBadge = document.getElementById('status-badge');
    
    const stepUpload = document.getElementById('step-upload');
    const stepAddress = document.getElementById('step-address');
    const stepShopping = document.getElementById('step-shopping');
    const stepSummary = document.getElementById('step-summary');

    const fileInput = document.getElementById('file-input');
    const uploadArea = document.getElementById('upload-area');
    const uploadLoading = document.getElementById('upload-loading');

    const addressList = document.getElementById('address-list');

    const currentItemTitle = document.getElementById('current-item-title');
    const currentItemQty = document.getElementById('current-item-qty');
    const shoppingProgress = document.getElementById('shopping-progress');
    const productsGrid = document.getElementById('products-grid');
    const productsLoading = document.getElementById('products-loading');
    const btnSkip = document.getElementById('btn-skip');

    const summaryLoading = document.getElementById('summary-loading');
    const summaryContent = document.getElementById('summary-content');
    const summaryText = document.getElementById('summary-text');

    // Utility: Switch sections
    function showSection(section) {
        [stepUpload, stepAddress, stepShopping, stepSummary].forEach(sec => sec.classList.add('hidden'));
        section.classList.remove('hidden');
        section.classList.add('active');
    }

    // --- STEP 1: UPLOAD ---
    uploadArea.addEventListener('click', () => fileInput.click());
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        if (e.dataTransfer.files.length) {
            handleFileUpload(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length) {
            handleFileUpload(e.target.files[0]);
        }
    });

    async function handleFileUpload(file) {
        uploadArea.classList.add('hidden');
        uploadLoading.classList.remove('hidden');

        const formData = new FormData();
        formData.append('file', file);

        try {
            const res = await fetch('/api/vision', { method: 'POST', body: formData });
            if (!res.ok) throw new Error(await res.text());
            const data = await res.json();
            groceryList = data.items;
            
            // Move to address step
            loadAddresses();
        } catch (error) {
            alert('Error parsing image: ' + error.message);
            uploadArea.classList.remove('hidden');
            uploadLoading.classList.add('hidden');
        }
    }

    // --- STEP 2: ADDRESSES ---
    async function loadAddresses() {
        showSection(stepAddress);
        try {
            const res = await fetch('/api/addresses');
            const data = await res.json();
            
            addressList.innerHTML = '';
            data.addresses.forEach(addr => {
                const div = document.createElement('div');
                div.className = 'address-card';
                div.innerHTML = `
                    <div class="address-title">${addr.name}</div>
                    <div class="address-id">ID: ${addr.id}</div>
                `;
                div.addEventListener('click', () => {
                    selectedAddressId = addr.id;
                    startShopping();
                });
                addressList.appendChild(div);
            });
        } catch (error) {
            alert('Failed to load addresses.');
        }
    }

    // --- STEP 3: SHOPPING LOOP ---
    function startShopping() {
        showSection(stepShopping);
        currentItemIndex = 0;
        loadCurrentItem();
    }

    async function loadCurrentItem() {
        if (currentItemIndex >= groceryList.length) {
            showSummary();
            return;
        }

        const item = groceryList[currentItemIndex];
        currentItemTitle.textContent = item.item;
        currentItemQty.textContent = `Quantity: ${item.quantity}`;
        shoppingProgress.style.width = `${((currentItemIndex) / groceryList.length) * 100}%`;
        
        productsGrid.innerHTML = '';
        productsLoading.classList.remove('hidden');

        try {
            const res = await fetch('/api/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: item.item, addressId: selectedAddressId })
            });
            const data = await res.json();
            productsLoading.classList.add('hidden');
            
            if (!data.products || data.products.length === 0) {
                productsGrid.innerHTML = '<p style="grid-column: 1/-1; text-align: center;">No items found. Skipping automatically...</p>';
                setTimeout(() => {
                    currentItemIndex++;
                    loadCurrentItem();
                }, 2000);
                return;
            }

            data.products.forEach(prod => {
                const card = document.createElement('div');
                card.className = 'product-card';
                card.innerHTML = `
                    <div class="product-img-wrapper">
                        <img class="product-img" src="${prod.imageUrl || 'https://via.placeholder.com/150'}" alt="${prod.name}">
                    </div>
                    <div class="product-info">
                        <div class="product-name">${prod.name}</div>
                        <div class="product-price">₹${prod.price}</div>
                        <button class="btn-add">Add to Cart</button>
                    </div>
                `;
                
                const btn = card.querySelector('.btn-add');
                btn.addEventListener('click', () => addToCart(prod.id, btn));
                
                productsGrid.appendChild(card);
            });

        } catch (error) {
            productsLoading.classList.add('hidden');
            alert('Error searching: ' + error.message);
        }
    }

    btnSkip.addEventListener('click', () => {
        currentItemIndex++;
        loadCurrentItem();
    });

    async function addToCart(spinId, btnElement) {
        const item = groceryList[currentItemIndex];
        btnElement.textContent = 'Added ✓';
        btnElement.style.background = 'var(--success)';
        btnElement.style.color = 'white';
        btnElement.disabled = true;

        pendingCart.push({
            spinId: spinId,
            quantity: item.quantity,
            itemName: item.item
        });

        // Wait a sec then go to next item
        setTimeout(() => {
            currentItemIndex++;
            loadCurrentItem();
        }, 600);
    }

    // --- STEP 4: SUMMARY ---
    async function showSummary() {
        shoppingProgress.style.width = '100%';
        showSection(stepSummary);
        
        try {
            if (pendingCart.length > 0) {
                summaryLoading.querySelector('p').textContent = 'Committing items to Swiggy Cart...';
                const commitRes = await fetch('/api/cart/commit', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        addressId: selectedAddressId,
                        items: pendingCart
                    })
                });
                
                if (!commitRes.ok) throw new Error(await commitRes.text());
            }

            summaryLoading.querySelector('p').textContent = 'Fetching final cart summary...';
            
            const res = await fetch(`/api/cart?addressId=${selectedAddressId}`);
            const data = await res.json();
            
            summaryLoading.classList.add('hidden');
            summaryContent.classList.remove('hidden');
            summaryText.textContent = data.cart;
        } catch (error) {
            summaryLoading.innerHTML = `<p style="color: red;">Failed to process cart: ${error.message}</p>`;
        }
    }

    // Initial Badge update
    setTimeout(() => {
        statusBadge.classList.remove('connecting');
        statusBadge.classList.add('connected');
        statusBadge.innerHTML = 'Connected to Swiggy MCP';
    }, 1500);
});
