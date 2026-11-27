
const API_BASE_URL = "http://127.0.0.1:8000";

// FORM ELEMENTS
const form = document.getElementById("requestForm");
const submitBtn = document.getElementById("submitBtn");
const message = document.getElementById("formMessage");
const transactionList = document.getElementById("transactionList");

// SEARCH ELEMENTS
const searchForm = document.getElementById("transactionSearchForm");
const searchInput = document.getElementById("transactionSearchInput");
const clearSearchButton = document.getElementById("clearTransactionSearch");
const searchMessage = document.getElementById("searchMessage");

// TRANSACTION DATA
let transactions = [];
let allTransactions = [];


// UPDATE DASHBOARD COUNTS
function updateDashboard() {
    document.getElementById("totalCount").textContent =
        allTransactions.length;

    document.getElementById("autoCount").textContent =
        allTransactions.filter(
            t => t.status === "AUTO_PROCESSED"
        ).length;

    document.getElementById("pendingCount").textContent =
        allTransactions.filter(
            t => t.status === "PENDING_APPROVAL"
        ).length;

    document.getElementById("exceptionCount").textContent =
        allTransactions.filter(
            t => t.status === "NEEDS_CORRECTION"
        ).length;
}


// DISPLAY TRANSACTIONS
function renderTransactions() {
    transactionList.replaceChildren();

    if (transactions.length === 0) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 6;
        cell.className = "empty";

        cell.textContent = "No matching transactions found.";

        row.appendChild(cell);
        transactionList.appendChild(row);
        return;
    }

    transactions.forEach(t => {
        const row = document.createElement("tr");

        const values = [
            (t.requestId || "").slice(0, 8),
            t.vendorName || "—",
            `₹${Number(t.amount).toLocaleString("en-IN")}`,
            t.department || "—"
        ];

        values.forEach(value => {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        });

        // STATUS
        const statusCell = document.createElement("td");
        const badge = document.createElement("span");

        badge.className = `status ${t.status}`;
        badge.textContent = t.status.replaceAll("_", " ");

        statusCell.appendChild(badge);
        row.appendChild(statusCell);

        // APPROVAL ACTIONS
        const actionsCell = document.createElement("td");

        if (t.status === "PENDING_APPROVAL") {

            const approveButton = document.createElement("button");
            approveButton.type = "button";
            approveButton.className =
                "decision-button approve-button";
            approveButton.textContent = "Approve";

            const rejectButton = document.createElement("button");
            rejectButton.type = "button";
            rejectButton.className =
                "decision-button reject-button";
            rejectButton.textContent = "Reject";

            approveButton.addEventListener("click", () =>
                decideTransaction(
                    t,
                    "approve",
                    approveButton,
                    rejectButton
                )
            );

            rejectButton.addEventListener("click", () =>
                decideTransaction(
                    t,
                    "reject",
                    approveButton,
                    rejectButton
                )
            );

            actionsCell.append(
                approveButton,
                rejectButton
            );

        } else {
            actionsCell.textContent = "—";
        }

        row.appendChild(actionsCell);
        transactionList.appendChild(row);
    });
}


// SEARCH TRANSACTIONS
async function searchTransactions(query) {

    if (!query.trim()) {
        transactions = allTransactions;
        renderTransactions();

        if (searchMessage) {
            searchMessage.textContent = "Showing all requests.";
        }

        return;
    }

    try {
        if (searchMessage) {
            searchMessage.textContent = "Searching...";
        }

        const response = await fetch(
            `${API_BASE_URL}/api/requests/search?q=${encodeURIComponent(query)}`
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.detail || "Search failed."
            );
        }

        transactions = result.requests || [];

        renderTransactions();

        if (searchMessage) {
            searchMessage.textContent =
                `${result.count} matching request(s) found.`;
        }

    } catch (error) {
        console.error("Search failed:", error);

        if (searchMessage) {
            searchMessage.textContent = error.message;
        }
    }
}


// SEARCH FORM SUBMISSION
if (searchForm) {
    searchForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const query = searchInput.value.trim();

        await searchTransactions(query);
    });
}


// CLEAR SEARCH
if (clearSearchButton) {
    clearSearchButton.addEventListener("click", async () => {

        searchInput.value = "";

        if (searchMessage) {
            searchMessage.textContent = "";
        }

        transactions = allTransactions;

        renderTransactions();
    });
}


// APPROVE OR REJECT REQUEST
async function decideTransaction(
    transaction,
    decision,
    approveButton,
    rejectButton
) {

    approveButton.disabled = true;
    rejectButton.disabled = true;

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/requests/${encodeURIComponent(transaction.requestId)}/${decision}`,
            {
                method: "POST"
            }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.detail || `Server returned ${response.status}`
            );
        }

        message.textContent =
            `Request ${transaction.requestId.slice(0, 8)}: ${result.status}`;

        // Reload database records and preserve active search
        await loadTransactions();

    } catch (error) {
        console.error(
            `Could not ${decision} request:`,
            error
        );

        message.textContent =
            error.message || "Could not save the approval decision.";

        approveButton.disabled = false;
        rejectButton.disabled = false;
    }
}


// LOAD SAVED TRANSACTIONS FROM SQLITE
async function loadTransactions() {

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/requests`
        );

        if (!response.ok) {
            throw new Error(
                `Server returned ${response.status}`
            );
        }

        const result = await response.json();

        // Store all database records
        allTransactions = result.requests || [];

        // Update dashboard using all records
        updateDashboard();

        // Restore active search if present
        const query = searchInput
            ? searchInput.value.trim()
            : "";

        if (query) {
            await searchTransactions(query);
        } else {
            transactions = allTransactions;
            renderTransactions();
        }

    } catch (error) {
        console.error(
            "Could not load transactions:",
            error
        );

        message.textContent =
            "Could not load saved transactions. Check whether the backend is running.";
    }
}


// SUBMIT A NEW PURCHASE REQUEST
form.addEventListener("submit", async (event) => {

    event.preventDefault();

    const amount = Number(
        document.getElementById("amount").value
    );

    if (!Number.isFinite(amount) || amount <= 0) {
        message.textContent =
            "Enter a valid purchase amount.";

        return;
    }

    const payload = {
        requestId: crypto.randomUUID(),

        requester:
            document.getElementById("requester").value.trim(),

        department:
            document.getElementById("department").value,

        vendorName:
            document.getElementById("vendor").value.trim(),

        amount,

        currency: "INR",

        category:
            document.getElementById("category").value,

        description:
            document.getElementById("description").value.trim(),

        submittedAt: new Date().toISOString()
    };

    submitBtn.disabled = true;
    submitBtn.textContent = "Processing...";

    message.textContent =
        "Sending request to ProcureFlow AI...";

    try {
        const response = await fetch(
            `${API_BASE_URL}/api/requests`,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(payload)
            }
        );

        if (!response.ok) {
            const errorDetails = await response.text();
            throw new Error(errorDetails);
        }

        const result = await response.json();

        if (!result.success) {
            throw new Error(
                "Request processing was unsuccessful."
            );
        }

        message.textContent =
            `Request ${payload.requestId.slice(0, 8)}: ${result.status}`;

        form.reset();

        // Reload database records
        await loadTransactions();

    } catch (error) {
        console.error(
            "Submission failed:",
            error
        );

        message.textContent =
            "Request failed. Check the backend and try again.";

    } finally {
        submitBtn.disabled = false;

        submitBtn.textContent =
            "Submit for AI Processing →";
    }
});


// INITIALIZE DASHBOARD
loadTransactions();
