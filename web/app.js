/* Arqoria · Veille ESS & Formation — front vanilla.
   Lecture seule via la RPC publique ; ne JAMAIS mettre la clé service_role ici. */
const SUPABASE_URL = "https://pldsrrikpsestmbrxtkg.supabase.co";        // ex. https://xxxx.supabase.co
const SUPABASE_ANON_KEY = "sb_publishable_W1xCcoHDX607su9LgP4aFg_1EejC2RE";   // clé publique "anon"

const VUES = {
  insertion: { rpc: "insertion_fse", titre: "Insertion & FSE+", sous: "Appels FSE+, marchés d'accompagnement social et d'insertion, aides pertinentes — Alpes-Maritimes, PACA, national.", cfa: false },
  cfa: { rpc: "cfa_of", titre: "CFA / Organisme de Formation", sous: "Marchés de formation, subventions d'apprentissage et de formation pour établissements publics — Alpes-Maritimes, PACA, national.", cfa: true }
};
const STATUTS = ["À étudier", "Go", "Déposé", "Écarté"];
const $ = (s) => document.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const J = 86400000;

let vue = "insertion", mode = "tableau", data = { total_count: 0, items: [] }, demo = false;

/* ---------- Données ---------- */
function jeuDemo(v) {
  const d = (n) => new Date(Date.now() + n * J).toISOString();
  const base = {
    insertion: [
      { id: "demo_1", title: "Appel à projets FSE+ — Accompagnement vers l'emploi des publics éloignés", issuer: "FSE+ — Autorité de gestion", territory: "PACA", category_badge: "FSE+", complexity: "Lourd", deadline: d(24), matched_criteria: ["accompagnement vers l'emploi", "jeunes"], url: "https://fse.gouv.fr", summary: "Exemple fictif de démonstration." },
      { id: "demo_2", title: "Accompagnement socioprofessionnel de bénéficiaires du RSA", issuer: "Département (démo)", territory: "Alpes-Maritimes (06)", category_badge: "MARCHÉ INSERTION", complexity: "Moyen", deadline: d(9), matched_criteria: ["CPV 85312", "accompagnement socioprofessionnel"], url: "https://www.boamp.fr", summary: "Exemple fictif de démonstration." }],
    cfa: [
      { id: "demo_3", title: "Actions de formation professionnelle — remise à niveau et savoirs de base", issuer: "Région (démo)", territory: "PACA (13, 83)", category_badge: "MARCHÉ FORMATION", complexity: "Lourd", deadline: d(21), matched_criteria: ["CPV 80500000", "savoirs de base"], url: "https://www.boamp.fr", dce_url: "https://example.org/dce", summary: "Exemple fictif de démonstration." },
      { id: "demo_4", title: "Subvention — développement de l'apprentissage en CFA public", issuer: "Aides-territoires (démo)", territory: "PACA / National", category_badge: "SUBVENTION CFA / PUBLIC", complexity: "Léger", deadline: d(52), matched_criteria: ["apprentissage"], url: "https://aides-territoires.beta.gouv.fr", summary: "Exemple fictif de démonstration." }]
  };
  return { total_count: base[v].length + 6, items: base[v] };
}

async function charger() {
  demo = !SUPABASE_URL || !SUPABASE_ANON_KEY;
  $("#demo-note").hidden = !demo;
  if (demo) { data = jeuDemo(vue); return; }
  try {
    const r = await fetch(`${SUPABASE_URL}/rest/v1/rpc/get_demo_opportunities`, {
      method: "POST",
      headers: { apikey: SUPABASE_ANON_KEY, Authorization: `Bearer ${SUPABASE_ANON_KEY}`, "Content-Type": "application/json" },
      body: JSON.stringify({ p_view: VUES[vue].rpc })
    });
    if (!r.ok) throw new Error(r.status);
    const j = await r.json();
    data = { total_count: j.total_count ?? 0, items: j.items ?? [] };
  } catch (e) {
    data = { total_count: 0, items: [] };
    $("#liste").innerHTML = `<div class="vide">Impossible de charger les opportunités (${esc(e.message)}).</div>`;
    throw e;
  }
}

/* ---------- Utilitaires ---------- */
const jours = (iso) => (iso ? Math.ceil((new Date(iso) - Date.now()) / J) : null);
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleDateString("fr-FR", { day: "2-digit", month: "short", year: "numeric" }) : "Échéance non précisée");
const lireStatuts = () => { try { return JSON.parse(localStorage.getItem("arqoria_statuts") || "{}"); } catch { return {}; } };
const statutDe = (id) => lireStatuts()[id] || "À étudier";
function setStatut(id, s) { const m = lireStatuts(); m[id] = s; localStorage.setItem("arqoria_statuts", JSON.stringify(m)); }
const typeDossier = (o) => (o.category_badge === "FSE+" ? "fse" : o.category_badge.startsWith("SUBVENTION") ? "subvention" : "marche");

function urgence(o) {
  const j = jours(o.deadline);
  if (j === null) return "";
  let h = "";
  if (j < 15) h += `<span class="urg">⚠️ URGENT J-${Math.max(j, 0)}</span>`;
  if (o.complexity === "Lourd" && j < 30) h += ` <span class="serre">Délai serré pour un montage lourd</span>`;
  return h;
}

/* ---------- Rendu ---------- */
function carte(o) {
  const dce = o.dce_url ? `<a href="${esc(o.dce_url)}" target="_blank" rel="noopener">Dossier de consultation (DCE)</a>` : "";
  const crit = (o.matched_criteria || []).map((c) => `<span>${esc(c)}</span>`).join("");
  const st = statutDe(o.id);
  return `<article class="carte" data-id="${esc(o.id)}">
    <h3>${esc(o.title)}</h3>
    <div class="meta"><span class="badge ${o.complexity === "Lourd" ? "lourd" : ""}">${esc(o.category_badge)}</span>
      <span>${esc(o.territory)}</span><span>${esc(o.issuer)}</span>
      <span>Échéance : <strong>${fmtDate(o.deadline)}</strong></span><span>Montage ${esc((o.complexity || "").toLowerCase())}</span> ${urgence(o)}</div>
    <p class="resume">${esc(o.summary || "Détails complets et pièces de consultation disponibles sur l'avis officiel.")}</p>
    ${crit ? `<div class="crit">Critères : ${crit}</div>` : ""}
    <div class="pied-carte">
      <a href="${esc(o.url)}" target="_blank" rel="noopener">Source officielle</a>${dce}
      <label>Statut <select data-statut="${esc(o.id)}" aria-label="Statut de l'opportunité">${STATUTS.map((s) => `<option ${s === st ? "selected" : ""}>${s}</option>`).join("")}</select></label>
      <button type="button" class="btn lien-btn" data-dossier="${esc(o.id)}">Préparer le dossier</button>
    </div></article>`;
}

function rendre() {
  const v = VUES[vue];
  document.body.classList.toggle("cfa", v.cfa);
  $("#titre-vue").textContent = v.titre;
  $("#sous-titre").textContent = v.sous;
  $("#btn-qualiopi").hidden = !v.cfa;
  const n = data.items.length;
  $("#compteur").textContent = `${demo ? "Aperçu démonstrateur (données fictives)" : "Aperçu démonstrateur"} : ${n} opportunité${n > 1 ? "s" : ""} affichée${n > 1 ? "s" : ""} sur ${data.total_count} active${data.total_count > 1 ? "s" : ""} détectée${data.total_count > 1 ? "s" : ""}`;
  const items = [...data.items].sort((a, b) => (a.deadline || "9") .localeCompare(b.deadline || "9"));
  if (!items.length) { $("#liste").innerHTML = `<div class="vide">Aucune opportunité active pour cette vue.</div>`; return; }
  if (mode === "tableau") { $("#liste").innerHTML = items.map(carte).join(""); return; }
  const groupes = {};
  items.forEach((o) => {
    const k = o.deadline ? new Date(o.deadline).toLocaleDateString("fr-FR", { month: "long", year: "numeric" }) : "Sans échéance précisée";
    (groupes[k] = groupes[k] || []).push(o);
  });
  $("#liste").innerHTML = Object.entries(groupes).map(([k, l]) => `<h2 class="mois">${esc(k)}</h2>${l.map(carte).join("")}`).join("");
}

/* ---------- Dossier : rétroplanning + checklist ---------- */
const CHECK = {
  fse: ["Note d'opportunité et décision Go / No-Go", "Budget prévisionnel détaillé et plan de financement (cofinancement)", "Indicateurs de réalisation et de résultat", "Attestations sociales et fiscales, statuts, RIB", "Lettres d'engagement des partenaires", "Règles de publicité FSE+ et piste d'audit"],
  marche: ["DUME ou DC1/DC2", "Attestations sociales et fiscales à jour", "Certificat Qualiopi (action de formation) et références", "Mémoire technique (méthode, moyens, CV des intervenants)", "Offre de prix (BPU / DPGF)", "Questions à l'acheteur déposées avant la date limite"],
  subvention: ["Vérification d'éligibilité (public, périmètre, dépenses)", "Formulaire de demande et pièces administratives", "Budget prévisionnel et plan de financement", "Description du projet CFA / apprentissage et indicateurs", "Éventuel dossier Erasmus+ (mobilité de courte durée) si concerné"]
};
const ETAPES = [[-30, "Décision Go / No-Go"], [-21, "Cadrage et répartition des rôles"], [-14, "Rédaction du premier jet"], [-7, "Relecture croisée, chiffrage figé"], [-3, "Pièces administratives complètes"], [-1, "Dépôt (marge de sécurité)"], [0, "Date limite officielle"]];

function trouver(id) { return data.items.find((o) => o.id === id); }
function planning(o) {
  if (!o.deadline) return [];
  const fin = new Date(o.deadline).getTime();
  return ETAPES.map(([d, l]) => ({ date: new Date(fin + d * J), label: l, passe: fin + d * J < Date.now() }));
}
function note(o) {
  const j = jours(o.deadline);
  return `NOTE DE CADRAGE — ${o.title}\nType : ${o.category_badge} (montage ${(o.complexity || "").toLowerCase()})\nÉmetteur : ${o.issuer}\nTerritoire : ${o.territory}\nÉchéance : ${fmtDate(o.deadline)}${j !== null ? ` (J-${j})` : ""}\nCritères repérés : ${(o.matched_criteria || []).join(", ") || "—"}\nLien officiel : ${o.url}${o.dce_url ? `\nDCE : ${o.dce_url}` : ""}\n\nÀ trancher : intérêt stratégique ? capacité de production ? partenaires à mobiliser ? décision Go/No-Go ${planning(o)[0] ? (planning(o)[0].passe ? "dès aujourd'hui" : "le " + planning(o)[0].date.toLocaleDateString("fr-FR")) : "à planifier"}.`;
}
function ouvrirDossier(id) {
  const o = trouver(id); if (!o) return;
  $("#dossier-titre").textContent = o.title;
  const plan = planning(o).map((e) => e.passe
    ? `<tr><td>Dès aujourd'hui</td><td>${esc(e.label)} <span class="prio">Prioritaire</span></td></tr>`
    : `<tr><td>${e.date.toLocaleDateString("fr-FR")}</td><td>${esc(e.label)}</td></tr>`).join("");
  $("#dossier-body").innerHTML = `<h3>Rétroplanning indicatif de montage</h3>${plan ? `<table>${plan}</table>` : "<p>Pas d'échéance connue : planning impossible.</p>"}
    <h3>Socle administratif standard <small>(selon la procédure — vérifier les pièces spécifiques au DCE / règlement)</small></h3><ul>${CHECK[typeDossier(o)].map((c, i) => `<li><label><input type="checkbox" data-chk="${esc(o.id)}-${i}" ${localStorage.getItem("chk_" + o.id + "-" + i) ? "checked" : ""}> ${esc(c)}</label></li>`).join("")}</ul>
    <h3>Note de cadrage</h3><textarea id="note-txt" readonly>${esc(note(o))}</textarea>`;
  $("#dossier").dataset.id = id;
  $("#dossier").showModal();
}

/* ---------- Copie / export ---------- */
async function copier(txt, btn) {
  try { await navigator.clipboard.writeText(txt); }
  catch { const t = document.createElement("textarea"); t.value = txt; document.body.append(t); t.select(); document.execCommand("copy"); t.remove(); }
  if (btn) { const o = btn.textContent; btn.textContent = "Copié ✓"; setTimeout(() => (btn.textContent = o), 1500); }
}
function memo() {
  const l = [...data.items].sort((a, b) => (a.deadline || "9").localeCompare(b.deadline || "9"))
    .map((o) => `• ${o.title} — ${o.category_badge} — ${o.territory} — échéance ${fmtDate(o.deadline)} [${statutDe(o.id)}]\n  ${o.url}`);
  return `MÉMO VEILLE — ${VUES[vue].titre} — ${new Date().toLocaleDateString("fr-FR")}\n${data.items.length} opportunité(s) affichée(s) sur ${data.total_count} actives\n\n${l.join("\n")}`;
}
function csv(qualiopi) {
  const cols = ["Date de veille", "Source / type", "Intitulé", "Émetteur", "Territoire", "Échéance", "Critères repérés", "Lien officiel", "Statut"];
  const q = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lignes = data.items.map((o) => [new Date().toLocaleDateString("fr-FR"), o.category_badge, o.title, o.issuer, o.territory, o.deadline ? o.deadline.slice(0, 10) : "", (o.matched_criteria || []).join(" | "), o.url, statutDe(o.id)].map(q).join(";"));
  const entete = qualiopi ? [`"Preuve de veille — Qualiopi (indicateurs 23 à 25 : veille légale, réglementaire, emplois/métiers, pédagogique)"`, `"Générée le ${new Date().toLocaleString("fr-FR")} — sources : BOAMP, fse.gouv.fr, Aides-territoires"`, ""] : [];
  const blob = new Blob(["\ufeff" + [...entete, cols.map(q).join(";"), ...lignes].join("\n")], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${qualiopi ? "preuve-veille-qualiopi" : "veille"}-${new Date().toISOString().slice(0, 10)}.csv`;
  a.click(); URL.revokeObjectURL(a.href);
}

/* ---------- Événements ---------- */
async function changerVue(v) {
  vue = VUES[v] ? v : "insertion";
  $("#vue").value = vue;
  const u = new URL(location); u.searchParams.set("vue", vue); history.replaceState(null, "", u);
  try { await charger(); rendre(); } catch (e) { console.error(e); }
}
$("#vue").addEventListener("change", (e) => changerVue(e.target.value));
for (const m of ["tableau", "echeancier"]) $("#mode-" + m).addEventListener("click", () => {
  mode = m;
  $("#mode-tableau").setAttribute("aria-pressed", m === "tableau");
  $("#mode-echeancier").setAttribute("aria-pressed", m === "echeancier");
  rendre();
});
$("#liste").addEventListener("change", (e) => { if (e.target.dataset.statut) setStatut(e.target.dataset.statut, e.target.value); });
$("#liste").addEventListener("click", (e) => { const b = e.target.closest("[data-dossier]"); if (b) ouvrirDossier(b.dataset.dossier); });
$("#dossier-body").addEventListener("change", (e) => {
  const k = e.target.dataset.chk; if (!k) return;
  e.target.checked ? localStorage.setItem("chk_" + k, "1") : localStorage.removeItem("chk_" + k);
});
$("#btn-memo").addEventListener("click", (e) => copier(memo(), e.currentTarget));
$("#btn-csv").addEventListener("click", () => csv(false));
$("#btn-qualiopi").addEventListener("click", () => csv(true));
$("#dossier-copy").addEventListener("click", (e) => copier($("#note-txt").value, e.currentTarget));
for (const id of ["#dossier-close", "#dossier-fermer"]) $(id).addEventListener("click", () => $("#dossier").close());
$("#dossier").addEventListener("click", (e) => { if (e.target === $("#dossier")) $("#dossier").close(); });

const p = new URLSearchParams(location.search).get("vue");
changerVue(p === "cfa" ? "cfa" : "insertion");
