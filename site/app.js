// Vols pas chers — interface. Données : <script id="donnees"> (écrit chaque jour par veille_vols.py).
// Verre liquide : Liquid Glass UI (WebGL2). Animations : Magic UI. Tous deux en versions sans React.
import { glassCard, glassButton, glassAvailable } from './liquid-glass/index.js'
import { numberTicker, blurFade, magicCards, MAGIC_LAYERS, borderBeam, shimmerInner, auroraText, meteors, marquee,
  scrollProgress, circularProgress } from './magicui/magicui.js'

let D = {}
try { D = JSON.parse(document.getElementById('donnees').textContent) || {} } catch (e) { D = {} }
const O = D.offres || [], T = D.types || {}, DS = D.dests || {}, AE = D.aeroports || {}, RG = D.reglages || {}, L = D.lancements || []
const PLAF = D.plafond || 150
const $ = (s) => document.querySelector(s)
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]))
const norm = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()
const flag = (cc) => /^[A-Z]{2}$/.test(cc || '') ? String.fromCodePoint(...[...cc].map((c) => 127397 + c.charCodeAt(0))) : '✈️'
const fd = (d) => new Date(d.slice(0, 10) + 'T12:00:00').toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric', month: 'short' })
const fcourt = (d) => new Date(d.slice(0, 10) + 'T12:00:00').toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })
const eur = (n) => n == null ? '–' : `${String(n).replace('.', ',')} €`
const REF = D.genere ? D.genere.slice(0, 10) : new Date().toISOString().slice(0, 10)
const age = (d) => d ? Math.round((new Date(REF + 'T12:00:00') - new Date(d.slice(0, 10) + 'T12:00:00')) / 864e5) : 999
const AUJ = new Date().toLocaleDateString('sv-SE')
const dn = (x) => (DS[x.v] || {}).n || x.v
const baisse = (x) => x.av != null && x.p < x.av
const hausse = (x) => x.av != null && x.p > x.av
const estRecord = (x) => x.rec && x.s !== 'r' && x.rec[2] >= (RG.record_min || 5) && x.p <= x.rec[0]
const evt = (x) => baisse(x) && x.pc && x.pc > x.pv ? x.pc : x.pv

// Une couleur de carte postale par destination (toujours la même).
const hue = (code) => { let h = 0; for (const c of String(code)) h = (h * 31 + c.charCodeAt(0)) % 360; return h }
const palette = (code) => { const h = hue(code); return `--h1:hsl(${h} 82% 56%);--h2:hsl(${(h + 40) % 360} 95% 66%);--h3:hsl(${(h + 320) % 360} 72% 40%)` }

let saved = null
try { saved = +localStorage.getItem('budget') || null } catch (e) { /* stockage indisponible */ }
const S = { tab: 'r', view: 'dest', type: '', max: Math.min(PLAF, saved || D.budget || 60), q: '', dep: '', kont: '', pays: '', month: '',
  vus: 999, ver: false, direct: false, sort: 'p', dest: '', per: 7 }

// ------------------------------------------------------------------ Hero
if (D.demo) $('#demo').hidden = false
const villes = (D.villes_depart || []).map((v) => v.nom)
if (villes.length) $('#eyebrow').textContent = `Depuis ${villes.slice(0, -1).join(', ')}${villes.length > 1 ? ' et ' : ''}${villes.slice(-1)}, vers toutes les destinations`
meteors($('#meteors'), { number: 14 })
scrollProgress()

let santeMal = false
if (L.length) {
  const l = L[L.length - 1], rech = +l.recherches || 0, ech = +l.echecs || 0
  const quand = new Date(l.quand)
  const jour = age(l.quand) <= 0 ? 'ce matin' : `le ${quand.toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' })}`
  santeMal = (rech && ech / rech > 0.3) || /freine/.test(l.arret || '') || !rech
  $('#sante').classList.toggle('mal', santeMal)
  $('#sante-txt').textContent = `Collecte ${jour} à ${quand.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })} · ${l.ok || 0} prix confirmés` + (santeMal ? ' · Google a freiné' : '')
  $('#sante').title = `${l.reperage === 'réutilisé' ? 'Repérage du matin réutilisé' : `${(+l.pistes || 0).toLocaleString('fr-FR')} pistes repérées`}, ${rech} vérifications Google Flights : ${l.ok} prix confirmés, ${l.introuvables} vols écartés, ${ech} échecs. Clique pour l'historique.`
  $('#journal').innerHTML = `<p class="muted">Le matin : repérage des pistes (Travelpayouts). Plusieurs fois par jour : vérification une à une sur Google Flights, chaque fois depuis une machine différente. Quand Google freine, la collecte fait une pause puis reprend ; si ça continue, elle s'arrête et les prix « repérés » restent affichés.</p>
    <div style="overflow-x:auto"><table><thead><tr><th>Collecte</th><th>Pistes</th><th>Nouvelles</th><th>Vérifiées</th><th>Prix OK</th><th>Écartés</th><th>Échecs</th><th>Durée</th><th>Remarque</th></tr></thead><tbody>${
    L.slice().reverse().map((l) => `<tr><td>${esc(new Date(l.quand).toLocaleString('fr-FR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }))}</td><td>${l.reperage === 'réutilisé' ? '<span title="repérage du matin réutilisé">↺</span>' : esc(l.pistes)}</td><td>${esc(l.nouvelles)}</td><td>${esc(l.recherches)}</td><td>${esc(l.ok)}</td><td>${esc(l.introuvables)}</td><td>${esc(l.echecs)}</td><td>${esc(l.minutes)} min</td><td>${esc(l.arret)}${l.erreur ? `<div class="muted">${esc(l.erreur)}</div>` : ''}</td></tr>`).join('')}</tbody></table></div>`
}

function spark() {
  const s = L.filter((l) => l.prix_min !== '' && l.prix_min != null)
  const box = $('#spark')
  if (s.length < 2) { box.innerHTML = '<div class="lbl"><span>La courbe apparaîtra après quelques collectes.</span></div>'; return }
  const W = 300, H = 54, P = 5, v = s.map((l) => +l.prix_min), lo = Math.min(...v), hi = Math.max(...v), sp = (hi - lo) || 1
  const pts = v.map((y, i) => [P + i * (W - 2 * P) / (v.length - 1), H - P - (y - lo) * (H - 2 * P) / sp])
  const last = pts[pts.length - 1]
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="sg" x1="0" x2="1"><stop offset="0" stop-color="#38bdf8"/><stop offset=".5" stop-color="#7928CA"/><stop offset="1" stop-color="#FF0080"/></linearGradient></defs>
    <polyline fill="none" stroke="url(#sg)" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke" points="${pts.map((p) => p.join(',')).join(' ')}"/>
    <circle cx="${last[0]}" cy="${last[1]}" r="4" fill="#FF0080"/></svg>
    <div class="lbl"><span>${esc(fcourt(s[0].quand))} : ${v[0]} €</span><span>aujourd'hui : <b>${v[v.length - 1]} €</b></span></div>`
}
spark()

function tickerDeals() {
  const r = O.filter((x) => x.a > AUJ && age(evt(x)) <= 2 && (age(x.pv) <= 2 || baisse(x)) && x.p <= Math.max(S.max, 60))
    .sort((a, b) => a.p - b.p).slice(0, 16)
  if (!r.length) { $('#ticker').hidden = true; return }
  marquee($('#ticker'), r.map((x) => `<a class="chip" href="${esc(x.l[0].u)}" target="_blank" rel="noopener">${baisse(x) ? '📉' : '🆕'} ${flag((DS[x.v] || {}).cc)} ${esc(dn(x))} <b>${x.p} €</b> <i>${esc(x.o)} · ${esc(fcourt(x.a))}</i></a>`).join(''), { duration: 60 })
}
tickerDeals()

$('#pied').innerHTML = `<p><b>D'où viennent les prix ?</b> Chaque matin, les offres sont <b>repérées</b> via l'API Aviasales/Travelpayouts (prix vus récemment par d'autres voyageurs), puis <b>vérifiées</b> une à une sur Google Flights. Un prix « ✔️ vérifié » est celui que Google Flights affichait à l'heure indiquée ; un prix « ⚠️ repéré » n'a pas encore été vérifié. Le bouton Google Flights ouvre exactement ces aéroports et ces dates.</p>
  <p><b>Séjour estimé</b> = vol + hôtel (nuit par personne en chambre double, selon la saison) + transfert aéroport ⇄ centre-ville : des ordres de grandeur pour comparer. Prix pour 1 adulte, bagage cabine seulement le plus souvent.</p>
  <p>Interface : <a href="https://github.com/bilalgursen/liquid-glass" target="_blank" rel="noopener">Liquid Glass UI</a> et <a href="https://github.com/magicuidesign/magicui" target="_blank" rel="noopener">Magic UI</a> (licences MIT).</p>`

// ------------------------------------------------------------------ Contrôles
const segT = $('#f-type')
;[['', 'Tous les séjours']].concat(Object.entries(T).map(([k, v]) => [k, v.n])).forEach(([k, l]) => {
  const b = document.createElement('button'); b.type = 'button'; b.textContent = l; if (!k) b.className = 'on'
  if (T[k]) b.title = T[k].d
  b.onclick = () => { S.type = k; segT.querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b)); render() }
  segT.appendChild(b)
})
const deps = D.villes_depart || [], parVille = {}
Object.keys(AE).forEach((c) => { const v = deps.find((v) => AE[c].startsWith(v.nom)) || { nom: 'Autres' }; (parVille[v.nom] = parVille[v.nom] || []).push(c) })
$('#f-dep').innerHTML = '<option value="">Tous les départs</option>' + Object.entries(parVille).map(([v, cs]) =>
  `<option value="${esc(cs.join(','))}">${esc(v)} (tous)</option>` + (cs.length > 1 ? cs.map((c) => `<option value="${esc(c)}">  ${esc(AE[c])}</option>`).join('') : '')).join('')
$('#f-dep').onchange = (e) => { S.dep = e.target.value; render() }
const konts = [...new Set(Object.values(DS).map((v) => v.k))].sort((a, b) => a.localeCompare(b, 'fr'))
$('#f-kont').innerHTML = '<option value="">Tous les continents</option>' + konts.map((k) => `<option>${esc(k)}</option>`).join('')
function paysList() {
  const ps = [...new Set(Object.values(DS).filter((v) => !S.kont || v.k === S.kont).map((v) => v.p))].sort((a, b) => a.localeCompare(b, 'fr'))
  $('#f-pays').innerHTML = '<option value="">Tous les pays</option>' + ps.map((p) => `<option>${esc(p)}</option>`).join('')
}
paysList()
$('#f-kont').onchange = (e) => { S.kont = e.target.value; S.pays = ''; paysList(); render() }
$('#f-pays').onchange = (e) => { S.pays = e.target.value; render() }
$('#dl').innerHTML = Object.values(DS).map((v) => `<option value="${esc(v.n)}">`).join('')
;[...new Set(O.map((x) => x.a.slice(0, 7)))].sort().forEach((m) => { const o = document.createElement('option'); o.value = m; o.textContent = new Date(m + '-15').toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' }); $('#f-month').appendChild(o) })
$('#f-month').onchange = (e) => { S.month = e.target.value; render() }
$('#f-vus').onchange = (e) => { S.vus = +e.target.value; render() }
$('#f-ver').onchange = (e) => { S.ver = e.target.checked; render() }
$('#f-direct').onchange = (e) => { S.direct = e.target.checked; render() }
$('#f-q').oninput = (e) => { S.q = norm(e.target.value.trim()); S.dest = ''; render() }
$('#f-sort').onchange = (e) => { S.sort = e.target.value; render() }
$('#n-per').querySelectorAll('button').forEach((b) => b.onclick = () => { S.per = +b.dataset.v; $('#n-per').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b)); render() })
$('#f-view').querySelectorAll('button').forEach((b) => b.onclick = () => { S.view = b.dataset.v; S.dest = ''; $('#f-view').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b)); render() })
$('#more-f').onclick = () => { const open = $('#dock').classList.toggle('open'); $('#more-f').setAttribute('aria-expanded', open) }

const pr = $('#f-price'), np = $('#n-price')
pr.max = PLAF; np.max = PLAF
const PRE = [[60, '60 €'], [150, '150 €'], [400, '400 €'], [800, '800 €'], [PLAF, 'Tout']].filter((p, i, a) => p[0] <= PLAF && a.findIndex((q) => q[0] === p[0]) === i)
$('#presets').innerHTML = PRE.map(([v, l]) => `<button type="button" data-v="${v}">${l}</button>`).join('')
$('#presets').querySelectorAll('button').forEach((b) => b.onclick = () => setBudget(b.dataset.v))
function setBudget(v) {
  v = Math.max(10, Math.min(PLAF, Math.round(+v) || S.max))
  S.max = v; pr.value = v; if (document.activeElement !== np) np.value = v
  document.querySelectorAll('#presets button').forEach((b) => b.classList.toggle('on', +b.dataset.v === v))
  try { localStorage.setItem('budget', v) } catch (e) { /* rien */ }
  render()
}
pr.oninput = (e) => setBudget(e.target.value)
np.oninput = (e) => { if (e.target.value !== '') setBudget(e.target.value) }
np.onchange = () => { np.value = S.max }
function onglet(t) {
  S.tab = t; S.dest = ''
  $('#tab-r').classList.toggle('on', t === 'r'); $('#tab-n').classList.toggle('on', t === 'n')
  $('#tab-r').setAttribute('aria-selected', t === 'r'); $('#tab-n').setAttribute('aria-selected', t === 'n')
  $('#filtres-recherche').hidden = t !== 'r'; $('#filtres-nouv').hidden = t !== 'n'; $('#f-view').hidden = t !== 'r'
  render()
}
$('#tab-r').onclick = () => onglet('r'); $('#tab-n').onclick = () => onglet('n')

// ------------------------------------------------------------------ Filtres
const base = (sansBudget) => O.filter((x) => x.a > AUJ && (sansBudget || x.p <= S.max) && (!S.type || x.t === S.type))
function recherche(sansBudget) {
  const dps = S.dep ? S.dep.split(',') : null
  return base(sansBudget).filter((x) => {
    const g = DS[x.v] || {}
    return (!dps || dps.includes(x.o)) && (!S.kont || g.k === S.kont) && (!S.pays || g.p === S.pays) &&
      (!S.month || x.a.startsWith(S.month)) && age(x.vu) <= S.vus && (!S.ver || x.s === 'v') &&
      (!S.direct || !x.e) && (!S.dest || x.v === S.dest) &&
      (!S.q || norm(g.n).includes(S.q) || norm(g.p).includes(S.q) || norm(x.d).includes(S.q) || norm(x.dn).includes(S.q))
  }).sort({ p: (a, b) => a.p - b.p || a.a.localeCompare(b.a), tot: (a, b) => a.tot - b.tot || a.p - b.p, a: (a, b) => a.a.localeCompare(b.a) || a.p - b.p,
    vu: (a, b) => b.vu.localeCompare(a.vu) || a.p - b.p }[S.sort])
}
const nouvelles = () => base().filter((x) => age(evt(x)) <= S.per && (age(x.pv) <= S.per || baisse(x))).sort((a, b) => evt(b).localeCompare(evt(a)) || a.p - b.p)

// ------------------------------------------------------------------ Rendu
function tags(x) {
  let s = `<span class="tag">${esc((T[x.t] || {}).n || x.t)}</span>`
  if (age(x.pv) <= 1) s += '<span class="tag t-new">Nouveau</span>'
  if (baisse(x)) s += `<span class="tag t-down">−${x.av - x.p} €</span>`
  if (hausse(x)) s += `<span class="tag t-up">+${x.p - x.av} €</span>`
  if (estRecord(x)) s += '<span class="tag t-rec">Record</span>'
  return s
}
function statut(x) {
  if (x.s === 'v') return `<div class="st v">✔ Vérifié sur Google Flights le ${esc(fcourt(x.vu))}${x.vu.length > 10 ? ' à ' + esc(x.vu.slice(11, 16)) : ''}</div>`
  if (x.s === 'a') return `<div class="st a">Vérifié il y a ${age(x.vu)} jours, à revérifier</div>`
  return `<div class="st r">⚠ Prix repéré le ${esc(fcourt(x.vu))}, pas encore vérifié</div>`
}
function sejour(x) {
  if (!x.hn && !x.tr) return ''
  const parts = [`vol ${x.p} €`]
  if (x.hn) parts.push(`${x.n} nuit${x.n > 1 ? 's' : ''} × ${x.hn} €`)
  if (x.tr) parts.push(`${esc(x.trm)} ${eur(x.tr)}`)
  return `<div class="muted">Séjour estimé ≈ <b>${x.tot} €</b> (${parts.join(' + ')})</div>`
}
const escales = (x) => x.e ? `${x.e} escale${x.e > 1 ? 's' : ''}` : 'Direct'
function row(x) {
  const g = DS[x.v] || {}
  const rec = x.rec && x.rec[2] >= (RG.record_min || 5) ? `<div class="muted">Record de la ligne : ${x.rec[0]} € (le ${esc(fcourt(x.rec[1]))}, ${x.rec[2]} relevés)</div>` : ''
  const [first, ...rest] = x.l || []
  return `<article class="row mu-magic" style="${palette(x.v)}">${MAGIC_LAYERS}
    <span class="stripe"></span>
    <div><div><span class="ville">${flag(g.cc)} ${esc(dn(x))}</span><span class="code">${esc(x.d)}</span></div><div class="muted">${esc(g.p || '')}</div><div>${tags(x)}</div></div>
    <div class="c2"><div><b>${fd(x.a)}</b> → <b>${fd(x.r)}</b></div><div class="muted">${x.n} nuit${x.n > 1 ? 's' : ''}${x.h ? ' · départ ' + esc(x.h) : ''}</div>${sejour(x)}</div>
    <div class="c3"><div>Depuis ${esc(AE[x.o] || x.o)}</div><div class="muted">${esc(x.cie || 'Compagnie ?')} · ${escales(x)}</div>${statut(x)}${rec}</div>
    <div class="price">${x.p} €${x.av != null ? `<s>${x.av} €</s>` : ''}</div>
    <div class="btns">${first ? `<a class="mu-shimmer" href="${esc(first.u)}" target="_blank" rel="noopener">${shimmerInner(esc(first.t))}</a>` : ''}${rest.map((l) => `<a class="ghost" href="${esc(l.u)}" target="_blank" rel="noopener">${esc(l.t)}</a>`).join('')}</div>
  </article>`
}
function carte(l, i, champion) {
  const best = l[0], m = DS[best.v] || {}, mn = Math.min(...l.map((x) => x.p))
  const frais = l.some((x) => age(x.pv) <= 1)
  return `<article class="pc mu-magic" style="${palette(best.v)}">${MAGIC_LAYERS}
    <div class="pc-top" data-code="${esc(best.d)}">
      <span class="flag">${flag(m.cc)}</span>${frais ? '<span class="pc-badge">Nouveau</span>' : ''}<h3>${esc(dn(best))}</h3><div class="pays">${esc(m.p || '')}</div>
      <div class="pc-from"><small>dès</small><b>${mn} €</b></div>
    </div>
    <div class="pc-body">
      ${l.slice(0, 3).map((x) => `<a class="d" href="${esc(x.l[0].u)}" target="_blank" rel="noopener" title="${esc(AE[x.o] || x.o)} → ${esc(x.dn)} · ${x.s === 'v' ? 'prix vérifié' : 'prix repéré, non vérifié'}">
        <span class="s">${x.s === 'v' ? '✔' : x.s === 'a' ? '·' : '⚠'}</span><span class="w">${fd(x.a)} → ${fd(x.r)} · ${esc(x.o)}</span><span class="p">${x.p} €</span></a>`).join('')}
      <button class="pc-more" type="button" data-v="${esc(best.v)}">${l.length > 3 ? `Voir les ${l.length} dates →` : 'Détails →'}</button>
    </div>
    ${champion ? borderBeam({ size: 90, duration: 8, colorFrom: '#ffaa40', colorTo: '#ff0080', borderWidth: 2 }) : ''}
  </article>`
}
function kpis(r) {
  const mn = r.length ? Math.min(...r.map((x) => x.p)) : null
  auroraText($('#h-min'), mn == null ? '–' : `${mn} €`)
  const nd = new Set(r.map((x) => x.v)).size
  $('#lede').innerHTML = r.length
    ? `<b>${r.length.toLocaleString('fr-FR')}</b> allers-retours à <b>${S.max} €</b> maximum, vers <b>${nd}</b> destination${nd > 1 ? 's' : ''}. Prix repérés chaque matin et vérifiés sur Google Flights.`
    : `Aucun aller-retour à ${S.max} € maximum avec ces filtres pour l'instant.`
  numberTicker($('#k-count'), r.length)
  numberTicker($('#k-dest'), nd)
  const pv = r.length ? Math.round(100 * r.filter((x) => x.s === 'v').length / r.length) : 0
  circularProgress($('#k-gauge'), pv, { primary: '#3ddc97', secondary: 'rgba(255,255,255,.16)', label: `${pv} %` })
  const n = nouvelles().length; $('#n-badge').hidden = !n; $('#n-badge').textContent = n
}
function refraction() {   // le contenu sous le dock a changé : le verre reprend sa photo de la page
  document.body.dispatchEvent(new Event('scroll'))
}
function render() {
  const out = $('#out')
  if (S.tab === 'n') {
    const r = nouvelles(); kpis(r)
    $('#res-title').textContent = 'Dernières offres'
    $('#count').textContent = `${r.length} offre${r.length > 1 ? 's' : ''}`
    if (!r.length) { out.innerHTML = `<div class="empty">Rien de neuf à <b>${S.max} €</b> maximum sur cette période.<br>Augmente le budget ou la période.</div>`; return refraction() }
    let h = '', dernier = ''
    r.slice(0, 200).forEach((x) => {
      const j = age(evt(x)), lab = j <= 0 ? "Aujourd'hui" : j === 1 ? 'Hier' : `Il y a ${j} jours`
      if (lab !== dernier) { h += `${dernier ? '</div>' : ''}<h3 class="jour">${lab}</h3><div class="list">`; dernier = lab }
      h += row(x)
    })
    out.innerHTML = h + '</div>'
    out.querySelectorAll('.row').forEach((el, i) => { if (i < 12) blurFade(el, { delay: i * 0.04 }) })
    return refraction()
  }
  const r = recherche(); kpis(r)
  $('#count').textContent = `${r.length} offre${r.length > 1 ? 's' : ''}`
  if (!r.length) {
    $('#res-title').textContent = 'Destinations'
    const tout = recherche(true), mn = tout.length ? Math.min(...tout.map((x) => x.p)) : null
    out.innerHTML = mn != null
      ? `<div class="empty">Aucune offre à <b>${S.max} €</b> maximum avec ces filtres.<br>Les offres correspondantes commencent à <b>${mn} €</b>.<br><button class="mu-shimmer" type="button" id="monter">${shimmerInner(`Passer le budget à ${Math.ceil(mn / 10) * 10} €`)}</button></div>`
      : '<div class="empty">Aucune offre avec ces filtres, quel que soit le budget.<br>Élargis les filtres (mois, départ, type de séjour).</div>'
    const m = $('#monter'); if (m) m.onclick = () => setBudget(Math.ceil(mn / 10) * 10)
    return refraction()
  }
  if (S.view === 'dest' && !S.dest) {
    $('#res-title').textContent = 'Destinations'
    const g = new Map()
    r.forEach((x) => { if (!g.has(x.v)) g.set(x.v, []); g.get(x.v).push(x) })
    const groupes = [...g.values()]
    const champ = groupes.reduce((m, l) => Math.min(m, ...l.map((x) => x.p)), Infinity)
    out.innerHTML = `<div class="grid">${groupes.slice(0, 120).map((l, i) => carte(l, i, i === 0 && Math.min(...l.map((x) => x.p)) === champ && S.sort === 'p')).join('')}</div>` +
      (groupes.length > 120 ? '<p class="note-max">120 premières destinations affichées : affine avec les filtres.</p>' : '')
    out.querySelectorAll('.pc').forEach((el, i) => { if (i < 12) blurFade(el, { delay: i * 0.05 }) })
    out.querySelectorAll('.pc-more').forEach((b) => b.onclick = () => { S.dest = b.dataset.v; render(); window.scrollTo({ top: $('#main').offsetTop - 20, behavior: 'smooth' }) })
    return refraction()
  }
  $('#res-title').textContent = S.dest ? `${dn(r[0])}, toutes les dates` : 'Toutes les offres'
  out.innerHTML = (S.dest ? '<button class="back" id="back" type="button">← Toutes les destinations</button>' : '') +
    `<div class="list">${r.slice(0, 300).map(row).join('')}</div>` + (r.length > 300 ? '<p class="note-max">300 premières offres affichées : affine avec les filtres.</p>' : '')
  out.querySelectorAll('.row').forEach((el, i) => { if (i < 12) blurFade(el, { delay: i * 0.04 }) })
  const bk = $('#back'); if (bk) bk.onclick = () => { S.dest = ''; render() }
  refraction()
}

// ------------------------------------------------------------------ Verre liquide et effets
magicCards($('#out'), '.mu-magic')
document.querySelectorAll('.kpi').forEach((el) => { el.classList.add('on-dark'); glassCard(el, { tint: 0.1, blur: 2 }) })
glassCard($('#dock'), { tint: 0.62, blur: 4 })
glassButton($('#sante'))
glassButton($('#totop'))
if (!glassAvailable()) document.documentElement.classList.add('sans-webgl2')

const totop = $('#totop')
addEventListener('scroll', () => totop.classList.toggle('show', scrollY > innerHeight), { passive: true })
totop.onclick = () => window.scrollTo({ top: 0, behavior: 'smooth' })

let modalGlass = null
const modal = $('#modal')
function fermer() { modal.hidden = true; modalGlass?.destroy(); modalGlass = null }
$('#sante').onclick = () => { if (!L.length) return; modal.hidden = false; modalGlass = glassCard($('#modal-card'), { tint: 0.72, blur: 8 }); $('#modal-x').focus() }
$('#modal-x').onclick = fermer
modal.onclick = (e) => { if (e.target === modal) fermer() }
addEventListener('keydown', (e) => { if (e.key === 'Escape' && !modal.hidden) fermer() })

setBudget(S.max)
