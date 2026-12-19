/* Contenu des onglets « Votre structure » */
const STRUCTURES = {
  of: {
    titre: "Organismes de formation & CFA",
    accroche: "Moins de temps sur les dossiers, plus de temps avec vos stagiaires et apprentis.",
    objectifs: [
      ["Rester prêt pour Qualiopi", "Preuves, indicateurs et pièces classés au fil de l'eau, pas dans la panique avant l'audit."],
      ["Repérer les bons financements", "Appels à projets, consultations OPCO et marchés publics (BOAMP) triés selon vos formations."],
      ["Alléger l'administratif", "Convocations, attestations et suivi des présences préparés pour vous."]
    ],
    vocab: ["Qualiopi", "OPCO", "BOAMP", "CPF", "Apprentissage", "Référentiels"]
  },
  siae: {
    titre: "Structures d'insertion (SIAE)",
    accroche: "Garder le cap sur l'accompagnement, sans se noyer dans les bilans.",
    objectifs: [
      ["Suivre les parcours", "Une vue claire des salariés en insertion, de leurs étapes et de leurs freins levés."],
      ["Préparer les sorties positives", "Repérer à temps les offres durables et faire le lien avec les entreprises."],
      ["Rendre des comptes sereinement", "Données prêtes pour la DDETS et les financeurs, sans ressaisie."]
    ],
    vocab: ["Chantiers", "DDETS", "Sorties positives", "ACI / EI / ETTI", "PMSMP", "Dialogue de gestion"]
  },
  asso: {
    titre: "Associations employeuses & FLE",
    accroche: "Des outils simples pour les équipes de terrain, les bénévoles et les financeurs.",
    objectifs: [
      ["Émarger sans papier", "Feuilles de présence sur téléphone, signées en quelques secondes en atelier."],
      ["Trouver des subventions", "FSE+, FDVA et aides locales repérés pour votre projet et votre territoire."],
      ["Montrer l'impact", "Bilans lisibles pour les financeurs, notamment en quartiers prioritaires (QPV)."]
    ],
    vocab: ["Émargement", "QPV", "FDVA", "FSE+", "Ateliers sociolinguistiques", "Bilan financeur"]
  }
};

const tabs = document.querySelectorAll('[role="tab"]');
const panel = document.getElementById('panel');

function afficher(cle) {
  const s = STRUCTURES[cle];
  panel.innerHTML = `
    <h3>${s.titre}</h3>
    <p>${s.accroche}</p>
    <div class="objectifs">
      ${s.objectifs.map((o, i) => `<div class="objectif"><span class="n">0${i + 1}</span><h4>${o[0]}</h4><p>${o[1]}</p></div>`).join('')}
    </div>
    <div class="vocab"><span class="lbl">Votre vocabulaire :</span>${s.vocab.map(v => `<span class="chip">${v}</span>`).join('')}</div>`;
  panel.setAttribute('aria-labelledby', 'tab-' + cle);
  tabs.forEach(t => {
    const actif = t.dataset.cle === cle;
    t.setAttribute('aria-selected', actif);
    t.tabIndex = actif ? 0 : -1;
  });
}
tabs.forEach((t, i) => {
  t.addEventListener('click', () => afficher(t.dataset.cle));
  t.addEventListener('keydown', e => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    const n = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
    n.focus(); afficher(n.dataset.cle);
  });
});
afficher('of');

/* Démos factices : à brancher plus tard.
   Chaque bouton porte data-demo="nom" ; remplacez l'URL ci-dessous quand l'outil existe. */
const DEMOS = {
  pdf: null,      // ex. "/demos/fiche-exemple.pdf"
  terrain: null   // ex. "https://demo.arqoria.fr"
};
document.querySelectorAll('[data-demo]').forEach(b => {
  b.addEventListener('click', () => {
    const url = DEMOS[b.dataset.demo];
    const retour = document.getElementById('retour-' + b.dataset.demo);
    if (url) { window.open(url, '_blank', 'noopener'); return; }
    if (retour) retour.textContent = "Cette démonstration sera bientôt disponible.";
  });
});

/* Encart d'essai e-mail (factice : rien n'est envoyé) */
const fm = document.getElementById('form-essai');
fm.addEventListener('submit', e => {
  e.preventDefault();
  document.getElementById('retour-mail').textContent = "Démo : aucun message n'a été envoyé. L'envoi réel sera branché prochainement.";
});

/* Contact : ouvre le client mail avec le message prérempli */
document.getElementById('form-contact').addEventListener('submit', e => {
  e.preventDefault();
  const d = new FormData(e.target);
  const corps = `${d.get('message')}\n\n— ${d.get('nom')} (${d.get('email')})`;
  location.href = 'mailto:contact@arqoria.fr?subject=' + encodeURIComponent('Contact via arqoria.fr') + '&body=' + encodeURIComponent(corps);
});
