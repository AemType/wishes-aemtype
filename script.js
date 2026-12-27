const tg = window.Telegram?.WebApp;

if (tg) {
    tg.ready();
    tg.expand();
}

const categoryButtons = document.querySelectorAll(".category");
const wishCards = document.querySelectorAll(".wish-card");

categoryButtons.forEach(button => {
    button.addEventListener("click", () => {
        categoryButtons.forEach(item => {
            item.classList.remove("active");
        });

        button.classList.add("active");

        const selected = button.dataset.category;

        wishCards.forEach(card => {
            const matches =
                selected === "all" ||
                card.dataset.category === selected;

            card.classList.toggle("hidden", !matches);
        });
    });
});

document.getElementById("add-button").addEventListener("click", () => {
    const length = tg?.initData?.length || 0;

    if (tg) {
        tg.showAlert("Данные Telegram: " + length);
    } else {
        alert("Telegram WebApp не обнаружен");
    }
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
