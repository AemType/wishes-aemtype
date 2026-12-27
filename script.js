const tg = window.Telegram?.WebApp;

if (tg) {
    tg.ready();
    tg.expand();
}

const categoryButtons = document.querySelectorAll(".category");
const wishList = document.getElementById("wish-list");
const wishFormSection = document.getElementById("wish-form-section");
const wishForm = document.getElementById("wish-form");
const addButton = document.getElementById("add-button");
const cancelButton = document.getElementById("cancel-wish");
const wishCount = document.getElementById("wish-count");

let selectedCategory = "all";

function updateCount() {
    wishCount.textContent =
        wishList.querySelectorAll(".wish-card").length;
}

function applyFilter() {
    document.querySelectorAll(".wish-card").forEach(card => {
        const matches =
            selectedCategory === "all" ||
            card.dataset.category === selectedCategory;

        card.classList.toggle("hidden", !matches);
    });
}

categoryButtons.forEach(button => {
    button.addEventListener("click", () => {
        categoryButtons.forEach(item => {
            item.classList.remove("active");
        });

        button.classList.add("active");
        selectedCategory = button.dataset.category;

        applyFilter();
    });
});

addButton.addEventListener("click", () => {
    wishFormSection.classList.remove("hidden");

    wishFormSection.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
});

cancelButton.addEventListener("click", () => {
    wishForm.reset();
    wishFormSection.classList.add("hidden");
});

wishForm.addEventListener("submit", event => {
    event.preventDefault();

    const title = document.getElementById("wish-title").value.trim();
    const description = document.getElementById("wish-description").value.trim();
    const price = document.getElementById("wish-price").value;
    const link = document.getElementById("wish-link").value.trim();
    const category = document.getElementById("wish-category").value;

    if (!title) return;

    const card = document.createElement("article");
    card.className = "wish-card";
    card.dataset.category = category;

    const picture = document.createElement("div");
    picture.className = "wish-picture";
    picture.textContent = "♡";

    const info = document.createElement("div");
    info.className = "wish-info";

    const categoryLabel = document.createElement("span");
    categoryLabel.className = "wish-category";
    categoryLabel.textContent = category.toUpperCase();

    const heading = document.createElement("h3");
    heading.textContent = title;

    const descriptionText = document.createElement("p");
    descriptionText.textContent = description || "Моя новая мечта ♡";

    const priceText = document.createElement("div");
    priceText.className = "wish-price";
    priceText.textContent = price
        ? Number(price).toLocaleString("ru-RU") + " ₽"
        : "Цена не указана";

    info.append(categoryLabel, heading, descriptionText, priceText);

    if (link) {
        const linkElement = document.createElement("a");
        linkElement.href = link;
        linkElement.textContent = "Открыть товар";
        linkElement.target = "_blank";
        linkElement.rel = "noopener noreferrer";
        info.appendChild(linkElement);
    }

    const heart = document.createElement("span");
    heart.className = "wish-heart";
    heart.textContent = "♡";

    const deleteButton = document.createElement("button");
    deleteButton.className = "delete-wish";
    deleteButton.type = "button";
    deleteButton.textContent = "✕";
    deleteButton.setAttribute("aria-label", "Удалить желание");

    deleteButton.addEventListener("click", () => {
        const confirmed = confirm("Удалить это желание?");

        if (confirmed) {
            card.remove();
            updateCount();
        }
    });

    card.append(picture, info, heart, deleteButton);
    wishList.appendChild(card);

    updateCount();
    applyFilter();

    wishForm.reset();
    wishFormSection.classList.add("hidden");

    if (tg) {
        tg.showAlert("Желание добавлено на экран! ♡");
    } else {
        alert("Желание добавлено на экран! ♡");
    }

    document.getElementById("wishes").scrollIntoView({
        behavior: "smooth"
    });
});

document.querySelectorAll(".nav-item").forEach(button => {
    button.addEventListener("click", () => {
        document.querySelectorAll(".nav-item").forEach(item => {
            item.classList.remove("active");
        });

        button.classList.add("active");

        const target = button.dataset.target;

        if (target === "wishes") {
            document.getElementById("wishes").scrollIntoView({
                behavior: "smooth"
            });
        }

        if (target === "home") {
            window.scrollTo({
                top: 0,
                behavior: "smooth"
            });
        }

        if (target === "profile" && tg) {
            tg.showAlert("Раздел профиля скоро появится ♡");
        }
    });
});

updateCount();
