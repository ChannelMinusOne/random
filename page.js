// Nothing you tap leaves this page.
import { load, best } from "./net.js?1";

const ROUND = 20, OURS = 4;
const $ = id => document.getElementById(id);
const make = (tag, text = "", cls = "") => Object.assign(document.createElement(tag), { textContent: text, className: cls });
const wait = ms => new Promise(done => setTimeout(done, ms));

// CROWD[n]: how many of the 835 people had n of their first 20 digits on our side. From results/cards.json
const CROWD = [0, 0, 2, 1, 3, 1, 4, 11, 10, 11, 24, 34, 79, 76, 118, 118, 127, 100, 76, 27, 13];
const PLACES = [23.0, 19.9, 16.6, 13.3, 9.6, 6.2, 3.9, 2.9, 4.5]; // how often each place in the row is called, in %
const PEOPLE = CROWD.reduce((a, b) => a + b, 0);

const net = load("net.bin").catch(() => null);
let said = [], pace = 0, last = null;

// ---- the cards

/** Moves the card of digit d to the end of the row. Returns where it was, 0 is the front. */
function call(row, d) {
  const at = row.indexOf(d);
  row.push(row.splice(at, 1)[0]);
  return at;
}

/** For each digit: was it on our side? */
function played(digits) {
  const row = [1, 2, 3, 4, 5, 6, 7, 8, 9];
  return digits.map(d => call(row, d) < OURS);
}

// ---- the page

function tap(d) {
  if ($("play").hidden || said.length >= ROUND) return;
  said.push(d);
  $("dots").children[said.length - 1].className = "done";
  $("dots").setAttribute("aria-label", `${said.length} of ${ROUND}`);
  if (said.length === ROUND) setTimeout(show, 250);
}

function start() {
  said = [];
  $("table").hidden = $("verdict").hidden = true;
  $("play").hidden = false;
  $("dots").replaceChildren(...Array.from({ length: ROUND }, () => make("i")));
  $("dots").setAttribute("aria-label", `0 of ${ROUND}`);
  $("note").textContent = "";
}

/** Plays the round again with the cards face up. A tap on the table hurries it along. */
async function show() {
  $("play").hidden = true;
  $("table").hidden = false;
  const row = [1, 2, 3, 4, 5, 6, 7, 8, 9], cards = {}, score = [0, 0];
  $("row").replaceChildren(...row.map(d => cards[d] = make("span", d === 1 ? "A" : d)));
  const lay = () => row.forEach((d, i) => cards[d].style.setProperty("--at", i));
  $("tape").replaceChildren(...said.map(() => make("i", "0")));
  $("ours").textContent = $("yours").textContent = 0;
  lay();
  pace = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 1;
  scrollTo({ top: 0 });
  await wait(700 * pace);
  for (const [t, d] of said.entries()) {
    const ours = row.indexOf(d) < OURS, slow = t < 3 ? 620 : t < 6 ? 330 : 170;
    cards[d].classList.add("up", ours ? "o" : "y");
    $("tape").children[t].textContent = d;
    $("tape").children[t].className = ours ? "o" : "y";
    $(ours ? "ours" : "yours").textContent = ++score[ours ? 0 : 1];
    if (pace) await wait(slow);
    call(row, d);
    lay();
    if (pace) await wait(slow * .55);
    cards[d].classList.remove("up", "o", "y");
    if (pace) await wait(slow * .45);
  }
  await wait(500 * pace);
  verdict(...score);
}

async function verdict(ours, yours) {
  $("outcome").textContent = ours > yours ? `We win, ${ours} to ${yours}` : ours < yours ? `You win, ${yours} to ${ours}` : `${ours} each`;
  const twice = said.filter((d, i) => i && d === said[i - 1]).length, beat = CROWD.slice(0, ROUND / 2).reduce((a, b) => a + b, 0);
  const first = ours > yours ? "And you had five digits to our four." : ours < yours ? `Only ${beat} of ${PEOPLE} people did that, and they didn't know the rule.` : "With five digits to our four, you should have been ahead.";
  const often = twice === 0 ? "You never tapped the same digit twice in a row." : twice === 1 ? "You tapped the same digit twice in a row once." : `You tapped the same digit twice in a row ${twice} times.`;
  $("habit").textContent = `${first} ${often} ${twice > 5 ? "Random digits do that about twice in 20, so that wasn't random either." : "Random digits do that about twice in 20."}`;
  const more = CROWD.slice(ours + 1).reduce((a, b) => a + b, 0) / PEOPLE;
  chart($("crowd"), CROWD, i => i === ours ? "you" : "", i => i === ours ? ours : "");
  $("crowd").setAttribute("aria-label", `How many of their first 20 digits were ours, for ${PEOPLE} people. Yours: ${ours}.`);
  $("place").textContent = `${PEOPLE} people and how many of their 20 digits were ours, from 0 to 20. You're the white bar. You were harder to catch than ${Math.round(100 * more)}% of them. With random digits it would be about 9.`;
  last = post(ours, yours);
  $("net").textContent = "";
  $("verdict").hidden = $("rest").hidden = false;
  $("skip").hidden = true;
  $("outcome").focus({ preventScroll: true });
  const w = await net;
  if (w) {
    const n = said.filter((d, t) => best(w, said.slice(0, t), OURS).includes(d)).length;
    $("net").textContent = `We also let a small neural net choose its four digits before each of yours. It learned from the 835 people, and against you it scores ${n}.`;
  }
}

const post = (ours, yours) => `${ours > yours ? `I tried to be random. Nine playing cards beat me ${ours} to ${yours}.` : ours < yours ? `I was random enough for nine playing cards. I beat them ${yours} to ${ours}.` : `I tried to be random. Nine playing cards and I drew, ${ours} each.`}

${played(said).map((o, i) => (o ? "🟨" : "🟦") + (i === ROUND / 2 - 1 ? "\n" : "")).join("")}

https://channelminusone.github.io/random/`;

/** A row of bars. Heights are relative to the largest value. */
function chart(box, values, cls, label, luck) {
  const top = Math.max(...values);
  box.className = "chart";
  box.replaceChildren(...values.map((v, i) => {
    const column = make("div", "", cls(i)), bar = make("i");
    bar.style.height = `${v / top * 84}%`;
    column.append(make("span", label(i, v)), bar);
    return column;
  }));
  if (luck) {
    const line = make("b", "", "luck");
    line.style.bottom = `${luck / top * 84}%`;
    box.append(line);
  }
}

for (let d = 1; d <= 9; d++) {
  const key = make("button", d);
  key.addEventListener("pointerdown", e => { e.preventDefault(); tap(d); });
  key.addEventListener("click", e => { if (e.detail === 0) tap(d); }); // Enter or space on a focused key
  $("keys").append(key);
}
addEventListener("keydown", e => {
  if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || !/^[1-9]$/.test(e.key) || $("play").hidden) return;
  const key = $("keys").children[e.key - 1];
  key.classList.add("hit");
  setTimeout(() => key.classList.remove("hit"), 90);
  tap(+e.key);
});
$("table").addEventListener("pointerdown", () => { pace = 0; });
$("again").addEventListener("click", () => { start(); scrollTo({ top: 0 }); });
$("skip").addEventListener("click", () => { $("rest").hidden = false; $("skip").hidden = true; $("rest").scrollIntoView({ behavior: "smooth" }); });
$("post").addEventListener("click", () => open("https://x.com/intent/post?text=" + encodeURIComponent(last), "_blank", "noopener"));
$("copy").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(last); $("note").textContent = "Copied."; } catch { $("note").textContent = last; }
});
$("rest").hidden = true; // the rule comes after the first round
chart($("cards"), PLACES, i => i < OURS ? "o" : "y", (i, v) => v.toFixed(v < 10 ? 1 : 0), 100 / 9);
start();
