const tg = window.Telegram?.WebApp;
const API_URL = "https://wishes-aemtype.vercel.app";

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

const profileSection = document.getElementById("profile-section");
const profileAvatar = document.getElementById("profile-avatar");
const profileName = document.getElementById("profile-name");
const profileSize = document.getElementById("profile-size");
const profileHeight = document.getElementById("profile-height");
const editProfileButton = document.getElementById("edit-profile-button");

let selectedCategory = "all";
let isOwner = false;

addButton.classList.add("hidden");
addButton.style.setProperty("display", "none", "important");
wishFormSection.classList.add("hidden");
wishFormSection.style.setProperty("display", "none", "important");
profileSection.classList.add("hidden");
editProfileButton.classList.add("hidden");

function notify(message) {
    if (tg?.showAlert) {
        tg.showAlert(message);
    } else {
        alert(message);
    }
}

async function apiRequest(path, options = {}) {
    const response = await fetch(API_URL + path, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            "Authorization": `tma ${tg?.initData || ""}`,
            ...options.headers
        }
    });

    let data;

    try {
        data = await response.json();
    } catch {
        throw new Error("Сервер вернул некорректный ответ");
    }

    if (!response.ok) {
        throw new Error(data.error || "Ошибка сервера");
    }

    return data;
}

function updateOwnerInterface() {
    if (isOwner) {
        addButton.classList.remove("hidden");
        addButton.style.removeProperty("display");
        editProfileButton.classList.remove("hidden");
    } else {
        addButton.classList.add("hidden");
        addButton.style.setProperty("display", "none", "important");
        editProfileButton.classList.add("hidden");
    }

    wishFormSection.classList.add("hidden");
    wishFormSection.style.removeProperty("display");
}

function updateCount() {
    wishCount.textContent =
        wishList.querySelectorAll(".wish-card").length;
}

function applyFilter() {
    wishList.querySelectorAll(".wish-card").forEach(card => {
        const matches =
            selectedCategory === "all" ||
            card.dataset.category === selectedCategory;

        card.classList.toggle("hidden", !matches);
    });
}

function safeUrl(value) {
    try {
        const url = new URL(value);

        if (url.protocol === "https:" || url.protocol === "http:") {
            return url.href;
        }
    } catch {
        return null;
    }

    return null;
}

function createWishCard(wish) {
    const card = document.createElement("article");
    card.className = "wish-card";
    card.dataset.category = wish.category || "";

    const picture = document.createElement("div");
    picture.className = "wish-picture";
    picture.textContent = "♡";

    const photoUrl = safeUrl(wish.photo);

    if (photoUrl) {
        const image = document.createElement("img");
        image.src = photoUrl;
        image.alt = wish.title;
        image.style.width = "100%";
        image.style.height = "100%";
        image.style.objectFit = "cover";
        picture.replaceChildren(image);
    }

    const info = document.createElement("div");
    info.className = "wish-info";

    const categoryLabel = document.createElement("span");
    categoryLabel.className = "wish-category";
    categoryLabel.textContent = (wish.category || "").toUpperCase();

    const heading = document.createElement("h3");
    heading.textContent = wish.title;

    const description = document.createElement("p");
    description.textContent = wish.description || "Моя новая мечта ♡";

    const priceText = document.createElement("div");
    priceText.className = "wish-price";
    priceText.textContent = wish.price
        ? Number(wish.price).toLocaleString("ru-RU") + " ₽"
        : "Цена не указана";

    info.append(categoryLabel, heading, description, priceText);

    const linkUrl = safeUrl(wish.link);

    if (linkUrl) {
        const link = document.createElement("a");
        link.href = linkUrl;
        link.textContent = "Открыть товар";
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        info.appendChild(link);
    }

    const heart = document.createElement("span");
    heart.className = "wish-heart";
    heart.textContent = "♡";

    card.append(picture, info, heart);

    if (isOwner) {
        const deleteButton = document.createElement("button");
        deleteButton.className = "delete-wish";
        deleteButton.type = "button";
        deleteButton.textContent = "✕";
        deleteButton.setAttribute("aria-label", "Удалить желание");

        deleteButton.addEventListener("click", async () => {
            if (!confirm("Удалить это желание?")) return;

            deleteButton.disabled = true;

            try {
                await apiRequest(`/api/wishes/${wish.id}`, {
                    method: "DELETE"
                });

                await loadWishes();
                notify("Желание удалено!");
            } catch (error) {
                notify(error.message);
                deleteButton.disabled = false;
            }
        });

        card.appendChild(deleteButton);
    } else {
        const reserveButton = document.createElement("button");
        reserveButton.type = "button";
        reserveButton.className = "reserve-wish";

        const reserved = wish.is_reserved || wish.is_purchased;

        reserveButton.textContent = reserved
            ? "Уже забронировано"
            : "Забронировать ♡";

        reserveButton.disabled = Boolean(reserved);

        reserveButton.addEventListener("click", async () => {
            if (!confirm("Забронировать это желание?")) return;

            reserveButton.disabled = true;

            try {
                await apiRequest(`/api/wishes/${wish.id}/reserve`, {
                    method: "POST"
                });

                await loadWishes();
                notify("Желание забронировано! ♡");
            } catch (error) {
                notify(error.message);
                reserveButton.disabled = false;
            }
        });

        info.appendChild(reserveButton);
    }

    return card;
}

async function loadWishes() {
    const wishes = await apiRequest("/api/wishes");
    wishList.replaceChildren();

    wishes.forEach(wish => {
        wishList.appendChild(createWishCard(wish));
    });

    updateCount();
    applyFilter();
}

// Загрузка профиля владельца
async function loadProfile() {
    const profile = await apiRequest("/api/profile");

    profileName.textContent =
        profile.telegram_name || "Владелец";

    profileSize.textContent =
        profile.clothing_size || "Не указан";

    profileHeight.textContent =
        profile.height || "Не указан";

    if (
        profile.telegram_avatar &&
        /^data:image\/(jpeg|png|webp);base64,/.test(
            profile.telegram_avatar
        )
    ) {
        if (profileAvatar.tagName === "IMG") {
            profileAvatar.src = profile.telegram_avatar;
            profileAvatar.alt = "Аватарка владельца";
            profileAvatar.style.display = "block";
            profileAvatar.style.objectFit = "cover";
        } else {
            const image = document.createElement("img");
            image.src = profile.telegram_avatar;
            image.alt = "Аватарка владельца";
            image.style.width = "100%";
            image.style.height = "100%";
            image.style.objectFit = "cover";
            image.style.borderRadius = "50%";

            profileAvatar.replaceChildren(image);
        }
    } else {
        if (profileAvatar.tagName === "IMG") {
            profileAvatar.removeAttribute("src");
            profileAvatar.style.display = "none";
        } else {
            profileAvatar.textContent = "♡";
        }
    }
}

// Редактирование профиля
editProfileButton.addEventListener("click", async () => {
    if (!isOwner) return;

    try {
        const profile = await apiRequest("/api/profile");

        const clothingSize = prompt(
            "Введи размер одежды:",
            profile.clothing_size || ""
        );

        if (clothingSize === null) return;

        const height = prompt(
            "Введи рост (например, 170 см):",
            profile.height || ""
        );

        if (height === null) return;

        await apiRequest("/api/profile", {
            method: "POST",
            body: JSON.stringify({
                clothing_size: clothingSize.trim(),
                height: height.trim()
            })
        });

        await loadProfile();
        notify("Профиль сохранён! ♡");
    } catch (error) {
        notify(error.message);
    }
});

// Запуск приложения
async function initApp() {
    try {
        const me = await apiRequest("/api/me");
        isOwner = Boolean(me.is_owner);
        updateOwnerInterface();

        await loadWishes();
    } catch (error) {
        console.error("Ошибка запуска:", error);
        isOwner = false;
        updateOwnerInterface();
        notify("Не удалось загрузить данные. Открой приложение через Telegram.");
    }
}

// Категории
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

// Добавление желания
addButton.addEventListener("click", () => {
    if (!isOwner) return;

    wishFormSection.style.removeProperty("display");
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

wishForm.addEventListener("submit", async event => {
    event.preventDefault();
    if (!isOwner) return;

    const title = document.getElementById("wish-title").value.trim();
    const description = document.getElementById("wish-description").value.trim();
    const price = document.getElementById("wish-price").value;
    const link = document.getElementById("wish-link").value.trim();
    const category = document.getElementById("wish-category").value;

    if (!title) return;

    const submitButton = wishForm.querySelector('[type="submit"]');
    if (submitButton) submitButton.disabled = true;

    try {
        await apiRequest("/api/wishes", {
            method: "POST",
            body: JSON.stringify({
                title,
                description,
                price: price ? Number(price) : null,
                link,
                category,
                photo: ""
            })
        });

        wishForm.reset();
        wishFormSection.classList.add("hidden");
        await loadWishes();

        notify("Желание сохранено в базе данных! ♡");

        document.getElementById("wishes").scrollIntoView({
            behavior: "smooth"
        });
    } catch (error) {
        notify(error.message);
    } finally {
        if (submitButton) submitButton.disabled = false;
    }
});

// Нижняя навигация
document.querySelectorAll(".nav-item").forEach(button => {
    button.addEventListener("click", async () => {
        document.querySelectorAll(".nav-item").forEach(item => {
            item.classList.remove("active");
        });

        button.classList.add("active");
        const target = button.dataset.target;

        profileSection.classList.add("hidden");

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

        if (target === "profile") {
            profileSection.classList.remove("hidden");

            profileSection.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

            try {
                await loadProfile();
            } catch (error) {
                notify(error.message);
            }
        }
    });
});

initApp();
