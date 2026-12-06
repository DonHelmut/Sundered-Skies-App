// 👥 Unser Eigentum + „Am Schiff" im Reiter Gruppe (Kalle 06.12.2026,
// Variante B). Alles, was der Gruppe gehört, an einem Ort: das Schiff, die
// Gruppenkasse und der Besitz (Lagerhalle, Kanone, Karte …). Die Einträge
// selbst sind 👥 Notizen (Thema „Eigentum" bzw. „Schiff") - keine zweite
// Liste am Server; ein Tipp springt in die Notizen und klappt sie dort auf.
// Läuft erst beim Zeichnen, darf also auf spätere Dateien (geld.js) zugreifen.

function eigNotizenAn() { return App.role === "player" && handyReiterListe().includes("notizen"); }
function eigOffen(thema) { return gruppenNotizen().filter((e) => e.thema === thema && !e.erledigt); }

// Unter den Werten der Schiffkarte: was die Gruppe zum Schiff notiert hat.
function eigAmSchiffHtml() {
  if (!eigNotizenAn()) return "";
  const l = eigOffen("Schiff");
  return `<div class="ls-zeile"><span class="ls-l">Am Schiff</span>
      <button type="button" class="eig-plus" data-act="eig-neu" data-thema="Schiff" aria-label="Notiz zum Schiff" title="Notiz zum Schiff">${symbolSvg("plus")}</button></div>
    ${l.length ? `<div class="eig-am-schiff">${l.map((e) => `<button type="button" data-act="eig-zeigen" data-id="${esc(e.id)}">
      <b>${esc(notizTitel(e))}</b>${notizKoerper(e) ? `<span>${esc(notizKoerper(e).split("\n")[0])}</span>` : ""}</button>`).join("")}</div>` : ""}`;
}

// Truhe unter dem Schiff: Gruppenkasse (Tipp = Geld-Reiter) + Besitz.
function eigTruheHtml() {
  if (App.role !== "player") return "";
  const geldDa = handyReiterListe().includes("geld");
  const notizenDa = eigNotizenAn();
  if (!geldDa && !notizenDa) return "";
  const kasse = geldDa ? `<button type="button" class="eig-kasse" data-act="eig-kasse">
      <span class="eig-l">Gruppenkasse</span><span class="eig-geld">${geldSymboleStand(geldKonto("gruppe").stand, 20)}</span>
      <span class="eig-chev">${symbolSvg("chevron-right")}</span></button>` : "";
  const dinge = notizenDa ? eigOffen("Eigentum").map((e) => {
    const wert = notizFeld(e, "Wert").split("\n")[0];
    const wo = notizFeld(e, "Wo ist es").split("\n")[0] || notizKoerper(e).split("\n")[0];
    return `<button type="button" class="eig-ding" data-act="eig-zeigen" data-id="${esc(e.id)}">
      <span class="eig-ic">${symbolSvg("truhe")}</span>
      <span class="eig-n"><b>${esc(notizTitel(e))}</b>${wo ? `<small>${esc(wo)}</small>` : ""}</span>
      ${wert ? `<span class="eig-w">${esc(wert)}</span>` : ""}<span class="eig-chev">${symbolSvg("chevron-right")}</span></button>`;
  }).join("") : "";
  return `<div class="eig-wrap"><h2 class="gr-titel">Unser Eigentum</h2><div class="gr-zier"></div>
    <div class="eig-truhe"><div class="eig-deckel"><span class="eig-schloss"></span></div>
      ${kasse}${dinge}
      ${notizenDa ? `<button type="button" class="eig-neu" data-act="eig-neu" data-thema="Eigentum">${symbolSvg("plus")} Besitz</button>` : ""}
    </div></div>`;
}

function eigInNotizen(thema) {
  App.handyReiter = "notizen";
  try { localStorage.setItem("handyReiter", "notizen"); } catch { /* privates Fenster */ }
  App.notizSuche = null;
  App.notizFilter = thema;
  notizSpeicherSchreiben("notizFilter", thema);
}

document.addEventListener("click", (e) => {
  const t = e.target.closest && e.target.closest("[data-act]");
  if (!t || !t.dataset.act.startsWith("eig-")) return;
  e.preventDefault();
  const act = t.dataset.act;
  if (act === "eig-kasse") {
    App.geld.konto = "gruppe";
    App.handyReiter = "geld";
    try { localStorage.setItem("handyReiter", "geld"); } catch { /* privates Fenster */ }
    render();
    window.scrollTo(0, 0);
  } else if (act === "eig-zeigen") {
    const n = gruppenNotizen().find((x) => x.id === t.dataset.id);
    if (!n) return;
    eigInNotizen(n.thema);
    notizAuf().add(notizKey({ id: n.id, gruppe: true }));
    render();
    const li = document.querySelector(`.panel.notizen li.karte[data-id="${CSS.escape(n.id)}"]`);
    if (li) li.scrollIntoView({ block: "center" }); else window.scrollTo(0, 0);
  } else if (act === "eig-neu") {
    // Gehört allen: „Für alle" fest vorgewählt.
    const thema = t.dataset.thema;
    if (App.notizEdit && !App.notizEdit.neu) notizFertig();
    eigInNotizen(thema);
    App.notizEdit = { id: notizNeueId(), neu: true, gruppe: true, thema, titel: "", koerper: "", felder: notizFelderMitStandard(thema, []) };
    render();
    window.scrollTo(0, 0);
    const f = $("notiz-edit-titel");
    if (f) f.focus();
  }
});
