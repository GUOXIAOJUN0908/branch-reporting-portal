// Round axis values that cover the data: ticks(1104, 1655) -> [1000, 1200, 1400, 1600, 1800]
export function ticks(min, max, count = 4) {
  if (min === max) { min -= Math.abs(min) / 10 || 1; max += Math.abs(max) / 10 || 1 }
  const rough = (max - min) / count
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 2.5, 5, 10].find((m) => m * power >= rough * 0.999) * power
  const out = []
  for (let i = Math.floor(min / step + 1e-9); ; i++) {
    out.push(Number((i * step).toPrecision(12)))
    if (i * step >= max - step * 1e-9) return out
  }
}
