(() => {
  "use strict";

  const stageMeta = [
    { title: "1. Schreiben", label: "Bereit", message: "Seite 12 ist ausgewählt. Die Originalhandschrift bleibt unverändert.", copy: "Schreibe eine Frage oder Aufgabe auf die Seite. Die KI wartet auf eine bewusste Aktion." },
    { title: "2. Auslösen", label: "Auswahl", message: "Seite 12 wird verarbeitet. Bitte bestätige die bewusste Freigabe.", copy: "Prüfe, welche Seite verarbeitet wird. Erst nach deiner Bestätigung beginnt die Mock-Verarbeitung." },
    { title: "3. Verarbeitung", label: "Wird verarbeitet", message: "Mock-Verarbeitung: Paper-Pro-App → Backend → OpenAI-API.", copy: "Die Seite wird simuliert übertragen. Es findet kein echter Netzwerkaufruf statt." },
    { title: "4. Antwort darunter", label: "Antwort verfügbar", message: "Die Mock-Antwort ist bereit und kann unterhalb der Originalnotiz erscheinen.", copy: "Variante A folgt dem natürlichen Schreibfluss. Die Antwort ist als KI-Inhalt gekennzeichnet." },
    { title: "5. Kein Platz", label: "Teilweise eingefügt", message: "Kein Platz – Fortsetzungsseite erzeugt. Die Originalseite bleibt unverändert.", copy: "Variante C schützt die Originalseite und führt die Antwort auf Seite 13 fort." }
  ];
  const state = { stage: 0, layout: "below", processingTimer: null };
  const $ = (selector) => document.querySelector(selector);
  const $$ = (selector) => [...document.querySelectorAll(selector)];

  function answerMarkup() {
    return `<div class="answer-block">
      <div class="answer-label">✦ KI-ANTWORT · MOCK</div>
      <div class="answer-title">Vorbereitung für den Kundentermin</div>
      <p class="answer-text">Bereite dich mit einer kurzen Checkliste vor:</p>
      <ul class="answer-list"><li>Ziel und gewünschtes Ergebnis notieren.</li><li>Die wichtigsten Fragen vorbereiten.</li><li>Relevante Unterlagen bereitlegen.</li></ul>
      <div class="answer-footnote">Antwort zu Seite 12 · keine echte API-Anfrage</div>
    </div>`;
  }

  function originalPage(extraClass = "") {
    return `<article class="paper-page ${extraClass}">
      <div class="page-topline"><strong>Seite 12</strong><span>Original · geschützt</span></div>
      <div class="handwriting">Was sollte ich vor dem Kundentermin morgen vorbereiten?<span class="small-hand">— kurze Checkliste für morgen</span></div>
    </article>`;
  }

  function renderPage() {
    const stage = state.stage;
    const selection = stage === 1 ? `<div class="selection-label">Ausgewählter Bereich · ganze Seite</div><div class="selection-outline"></div>` : "";
    const processing = stage === 2 ? `<div class="paper-status"><div class="paper-status-card"><div class="spinner"></div><h4>Wird verarbeitet …</h4><p>Lokaler Mock · keine Daten verlassen den Browser.</p></div></div>` : "";
    let markup = "";
    if (stage < 3) {
      markup = `<div class="single-layout">${originalPage()}${selection}${processing}${stage === 1 ? `<div class="paper-status"><div class="paper-status-card selection-card"><span class="eyebrow">Bereit zur Freigabe</span><h4>Seite 12 senden?</h4><p>Die Originalnotiz bleibt geschützt.</p><button class="confirm-button" type="button" id="confirm-button">Verarbeitung starten</button></div></div>` : ""}</div>`;
    } else if (state.layout === "side") {
      markup = `<div class="side-layout">${originalPage()}<article class="paper-page"><div class="page-topline"><strong>Antwortbereich</strong><span>Variante B</span></div>${answerMarkup()}</article></div>`;
    } else if (state.layout === "continuation" || stage === 4) {
      markup = `<div class="spread-layout">${originalPage()}<article class="paper-page continuation-page"><div class="page-topline"><strong>Seite 13</strong><span>Fortsetzung</span></div>${answerMarkup()}<div class="continuation-alert">↳ Kein Platz auf Seite 12 · Original bleibt unverändert</div></article></div>`;
    } else {
      markup = `<div class="below-layout">${originalPage()}${answerMarkup()}</div>`;
    }
    $("#paper-stage").innerHTML = markup;
    const confirmButton = $("#confirm-button");
    if (confirmButton) confirmButton.addEventListener("click", startProcessing);
  }

  function renderControls() {
    const meta = stageMeta[state.stage];
    $("#state-label").textContent = meta.label;
    $("#state-message").textContent = meta.message;
    $("#control-title").textContent = meta.title;
    $("#control-copy").textContent = meta.copy;
    $$("[data-stage]").forEach((button) => button.classList.toggle("active", Number(button.dataset.stage) === state.stage));
    $$("[data-layout]").forEach((button) => button.classList.toggle("active", button.dataset.layout === state.layout));
    $("#generate-button").disabled = state.stage === 2;
    $("#generate-button").textContent = state.stage === 2 ? "Wird verarbeitet …" : (state.stage >= 3 ? "↻ Neu erzeugen" : "✦ Antwort erzeugen");
  }

  function render() { renderControls(); renderPage(); }

  function setStage(nextStage) {
    if (state.processingTimer) window.clearTimeout(state.processingTimer);
    state.processingTimer = null;
    state.stage = Math.max(0, Math.min(4, nextStage));
    if (state.stage === 4) state.layout = "continuation";
    render();
  }

  function startProcessing() {
    if (state.processingTimer) return;
    state.stage = 2;
    render();
    state.processingTimer = window.setTimeout(() => {
      state.processingTimer = null;
      state.stage = state.layout === "continuation" ? 4 : 3;
      render();
    }, 1100);
  }

  $$("[data-stage]").forEach((button) => button.addEventListener("click", () => setStage(Number(button.dataset.stage))));
  $$("[data-layout]").forEach((button) => button.addEventListener("click", () => {
    state.layout = button.dataset.layout;
    if (state.layout === "continuation" && state.stage >= 3) state.stage = 4;
    if (state.layout !== "continuation" && state.stage === 4) state.stage = 3;
    render();
  }));
  $("#generate-button").addEventListener("click", () => {
    if (state.stage === 3 || state.stage === 4) { startProcessing(); } else if (state.stage === 1) { startProcessing(); } else { setStage(1); }
  });
  $("#reset-button").addEventListener("click", () => { if (state.processingTimer) window.clearTimeout(state.processingTimer); state.processingTimer = null; state.stage = 0; state.layout = "below"; render(); });
  render();
})();
