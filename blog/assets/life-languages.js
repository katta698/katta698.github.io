(() => {
  "use strict";
  const bar = document.getElementById("life-languages");
  if (!bar) return;
  const article = bar.closest("article");
  const body = article.querySelector(".post-body");
  const header = article.querySelector(".post-header");
  const trigger = bar.querySelector("#life-trigger");
  const choices = bar.querySelector("#life-choices");
  const buttons = [...choices.querySelectorAll("button")];
  const languages = buttons.map(b => b.lang);
  const key = "jk.life.language.v1";
  const data = JSON.parse(document.getElementById("life-copy").textContent);
  const nodes = [...header.querySelectorAll("h1,.post-description"),
    ...[...body.querySelectorAll("p,h2,h3,h4,li,span,figcaption")].filter(el => {
      if (!el.textContent.trim()) return false;
      if (el.matches("li") && el.querySelector("p")) return false;
      return !el.matches("span") || !(el.closest("p,li,h2,h3,h4,figcaption") || el.querySelector("span"));
    })];
  if (languages.slice(1).some(code => data[code]?.length !== nodes.length)) return;
  const originals = nodes.map(n => [...n.childNodes]);
  const images = [...body.querySelectorAll("img")];
  const alts = images.map(n => n.getAttribute("alt"));
  const meta = header.querySelectorAll(".post-info > span");
  const tags = [...header.querySelectorAll(".tag-badge")];
  const labels = tags.map(n => n.textContent);
  const date = meta[0].textContent, time = meta[2].textContent;
  const texts = {
    en: ["Read in", "", time, "Life", "Health", "Career", "Personal Growth", "Financial Thinking"],
    te: ["భాషను ఎంచుకోండి","ఆంగ్లంలో అసలు వ్యాసం చదవండి", "చదవడానికి " + data.minutes + (data.minutes === 1 ? " నిమిషం" : " నిమిషాలు"), "జీవితం","ఆరోగ్యం","వృత్తి","వ్యక్తిగత వికాసం","ఆర్థిక ఆలోచనలు"],
    hi: ["भाषा चुनें","मूल लेख अंग्रेज़ी में पढ़ें", "पढ़ने में " + data.minutes + " मिनट","जीवन","स्वास्थ्य","करियर","व्यक्तिगत विकास","वित्तीय सोच"],
    es: ["Leer en","Leer el original en inglés", data.minutes + " min de lectura","Vida","Salud","Carrera","Crecimiento personal","Perspectiva financiera"],
    ta: ["மொழியைத் தேர்ந்தெடுக்கவும்","ஆங்கில மூலத்தைப் படிக்கவும்", "படிக்க " + data.minutes + (data.minutes === 1 ? " நிமிடம்" : " நிமிடங்கள்"), "வாழ்க்கை","உடல்நலம்","தொழில்","தனிப்பட்ட வளர்ச்சி","நிதிச் சிந்தனை"],
    kn: ["ಭಾಷೆ ಆಯ್ಕೆಮಾಡಿ","ಮೂಲ ಇಂಗ್ಲಿಷ್ ಲೇಖನ ಓದಿ", "ಓದಲು " + data.minutes + (data.minutes === 1 ? " ನಿಮಿಷ" : " ನಿಮಿಷಗಳು"), "ಜೀವನ","ಆರೋಗ್ಯ","ವೃತ್ತಿ","ವೈಯಕ್ತಿಕ ಬೆಳವಣಿಗೆ","ಹಣಕಾಸಿನ ಚಿಂತನೆ"],
    ml: ["ഭാഷ തിരഞ്ഞെടുക്കുക","ഇംഗ്ലീഷിലുള്ള മൂലലേഖനം വായിക്കുക", data.minutes + " മിനിറ്റ്", "ജീവിതം","ആരോഗ്യം","തൊഴിൽ","വ്യക്തിവികസനം","സാമ്പത്തിക ചിന്തകൾ"],
    fr: ["Lire en","Lire l’original en anglais", data.minutes + " min de lecture","Vie","Santé","Carrière","Développement personnel","Réflexions financières"],
    de: ["Sprache wählen","Englisches Original lesen", data.minutes + " Min. Lesezeit","Leben","Gesundheit","Beruf","Persönliche Entwicklung","Finanzfragen"],
    zh: ["选择语言","阅读英文原文", "阅读需 " + data.minutes + " 分钟","生活","健康","职业","个人成长","理财思考"]
  };
  const back = document.createElement("button");
  back.type = "button";
  back.id = "life-original";
  body.after(back);
  const title = document.title;
  const info = header.querySelector(".post-info");
  info.append(bar);
  info.classList.add("life-meta");
  nodes[0].setAttribute("aria-live", "polite");
  // Capture precedes the shared blog filters, which normalize the query string.
  const requested = bar.dataset.requested;
  function render(code) {
    if (!languages.includes(code)) code = "en";
    const english = code === "en";
    const ui = texts[code];
    // Only allow plain text, author emphasis and line breaks from language packs.
    nodes.forEach((node, i) => {
      if (english) {
        node.replaceChildren(...originals[i]);
        return;
      }
      const fragment = document.createDocumentFragment();
      data[code][i].split("*").forEach((chunk, n) => {
        const parent = n % 2 ? document.createElement("strong") : fragment;
        chunk.split(" / ").forEach((part, j) => {
          if (j) parent.append(document.createElement("br"));
          parent.append(part);
        });
        if (parent !== fragment) fragment.append(parent);
      });
      node.replaceChildren(fragment);
    });
    images.forEach((image, i) => {
      const alt = data.alt[code]?.[i] ?? alts[i];
      if (alt === null) image.removeAttribute("alt");
      else image.alt = alt;
    });
    tags.forEach((tag, i) => {
      const index = texts.en.indexOf(labels[i]);
      tag.textContent = index >= 3 ? ui[index] : labels[i];
    });
    nodes[0].lang = info.lang = body.lang = back.lang = bar.lang = code;
    tags.forEach(t => t.lang = code);
    const description = header.querySelector(".post-description");
    if (description) description.lang = code;
    article.dataset.readingLanguage = code;
    document.title = english ? title : data[code][0] + " | Jayanth Katta Blog";
    meta[0].textContent = english ? date : new Date(data.date + "T12:00:00Z").toLocaleDateString(code, {
      day: "numeric", month: "short", year: "numeric", timeZone: "UTC"
    });
    meta[2].textContent = ui[2];
    back.hidden = english;
    back.textContent = ui[1];
    const language = buttons.find(b => b.lang === code).textContent;
    trigger.querySelector("span").textContent = language;
    trigger.setAttribute("aria-label", ui[0] + " · " + language);
    choices.setAttribute("aria-label", ui[0]);
    buttons.forEach(b => b.setAttribute("aria-pressed", String(b.lang === code)));
  }
  function updateAddress(code) {
    try {
      const url = new URL(location.href);
      url.searchParams.set("lang", code);
      history.replaceState(history.state, "", url);
    } catch (_) { /* embedded previews may disallow history */ }
  }
  function select(code) {
    render(code);
    try { localStorage.setItem(key, code); } catch (_) { /* storage can be blocked */ }
    updateAddress(code);
  }
  // Keep a single control in the reading-time line. The top layer keeps the
  // open list above fixed site controls, including the feedback button.
  if (choices.showPopover) choices.setAttribute("popover", "manual");
  function position() {
    if (choices.hidden) return;
    const rect = trigger.getBoundingClientRect();
    const below = innerHeight - rect.bottom - 16;
    const above = rect.top - 16;
    const up = below < 458 && above > below;
    choices.style.maxHeight = Math.max(48, up ? above : below) + "px";
    choices.style.left = Math.max(8, Math.min(rect.right - choices.offsetWidth, innerWidth - choices.offsetWidth - 8)) + "px";
    choices.style.top = (up ? rect.top - choices.offsetHeight - 4 : rect.bottom + 4) + "px";
  }
  function close(restoreFocus = false) {
    if (choices.hidden) return;
    choices.hidePopover?.();
    choices.hidden = true;
    trigger.setAttribute("aria-expanded", "false");
    if (restoreFocus) trigger.focus({preventScroll:true});
  }
  function focusChoice(button) {
    buttons.forEach(b => b.tabIndex = b === button ? 0 : -1);
    button.focus({preventScroll:true});
    button.scrollIntoView({block:"nearest"});
  }
  function open() {
    if (!choices.hidden) return;
    choices.hidden = false;
    choices.showPopover?.();
    trigger.setAttribute("aria-expanded", "true");
    position();
    focusChoice(buttons.find(b => b.getAttribute("aria-pressed") === "true"));
  }
  trigger.addEventListener("click", () => choices.hidden ? open() : close(true));
  bar.addEventListener("keydown", event => {
    if (event.key === "Escape" && !choices.hidden) {
      event.preventDefault();
      event.stopPropagation();
      close(true);
      return;
    }
    if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    if (choices.hidden) return open();
    const index = buttons.indexOf(document.activeElement);
    const next = event.key === "Home" ? 0 : event.key === "End" ? buttons.length - 1 :
      (index + (event.key === "ArrowDown" ? 1 : -1) + buttons.length) % buttons.length;
    focusChoice(buttons[next]);
  });
  buttons.forEach(b => b.addEventListener("click", () => {
    select(b.lang);
    close(true);
  }));
  document.addEventListener("pointerdown", e => { if (!bar.contains(e.target)) close(); });
  document.addEventListener("focusin", e => { if (!bar.contains(e.target)) close(); });
  window.addEventListener("resize", position);
  window.addEventListener("scroll", () => close(), {passive:true});
  back.addEventListener("click", () => {
    select("en");
    trigger.focus({preventScroll:true});
    header.scrollIntoView({block:"start"});
  });
  let saved;
  try { saved = localStorage.getItem(key); } catch (_) { /* use English */ }
  render(languages.includes(requested) ? requested : saved);
  if (languages.includes(requested)) updateAddress(requested);
  bar.hidden = false;
})();
