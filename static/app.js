// The browser only talks to OUR backend.
// Our backend is the one that calls the partner's API.

const form = document.getElementById("product-form");
const formMessage = document.getElementById("form-message");
const saveBtn = document.getElementById("save-btn");
const cancelBtn = document.getElementById("cancel-btn");

let ourProducts = [];

// Escape text before putting it into HTML (protects against HTML injection).
function esc(value) {
  const div = document.createElement("div");
  div.textContent = value ?? "";
  return div.innerHTML;
}

function money(price, currency) {
  return Number(price).toFixed(2) + " " + (currency || "PLN");
}

function stockText(stock) {
  return stock > 0 ? stock : '<span class="out">out of stock</span>';
}

// ---------------------------- OUR PRODUCTS ----------------------------

async function loadOurProducts() {
  const tbody = document.getElementById("our-products");
  try {
    const response = await fetch("/api/products");
    ourProducts = await response.json();
    if (ourProducts.length === 0) {
      tbody.innerHTML = '<tr><td colspan="7">No products yet – add one above.</td></tr>';
      return;
    }
    tbody.innerHTML = ourProducts.map(p => `
      <tr>
        <td>${p.id}</td>
        <td><strong>${esc(p.name)}</strong></td>
        <td>${esc(p.category)}</td>
        <td>${esc(p.description)}</td>
        <td class="price">${money(p.price, p.currency)}</td>
        <td>${stockText(p.stock)}</td>
        <td class="actions">
          <button class="small" onclick="startEdit(${p.id})">Edit</button>
          <button class="small danger" onclick="deleteProduct(${p.id}, this)">Delete</button>
        </td>
      </tr>`).join("");
  } catch (error) {
    tbody.innerHTML = '<tr><td colspan="7">Could not load our products.</td></tr>';
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const id = document.getElementById("product-id").value;
  const product = {
    name: document.getElementById("name").value,
    category: document.getElementById("category").value,
    price: document.getElementById("price").value,
    stock: document.getElementById("stock").value,
    description: document.getElementById("description").value,
  };

  // No id -> create (POST). Has id -> update (PUT).
  const response = await fetch(id ? `/api/products/${id}` : "/api/products", {
    method: id ? "PUT" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(product),
  });

  if (response.ok) {
    formMessage.textContent = id ? "Product updated." : "Product added.";
    formMessage.className = "message ok";
    resetForm();
    loadOurProducts();
  } else {
    const body = await response.json();
    formMessage.textContent = body.error || "Something went wrong.";
    formMessage.className = "message error";
  }
});

function startEdit(id) {
  const p = ourProducts.find(item => item.id === id);
  document.getElementById("product-id").value = p.id;
  document.getElementById("name").value = p.name;
  document.getElementById("category").value = p.category;
  document.getElementById("price").value = p.price;
  document.getElementById("stock").value = p.stock;
  document.getElementById("description").value = p.description;
  saveBtn.textContent = "Save changes";
  cancelBtn.hidden = false;
  formMessage.textContent = `Editing product #${id}`;
  formMessage.className = "message";
}

function resetForm() {
  form.reset();
  document.getElementById("product-id").value = "";
  saveBtn.textContent = "Add product";
  cancelBtn.hidden = true;
}

cancelBtn.addEventListener("click", () => {
  resetForm();
  formMessage.textContent = "";
});

async function deleteProduct(id, button) {
  // Click once -> "Sure?", click again within 3 s -> delete
  if (button.dataset.confirm !== "yes") {
    button.dataset.confirm = "yes";
    button.textContent = "Sure?";
    setTimeout(() => { button.dataset.confirm = ""; button.textContent = "Delete"; }, 3000);
    return;
  }
  const response = await fetch(`/api/products/${id}`, { method: "DELETE" });
  formMessage.textContent = response.ok ? "Product deleted." : "Could not delete the product.";
  formMessage.className = response.ok ? "message ok" : "message error";
  loadOurProducts();
}

// ----------------------- EXTERNAL SUPPLIER PRODUCTS -----------------------

async function loadExternalProducts() {
  const status = document.getElementById("partner-status");
  const tbody = document.getElementById("external-products");
  status.className = "status";
  status.textContent = "Loading partner products… (a sleeping free server can take a while to wake up)";

  try {
    const response = await fetch("/api/external-products");
    const data = await response.json();

    if (data.available) {
      status.className = "status ok";
      status.textContent = `Connected to ${data.partner} – ${data.products.length} products (${data.source})`;
    } else {
      status.className = "status error";
      status.textContent = "⚠ " + data.message + " Our own products still work normally.";
    }

    if (data.products.length === 0) {
      tbody.innerHTML = '<tr><td colspan="7">No external products to show.</td></tr>';
      return;
    }
    tbody.innerHTML = data.products.map(p => `
      <tr${data.stale ? ' class="stale"' : ""}>
        <td>${esc(p.id)}</td>
        <td><strong>${esc(p.name)}</strong></td>
        <td>${esc(p.category)}</td>
        <td>${esc(p.description)}</td>
        <td class="price">${money(p.price, p.currency)}</td>
        <td>${stockText(p.stock)}</td>
        <td>${esc(p.supplier)}</td>
      </tr>`).join("");
  } catch (error) {
    status.className = "status error";
    status.textContent = "⚠ Could not load external products. Our own products still work normally.";
    tbody.innerHTML = "";
  }
}

document.getElementById("reload-external").addEventListener("click", loadExternalProducts);

// Load both sections when the page opens (independently of each other).
loadOurProducts();
loadExternalProducts();
