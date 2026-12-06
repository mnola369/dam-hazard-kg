const API = "http://localhost:5001";

let currentQuery = "";
let currentParams = new URLSearchParams();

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

const countyPanel = document.getElementById("county-panel");
const countyOverlay = document.getElementById("county-overlay");
const countyTitle = document.getElementById("county-title");
const countySubtitle = document.getElementById("county-subtitle");
const countyContent = document.getElementById("county-content");


// ============================================================
// GENERAL HELPERS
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
    if (!value) {
        return "—";
    }

    return String(value)
        .replace(/([a-z])([A-Z])/g, "$1 $2")
        .replaceAll("_", " ")
        .replace(/\b\w/g, char => char.toUpperCase());
}


function showMessage(text, type = "") {
    messageBox.textContent = text;
    messageBox.className = `message-box ${type}`;
}


function hideMessage() {
    messageBox.className = "message-box hidden";
    messageBox.textContent = "";
}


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

        // State options
        (data.states || []).forEach(state => {
            const option = document.createElement("option");

            option.value = state.fips;
            option.textContent = state.name;

            stateFilter.appendChild(option);
        });

        // Other filters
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

        // KG statistics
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
// BUILD FILTER PARAMETERS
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

async function searchDams() {
    hideMessage();

    /*
     * IMPORTANT PERFORMANCE RULE
     *
     * An unfiltered search over every dam takes considerably
     * longer than a state/county search. Require a geographic
     * filter before sending the request.
     */

    if (!stateFilter.value && !countyFilter.value.trim()) {
        resultsTitle.textContent = "Dam Results";

        resultsSummary.textContent =
            "Select a state or enter a county FIPS code to search.";

        showMessage(
            "Please select a state or enter a county FIPS code before searching.",
            "error"
        );

        return;
    }

    // County FIPS must contain exactly five digits.
    if (
        countyFilter.value.trim() &&
        !/^\d{5}$/.test(countyFilter.value.trim())
    ) {
        resultsTitle.textContent = "Dam Results";

        resultsSummary.textContent =
            "Enter a valid 5-digit county FIPS code.";

        showMessage(
            "County FIPS must contain exactly 5 digits.",
            "error"
        );

        return;
    }

    resultsTitle.textContent = "Dam Results";
    resultsSummary.textContent = "Querying the knowledge graph...";

    resultsBody.innerHTML = `
        <tr>
            <td colspan="9" class="empty-state">
                Loading...
            </td>
        </tr>
    `;

    currentParams = getFilterParams();

    try {
        const data = await apiFetch(
            `/api/dams?${currentParams.toString()}`
        );

        currentQuery = data.query || "";

        updateQueryButton();

        renderResults(
            data.columns || [],
            data.rows || []
        );

        const count = (data.rows || []).length;

        resultsSummary.textContent =
            `${count} dam${count === 1 ? "" : "s"} returned.`;

    } catch (error) {
        resultsBody.innerHTML = `
            <tr>
                <td colspan="9" class="empty-state">
                    No results available.
                </td>
            </tr>
        `;

        resultsSummary.textContent = "Search failed.";

        showMessage(
            error.message,
            "error"
        );
    }
}


// ============================================================
// PRESET QUESTION
// ============================================================

async function runPresetQuestion(id) {
    hideMessage();

    resultsTitle.textContent = "Preset Question";
    resultsSummary.textContent = "Running semantic query...";

    resultsBody.innerHTML = `
        <tr>
            <td colspan="9" class="empty-state">
                Loading...
            </td>
        </tr>
    `;

    let path =
        `/api/questions/${encodeURIComponent(id)}`;

    /*
     * State is optional for preset questions.
     * If a state has been selected, send it to the backend.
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

        resultsSummary.textContent =
            `${count} result${count === 1 ? "" : "s"} returned.`;

    } catch (error) {
        resultsSummary.textContent = "Query failed.";

        resultsBody.innerHTML = `
            <tr>
                <td colspan="9" class="empty-state">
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

    // Create table headers dynamically.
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

    // Create result rows.
    rows.forEach(row => {
        const tr = document.createElement("tr");

        tr.className = "result-row";

        columns.forEach(column => {
            const td = document.createElement("td");

            const value = row[column];

            td.textContent =
                value === null ||
                value === undefined ||
                value === ""
                    ? "—"
                    : value;

            tr.appendChild(td);
        });

        /*
         * Try to find the county FIPS in the result.
         * Different queries can return different column names.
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
     * Look for any value that is exactly five digits.
     * This is a fallback for preset queries that return FIPS
     * using a different variable name.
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
// COUNTY DETAIL PANEL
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
                    No disaster declarations are linked
                    to this county.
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
                                    declaration.date
                                        ? ` · ${escapeHtml(
                                            declaration.date
                                        )}`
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
     * Use the same filters as the current search.
     *
     * Also require state/county here so the export does not
     * accidentally execute the expensive unfiltered query.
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

    resultsSummary.textContent =
        "Select a state or enter a county FIPS code to search.";

    /*
     * Restore the original table headers.
     */
    resultsHead.innerHTML = `
        <th>Dam ID</th>
        <th>Dam Name</th>
        <th>County</th>
        <th>State</th>
        <th>Hazard Potential</th>
        <th>Condition</th>
        <th>Last Inspection</th>
        <th>Declarations</th>
        <th>Latest Declaration</th>
    `;

    resultsBody.innerHTML = `
        <tr>
            <td
                colspan="9"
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
        searchDams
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


// Only allow numbers in the County FIPS field.
countyFilter.addEventListener(
    "input",
    () => {
        countyFilter.value =
            countyFilter.value
                .replace(/\D/g, "")
                .slice(0, 5);
    }
);


// Press Enter from the county field to search.
countyFilter.addEventListener(
    "keydown",
    event => {
        if (event.key === "Enter") {
            searchDams();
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


// ============================================================
// STARTUP
// ============================================================

async function initialize() {
    /*
     * Do NOT automatically run /api/dams here.
     *
     * The user must select a state or county first because an
     * unfiltered query across all dams is significantly slower.
     */

    resultsSummary.textContent =
        "Select a state or enter a county FIPS code to search.";

    resultsBody.innerHTML = `
        <tr>
            <td
                colspan="9"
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