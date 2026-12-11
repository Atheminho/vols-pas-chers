// Magic UI — vanilla ports of components from https://github.com/magicuidesign/magicui (MIT).
// Each function builds the same DOM, defaults and motion as the React component it is named after
// (motion's springs are integrated here with the same stiffness, damping and mass).

const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches

/** motion's spring: x'' = -k(x - target) - c x' (mass m). Calls onChange each frame, resolves at rest. */
export function spring(from, to, { stiffness = 100, damping = 10, mass = 1, restDelta = 0.01 } = {}, onChange) {
  let x = from, v = 0, last = performance.now(), raf = 0
  if (reduced()) { onChange(to); return { stop() {} } }
  const step = (now) => {
    const dt = Math.min(0.064, (now - last) / 1000)
    last = now
    for (let i = 0; i < 4; i++) {   // four sub-steps keep stiff springs stable
      const a = (-stiffness * (x - to) - damping * v) / mass
      v += a * dt / 4
      x += v * dt / 4
    }
    if (Math.abs(x - to) < restDelta && Math.abs(v) < restDelta) { onChange(to); return }
    onChange(x)
    raf = requestAnimationFrame(step)
  }
  raf = requestAnimationFrame(step)
  return { stop() { cancelAnimationFrame(raf) } }
}

/** NumberTicker: counts from startValue to value with useSpring({ damping: 60, stiffness: 100 }) once in view. */
export function numberTicker(el, value, { startValue = 0, delay = 0, decimalPlaces = 0, locale = 'fr-FR', suffix = '' } = {}) {
  const fmt = new Intl.NumberFormat(locale, { minimumFractionDigits: decimalPlaces, maximumFractionDigits: decimalPlaces })
  const from = el._tickerAt ?? startValue
  el._ticker?.stop()
  const run = () => {
    el._ticker = spring(from, value, { damping: 60, stiffness: 100 }, (x) => {
      el._tickerAt = x
      el.textContent = fmt.format(Number(x.toFixed(decimalPlaces))) + suffix
    })
  }
  if (el._tickerSeen) return run()
  const io = new IntersectionObserver(([e]) => {
    if (!e.isIntersecting) return
    io.disconnect()
    el._tickerSeen = true
    setTimeout(run, delay * 1000)
  })
  io.observe(el)
}

/** BlurFade: fades in from a 6px blur and a 6px offset over 0.4s, after `delay` (inView = false: as soon as it is mounted). */
export function blurFade(el, { delay = 0, duration = 0.4, offset = 6, blur = '6px' } = {}) {
  el.style.setProperty('--delay', `${delay}s`)
  el.style.setProperty('--duration', `${duration}s`)
  el.style.setProperty('--offset', `${offset}px`)
  el.style.setProperty('--blur', blur)
  el.classList.add('mu-blur-fade')
}

/** MagicCard (gradient mode): a border and a glow that follow the pointer. One listener for a whole container. */
export function magicCards(container, selector, { gradientSize = 200 } = {}) {
  const off = -gradientSize
  container.addEventListener('pointermove', (e) => {
    const card = e.target.closest(selector)
    if (!card) return
    const r = card.getBoundingClientRect()
    card.style.setProperty('--mx', `${e.clientX - r.left}px`)
    card.style.setProperty('--my', `${e.clientY - r.top}px`)
  })
  container.addEventListener('pointerout', (e) => {
    const card = e.target.closest(selector)
    if (card && !card.contains(e.relatedTarget)) {
      card.style.setProperty('--mx', `${off}px`)
      card.style.setProperty('--my', `${off}px`)
    }
  })
}
/** The three layers MagicCard draws under its content. */
export const MAGIC_LAYERS = '<span class="mu-magic-border"></span><span class="mu-magic-fill"></span><span class="mu-magic-glow"></span>'

/** BorderBeam markup: size 50, duration 6s, colours #ffaa40 → #9c40ff by default. */
export const borderBeam = ({ size = 50, duration = 6, delay = 0, colorFrom = '#ffaa40', colorTo = '#9c40ff', borderWidth = 1.5 } = {}) =>
  `<span class="mu-beam" style="--border-beam-width:${borderWidth}px"><i style="--size:${size}px;--duration:${duration}s;--delay:-${delay}s;--color-from:${colorFrom};--color-to:${colorTo}"></i></span>`

/** ShineBorder markup. */
export const shineBorder = ({ borderWidth = 1, duration = 14, shineColor = ['#A07CFE', '#FE8FB5', '#FFBE7B'] } = {}) =>
  `<span class="mu-shine" style="--border-width:${borderWidth}px;--duration:${duration}s;background-image:radial-gradient(transparent,transparent,${[].concat(shineColor).join(',')},transparent,transparent)"></span>`

/** ShimmerButton inner markup (put on an <a> or <button> with class mu-shimmer). */
export const shimmerInner = (label) =>
  `<span class="mu-spark-box"><span class="mu-spark"></span></span>${label}<span class="mu-highlight"></span><span class="mu-backdrop"></span>`

/** AuroraText: an sr-only copy and a gradient copy that drifts. */
export function auroraText(el, text, { colors = ['#FF0080', '#7928CA', '#0070F3', '#38bdf8'], speed = 1 } = {}) {
  el.classList.add('mu-aurora')
  el.innerHTML = ''
  const sr = document.createElement('span'); sr.className = 'sr-only'; sr.textContent = text
  const g = document.createElement('span'); g.setAttribute('aria-hidden', 'true'); g.textContent = text
  g.style.backgroundImage = `linear-gradient(135deg, ${colors.join(', ')}, ${colors[0]})`
  g.style.animationDuration = `${10 / speed}s`
  el.append(sr, g)
}

/** Meteors: `number` streaks at `angle`, random delays (0.2–1.2s) and durations (2–10s). */
export function meteors(container, { number = 20, minDelay = 0.2, maxDelay = 1.2, minDuration = 2, maxDuration = 10, angle = 215 } = {}) {
  const w = container.clientWidth || innerWidth
  for (let i = 0; i < number; i++) {
    const m = document.createElement('span')
    m.className = 'mu-meteor'
    m.style.setProperty('--angle', `${-angle}deg`)
    m.style.top = '-5%'
    m.style.left = `${Math.floor(Math.random() * w)}px`
    m.style.animationDelay = `${Math.random() * (maxDelay - minDelay) + minDelay}s`
    m.style.animationDuration = `${Math.floor(Math.random() * (maxDuration - minDuration) + minDuration)}s`
    container.appendChild(m)
  }
}

/** Marquee: the children repeated `repeat` times, scrolling (40s, gap 1rem by default). */
export function marquee(el, html, { repeat = 4, duration = 40, pauseOnHover = true } = {}) {
  el.classList.add('mu-marquee')
  el.classList.toggle('pause', pauseOnHover)
  el.style.setProperty('--duration', `${duration}s`)
  el.innerHTML = Array.from({ length: repeat }, (_, i) => `<div class="mu-marquee-track"${i ? ' aria-hidden="true"' : ''}>${html}</div>`).join('')
}

/** ScrollProgress: a 2px bar scaled by how far the page has scrolled. */
export function scrollProgress() {
  const bar = document.createElement('div')
  bar.className = 'mu-scroll-progress'
  document.body.prepend(bar)
  const upd = () => {
    const max = document.documentElement.scrollHeight - innerHeight
    bar.style.transform = `scaleX(${max > 0 ? Math.min(1, scrollY / max) : 0})`
  }
  addEventListener('scroll', upd, { passive: true })
  addEventListener('resize', upd)
  upd()
  return upd
}

/** AnimatedCircularProgressBar: a gauge with a 5% gap between the filled and the empty arc. */
export function circularProgress(el, value, { min = 0, max = 100, primary = '#ee4f27', secondary = 'rgba(0,0,0,.1)', label = null } = {}) {
  const C = 2 * Math.PI * 45, px = C / 100
  const pct = Math.round(((value - min) / (max - min)) * 100)
  const gap = 5, deg = 3.6
  el.classList.add('mu-gauge')
  if (!el.querySelector('svg')) {
    el.innerHTML = `<svg viewBox="0 0 100 100" fill="none" aria-hidden="true">
      <circle class="g2" cx="50" cy="50" r="45" stroke-width="10" stroke-linecap="round" style="transform-origin:50px 50px"/>
      <circle class="g1" cx="50" cy="50" r="45" stroke-width="10" stroke-linecap="round" style="transform-origin:50px 50px;stroke-dasharray:0 ${C}"/></svg><span></span>`
  }
  const [g2, g1] = el.querySelectorAll('circle')
  g2.style.stroke = secondary
  g1.style.stroke = primary
  g2.style.display = pct <= 90 && pct >= 0 ? '' : 'none'
  g2.style.strokeDasharray = `${Math.max(0, 90 - pct) * px} ${C}`
  g2.style.transform = `rotate(${360 - 90 - gap * deg}deg) scaleY(-1)`
  g1.style.transform = `rotate(${-90 + gap * deg * 0}deg)`
  requestAnimationFrame(() => { g1.style.strokeDasharray = `${Math.max(0, pct) * px} ${C}` })
  el.querySelector('span').textContent = label ?? `${pct}`
}
