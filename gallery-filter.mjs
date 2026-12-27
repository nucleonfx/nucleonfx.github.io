// Filter buttons above the gallery. scripts/build_gallery.py supplies the types.
const STYLE = `
  .row { display: flex; flex-wrap: wrap; gap: .5rem; margin: 0 0 1rem; }
  button { font: inherit; font-size: .95rem; line-height: 1; padding: .6rem .9rem; border-radius: 999px;
    border: 1px solid rgba(128,128,128,.5); background: none; color: inherit; cursor: pointer; }
  button:hover { border-color: var(--accent, #ffd21f); }
  button:focus-visible { outline: 2px solid var(--accent, #ffd21f); outline-offset: 2px; }
  button[aria-pressed=true] { background: var(--accent, #ffd21f); border-color: var(--accent, #ffd21f); color: #111; }
  span { opacity: .65; margin-left: .35em; font-size: .85em; }
  [role=status]:not(:empty) { margin: 0 0 1rem; opacity: .7; }`;
const key = (label) => label.toLowerCase();

export default {
  render({ model, el }) {
    const types = model.get("types") || [];
    // One style sheet does the hiding, so it works together with the search box.
    let sheet = document.getElementById("gallery-filter");
    if (!sheet) document.head.append((sheet = Object.assign(document.createElement("style"), { id: "gallery-filter" })));

    el.innerHTML = `<style>${STYLE}</style><div class="row" role="group" aria-label="Filter by type of effect"></div><div role="status"></div>`;
    const row = el.querySelector(".row"), status = el.querySelector("[role=status]");

    const checkEmpty = () => {
      const cards = [...document.querySelectorAll(".myst-listing-gallery .myst-card")];
      const gallery = document.querySelector(".myst-listing-gallery");
      const none = cards.length && gallery.style.display !== "none" && !cards.some((c) => getComputedStyle(c).display !== "none");
      status.textContent = none ? "No plugins of this type match your search." : "";
    };
    const choose = (type, remember) => {
      const keep = type && type.plugins.map((slug) => `:not([href$="/${slug}"]):not([href$="/${slug}/"])`).join("");
      sheet.textContent = keep ? `.myst-listing-gallery .myst-card${keep} { display: none !important; }` : "";
      for (const b of row.children) b.setAttribute("aria-pressed", String(b.dataset.type === (type ? key(type.label) : "")));
      if (remember) {
        const url = new URL(location.href);
        if (type) url.searchParams.set("type", key(type.label)); else url.searchParams.delete("type");
        try { history.replaceState(history.state, "", url); } catch {}
      }
      checkEmpty();
    };
    const add = (label, count, type) => {
      const b = document.createElement("button");
      b.type = "button";
      b.dataset.type = type ? key(label) : "";
      b.append(label, Object.assign(document.createElement("span"), { textContent: count }));
      b.addEventListener("click", () => choose(type, true));
      row.append(b);
    };
    add("All", model.get("total"), null);
    for (const t of types) add(t.label, t.plugins.length, t);

    const onSearch = () => setTimeout(checkEmpty);
    document.addEventListener("input", onSearch);
    document.addEventListener("click", onSearch);
    const wanted = new URL(location.href).searchParams.get("type");
    choose(types.find((t) => key(t.label) === wanted) || null, false);
    return () => {
      document.removeEventListener("input", onSearch);
      document.removeEventListener("click", onSearch);
      sheet.textContent = "";
    };
  },
};
