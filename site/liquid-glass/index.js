// Liquid Glass UI (MIT, github.com/bilalgursen/liquid-glass) — vanilla versions of GlassCard and
// GlassButton for this site. The optics below are GlassCard's and GlassButton's own values
// (glass-card.tsx, glass-button.tsx); the glass is drawn by the library's engine (engine.js).
import { mountGlassLayer, followGlass } from './glass-layer.js'
import { getGlassEngine } from './engine.js'

export { followGlass }

// glass-card.tsx — CARD_OPTICS, TINT, DARK, BLUR, SHADOW (verbatim values)
const CARD_OPTICS = {
  bendMode: 'radial',
  borderColor: '#000000', borderAlpha: 0, borderWidth: 0.95,
  outlineColor: '#000000', outlineAlpha: 0, outlineWidth: 0.1,
  frostMix: 1, frostEdge: 1, saturation: 1.5, refraction: 1, bendDepth: 0.7, bendCurve: 12,
  dispersion: 0, magnify: 0, light: 0, cursorLight: false, shadow: 0,
}
const SHADOW = '0 16.5px 36px rgba(0, 0, 0, 0.08), 0 26.4px 55.9px rgba(0, 0, 0, 0.08)'
const TINT = 0.85
const DARK = { tintColor: '#282828', tint: 0.62, borderColor: '#ffffff', borderAlpha: 0.45, outlineColor: '#000000', outlineAlpha: 0.17 }
const BLUR = 3

/** Whether the engine can draw (WebGL2). Without it every host keeps its CSS look (.lg-fallback). */
export const glassAvailable = () => !!getGlassEngine()

/** GlassCard: frosted, still glass that holds content. */
export function glassCard(el, { tint, blur = BLUR, live = false, optics } = {}) {
  el.classList.add('lg-card')
  el.style.setProperty('--glass-card-tint', `${Math.min(1, Math.max(0, tint ?? TINT)) * 100}%`)
  el.style.setProperty('--glass-card-tint-dark', `${Math.min(1, Math.max(0, tint ?? DARK.tint)) * 100}%`)
  el.style.setProperty('--glass-card-blur', `${Math.max(0, blur)}px`)
  const glass = {
    ...CARD_OPTICS, ...optics,
    dark: { tintColor: DARK.tintColor, tint: tint ?? DARK.tint, borderColor: optics?.borderColor ?? DARK.borderColor,
      borderAlpha: optics?.borderAlpha ?? DARK.borderAlpha, outlineColor: optics?.outlineColor ?? DARK.outlineColor,
      outlineAlpha: optics?.outlineAlpha ?? DARK.outlineAlpha, ...optics?.dark },
  }
  const layer = mountGlassLayer(el, { material: 'clear', tint: tint ?? TINT, blur, live, swell: false, optics: glass })
  // The drop shadow, under the glass (an outer box-shadow never paints inside its own box).
  const sh = document.createElement('span')
  sh.setAttribute('aria-hidden', 'true')
  sh.style.cssText = `pointer-events:none;position:absolute;inset:0;border-radius:inherit;z-index:-2;box-shadow:${SHADOW}`
  el.firstChild.after(sh)
  return layer
}

/** GlassButton: clear glass (bends the page) or tinted (its own CSS background), swells and can be pulled. */
export function glassButton(el, { material = 'clear', tint, pull = true } = {}) {
  el.classList.add(material === 'clear' ? 'lg-button' : 'lg-button-tinted')
  return mountGlassLayer(el, { material, tint, pull })
}
