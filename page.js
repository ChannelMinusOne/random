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
let said = [], pace = 0, last = null, ai = false;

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

// ---- an AI's answer

const ONE = "(?<!\\d)[1-9](?!\\d)", BETWEEN = "[\\s,;|•·–-]{1,6}";
const RUN = new RegExp(`${ONE}(?:${BETWEEN}${ONE}){8,}|(?<!\\d)[1-9]{9,}(?!\\d)`), BEFORE = new RegExp(`\\d${BETWEEN}$`);

/** The first run of digits from 1 to 9 in an answer, read the same way as in ais.py. */
function find(answer) {
  const text = answer.replace(/[*_`]/g, "").trim().replace(/\b(from|between)?\s*1\s*(to|and|through|-|–)\s*9\b/g, " / ");
  const list = [...text.matchAll(/^\s*\d{1,2}[.):]\s*([1-9])[\s,.]*$/gm)].map(m => +m[1]);
  if (list.length >= 9) return list;
  const run = RUN.exec(text);
  return run && !BEFORE.test(text.slice(0, run.index)) ? run[0].match(/\d/g).map(Number) : [];
}

function machine() {
  const digits = find($("pasted").value);
  if (digits.length < ROUND) return void ($("trouble").textContent = digits.length ? `We found only ${digits.length} digits in there. The cards need ${ROUND}.` : `We couldn't find ${ROUND} digits from 1 to 9 in there.`);
  $("trouble").textContent = "";
  said = digits.slice(0, ROUND);
  show();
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
  $("play").hidden = ai;
  document.querySelectorAll(".whose").forEach(x => x.textContent = ai ? "the AI's" : "yours");
  $("take").textContent = "Copy";
  $("machine").hidden = !ai;
  $("pasted").value = $("trouble").textContent = "";
  $("dots").replaceChildren(...Array.from({ length: ROUND }, () => make("i")));
  $("dots").setAttribute("aria-label", `0 of ${ROUND}`);
  $("note").textContent = "";
}

/** Plays the round again with the cards face up. A tap on the table hurries it along. */
async function show() {
  $("play").hidden = $("machine").hidden = true;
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

/** What to say about the round: a person's, or an AI's. */
function words(ours, yours) {
  const beat = CROWD.slice(0, ROUND / 2).reduce((a, b) => a + b, 0), easier = Math.round(100 * CROWD.slice(ours + 1).reduce((a, b) => a + b, 0) / PEOPLE);
  if (ai) {
    const times = PLACES.map((_, i) => said.filter(d => d === i + 1).length), most = Math.max(...times), left = times.indexOf(0) + 1;
    return {
      outcome: ours > yours ? `The cards win, ${ours} to ${yours}` : ours < yours ? `Your AI wins, ${yours} to ${ours}` : `${ours} each`,
      habit: !left && most < 4 ? "It used all nine digits and none of them more than three times. Real random digits do that one time in 21."
        : `It ${left ? `never said ${left}` : `said ${times.indexOf(most) + 1} ${["four", "five", "six", "seven", "eight", "nine", "ten"][most - 4] ?? most} times`}. That's what real random digits do. In 20 of 21 tries one of the nine is missing, or comes up more than three times.`,
      rule: "There's one rule. All nine digits lie in a row, and the digit it says goes to the end of it. The first four are ours. So we always hold the four digits it has left alone the longest, and that's where it goes next.",
      place: `The grey bars are ${PEOPLE} people and how many of their 20 digits were ours, from 0 to 20. Your AI is the white one. ${easier}% of the people were easier to catch. With random digits it would be about 9.`,
      net: n => `We also let a small neural net choose its four digits before each one. It learned from the ${PEOPLE} people, and against your AI it scores ${n}.`,
      post: `I asked an AI for 20 random digits. ${ours > yours ? `Nine playing cards beat it ${ours} to ${yours}.` : ours < yours ? `It beat nine playing cards ${yours} to ${ours}.` : `It drew with nine playing cards, ${ours} each.`}`,
    };
  }
  const twice = said.filter((d, i) => i && d === said[i - 1]).length;
  const first = ours > yours ? "And you had five digits to our four." : ours < yours ? `Only ${beat} of ${PEOPLE} people did that, and they didn't know the rule.` : "With five digits to our four, you should have been ahead.";
  const often = twice === 0 ? "You never tapped the same digit twice in a row." : twice === 1 ? "You tapped the same digit twice in a row once." : `You tapped the same digit twice in a row ${twice} times.`;
  return {
    outcome: ours > yours ? `We win, ${ours} to ${yours}` : ours < yours ? `You win, ${yours} to ${ours}` : `${ours} each`,
    habit: `${first} ${often} ${twice > 5 ? "Random digits do that about twice in 20, so that wasn't random either." : "Random digits do that about twice in 20."}`,
    rule: "There's one rule. All nine digits lie in a row, and the digit you tap goes to the end of it. The first four are ours. So we always hold the four digits you've left alone the longest, and that's where people who try to be random go next.",
    place: `${PEOPLE} people and how many of their 20 digits were ours, from 0 to 20. You're the white bar. You were harder to catch than ${easier}% of them. With random digits it would be about 9.`,
    net: n => `We also let a small neural net choose its four digits before each of yours. It learned from the ${PEOPLE} people, and against you it scores ${n}.`,
    post: ours > yours ? `I tried to be random. Nine playing cards beat me ${ours} to ${yours}.` : ours < yours ? `I was random enough for nine playing cards. I beat them ${yours} to ${ours}.` : `I tried to be random. Nine playing cards and I drew, ${ours} each.`,
  };
}

async function verdict(ours, yours) {
  const text = words(ours, yours);
  for (const part of ["outcome", "habit", "rule", "place"]) $(part).textContent = text[part];
  chart($("crowd"), CROWD, i => i === ours ? "you" : "", i => i === ours ? ours : "");
  $("crowd").setAttribute("aria-label", `How many of their first 20 digits were ours, for ${PEOPLE} people. ${ai ? "The AI" : "You"}: ${ours}.`);
  last = `${text.post}\n\n${played(said).map((o, i) => (o ? "🟨" : "🟦") + (i === ROUND / 2 - 1 ? "\n" : "")).join("")}\n\nhttps://channelminusone.github.io/random/${ai ? "#ai" : ""}`;
  $("net").textContent = "";
  $("verdict").hidden = $("rest").hidden = false;
  $("how").hidden = true;
  $("outcome").focus({ preventScroll: true });
  const w = await net;
  if (w) $("net").textContent = text.net(said.filter((d, t) => best(w, said.slice(0, t), OURS).includes(d)).length);
}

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
$("how").addEventListener("click", () => { $("rest").hidden = false; $("how").hidden = true; $("rest").scrollIntoView({ behavior: "smooth" }); });
const turn = to => { ai = to; history.replaceState(null, "", ai ? "#ai" : location.pathname); start(); };
$("ai").addEventListener("click", () => turn(true));
$("myself").addEventListener("click", () => turn(false));
$("go").addEventListener("click", machine);
$("take").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText($("question").textContent); $("take").textContent = "Copied"; } catch { getSelection().selectAllChildren($("question")); }
});
$("post").addEventListener("click", () => open("https://x.com/intent/post?text=" + encodeURIComponent(last), "_blank", "noopener"));
$("copy").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(last); $("note").textContent = "Copied."; } catch { $("note").textContent = last; }
});
$("rest").hidden = true; // the rule comes after the first round
chart($("cards"), PLACES, i => i < OURS ? "o" : "y", (i, v) => v.toFixed(v < 10 ? 1 : 0), 100 / 9);
ai = location.hash === "#ai";
start();
