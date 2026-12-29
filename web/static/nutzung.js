// Klick-Zähler für das Entrümpeln (siehe server/nutzung.py): meldet gebündelt,
// WELCHE Bedienelemente angefasst wurden - nur Bezeichner aus id/Klassen/
// aria-label, nie Texte oder Namen (die stehen auf Karten und Figuren, sonst
// landeten Spielernamen in der Zählung). Läuft still, nichts davon ist sichtbar.
(function () {
  const zaehler = {};
  const WAS = "button,[role=button],[role=tab],summary,a,label,input,select";

  function schluessel(el) {
    const ansicht = (typeof App !== "undefined" && App.role === "gm") ? "sl" : "handy";
    const roh = el.id || el.getAttribute("aria-label") || el.getAttribute("title")
      || (el.className && typeof el.className === "string" ? el.className.split(/\s+/).slice(0, 3).join(".") : "");
    // Zahlen/Ids raus: „zone-3" und „zone-7" sollen ein Schlüssel sein.
    const sauber = String(roh).toLowerCase().replace(/\d+/g, "#").replace(/[^a-z0-9_.#\-\säöüß]/g, "").trim().slice(0, 60);
    return sauber ? `klick:${ansicht}:${sauber}` : null;
  }

  document.addEventListener("click", (e) => {
    const el = e.target && e.target.closest ? e.target.closest(WAS) : null;
    const k = el && schluessel(el);
    if (k) zaehler[k] = (zaehler[k] || 0) + 1;
  }, true);

  function melden() {
    if (!Object.keys(zaehler).length) return;
    const klicks = {};
    for (const k of Object.keys(zaehler)) { klicks[k] = zaehler[k]; delete zaehler[k]; }
    try { if (typeof wsSend === "function") wsSend({ type: "nutzung", klicks }); } catch { /* egal */ }
  }
  setInterval(melden, 60000);
  document.addEventListener("visibilitychange", () => { if (document.hidden) melden(); });
})();
