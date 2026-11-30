// ===== Превод на интерфейса: български ⇄ английски =====
// Изборът се пази в браузъра (localStorage), както темата.
// Скриптът минава през всички текстове на страницата и сменя тези, които намери в речника.

// --- 1) Думи на английски от базата (статуси, причини, роли) → на български ---
const TO_BG = {
    "new": "Нова", "in_production": "В производство", "done": "Готова",
    "shipped": "Изпратена", "cancelled": "Отказана",
    "delivery": "Доставка", "correction": "Корекция", "shipment": "Изпращане"
    // „production“, „director“ и „warehouse“ ги няма тук: така се казват и потребителите!
};

// --- 2) Същите думи от базата → на английски (по-четливо) ---
const CODES_EN = {
    "new": "New", "in_production": "In production", "done": "Done",
    "shipped": "Shipped", "cancelled": "Cancelled",
    "delivery": "Delivery", "correction": "Correction", "shipment": "Shipment"
};

// --- 3) Цели текстове: български → английски ---
const TO_EN = {
    // меню и общи
    "Склад ▾": "Warehouse ▾", "Движения ▾": "Movements ▾", "Производство ▾": "Production ▾",
    "Администрация ▾": "Administration ▾", "Компоненти": "Components", "Продукти": "Products",
    "Поръчки": "Orders", "Процеси": "Processes", "AI прогноза": "AI forecast", "Продажби": "Sales",
    "Отчет": "Report", "Потребители": "Users", "Потребител": "User", "Склад": "Warehouse", "Движения": "Movements", "Лог на активността": "Activity log",
    "Настройки": "Settings", "Смени паролата": "Change password", "Смени езика": "Change language", "Тъмна тема": "Dark theme",
    "Светла тема": "Light theme", "Изход": "Log out", "Към началото": "Home",
    "Отказ": "Cancel", "Запази": "Save", "Запиши": "Save", "Смени": "Change", "Създай": "Create",
    "Покажи": "Show", "Изчисти": "Clear", "всички": "all", "никога": "never",
    "Следваща →": "Next →", "← Предишна": "← Previous", "Директор": "Director",
    "Началник склад": "Warehouse manager", "Производство": "Production",
    // вход и парола
    "Вход": "Log in", "Влез": "Log in", "Потребител:": "User:", "Парола:": "Password:",
    "Грешно име или парола": "Wrong username or password",
    "Смяна на парола": "Change password", "Стара парола:": "Old password:",
    "Нова парола:": "New password:", "Повтори новата:": "Repeat new:",
    "Повтори паролата:": "Repeat password:",
    "Старата парола е грешна": "The old password is wrong",
    "Новите пароли не съвпадат": "The new passwords do not match",
    "Новата парола трябва да е поне 6 символа": "The new password must be at least 6 characters",
    // начало
    "Под минимума": "Below minimum", "Всичко е наред": "All good", "Няма": "None",
    "AI: ще свършат до 7 дни": "AI: run out within 7 days",
    "Поръчки за производство": "Production orders",
    "нови · в производство · готови": "new · in production · done",
    "Продажби този месец": "Sales this month", "Можем да произведем": "We can make",
    "Стойност на склада": "Stock value", "Компоненти в склада": "Components in stock", "обща стойност (брой × цена)": "total value (qty × price)", "Продукти в склада": "Products in stock", "всички компоненти × цена": "all components × price",
    "Задай месечна цел в Администрация → Настройки": "Set a monthly target in Administration → Settings",
    "Продажби по месеци (€)": "Sales by month (€)", "Продажби по продукти (бр.)": "Sales by product (pcs)",
    "Последните 6 месеца": "Last 6 months", "Последните 12 месеца": "Last 12 months", "Тази година": "This year",
    "Яну": "Jan", "Фев": "Feb", "Мар": "Mar", "Апр": "Apr", "Май": "May", "Юни": "Jun", "Юли": "Jul", "Авг": "Aug", "Сеп": "Sep", "Окт": "Oct", "Ное": "Nov", "Дек": "Dec",
    "Последните 10 движения": "Last 10 movements", "Още няма движения": "No movements yet",
    "Чакащи продажби": "Pending sales", "Няма чакащи продажби": "No pending sales",
    "Най-продавани този месец": "Best sellers this month", "Място": "Rank", "Продадени": "Sold",
    "Този месец още няма продажби": "No sales this month yet",
    "Без продажба последните 30 дни": "No sales in the last 30 days",
    "Последна продажба": "Last sale", "Всички продукти се продават": "All products are selling",
    // таблици
    "Дата": "Date", "Код": "Code", "Вид": "Kind", "Промяна": "Change", "Причина": "Reason",
    "№": "No.", "Клиент": "Customer", "Продукт": "Product", "Брой": "Qty", "На склад": "In stock",
    "Статус": "Status", "Действие": "Action", "Име": "Name", "Тип": "Type",
    "Количество": "Quantity", "Минимум": "Minimum", "Цена (€)": "Price (€)",
    "В рецепти": "In recipes", "Компонент": "Component", "Документ": "Document",
    "Срок": "Due date", "Наличност": "Stock", "Роля": "Role", "Парола": "Password",
    "Изтриване": "Delete", "Последен вход": "Last login", "Процес": "Process",
    "Минути": "Minutes", "Ставка (€/мин)": "Rate (€/min)", "Ставка (€/ч)": "Rate (€/h)",
    "Общо": "Total", "Общо (€)": "Total (€)", "Общо материали": "Total materials",
    "Материали": "Materials", "Труд": "Labour", "Режийни": "Overhead",
    "Себестойност (€)": "Cost (€)", "Продажна цена (€)": "Sale price (€)",
    "Печалба (€)": "Profit (€)", "Печалба (%)": "Profit (%)",
    "Харчене на ден": "Use per day", "Ще стигне за": "Will last", "Поръчай": "Order",
    "Ползва се в продукти": "Used in products", "компонент": "component", "продукт": "product",
    // склад
    "Склад: компоненти": "Warehouse: components", "Всички компоненти": "All components",
    "+ Нов компонент": "+ New component", "+ Нова доставка": "+ New delivery",
    "Корекция": "Correction", "Нов компонент": "New component", "Код:": "Code:", "Име:": "Name:",
    "Тип:": "Type:", "Минимум:": "Minimum:", "Доставчик:": "Supplier:",
    "Добави компонент": "Add component", "Нова доставка": "New delivery",
    "Пишете кода на компонента: след първата буква излизат предложения. Редовете са неограничени.":
        "Type the component code: suggestions appear after the first letter. Rows are unlimited.",
    "Код на компонент": "Component code", "Цена за брой (€)": "Price per unit (€)",
    "+ Добави ред": "+ Add row", "Заприхождавай": "Receive", "Махни реда": "Remove row",
    "напр. RES": "e.g. RES", "Няма такъв компонент": "No such component",
    "Корекция на наличност": "Stock correction",
    "При брак, загуба или намерени бройки. Отрицателно число намалява, положително увеличава.":
        "For scrap, loss or found items. A negative number decreases, a positive one increases.",
    "Ползва се при инвентаризация: брак, загуба или намерени бройки. Отрицателно число намалява, положително увеличава.":
        "Used at stocktaking: scrap, loss or found items. A negative number decreases, a positive one increases.",
    "Компонент:": "Component:", "Промяна (бр.):": "Change (pcs):",
    "Запиши корекцията": "Save correction", "Премахни": "Remove",
    // движения
    "Дневник на движенията": "Movement log", "Причина:": "Reason:", "По:": "Per page:", "От:": "From:", "До:": "To:",
    "Доставка": "Delivery", "Изпращане": "Shipment",
    // продукти
    "Всички продукти": "All products", "+ Нов продукт": "+ New product", "Нов продукт": "New product",
    "Продажна цена (€):": "Sale price (€):", "Добави продукт": "Add product",
    "След добавяне се отваря страницата на продукта. Там добави рецептата и минутите.":
        "After adding, the product page opens. Add the recipe and the minutes there.",
    "← Всички продукти": "← All products", "Себестойност (за 1 брой)": "Cost (per unit)",
    "Рецепта (компоненти за 1 брой)": "Recipe (components per unit)",
    "Процеси (минути за 1 брой)": "Processes (minutes per unit)",
    "Промяна на рецептата": "Edit recipe", "Брой за 1 продукт:": "Qty per product:",
    "Нов компонент се добавя. При съществуващ се сменя броят. Брой 0 го маха от рецептата.":
        "A new component is added. For an existing one the quantity changes. Quantity 0 removes it from the recipe.",
    "Промяна на процесите": "Edit processes", "Процес:": "Process:",
    "Минути за 1 брой:": "Minutes per unit:", "Запиши минутите": "Save minutes",
    "Нова продажна цена:": "New sale price:", "Смени цената": "Change price",
    "Импорт на рецепта": "Import recipe", "Импорт на рецепта от файл": "Import recipe from file",
    "Текстов файл (.txt или .csv), по един компонент на ред:": "Text file (.txt or .csv), one component per line:",
    "КОД;БРОЙ;ИМЕ": "CODE;QTY;NAME",
    "Името е по желание и се ползва само ако компонентът е нов. Редове с # отпред се прескачат.":
        "The name is optional and used only for a new component. Lines starting with # are skipped.",
    "Внимание: импортът": "Warning: the import", "заменя": "replaces",
    "цялата рецепта на продукта.": "the whole recipe of the product.", "Импортирай": "Import",
    // поръчки и продажби
"Всички поръчки": "All orders",
    "+ Нова поръчка": "+ New order", "Нова поръчка за производство": "New production order",
    "Продукт:": "Product:", "Брой:": "Qty:", "Срок:": "Due date:", "Създай поръчка": "Create order",
    "Пусни в производство": "Start production", "Готово": "Done", "Откажи": "Cancel",
    "Всички продажби": "All sales", "+ Нова продажба": "+ New sale", "Нова продажба": "New sale",
    "Клиент:": "Customer:", "Създай продажба": "Create sale", "Изпрати": "Ship",
    "Статус:": "Status:",
    "Режийни разходи": "Overhead costs", "Преки разходи": "Direct costs", "Режийни (непреки) разходи": "Overhead (indirect) costs",
    "Заплати в производството": "Production wages", "Ток": "Electricity", "Вода": "Water", "Наем": "Rent",
    "Други режийни": "Other overhead", "Процент режийни": "Overhead percentage",
    "Въведи разходите за миналата година в €. От тях програмата смята процента режийни, който се добавя към себестойността на всеки продукт.":
        "Enter last year's costs in €. From them the program calculates the overhead percentage added to the cost of every product.",
    "Още няма въведени разходи, затова се ползва стандартният процент.": "No costs entered yet, so the default percentage is used.",
    "Режийни / преки разходи × 100. С този процент се смята себестойността.": "Overhead / direct costs × 100. This percentage is used to calculate the cost price.",
    "Преките разходи трябва да са повече от 0, иначе не можем да сметнем процента": "Direct costs must be greater than 0, otherwise we cannot calculate the percentage",
    "Срок от:": "Due from:", "до:": "to:",
    // процеси, отчет, прогноза
    "Процеси и часови ставки": "Processes and hourly rates",
    "Смяна на часовата ставка": "Change hourly rate", "Нова ставка (€ на час):": "New rate (€ per hour):",
    "Смени ставка": "Change rate",
    "Себестойността на всички продукти с този процес се преизчислява веднага.":
        "The cost of all products using this process is recalculated at once.",
    "Отчет за печалбата": "Profit report", "AI прогноза за поръчки": "AI order forecast",
    "Прогнозата се смята с линейна регресия по харченето през последните 90 дни.":
        "The forecast uses linear regression on usage over the last 90 days.",
    // администрация
    "Администрация: потребители": "Administration: users", "+ Нов потребител": "+ New user",
    "Нов потребител": "New user", "Роля:": "Role:", "Смяна на ролята": "Change role",
    "Изтрий": "Delete", "Администрация: лог на активността": "Administration: activity log",
    "Последните 100 влизания": "Last 100 logins", "Последно действие": "Last action",
    "Състояние": "State", "Онлайн": "Online", "Излязъл": "Logged out", "Неактивен": "Inactive",
    "Грешна парола": "Wrong password",
    "„Онлайн“ значи, че потребителят е влязъл, не е натиснал „Изход“ и е отварял страница през последните 15 минути.":
        "“Online” means the user has logged in, has not pressed “Log out” and opened a page in the last 15 minutes.",
    "Никой (освен ако не сте влезли преди повече от 15 минути без действие).":
        "Nobody (unless you logged in more than 15 minutes ago without any action).",
    "Администрация: настройки": "Administration: settings", "Име на фирмата": "Company name",
    "Месечна цел за продажби": "Monthly sales target", "Цел (€):": "Target (€):", "напр. 5000": "e.g. 5000",
    "Месечна цел за продажби (€)": "Monthly sales target (€)", "Настройките са запазени": "Settings saved",
    "Показва се горе вляво в менюто и в заглавието на раздела.": "Shown at the top left of the menu and in the browser tab title.", "На таблото ще виждаме колко процента сме изпълнили.": "The dashboard will show what percentage we have reached.",
    "Сумата от продажби за един месец, към която се стремим. На таблото ще виждаме колко процента сме изпълнили.": "The monthly sales amount we aim for. The dashboard will show what percentage we have reached.",
    "Целта трябва да е число, например 5000": "The target must be a number, e.g. 5000", "Целта трябва да е по-голяма от 0": "The target must be greater than 0",
    "Това име се показва горе вляво в менюто и в заглавието на раздела в браузъра.":
        "This name is shown at the top left of the menu and in the browser tab title.",
    // съобщения без променливи части
    "Продуктът е добавен. Сега добави рецептата и часовете.": "The product was added. Now add the recipe and the hours.",
    "Рецептата е обновена": "The recipe was updated",
    "Поръчката за производство е създадена": "The production order was created",
    "Не е избран файл": "No file selected", "Файлът трябва да е текстов (UTF-8)": "The file must be text (UTF-8)",
    "Времето за процеса е записано": "The process time was saved",
    "Компонентът е премахнат": "The component was removed", "Продуктът е премахнат": "The product was removed",
    "Цената трябва да е по-голяма от 0": "The price must be greater than 0",
    "Минутите трябва да са повече от 0": "Minutes must be more than 0",
    "Ставката трябва да е повече от 0": "The rate must be more than 0",
    "Няма такъв процес": "No such process", "Количеството не може да стане отрицателно": "The quantity cannot become negative",
    "Кодът и името са задължителни": "Code and name are required", "Няма такъв продукт": "No such product",
    "Добавете поне един компонент": "Add at least one component", "Няма такава поръчка": "No such order",
    "Само нова поръчка може да влезе в производство": "Only a new order can go into production",
    "Само поръчка в производство може да стане готова": "Only an order in production can be finished",
    "Само нова поръчка може да се откаже": "Only a new order can be cancelled",
    "Файлът е празен": "The file is empty", "Няма такава продажба": "No such sale",
    "Само нова продажба може да се изпрати": "Only a new sale can be shipped",
    "Само нова продажба може да се откаже": "Only a new sale can be cancelled",
    "Името на фирмата не може да е празно": "The company name cannot be empty",
    "Името на фирмата може да е най-много 40 знака": "The company name can be at most 40 characters",
    "Името на фирмата трябва да съдържа поне една буква": "The company name must contain at least one letter",
    "Паролите не съвпадат": "The passwords do not match",
    "Паролата трябва да е поне 6 символа": "The password must be at least 6 characters",
    "Въведи потребителско име": "Enter a username", "Няма такава роля": "No such role",
    "Няма такъв потребител": "No such user", "Не можете да изтриете себе си": "You cannot delete yourself",
    "Това е последният директор. Първо направи друг потребител директор.":
        "This is the last director. First make another user a director.",
    "Това е последният директор и не може да бъде изтрит": "This is the last director and cannot be deleted",
    "Сигурни ли сте, че искате да излезете от профила си?": "Are you sure you want to log out?",
    // данни от началната база (seed)
    "Сензор за влажност": "Humidity sensor", "Ethernet контролер": "Ethernet controller",
    "LTE контролер": "LTE controller", "Регулатор AMS1117-3.3": "Regulator AMS1117-3.3",
    "LTE антена": "LTE antenna", "Пластмасова кутия 60×40×20 mm": "Plastic box 60×40×20 mm",
    "Кутия за DIN шина": "DIN rail box", "Кондензатор 100 nF": "Capacitor 100 nF",
    "Печатна платка PCB-ETH1": "Circuit board PCB-ETH1", "Печатна платка PCB-GSM1": "Circuit board PCB-GSM1",
    "Печатна платка PCB-HUM1": "Circuit board PCB-HUM1", "Резистор 10 kΩ": "Resistor 10 kΩ",
    "Конектор RJ45 с трансформатор": "RJ45 connector with transformer",
    "Датчик за влажност SHT31": "Humidity sensor SHT31", "Държач за SIM карта": "SIM card holder",
    "LTE модем SIM7080G": "LTE modem SIM7080G", "Микроконтролер STM32F103": "Microcontroller STM32F103",
    "Клемник 2 пина": "Terminal block 2 pins", "Ethernet чип W5500": "Ethernet chip W5500",
    "SMT монтаж": "SMT assembly", "Ръчно запояване": "Hand soldering", "Тест": "Testing",
    "антена": "antenna", "датчик": "sensor", "кондензатор": "capacitor", "конектор": "connector",
    "кутия": "box", "платка": "board", "резистор": "resistor", "чип": "chip",
    "регулатор": "regulator", "модем": "modem", "клемник": "terminal block",
    "микроконтролер": "microcontroller", "държач": "holder"
};

// --- 4) Текстове с числа или имена вътре (регулярни изрази) ---
// $1, $2 ... са частите в скобите. Функцията t() превежда и тях (например име на компонент).
const PATTERNS = [
    [/^Намерени: (\d+)$/, m => "Found: " + m[1]],
    [/^Настройките са запазени\. Новият процент режийни е ([\d.]+) %$/, m => "Settings saved. The new overhead percentage is " + m[1] + " %"],
    [/^„(.+)“ трябва да е число, например 12000$/, m => "“" + t(m[1]) + "” must be a number, e.g. 12000"],
    [/^„(.+)“ не може да е отрицателно число$/, m => "“" + t(m[1]) + "” cannot be a negative number"],
    [/^(-?\d+) бр\.$/, m => m[1] + " pcs"],
    [/^(\d+) дни$/, m => m[1] + " days"],
    [/^(.+) \((\d+) дни\)$/, m => m[1] + " (" + m[2] + " days)"],
    [/^(.+) \(налични: (-?\d+)\)$/, m => t(m[1]) + " (in stock: " + m[2] + ")"],
    [/^(.+) \(на склад (-?\d+)\)$/, m => t(m[1]) + " (in stock " + m[2] + ")"],
    [/^(.+) \(сега ([\d.]+) €\/ч\)$/, m => t(m[1]) + " (now " + m[2] + " €/h)"],
    [/^(.+) \(([\d.]+) €\/ч\)$/, m => t(m[1]) + " (" + m[2] + " €/h)"],
    [/^(\d+) \(не стига\)$/, m => m[1] + " (not enough)"],
    [/^(\d+) % от месечната цел$/, m => m[1] + " % of the monthly target"],
    [/^от целта (.+)$/, m => "of the " + m[1] + " target"],
    [/^(\d+) бр\. по себестойност$/, m => m[1] + " pcs at cost"],
    [/^по продажни цени: (.+)$/, m => "at sale prices: " + m[1]],
    [/^(\d+) бр\. \((\d+) %\)$/, m => m[1] + " pcs (" + m[2] + " %)"],
    [/^(\d+) изпратени продажби$/, m => m[1] + " sales shipped"],
    [/^(.+) \(вие\)$/, m => m[1] + " (you)"],
    [/^(.+) \(director\)$/, m => m[1] + " (Director)"],
    [/^(.+) \(warehouse\)$/, m => m[1] + " (Warehouse manager)"],
    [/^(.+) \(production\)$/, m => m[1] + " (Production)"],
    [/^Добре дошли, (.+)!$/, m => "Welcome, " + m[1] + "!"],
    [/^Нова парола за „(.+)“$/, m => "New password for “" + m[1] + "”"],
    [/^Онлайн в момента \((\d+)\)$/, m => "Online now (" + m[1] + ")"],
    [/^Страница (\d+) от (\d+) \(общо (\d+) движения\)$/, m => "Page " + m[1] + " of " + m[2] + " (" + m[3] + " movements in total)"],
    [/^Продажна цена: (.+)$/, m => "Sale price: " + m[1]],
    [/^Печалба: (.+)$/, m => "Profit: " + m[1]],
    [/^Компонентът „(.+)“ е добавен$/, m => "Component “" + m[1] + "” was added"],
    [/^Доставката е заприходена: (\d+) компонента$/, m => "Delivery received: " + m[1] + " components"],
    [/^Корекцията е записана: (.+) бр\.$/, m => "Correction saved: " + m[1] + " pcs"],
    [/^Поръчка №(\d+) е пусната в производство$/, m => "Order No. " + m[1] + " went into production"],
    [/^Поръчка №(\d+) е готова, продуктите са в склада$/, m => "Order No. " + m[1] + " is done, the products are in stock"],
    [/^Поръчка №(\d+) е отказана$/, m => "Order No. " + m[1] + " was cancelled"],
    [/^Новата цена е (.+)$/, m => "The new price is " + m[1]],
    [/^Продажбата за „(.+)“ е създадена$/, m => "The sale for “" + m[1] + "” was created"],
    [/^Продажба №(\d+) е изпратена$/, m => "Sale No. " + m[1] + " was shipped"],
    [/^Продажба №(\d+) е отказана$/, m => "Sale No. " + m[1] + " was cancelled"],
    [/^Ставката за „(.+)“ вече е (.+) €\/ч$/, m => "The rate for “" + t(m[1]) + "” is now " + m[2] + " €/h"],
    [/^Потребителят „(.+)“ е създаден$/, m => "User “" + m[1] + "” was created"],
    [/^Потребителят „(.+)“ е изтрит$/, m => "User “" + m[1] + "” was deleted"],
    [/^Паролата на „(.+)“ е сменена$/, m => "The password of “" + m[1] + "” was changed"],
    [/^„(.+)“ вече е (.+)$/, m => "“" + m[1] + "” is now " + t(m[2])],
    [/^Името на фирмата вече е „(.+)“$/, m => "The company name is now “" + m[1] + "”"],
    [/^Месечната цел за продажби вече е (.+)$/, m => "The monthly sales target is now " + m[1]],
    [/^Вече има компонент с код (.+)$/, m => "A component with code " + m[1] + " already exists"],
    [/^Вече има продукт с код (.+)$/, m => "A product with code " + m[1] + " already exists"],
    [/^Няма компонент с код „(.+)“$/, m => "No component with code “" + m[1] + "”"],
    [/^Количеството за „(.+)“ трябва да е поне 1$/, m => "The quantity for “" + m[1] + "” must be at least 1"],
    [/^Цената за „(.+)“ не може да е отрицателна$/, m => "The price for “" + m[1] + "” cannot be negative"],
    [/^Не достигат: (.+)$/, m => "Missing: " + m[1].replace(/нужни/g, "needed").replace(/има/g, "have")],
    [/^Ред (\d+): трябва да е КОД;БРОЙ$/, m => "Line " + m[1] + ": must be CODE;QTY"],
    [/^Ред (\d+): „(.+)“ не е цяло число$/, m => "Line " + m[1] + ": “" + m[2] + "” is not a whole number"],
    [/^Ред (\d+): бройката трябва да е повече от 0$/, m => "Line " + m[1] + ": the quantity must be more than 0"],
    [/^Няма достатъчно (.+): на склад (\d+), нужни (\d+)$/, m => "Not enough " + m[1] + ": in stock " + m[2] + ", needed " + m[3]],
    [/^Потребител „(.+)“ вече съществува$/, m => "User “" + m[1] + "” already exists"],
    [/^Наистина ли да изтрия потребителя „(.+)“\? Това не може да се върне\.$/, m => "Really delete user “" + m[1] + "”? This cannot be undone."],
    [/^Наистина ли да премахна (.+)\? Той ще бъде махнат и от рецептите на (.+)\.$/, m => "Really remove " + m[1] + "? It will also be removed from the recipes of " + m[2] + "."],
    [/^Наистина ли да премахна (.+)\? На склад има (\d+) бр\. Отворените поръчки и продажби за него \((\d+)\) ще бъдат отказани\.$/, m => "Really remove " + m[1] + "? There are " + m[2] + " pcs in stock. Its open orders and sales (" + m[3] + ") will be cancelled."],
    [/^Наистина ли да премахна (.+)\? На склад има (\d+) бр\.$/, m => "Really remove " + m[1] + "? There are " + m[2] + " pcs in stock."],
    [/^Наистина ли да премахна (.+)\?$/, m => "Really remove " + m[1] + "?"]
];

// Превежда един текст на английски. Ако не го намери, връща го както си е.
function t(text) {
    if (TO_EN[text] !== undefined) return TO_EN[text];
    if (CODES_EN[text] !== undefined) return CODES_EN[text];
    if (text.includes(" · ")) {                          // „TX-HUM1 · Сензор за влажност“: превеждаме всяка част
        return text.split(" · ").map(t).join(" · ");
    }
    for (const [regex, make] of PATTERNS) {
        const m = text.match(regex);
        if (m) return make(m);
    }
    return text;
}

// Връща избрания език: "en" или "bg" (по подразбиране е български)
function currentLang() {
    try { return localStorage.getItem("lang") || "bg"; } catch (e) { return "bg"; }
}

// Превежда всички текстове вътре в даден елемент
function translateElement(root) {
    const lang = currentLang();
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(function (node) {
        if (node.parentElement && node.parentElement.closest("script, style")) return;
        const raw = node.nodeValue;
        const text = raw.trim();
        if (text === "") return;
        const result = lang === "en" ? t(text) : (TO_BG[text] || text);
        if (result !== text) {
            node.nodeValue = raw.replace(text, result);  // пазим интервалите около текста
        }
    });
    if (lang === "en" && root.querySelectorAll) {
        root.querySelectorAll("[placeholder], [title]").forEach(function (el) {
            ["placeholder", "title"].forEach(function (attr) {
                const v = el.getAttribute(attr);
                if (v) el.setAttribute(attr, t(v));
            });
        });
    }
}

// Смяна на езика от менюто на зъбното колело
function toggleLanguage() {
    const next = currentLang() === "en" ? "bg" : "en";
    try { localStorage.setItem("lang", next); } catch (e) {}
    location.reload();                                   // презарежда страницата на новия език
}

// Докато превеждаме, страницата е скрита, за да не „мига“ на български
if (currentLang() === "en") {
    document.documentElement.classList.add("i18n-hide");
}

document.addEventListener("DOMContentLoaded", function () {
    const lang = currentLang();
    document.documentElement.lang = lang;
    translateElement(document.body);
    if (lang === "en") {
        document.title = document.title.split(" · ").map(t).join(" · ");
        // confirm() прозорчетата също на английски
        const originalConfirm = window.confirm;
        window.confirm = function (message) { return originalConfirm(t(message)); };
    }
    // Текстове, които JavaScript добавя по-късно (подсказки, надпис за темата)
    new MutationObserver(function (changes) {
        changes.forEach(function (change) {
            change.addedNodes.forEach(function (node) {
                if (node.nodeType === Node.ELEMENT_NODE) translateElement(node);
                else if (node.nodeType === Node.TEXT_NODE && node.parentElement) translateElement(node.parentElement);
            });
        });
    }).observe(document.body, { childList: true, subtree: true });
    document.documentElement.classList.remove("i18n-hide");   // вече е преведено: покажи страницата
});