(() => {
  "use strict";
  const bar = document.getElementById("life-languages");
  if (!bar) return;
  const article = bar.closest("article");
  const body = article.querySelector(".post-body");
  const header = article.querySelector(".post-header");
  const buttons = [...bar.querySelectorAll("button")];
  const languages = buttons.map(b => b.lang);
  const key = "jk.life.language.v1";
  const data = JSON.parse(document.getElementById("life-copy").textContent);
  const nodes = [...header.querySelectorAll("h1,.post-description"),
    ...[...body.querySelectorAll("p,h2,h3,h4,li,span,figcaption")].filter(el => {
      if (!el.textContent.trim()) return false;
      if (el.matches("li") && el.querySelector("p")) return false;
      return !el.matches("span") || !(el.closest("p,li,h2,h3,h4,figcaption") || el.querySelector("span"));
    })];
  if (languages.slice(1).some(code => data[code].length !== nodes.length)) return;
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
    es: ["Leer en","Leer el original en inglés", data.minutes + " min de lectura","Vida","Salud","Carrera","Crecimiento personal","Perspectiva financiera"]
  };
  const back = document.createElement("button");
  back.type = "button";
  back.id = "life-original";
  body.after(back);
  const title = document.title;
  const info = header.querySelector(".post-info");
  info.after(bar);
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
    bar.setAttribute("aria-label", ui[0]);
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
  buttons.forEach(b => b.addEventListener("click", () => select(b.lang)));
  back.addEventListener("click", () => {
    select("en");
    buttons[0].focus({preventScroll:true});
    header.scrollIntoView({block:"start"});
  });
  let saved;
  try { saved = localStorage.getItem(key); } catch (_) { /* use English */ }
  render(languages.includes(requested) ? requested : saved);
  if (languages.includes(requested)) updateAddress(requested);
  bar.hidden = false;
})();
