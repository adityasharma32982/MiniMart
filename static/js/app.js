
// MINI MART JAVASCRIPT

let cart = {};

// Get HTML elements
const cartOpen = document.getElementById("cart-open");
const cartClose = document.getElementById("cart-close");
const cartDrawer = document.getElementById("cart-drawer");
const overlay = document.getElementById("overlay");

const cartItems = document.getElementById("cart-items");
const cartCount = document.getElementById("cart-count");
const cartTotal = document.getElementById("cart-total");

const checkoutOpen = document.getElementById("checkout-open");
const checkoutModal = document.getElementById("checkout-modal");
const checkoutClose = document.getElementById("checkout-close");
const checkoutForm = document.getElementById("checkout-form");

const searchInput = document.getElementById("search");
const categorySelect = document.getElementById("category");
const sortSelect = document.getElementById("sort");


// OPEN CART
cartOpen.addEventListener("click", () => {
    cartDrawer.classList.add("active");
    overlay.classList.remove("hidden");
});


// CLOSE CART
function closeCart() {
    cartDrawer.classList.remove("active");
    overlay.classList.add("hidden");
}

cartClose.addEventListener("click", closeCart);
overlay.addEventListener("click", closeCart);


// ADD PRODUCT TO CART
document.addEventListener("click", function(event) {

    const button = event.target.closest("[data-add]");

    if (!button) return;

    const card = button.closest(".product-card");

    const id = card.dataset.id;
    const name = card.querySelector("h3").textContent;
    const price = Number(card.dataset.price);

    if (cart[id]) {
        cart[id].qty++;
    } else {
        cart[id] = {
            id: Number(id),
            name: name,
            price: price,
            qty: 1
        };
    }

    updateCart();

    button.textContent = "Added ✓";

    setTimeout(() => {
        button.textContent = "Add to Cart +";
    }, 800);

});


// UPDATE CART
function updateCart() {

    cartItems.innerHTML = "";

    let total = 0;
    let count = 0;

    Object.values(cart).forEach(item => {

        total += item.price * item.qty;
        count += item.qty;

        const row = document.createElement("div");
        row.className = "cart-item";

        const info = document.createElement("div");

        const name = document.createElement("strong");
        name.textContent = item.name;

        const price = document.createElement("p");
        price.textContent = "₹" + item.price + " each";

        info.append(name, price);

        const controls = document.createElement("div");

        const minus = document.createElement("button");
        minus.textContent = "−";
        minus.dataset.action = "minus";
        minus.dataset.id = item.id;

        const quantity = document.createElement("span");
        quantity.textContent = " " + item.qty + " ";

        const plus = document.createElement("button");
        plus.textContent = "+";
        plus.dataset.action = "plus";
        plus.dataset.id = item.id;

        controls.append(minus, quantity, plus);

        const remove = document.createElement("button");
        remove.textContent = "Remove";
        remove.dataset.action = "remove";
        remove.dataset.id = item.id;

        row.append(info, controls, remove);

        cartItems.appendChild(row);

    });

    if (count === 0) {
        cartItems.textContent = "Your cart is empty.";
    }

    cartCount.textContent = count;
    cartTotal.textContent = "₹" + total;

}


// CART QUANTITY CONTROLS
document.addEventListener("click", function(event) {

    const button = event.target.closest("[data-action]");

    if (!button) return;

    const id = button.dataset.id;
    const action = button.dataset.action;

    if (!cart[id]) return;

    if (action === "plus" && cart[id].qty < 20) {
        cart[id].qty++;
    }

    if (action === "minus") {
        cart[id].qty--;

        if (cart[id].qty <= 0) {
            delete cart[id];
        }
    }

    if (action === "remove") {
        delete cart[id];
    }

    updateCart();

});


// SEARCH AND FILTER
function filterProducts() {

    const search = searchInput.value.toLowerCase();
    const category = categorySelect.value;

    const cards = document.querySelectorAll(".product-card");

    let visibleCount = 0;

    cards.forEach(card => {

        const name = card.dataset.name;
        const productCategory = card.dataset.category;

        const searchMatch = name.includes(search);

        const categoryMatch =
            category === "All" ||
            productCategory === category;

        if (searchMatch && categoryMatch) {
            card.classList.remove("hidden");
            visibleCount++;
        } else {
            card.classList.add("hidden");
        }

    });

    document.getElementById("empty-state")
        .classList.toggle("hidden", visibleCount !== 0);

}

searchInput.addEventListener("input", filterProducts);

categorySelect.addEventListener("change", filterProducts);


// SORT PRODUCTS
sortSelect.addEventListener("change", function() {

    const grid = document.getElementById("product-grid");

    const cards = Array.from(
        grid.querySelectorAll(".product-card")
    );

    if (sortSelect.value === "low") {
        cards.sort((a, b) =>
            Number(a.dataset.price) - Number(b.dataset.price)
        );
    }

    if (sortSelect.value === "high") {
        cards.sort((a, b) =>
            Number(b.dataset.price) - Number(a.dataset.price)
        );
    }

    cards.forEach(card => grid.appendChild(card));

});


// OPEN CHECKOUT
checkoutOpen.addEventListener("click", function() {

    if (Object.keys(cart).length === 0) {
        alert("Please add products to your cart first!");
        return;
    }

    closeCart();
    checkoutModal.classList.remove("hidden");

});


// CLOSE CHECKOUT
checkoutClose.addEventListener("click", function() {
    checkoutModal.classList.add("hidden");
});

checkoutModal.addEventListener("click", function(event) {
    if (event.target === checkoutModal) {
        checkoutModal.classList.add("hidden");
    }
});


// PLACE ORDER
checkoutForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    if (Object.keys(cart).length === 0) {
        alert("Your cart is empty!");
        return;
    }

    const button = checkoutForm.querySelector("button[type='submit']");
    const result = document.getElementById("order-result");

    const formData = new FormData(checkoutForm);

    const orderData = {
        customer: formData.get("customer"),
        email: formData.get("email"),
        address: formData.get("address"),
        items: Object.values(cart).map(item => ({
            id: item.id,
            qty: item.qty
        }))
    };

    button.disabled = true;
    button.textContent = "Placing Order...";

    try {

        const response = await fetch("/api/order", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(orderData)
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Order failed");
        }

        result.textContent =
            "Order placed successfully! Order ID: " +
            data.order_id +
            " | Total: ₹" + data.total;

        result.style.color = "green";

        cart = {};
        updateCart();
        checkoutForm.reset();

    } catch (error) {

        result.textContent = error.message;
        result.style.color = "red";

    } finally {

        button.disabled = false;
        button.textContent = "Place Order";

    }

});


// AI SHOPPING ASSISTANT
const chatForm = document.getElementById("chat-form");

chatForm.addEventListener("submit", async function(event) {

    event.preventDefault();

    const input = document.getElementById("chat-input");
    const messages = document.getElementById("chat-messages");

    const question = input.value.trim();

    if (!question) return;

    const userMessage = document.createElement("p");
    userMessage.className = "user-msg";
    userMessage.textContent = question;

    messages.appendChild(userMessage);

    input.value = "";

    const botMessage = document.createElement("p");
    botMessage.className = "bot-msg";
    botMessage.textContent = "Thinking...";

    messages.appendChild(botMessage);

    try {

        const response = await fetch("/api/assistant", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: question
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error("Assistant is unavailable.");
        }

        botMessage.textContent = data.reply;

    } catch (error) {

        botMessage.textContent = error.message;

    }

    messages.scrollTop = messages.scrollHeight;

});


// INITIAL CART
updateCart();

console.log("MiniMart website loaded successfully!");
