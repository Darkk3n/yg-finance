// UI_DESIGN §8: follow the iPhone/iPad text size up to the largest standard size (~135%).

const DEFAULT_ROOT_PX = 17
const MAX_ROOT_PX = 23 // ≈ 135% of 17px; larger accessibility sizes are capped here.

/** iOS, and iPadOS (which reports itself as "Macintosh" but has a touch screen). */
export function isAppleTouchDevice(): boolean {
  const ua = navigator.userAgent
  return /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)
}

export function applySystemTextSize(): void {
  if (!isAppleTouchDevice()) return
  const root = document.documentElement
  root.classList.add('ios')
  const size = parseFloat(getComputedStyle(root).fontSize)
  if (size > MAX_ROOT_PX) root.style.fontSize = `${MAX_ROOT_PX}px`
  else if (Number.isNaN(size)) root.style.fontSize = `${DEFAULT_ROOT_PX}px`
}
