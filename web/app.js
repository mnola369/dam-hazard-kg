const API = "http://localhost:5001";

let currentQuery = "";
let currentParams = new URLSearchParams();
const PAGE_SIZE = 200;
let currentPage = 1;

// ============================================================
// DOM ELEMENTS
// ============================================================

const statusEl = document.getElementById("server-status");

const stateFilter = document.getElementById("state-filter");
const countyFilter = document.getElementById("county-filter");
const hazardPotentialFilter = document.getElementById("hazard-potential-filter");
const conditionFilter = document.getElementById("condition-filter");
const eapFilter = document.getElementById("eap-filter");
const hazardFilter = document.getElementById("hazard-filter");
const sinceFilter = document.getElementById("since-filter");

const presetContainer = document.getElementById("preset-questions");

const resultsTitle = document.getElementById("results-title");
const resultsSummary = document.getElementById("results-summary");
const resultsHead = document.getElementById("results-head");
const resultsBody = document.getElementById("results-body");

const messageBox = document.getElementById("message-box");

const queryPanel = document.getElementById("query-panel");
const queryText = document.getElementById("query-text");
const showQueryButton = document.getElementById("show-query");

const pagination = document.getElementById("pagination");
const previousPageButton = document.getElementById("previous-page");
const nextPageButton = document.getElementById("next-page");
const pageNumber = document.getElementById("page-number");

const countyPanel = document.getElementById("county-panel");
const countyOverlay = document.getElementById("county-overlay");
const countyTitle = document.getElementById("county-title");
const countySubtitle = document.getElementById("county-subtitle");
const countyContent = document.getElementById("county-content");


// ============================================================
// DISPLAY HELPERS
// ============================================================

function escapeHtml(value) {
    if (value === null || value === undefined) {
        return "";
    }

    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}


function prettyName(value) {
    if (value === null || value === undefined || value === "") {
        return "—";
    }

    const text = String(value);

    /*
     * Friendly labels for ontology/API identifiers.
     * The underlying values sent to the API do not change.
     */
    const labels = {
        notrated: "Not rated",
        NotRated: "Not rated",

        notavailable: "Not available",
        NotAvailable: "Not available",

        notrequired: "Not required",
        NotRequired: "Not required",

        flashFlood: "Flash flood",
        heavyRain: "Heavy rain",
        debrisFlow: "Debris flow",
        damLeveeBreak: "Dam/levee break",
        severeStorm: "Severe storm",
        winterStorm: "Winter storm",

        nidId: "Dam ID",
        damName: "Dam name",
        fips: "County FIPS",
        countyName: "County",
        stateName: "State",
        hazardPotential: "Hazard potential",
        lastInspection: "Last inspection",
        declarations: "Matching declarations in county",
        latestDeclaration: "Latest matching declaration",
        declarationDate: "Declaration date",
        declDate: "Declaration date",
        declID: "Declaration ID",
        declarationID: "Declaration ID"
    };

    if (labels[text]) {
        return labels[text];
    }

    return text
        .replace(/([a-z])([A-Z])/g, "$1 $2")
        .replaceAll("_", " ")
        .replace(/\b\w/g, char => char.toUpperCase());
}


function formatDate(value) {
    if (!value) {
        return "—";
    }

    const text = String(value);

    /*
     * RDF dates commonly arrive as:
     * 2019-04-17T00:00:00
     *
     * Only the calendar date is useful in the UI.
     */
    const match = text.match(/^(\d{4}-\d{2}-\d{2})T/);

    if (match) {
        return match[1];
    }

    return text;
}


function isDateColumn(column) {
    const name = String(column).toLowerCase();

    return (
        name.includes("date") ||
        name.includes("inspection") ||
        name.includes("latest")
    );
}


function displayValue(column, value) {
    if (value === null || value === undefined || value === "") {
        return "—";
    }

    if (isDateColumn(column)) {
        return formatDate(value);
    }

    /*
     * These result fields contain controlled-vocabulary names
     * and should be displayed using friendly labels.
     */
    if (
        column === "hazardPotential" ||
        column === "condition" ||
        column === "eap" ||
        column === "hazardType"
    ) {
        return prettyName(value);
    }

    return String(value);
}


function showMessage(text, type = "") {
    messageBox.textContent = text;
    messageBox.className = `message-box ${type}`;
}


function hideMessage() {
    messageBox.className = "message-box hidden";
    messageBox.textContent = "";
}


// ============================================================
// API
// ============================================================

async function apiFetch(path) {
    const response = await fetch(`${API}${path}`);

    let data;

    try {
        data = await response.json();
    } catch {
        throw new Error(
            `The server returned an invalid response (HTTP ${response.status}).`
        );
    }

    if (!response.ok) {
        throw new Error(
            data.error || `Request failed with HTTP ${response.status}.`
        );
    }

    return data;
}


// ============================================================
// BACKEND STATUS
// ============================================================

async function checkHealth() {
    try {
        await apiFetch("/api/health");

        statusEl.textContent = "Server connected";
        statusEl.className = "status status-ok";

    } catch {
        statusEl.textContent = "Server unavailable";
        statusEl.className = "status status-error";
    }
}


// ============================================================
// METADATA AND FILTER OPTIONS
// ============================================================

function addOptions(select, values) {
    values.forEach(value => {
        const option = document.createElement("option");

        option.value = value;
        option.textContent = prettyName(value);

        select.appendChild(option);
    });
}


async function loadMeta() {
    try {
        const data = await apiFetch("/api/meta");

        // States
        (data.states || []).forEach(state => {
            const option = document.createElement("option");

            option.value = state.fips;
            option.textContent = state.name;

            stateFilter.appendChild(option);
        });

        // Controlled vocabulary filters
        addOptions(
            hazardPotentialFilter,
            data.filters?.hazard_potential || []
        );

        addOptions(
            conditionFilter,
            data.filters?.condition || []
        );

        addOptions(
            eapFilter,
            data.filters?.eap || []
        );

        addOptions(
            hazardFilter,
            data.filters?.hazard || []
        );

        // Knowledge graph statistics
        const counts = data.counts || {};

        document.getElementById("kg-counts").textContent =
            `${counts.dams ?? 0} dams · ` +
            `${counts.counties ?? 0} counties · ` +
            `${counts.declarations ?? 0} disaster declarations`;

    } catch (error) {
        document.getElementById("kg-counts").textContent =
            "Knowledge graph statistics unavailable.";

        showMessage(error.message, "error");
    }
}


// ============================================================
// PRESET QUESTIONS
// ============================================================

async function loadQuestions() {
    try {
        const data = await apiFetch("/api/questions");

        presetContainer.innerHTML = "";

        (data.questions || []).forEach(question => {
            const button = document.createElement("button");

            button.type = "button";
            button.className = "preset-button";

            button.innerHTML = `
                <strong>${escapeHtml(question.title)}</strong>
                <span>${escapeHtml(question.description)}</span>
            `;

            button.addEventListener("click", () => {
                runPresetQuestion(question.id);
            });

            presetContainer.appendChild(button);
        });

    } catch (error) {
        presetContainer.innerHTML = `
            <p class="muted">
                ${escapeHtml(error.message)}
            </p>
        `;
    }
}


// ============================================================
// FILTER PARAMETERS
// ============================================================

function getFilterParams() {
    const params = new URLSearchParams();

    if (stateFilter.value) {
        params.set("state", stateFilter.value);
    }

    if (countyFilter.value.trim()) {
        params.set("county", countyFilter.value.trim());
    }

    if (hazardPotentialFilter.value) {
        params.set(
            "hazard_potential",
            hazardPotentialFilter.value
        );
    }

    if (conditionFilter.value) {
        params.set(
            "condition",
            conditionFilter.value
        );
    }

    if (eapFilter.value) {
        params.set(
            "eap",
            eapFilter.value
        );
    }

    if (hazardFilter.value) {
        params.set(
            "hazard",
            hazardFilter.value
        );
    }

    if (sinceFilter.value) {
        params.set(
            "since",
            sinceFilter.value
        );
    }

    return params;
}


// ============================================================
// MAIN DAM SEARCH
// ============================================================

async function searchDams(page = 1) {
    hideMessage();

    if (!stateFilter.value && !countyFilter.value.trim()) {
        resultsTitle.textContent = "Dam Results";
        resultsSummary.classList.remove("hidden");

        resultsSummary.textContent =
            "Select a state or enter a county FIPS code to search.";

        pagination.classList.add("hidden");

        showMessage(
            "Please select a state or enter a county FIPS code before searching.",
            "error"
        );

        return;
    }

    if (
        countyFilter.value.trim() &&
        !/^\d{5}$/.test(countyFilter.value.trim())
    ) {
        resultsSummary.classList.remove("hidden");

        resultsSummary.textContent =
            "Enter a valid 5-digit county FIPS code.";

        pagination.classList.add("hidden");

        showMessage(
            "County FIPS must contain exactly 5 digits.",
            "error"
        );

        return;
    }

    currentPage = page;

    resultsTitle.textContent = "Dam Results";

    // Normal searches use the pagination controls instead
    // of a result-count sentence below the heading.
    resultsSummary.classList.add("hidden");

    pagination.classList.remove("hidden");

    pageNumber.textContent = `Page ${currentPage}`;

    previousPageButton.disabled =
        currentPage === 1;

    nextPageButton.disabled = true;

    resultsBody.innerHTML = `
        <tr>
            <td colspan="10" class="empty-state">
                Loading...
            </td>
        </tr>
    `;

    currentParams = getFilterParams();

    currentParams.set("limit", PAGE_SIZE);
    currentParams.set(
        "offset",
        (currentPage - 1) * PAGE_SIZE
    );

    try {
        const data = await apiFetch(
            `/api/dams?${currentParams.toString()}`
        );

        currentQuery = data.query || "";

        updateQueryButton();

        const rows = data.rows || [];

        renderResults(
            data.columns || [],
            rows
        );

        /*
         * If fewer than PAGE_SIZE rows came back,
         * there cannot be another full page.
         */
        nextPageButton.disabled =
            rows.length < PAGE_SIZE;

        /*
         * If the requested page unexpectedly contains
         * no rows, disable Next.
         */
        if (rows.length === 0) {
            nextPageButton.disabled = true;
        }

    } catch (error) {
        pagination.classList.add("hidden");

        resultsSummary.classList.remove("hidden");
        resultsSummary.textContent = "Search failed.";

        resultsBody.innerHTML = `
            <tr>
                <td colspan="10" class="empty-state">
                    No results available.
                </td>
            </tr>
        `;

        showMessage(
            error.message,
            "error"
        );
    }
}


// ============================================================
// PRESET QUESTIONS
// ============================================================

async function runPresetQuestion(id) {
    hideMessage();
    pagination.classList.add("hidden");
    resultsSummary.classList.remove("hidden");

    resultsTitle.textContent = "Preset Question";
    resultsSummary.textContent = "Running semantic query...";

    resultsBody.innerHTML = `
        <tr>
            <td colspan="10" class="empty-state">
                Loading...
            </td>
        </tr>
    `;

    let path =
        `/api/questions/${encodeURIComponent(id)}`;

    /*
     * Preset questions can run across all states.
     * If a state is selected, the backend applies it.
     */
    if (stateFilter.value) {
        path +=
            `?state=${encodeURIComponent(stateFilter.value)}`;
    }

    try {
        const data = await apiFetch(path);

        currentQuery = data.query || "";

        updateQueryButton();

        resultsTitle.textContent =
            data.title || "Preset Question";

        renderResults(
            data.columns || [],
            data.rows || []
        );

        const count = (data.rows || []).length;

        const selectedState =
            stateFilter.options[stateFilter.selectedIndex];

        const appliedTo =
            stateFilter.value && selectedState
                ? selectedState.textContent
                : "All states";

        resultsSummary.textContent =
            `${count} result${count === 1 ? "" : "s"} shown · ` +
            `Applied to: ${appliedTo}`;

    } catch (error) {
        resultsSummary.textContent = "Query failed.";

        resultsBody.innerHTML = `
            <tr>
                <td colspan="10" class="empty-state">
                    The query could not be completed.
                </td>
            </tr>
        `;

        showMessage(
            error.message,
            "error"
        );
    }
}


// ============================================================
// RESULTS TABLE
// ============================================================

function renderResults(columns, rows) {
    resultsHead.innerHTML = "";
    resultsBody.innerHTML = "";

    if (!columns || columns.length === 0) {
        resultsHead.innerHTML =
            "<th>Results</th>";

        resultsBody.innerHTML = `
            <tr>
                <td class="empty-state">
                    No columns were returned.
                </td>
            </tr>
        `;

        return;
    }

    // Generate headers from the SPARQL result variables.
    columns.forEach(column => {
        const th = document.createElement("th");

        th.textContent = prettyName(column);

        resultsHead.appendChild(th);
    });

    if (!rows || rows.length === 0) {
        resultsBody.innerHTML = `
            <tr>
                <td
                    colspan="${columns.length}"
                    class="empty-state"
                >
                    No records matched this query.
                </td>
            </tr>
        `;

        return;
    }

    rows.forEach(row => {
        const tr = document.createElement("tr");

        tr.className = "result-row";

        columns.forEach(column => {
            const td = document.createElement("td");

            td.textContent =
                displayValue(column, row[column]);

            tr.appendChild(td);
        });

        /*
         * The main dam endpoint now returns the county FIPS.
         * This lets the frontend call /api/county/<fips>
         * when the user selects a dam.
         */
        const fips =
            row.fips ||
            row.countyFips ||
            row.countyFIPS ||
            extractCountyFips(row);

        if (fips) {
            tr.title =
                "Click to view county details";

            tr.addEventListener("click", () => {
                openCounty(fips);
            });
        }

        resultsBody.appendChild(tr);
    });
}


function extractCountyFips(row) {
    if (!row) {
        return null;
    }

    /*
     * Fallback for preset queries that may expose a
     * five-digit FIPS under a different variable name.
     */
    for (const value of Object.values(row)) {
        const text = String(value ?? "");

        if (/^\d{5}$/.test(text)) {
            return text;
        }
    }

    return null;
}


// ============================================================
// COUNTY DETAILS
// ============================================================

async function openCounty(fips) {
    countyPanel.classList.add("open");
    countyOverlay.classList.remove("hidden");

    countyTitle.textContent =
        "Loading county...";

    countySubtitle.textContent =
        `FIPS ${fips}`;

    countyContent.innerHTML = `
        <p class="muted">
            Loading declarations...
        </p>
    `;

    try {
        const data = await apiFetch(
            `/api/county/${encodeURIComponent(fips)}`
        );

        countyTitle.textContent =
            data.countyName || "County";

        countySubtitle.textContent =
            `${data.stateName || ""} · ` +
            `FIPS ${data.fips} · ` +
            `${data.dams} dam${Number(data.dams) === 1 ? "" : "s"}`;

        if (
            !data.declarations ||
            data.declarations.length === 0
        ) {
            countyContent.innerHTML = `
                <p class="muted">
                    No historical disaster declarations are
                    linked to this county.
                </p>
            `;

            return;
        }

        countyContent.innerHTML =
            data.declarations
                .map(declaration => {
                    const hazards =
                        (declaration.hazards || [])
                            .map(hazard => `
                                <span class="hazard-tag">
                                    ${escapeHtml(prettyName(hazard))}
                                </span>
                            `)
                            .join("");

                    const title =
                        declaration.title ||
                        declaration.declID ||
                        "Disaster Declaration";

                    const date =
                        declaration.date
                            ? formatDate(declaration.date)
                            : "";

                    return `
                        <article class="declaration-card">

                            <h4>
                                ${escapeHtml(title)}
                            </h4>

                            <div class="muted">
                                ${escapeHtml(
                                    declaration.declID || ""
                                )}

                                ${
                                    date
                                        ? ` · ${escapeHtml(date)}`
                                        : ""
                                }
                            </div>

                            <div>
                                ${hazards}
                            </div>

                        </article>
                    `;
                })
                .join("");

    } catch (error) {
        countyTitle.textContent =
            "County unavailable";

        countyContent.innerHTML = `
            <p class="muted">
                ${escapeHtml(error.message)}
            </p>
        `;
    }
}


function closeCounty() {
    countyPanel.classList.remove("open");
    countyOverlay.classList.add("hidden");
}


// ============================================================
// SPARQL VIEWER
// ============================================================

function updateQueryButton() {
    showQueryButton.disabled =
        !currentQuery;
}


function toggleQuery() {
    if (!currentQuery) {
        return;
    }

    queryText.textContent =
        currentQuery;

    queryPanel.classList.toggle("hidden");

    showQueryButton.textContent =
        queryPanel.classList.contains("hidden")
            ? "Show SPARQL"
            : "Hide SPARQL";
}


// ============================================================
// CSV EXPORT
// ============================================================

function exportCsv() {
    /*
     * Avoid accidentally executing the expensive
     * all-dams query during export.
     */
    if (!stateFilter.value && !countyFilter.value.trim()) {
        showMessage(
            "Please select a state or enter a county FIPS code before exporting.",
            "error"
        );

        return;
    }

    if (
        countyFilter.value.trim() &&
        !/^\d{5}$/.test(countyFilter.value.trim())
    ) {
        showMessage(
            "County FIPS must contain exactly 5 digits.",
            "error"
        );

        return;
    }

    const params =
        getFilterParams();

    window.location.href =
        `${API}/api/dams.csv?${params.toString()}`;
}


// ============================================================
// CLEAR FILTERS
// ============================================================

function clearFilters() {
    stateFilter.value = "";
    countyFilter.value = "";
    hazardPotentialFilter.value = "";
    conditionFilter.value = "";
    eapFilter.value = "";
    hazardFilter.value = "";
    sinceFilter.value = "";

    currentParams =
        new URLSearchParams();

    currentQuery = "";

    hideMessage();

    queryPanel.classList.add("hidden");

    queryText.textContent = "";

    showQueryButton.textContent =
        "Show SPARQL";

    updateQueryButton();

    resultsTitle.textContent =
        "Dam Results";

    resultsSummary.classList.remove("hidden");
    pagination.classList.add("hidden");
    currentPage = 1;
    
    resultsSummary.textContent =
        "Select a state or enter a county FIPS code to search.";

    resultsHead.innerHTML = `
        <th>Dam ID</th>
        <th>Dam Name</th>
        <th>County FIPS</th>
        <th>County</th>
        <th>State</th>
        <th>Hazard Potential</th>
        <th>Condition</th>
        <th>Last Inspection</th>
        <th>Matching declarations in county</th>
        <th>Latest matching declaration</th>
    `;

    resultsBody.innerHTML = `
        <tr>
            <td
                colspan="10"
                class="empty-state"
            >
                Select a state or county to begin.
            </td>
        </tr>
    `;
}


// ============================================================
// EVENT LISTENERS
// ============================================================

document
    .getElementById("apply-filters")
    .addEventListener(
        "click",
        () => searchDams(1)
    );


document
    .getElementById("clear-filters")
    .addEventListener(
        "click",
        clearFilters
    );


document
    .getElementById("export-csv")
    .addEventListener(
        "click",
        exportCsv
    );


showQueryButton.addEventListener(
    "click",
    toggleQuery
);


document
    .getElementById("close-query")
    .addEventListener(
        "click",
        () => {
            queryPanel.classList.add("hidden");

            showQueryButton.textContent =
                "Show SPARQL";
        }
    );


document
    .getElementById("close-county")
    .addEventListener(
        "click",
        closeCounty
    );


countyOverlay.addEventListener(
    "click",
    closeCounty
);


// County FIPS accepts digits only.
countyFilter.addEventListener(
    "input",
    () => {
        countyFilter.value =
            countyFilter.value
                .replace(/\D/g, "")
                .slice(0, 5);
    }
);


// Enter from the county field runs the search.
countyFilter.addEventListener(
    "keydown",
    event => {
        if (event.key === "Enter") {
            searchDams(1);
        }
    }
);


// Escape closes the county panel.
document.addEventListener(
    "keydown",
    event => {
        if (event.key === "Escape") {
            closeCounty();
        }
    }
);

previousPageButton.addEventListener(
    "click",
    () => {
        if (currentPage > 1) {
            searchDams(currentPage - 1);
        }
    }
);


nextPageButton.addEventListener(
    "click",
    () => {
        searchDams(currentPage + 1);
    }
);

// ============================================================
// STARTUP
// ============================================================

async function initialize() {
    /*
     * Do not automatically query all dams.
     * The user first selects a state or county.
     */
    resultsSummary.textContent =
        "Select a state or enter a county FIPS code to search.";

    resultsBody.innerHTML = `
        <tr>
            <td
                colspan="10"
                class="empty-state"
            >
                Select a state or county to begin.
            </td>
        </tr>
    `;

    await checkHealth();

    await Promise.all([
        loadMeta(),
        loadQuestions()
    ]);
}


initialize();