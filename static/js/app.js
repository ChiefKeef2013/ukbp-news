document.addEventListener("DOMContentLoaded", () => {
    const body = document.body;
    const header = document.querySelector("[data-header]");
    const menuToggle = document.querySelector("[data-menu-toggle]");
    const navigation = document.querySelector("[data-navigation]");
    const searchInput = document.querySelector("[data-search-input]");
    const searchForm = document.querySelector("[data-search-form]");
    const backToTop = document.querySelector("[data-back-to-top]");
    const toast = document.querySelector("[data-toast]");
    let toastTimer;

    const showToast = (message) => {
        if (!toast) return;
        toast.textContent = message;
        toast.classList.add("is-visible");
        window.clearTimeout(toastTimer);
        toastTimer = window.setTimeout(() => {
            toast.classList.remove("is-visible");
        }, 2800);
    };

    const closeMenu = () => {
        if (!menuToggle || !navigation) return;
        menuToggle.setAttribute("aria-expanded", "false");
        menuToggle.setAttribute("aria-label", "Открыть меню");
        navigation.classList.remove("is-open");
        body.classList.remove("menu-open");
    };

    if (menuToggle && navigation) {
        menuToggle.addEventListener("click", () => {
            const isOpen = menuToggle.getAttribute("aria-expanded") === "true";
            menuToggle.setAttribute("aria-expanded", String(!isOpen));
            menuToggle.setAttribute("aria-label", isOpen ? "Открыть меню" : "Закрыть меню");
            navigation.classList.toggle("is-open", !isOpen);
            body.classList.toggle("menu-open", !isOpen);
        });

        navigation.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", closeMenu);
        });

        window.addEventListener("resize", () => {
            if (window.innerWidth > 900) closeMenu();
        });
    }

    const focusSearch = () => {
        closeMenu();
        if (!searchInput) {
            const brandLink = document.querySelector(".brand");
            const homeUrl = brandLink ? brandLink.href : "/";
            window.location.href = `${homeUrl}?focus=search#rubrics`;
            return;
        }
        searchInput.scrollIntoView({ behavior: "smooth", block: "center" });
        window.setTimeout(() => searchInput.focus(), 320);
    };

    document.querySelectorAll("[data-focus-search]").forEach((button) => {
        button.addEventListener("click", focusSearch);
    });

    const pageParameters = new URLSearchParams(window.location.search);
    if (pageParameters.get("focus") === "search" && searchInput) {
        window.setTimeout(() => searchInput.focus(), 250);
        pageParameters.delete("focus");
        const cleanQuery = pageParameters.toString();
        const cleanUrl = `${window.location.pathname}${cleanQuery ? `?${cleanQuery}` : ""}${window.location.hash}`;
        window.history.replaceState({}, "", cleanUrl);
    }

    document.addEventListener("keydown", (event) => {
        const target = event.target;
        const isTyping = target instanceof HTMLElement && (
            target.tagName === "INPUT" ||
            target.tagName === "TEXTAREA" ||
            target.tagName === "SELECT" ||
            target.isContentEditable
        );

        if (event.key === "/" && !isTyping && !event.ctrlKey && !event.metaKey && !event.altKey) {
            event.preventDefault();
            focusSearch();
        }
        if (event.key === "Escape") {
            closeMenu();
            if (document.activeElement === searchInput) searchInput.blur();
        }
    });

    const clearSearch = document.querySelector("[data-clear-search]");
    if (clearSearch && searchInput && searchForm) {
        clearSearch.addEventListener("click", () => {
            searchInput.value = "";
            searchForm.requestSubmit();
        });
    }

    document.querySelectorAll("[data-auto-submit]").forEach((field) => {
        field.addEventListener("change", () => {
            if (field.form) field.form.requestSubmit();
        });
    });

    const updateScrollUI = () => {
        const scrollTop = window.scrollY;
        if (header) header.classList.toggle("is-scrolled", scrollTop > 10);
        if (backToTop) backToTop.classList.toggle("is-visible", scrollTop > 640);

        const progress = document.querySelector("[data-reading-progress]");
        if (progress) {
            const availableHeight = document.documentElement.scrollHeight - window.innerHeight;
            const percentage = availableHeight > 0 ? Math.min(100, (scrollTop / availableHeight) * 100) : 0;
            progress.style.width = `${percentage}%`;
        }
    };

    window.addEventListener("scroll", updateScrollUI, { passive: true });
    updateScrollUI();

    if (backToTop) {
        backToTop.addEventListener("click", () => {
            window.scrollTo({ top: 0, behavior: "smooth" });
        });
    }

    const copyText = async (text) => {
        if (navigator.clipboard && window.isSecureContext) {
            try {
                await navigator.clipboard.writeText(text);
                return;
            } catch (error) {
                // Если буфер обмена недоступен, используем резервный способ ниже.
            }
        }
        const helper = document.createElement("textarea");
        helper.value = text;
        helper.setAttribute("readonly", "");
        helper.style.position = "fixed";
        helper.style.opacity = "0";
        document.body.appendChild(helper);
        helper.select();
        const copied = document.execCommand("copy");
        helper.remove();
        if (!copied) throw new Error("Copy command failed");
    };

    document.querySelectorAll("[data-copy-link]").forEach((button) => {
        button.addEventListener("click", async () => {
            const url = button.dataset.copyUrl || window.location.href;
            const label = button.querySelector("span");
            const originalLabel = label ? label.textContent : "";
            try {
                await copyText(url);
                if (label) label.textContent = "Ссылка скопирована";
                showToast("Ссылка на новость скопирована");
                window.setTimeout(() => {
                    if (label) label.textContent = originalLabel;
                }, 2200);
            } catch (error) {
                showToast("Не удалось скопировать ссылку");
            }
        });
    });
});
