// Backend API Base URL (FastAPI default port 8000)
const API_BASE_URL = "http://localhost:8000/api/v1/invoices";



// DOM Elements
const dropZone = document.getElementById("drop-zone");
const fileInput = document.getElementById("file-input");
const browseBtn = document.getElementById("browse-btn");
const filePreview = document.getElementById("file-preview");
const selectedFilename = document.getElementById("selected-filename");
const extractBtn = document.getElementById("extract-btn");
const loader = document.getElementById("loader");
const errorBox = document.getElementById("error-box");

const resultSection = document.getElementById("result-section");
const itemsTbody = document.getElementById("items-tbody");
const historyTbody = document.getElementById("history-tbody");
const refreshBtn = document.getElementById("refresh-btn");

let selectedFile = null;

// Page load hote hi PostgreSQL se saved invoices ki list le aao
document.addEventListener("DOMContentLoaded", () => {
    fetchSavedInvoices();
});

// ===== 1. File Selection & Drag-and-Drop Handlers =====
browseBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    fileInput.click();
});

dropZone.addEventListener("click", () => {
    fileInput.click();
});

fileInput.addEventListener("change", (e) => {
    if (e.target.files.length > 0) {
        handleFileSelect(e.target.files[0]);
    }
});

dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
});

dropZone.addEventListener("dragleave", () => {
    dropZone.classList.remove("dragover");
});

dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    if (e.dataTransfer.files.length > 0) {
        handleFileSelect(e.dataTransfer.files[0]);
    }
});

function handleFileSelect(file) {
    const allowedTypes = ["application/pdf", "image/jpeg", "image/png", "image/webp"];
    if (!allowedTypes.includes(file.type)) {
        showError("Galat file format! Sirf PDF, JPG, PNG, ya WEBP upload karein.");
        return;
    }

    hideError();
    selectedFile = file;
    selectedFilename.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
    filePreview.classList.remove("hidden");
}

// ===== 2. Upload & Extract Invoice (Backend API Call) =====
extractBtn.addEventListener("click", async () => {
    if (!selectedFile) {
        showError("Pehle koi invoice file select karein.");
        return;
    }

    hideError();
    loader.classList.remove("hidden");
    extractBtn.disabled = true;

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Extraction fail ho gaya.");
        }

        // Extracted data screen par dikhao aur PostgreSQL history list refresh karo
        renderExtractedResult(data);
        await fetchSavedInvoices();

        // File input reset karo taaki agli file upload kar sakein
        selectedFile = null;
        fileInput.value = "";
        filePreview.classList.add("hidden");

    } catch (err) {
        showError(err.message || "Server se connect nahi ho paya. Check karein ki FastAPI aur Ollama chal rahe hain.");
    } finally {
        loader.classList.add("hidden");
        extractBtn.disabled = false;
    }
});

// ===== 3. Render Extracted Invoice Details =====
function renderExtractedResult(invoice) {
    resultSection.classList.remove("hidden");

    document.getElementById("res-invoice-number").textContent = invoice.invoice_number || "-";
    document.getElementById("res-vendor-name").textContent = invoice.vendor_name || "-";
    document.getElementById("res-vendor-gstin").textContent = invoice.vendor_gstin || "N/A";
    document.getElementById("res-invoice-date").textContent = invoice.invoice_date || "-";
    document.getElementById("res-due-date").textContent = invoice.due_date || "-";
    document.getElementById("res-currency").textContent = invoice.currency || "INR";

    const curr = invoice.currency || "INR";
    document.getElementById("res-subtotal").textContent = `${curr} ${formatMoney(invoice.subtotal)}`;
    document.getElementById("res-tax").textContent = `${curr} ${formatMoney(invoice.tax_amount)}`;
    document.getElementById("res-total").textContent = `${curr} ${formatMoney(invoice.total_amount)}`;

    // Line Items Table Render karo
    itemsTbody.innerHTML = "";
    const items = invoice.line_items || [];

    if (items.length === 0) {
        itemsTbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:#64748b;">Koi line items extract nahi hue</td></tr>`;
    } else {
        items.forEach((item, index) => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td>${index + 1}</td>
                <td>${escapeHtml(item.description || "-")}</td>
                <td>${item.quantity ?? 1}</td>
                <td>${formatMoney(item.unit_price)}</td>
                <td><strong>${formatMoney(item.total_price)}</strong></td>
            `;
            itemsTbody.appendChild(tr);
        });
    }

    // Smooth scroll karke result section par le jao
    resultSection.scrollIntoView({ behavior: "smooth" });
}

// ===== 4. Fetch & Manage Saved Invoices (PostgreSQL History) =====
refreshBtn.addEventListener("click", fetchSavedInvoices);

async function fetchSavedInvoices() {
    try {
        const response = await fetch(`${API_BASE_URL}/`);
        if (!response.ok) throw new Error("History fetch nahi ho payi.");

        const invoices = await response.json();
        historyTbody.innerHTML = "";

        if (invoices.length === 0) {
            historyTbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:#64748b;">Database me abhi koi invoice nahi hai</td></tr>`;
            return;
        }

        invoices.forEach((inv) => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td>#${inv.id}</td>
                <td><strong>${escapeHtml(inv.invoice_number)}</strong></td>
                <td>${escapeHtml(inv.vendor_name)}</td>
                <td>${inv.invoice_date || "-"}</td>
                <td>${inv.currency || "INR"} ${formatMoney(inv.total_amount)}</td>
                <td>
                    <div class="action-group">
                        <button type="button" class="btn-view" onclick="viewInvoice(${inv.id})">View</button>
                        <button type="button" class="btn-delete" onclick="deleteInvoice(${inv.id})">Delete</button>
                    </div>
                </td>
            `;
            historyTbody.appendChild(tr);
        });
    } catch (err) {
        console.error("History error:", err);
    }
}

// Kisi purane saved invoice par click karke uske line items dekhna
async function viewInvoice(id) {
    try {
        const response = await fetch(`${API_BASE_URL}/${id}`);
        if (!response.ok) throw new Error("Invoice details nahi milin.");
        const invoice = await response.json();
        renderExtractedResult(invoice);
    } catch (err) {
        showError(err.message);
    }
}

// PostgreSQL se invoice delete karna
async function deleteInvoice(id) {
    if (!confirm(`Kya aap sach me Invoice #${id} ko PostgreSQL se delete karna chahte hain?`)) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/${id}`, {
            method: "DELETE"
        });
        if (!response.ok) throw new Error("Delete nahi ho paya.");

        await fetchSavedInvoices();
    } catch (err) {
        showError(err.message);
    }
}

// ===== 5. Helper Functions =====
function formatMoney(val) {
    const num = parseFloat(val);
    return isNaN(num) ? "0.00" : num.toFixed(2);
}

function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove("hidden");
}

function hideError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}
