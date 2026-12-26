// The net: the last 24 digits, 256 neurons, 10 outputs. 64,266 numbers, two bytes each, written by people.py --page
const SEES = 24, NEURONS = 256, INSIDE = 10 * SEES * NEURONS, OUT = INSIDE + NEURONS, END = OUT + 10 * NEURONS;

const half = h => (h & 0x8000 ? -1 : 1) * (h & 0x7c00 ? 2 ** ((h >> 10 & 31) - 25) * (1024 + (h & 1023)) : (h & 1023) * 2 ** -24);

export async function load(file) {
  const answer = await fetch(file);
  if (!answer.ok) throw Error(answer.status);
  return Float32Array.from(new Uint16Array(await answer.arrayBuffer()), half);
}

/** The n digits the net w finds most likely after these ones, the likeliest first. */
export function best(w, past, n) {
  const h = w.slice(INSIDE, OUT), seen = past.slice(-SEES);
  seen.forEach((d, i) => {
    const k = ((SEES - seen.length + i) * 10 + d) * NEURONS;
    for (let j = 0; j < NEURONS; j++) h[j] += w[k + j];
  });
  const score = d => {
    let s = w[END + d];
    for (let j = 0; j < NEURONS; j++) if (h[j] > 0) s += h[j] * w[OUT + j * 10 + d];
    return s;
  };
  return [1, 2, 3, 4, 5, 6, 7, 8, 9].map(d => [score(d), d]).sort((a, b) => b[0] - a[0]).slice(0, n).map(x => x[1]);
}
