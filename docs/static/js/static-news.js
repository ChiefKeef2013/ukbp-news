/* Клиентские поиск, фильтры и пагинация для статической версии сайта (GitHub Pages).
   Данные всех новостей встроены в index.html в тег <script id="news-data">. */
document.addEventListener("DOMContentLoaded", () => {
    const dataNode = document.getElementById("news-data");
    if (!dataNode) return;

    let articles = [];
    try {
        articles = JSON.parse(dataNode.textContent);
    } catch (error) {
        return;
    }
    if (!Array.isArray(articles) || !articles.length) return;

    const PAGE_SIZE = 6;
    const TOTAL = articles.length;

    const feedSection = document.getElementById("news-feed");
    const container = feedSection ? feedSection.querySelector(".container") : null;
    const feedList = document.querySelector(".feed-list");
    const feedTitle = document.querySelector(".feed-title");
    const feedCountValue = document.querySelector(".feed-count strong");
    const searchForm = document.querySelector("[data-search-form]");
    const searchInput = document.querySelector("[data-search-input]");
    const yearSelect = searchForm ? searchForm.querySelector('select[name="year"]') : null;
    const chips = Array.from(document.querySelectorAll(".chip[data-category]"));
    const filterPanel = document.querySelector(".filter-panel");
    if (!feedList || !container) return;

    const categories = new Map();
    articles.forEach((article) => {
        if (!categories.has(article.categorySlug)) {
            categories.set(article.categorySlug, article.category);
        }
    });

    const state = { q: "", category: "", year: "", page: 1 };
    const params = new URLSearchParams(window.location.search);
    state.q = (params.get("q") || "").trim();
    const paramCategory = (params.get("category") || "").trim();
    state.category = categories.has(paramCategory) ? paramCategory : "";
    const paramYear = (params.get("year") || "").trim();
    state.year = /^\d{4}$/.test(paramYear) ? paramYear : "";
    const paramPage = parseInt(params.get("page") || "1", 10);
    state.page = Number.isFinite(paramPage) && paramPage > 0 ? paramPage : 1;

    const pad2 = (number) => String(number).padStart(2, "0");
    const esc = (value) => String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");

    const queryString = ({ q = "", category = "", year = "", page = 1 } = {}) => {
        const search = new URLSearchParams();
        if (q) search.set("q", q);
        if (category) search.set("category", category);
        if (year) search.set("year", year);
        if (page && page > 1) search.set("page", String(page));
        return search.toString();
    };

    const syncUrl = () => {
        try {
            const qs = queryString(state);
            const cleanUrl = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
            window.history.replaceState(null, "", cleanUrl);
        } catch (error) {
            // На file:// history.replaceState может быть недоступен — не страшно.
        }
    };

    const getFiltered = () => {
        const needle = state.q.toLowerCase();
        return articles.filter((article) => {
            if (state.category && article.categorySlug !== state.category) return false;
            if (state.year && String(article.year) !== state.year) return false;
            if (needle) {
                const haystack = `${article.title}\n${article.excerpt}\n${article.body}\n${article.category}`.toLowerCase();
                if (!haystack.includes(needle)) return false;
            }
            return true;
        });
    };

    let emptyState = container.querySelector(".empty-state");
    let pagination = container.querySelector(".pagination");
    let clearButton = document.querySelector(".search-clear");
    let activeFilters = filterPanel ? filterPanel.querySelector(".active-filters") : null;
    let categoryInput = searchForm ? searchForm.querySelector('input[name="category"]') : null;

    const ensureClearButton = () => {
        const control = searchInput ? searchInput.closest(".field-control") : null;
        if (!control) return;
        if (state.q) {
            if (!clearButton) {
                clearButton = document.createElement("button");
                clearButton.type = "button";
                clearButton.className = "search-clear";
                clearButton.setAttribute("aria-label", "Очистить поиск");
                clearButton.textContent = "×";
                clearButton.addEventListener("click", () => {
                    state.q = "";
                    state.page = 1;
                    render();
                    if (searchInput) searchInput.focus();
                });
                control.appendChild(clearButton);
            }
        } else if (clearButton) {
            clearButton.remove();
            clearButton = null;
        }
    };

    const ensureCategoryInput = () => {
        if (!searchForm) return;
        if (state.category) {
            if (!categoryInput) {
                categoryInput = document.createElement("input");
                categoryInput.type = "hidden";
                categoryInput.name = "category";
                searchForm.appendChild(categoryInput);
            }
            categoryInput.value = state.category;
        } else if (categoryInput) {
            categoryInput.remove();
            categoryInput = null;
        }
    };

    const renderChips = () => {
        chips.forEach((chip) => {
            const chipCategory = chip.getAttribute("data-category") || "";
            chip.classList.toggle("is-active", chipCategory === state.category);
            const qs = queryString({
                q: state.q,
                category: chipCategory,
                year: state.year,
                page: 1,
            });
            chip.setAttribute("href", qs ? `?${qs}` : "?");
        });
    };

    const renderActiveFilters = () => {
        if (!filterPanel) return;
        const isFiltered = Boolean(state.q || state.category || state.year);
        if (!isFiltered) {
            if (activeFilters) {
                activeFilters.remove();
                activeFilters = null;
            }
            return;
        }
        if (!activeFilters) {
            activeFilters = document.createElement("div");
            activeFilters.className = "active-filters";
            filterPanel.appendChild(activeFilters);
        }
        const parts = [];
        if (state.q) parts.push(`запрос «${state.q}»`);
        if (state.category) parts.push(`рубрика «${categories.get(state.category)}»`);
        if (state.year) parts.push(`${state.year} год`);
        activeFilters.innerHTML = `<span>Активные фильтры: ${esc(parts.join(" · "))}</span>`
            + '<a href="?">Сбросить всё <span aria-hidden="true">×</span></a>';
    };

    const renderItem = (article, number, lead) => {
        const href = esc(article.url);
        const factBox = lead ? `
            <aside class="fact-box" aria-label="Паспорт материала">
                <p class="fact-head">Паспорт материала</p>
                <dl class="fact-rows">
                    <div><dt>Рубрика</dt><dd>${esc(article.category)}</dd></div>
                    <div><dt>Дата</dt><dd>${esc(article.date)}</dd></div>
                    <div><dt>Чтение</dt><dd>${article.readingTime} мин</dd></div>
                    <div><dt>Номер</dt><dd>№ ${pad2(number)} / ${pad2(TOTAL)}</dd></div>
                </dl>
            </aside>` : "";
        return `
        <li class="feed-item${lead ? " feed-item--lead" : ""}">
            <div class="feed-index" aria-hidden="true">
                <span class="feed-num">${pad2(number)}</span>
            </div>
            <article class="feed-body">
                <div class="feed-main">
                    <div class="feed-meta">
                        <span class="feed-rubric"><i class="marker" aria-hidden="true"></i>${esc(article.category)}</span>
                        <time datetime="${esc(article.iso)}">${esc(article.date)}</time>
                        <span>${article.readingTime} мин чтения</span>
                    </div>
                    <h3 class="feed-item-title"><a href="${href}">${esc(article.title)}</a></h3>
                    <p class="feed-excerpt">${esc(article.excerpt)}</p>
                    <a class="read-link" href="${href}">Читать материал <span class="read-arrow" aria-hidden="true">→</span></a>
                </div>${factBox}
            </article>
        </li>`;
    };

    const renderPagination = (totalPages) => {
        if (pagination) {
            pagination.remove();
            pagination = null;
        }
        if (totalPages <= 1) return;

        const pageHref = (number) => {
            const qs = queryString({
                q: state.q,
                category: state.category,
                year: state.year,
                page: number,
            });
            return qs ? `?${qs}` : "?";
        };

        const nav = document.createElement("nav");
        nav.className = "pagination";
        nav.setAttribute("aria-label", "Страницы новостей");

        let html = "";
        html += state.page > 1
            ? `<a class="pagination-arrow" href="${esc(pageHref(state.page - 1))}" aria-label="Предыдущая страница">←</a>`
            : '<span class="pagination-arrow is-disabled" aria-hidden="true">←</span>';
        html += '<div class="pagination-pages">';
        for (let number = 1; number <= totalPages; number += 1) {
            html += number === state.page
                ? `<span class="pagination-page is-active" aria-current="page">${number}</span>`
                : `<a class="pagination-page" href="${esc(pageHref(number))}">${number}</a>`;
        }
        html += "</div>";
        html += state.page < totalPages
            ? `<a class="pagination-arrow" href="${esc(pageHref(state.page + 1))}" aria-label="Следующая страница">→</a>`
            : '<span class="pagination-arrow is-disabled" aria-hidden="true">→</span>';

        nav.innerHTML = html;
        feedList.insertAdjacentElement("afterend", nav);
        pagination = nav;
    };

    const showEmptyState = () => {
        if (emptyState) return;
        emptyState = document.createElement("div");
        emptyState.className = "empty-state";
        emptyState.innerHTML = `
            <p class="empty-code" aria-hidden="true">00</p>
            <h3>Новости не найдены</h3>
            <p>Попробуйте изменить поисковый запрос, выбрать другую рубрику или сбросить фильтры.</p>
            <a class="button button--ink" href="?">Показать все новости</a>`;
        feedList.insertAdjacentElement("afterend", emptyState);
    };

    const render = () => {
        const filtered = getFiltered();
        const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
        if (state.page > totalPages) state.page = totalPages;
        if (state.page < 1) state.page = 1;
        const start = (state.page - 1) * PAGE_SIZE;
        const pageItems = filtered.slice(start, start + PAGE_SIZE);

        if (searchInput) searchInput.value = state.q;
        if (yearSelect) yearSelect.value = state.year;
        ensureCategoryInput();
        ensureClearButton();
        renderChips();
        renderActiveFilters();

        if (feedTitle) {
            if (state.category) feedTitle.textContent = categories.get(state.category);
            else if (state.q) feedTitle.textContent = "Результаты поиска";
            else feedTitle.textContent = "Все новости";
        }
        if (feedCountValue) feedCountValue.textContent = pad2(filtered.length);

        if (!pageItems.length) {
            feedList.innerHTML = "";
            feedList.hidden = true;
            showEmptyState();
            if (pagination) {
                pagination.remove();
                pagination = null;
            }
            syncUrl();
            return;
        }

        if (emptyState) {
            emptyState.remove();
            emptyState = null;
        }
        feedList.hidden = false;
        feedList.innerHTML = pageItems
            .map((article, index) => renderItem(article, start + index + 1, state.page === 1 && index === 0))
            .join("");
        renderPagination(totalPages);
        syncUrl();
    };

    render();
});
