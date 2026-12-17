const $ = s => document.querySelector(s);
const el = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids.filter(k => k != null)); return n; };
const cls = s => s.split(" ")[0];
const hosted = !!window.HOSTED_API;        // the read-only copy on the web
const api = window.HOSTED_API || (async (url, opt) => { const r = await fetch(url, opt); const j = await r.json(); if (!r.ok) throw new Error(j.detail || "That did not work."); return j; });
const post = (url, body) => api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const KIND = { board: "board exam", second: "second or compartment exam", sample: "sample paper", upload: "school paper", practice: "practice paper" };
const saved = (() => { try { return localStorage.getItem("cls"); } catch { return null; } })();
let state = { cls: saved === "9" ? 9 : 10, subject: "", chapter: "", shown: 25, results: [], tab: "lesson" }, info;
const lessonData = {};

async function overview() {
  info = await api("/api/overview?cls=" + state.cls);
  $("#chapters").replaceChildren(...info.subjects.map(s => {
    const chs = info.chapters.filter(c => c.subject === s);
    const open = state.subject === s || chs.some(c => c.code === state.chapter);
    const pick = (o) => () => { state = { ...state, subject: "", chapter: "", ...o, shown: 25 }; $("#q").value = ""; show(); };
    return el("div", { className: `sub ${cls(s)}${open ? " open" : ""}` },
      Object.assign(el("button", { className: "head", textContent: s, onclick: pick({ subject: s }) })),
      ...chs.map(c => { const b = el("button", { className: c.board ? "" : "out", textContent: c.name + (c.board ? "" : " (not in board)") + (c.part && c.topics > 0 && !c.name.includes("map work") ? ` (Part ${c.part})` : ""), onclick: pick({ chapter: c.code }) });
        b.setAttribute("aria-current", c.code === state.chapter); return b; }));
  }));
  const nine = state.cls === 9;
  document.querySelectorAll(".classes button").forEach(b => b.setAttribute("aria-pressed", +b.dataset.cls === state.cls));
  $("#rail-note").textContent = nine ? "New book, 2026-27 school exams" : "For the 2027 board exam";
  $("#part-box").hidden = !nine;
  $("#q").placeholder = nine ? "5 mark questions from Democracy" : "5 mark questions from Nationalism in India";
  $("#src-title").textContent = nine ? "Practice papers for the new book" : "Official CBSE papers";
  $("#src-note").textContent = nine ? "Class 9 has no board exam, and older papers follow the old books. These are practice papers from Tiwari Academy, not past exams. Papers from your school count double, so upload any you can get." : "Downloads straight from the CBSE websites to this computer. Scanned papers can take several minutes each.";
  const starters = info.papers.filter(p => p.starter).length, real = info.papers.length - starters;
  const s = $("#starter"); s.hidden = real > 0;
  s.replaceChildren(nine ? "This order comes from CBSE's teaching hours, and the questions are practice questions. " : "This order comes from the topics in four CBSE sample papers, and the questions are practice questions. ",
    el("button", { className: "quiet", textContent: nine ? "Fetch practice papers" : "Fetch board papers", onclick: papersView }), nine ? " to get more questions." : " to see the real questions.");
}

async function show() {
  $("#view-papers").hidden = true; $("#view-questions").hidden = false;
  const p = new URLSearchParams({ q: $("#q").value, subject: state.subject, chapter: state.chapter, marks: $("#marks").value, cls: state.cls, part: state.cls === 9 ? $("#part").value : 0 });
  const d = await api("/api/questions?" + p);
  state.results = d.results; state.note = d.note; state.read = d.read;
  lessonData[state.cls] ??= await api("/api/lessons?cls=" + state.cls);
  await overview(); draw();
}

function draw() {
  const r = state.read, list = state.results.filter(t => !($("#hide-done").checked && t.done));
  const what = [r.type && r.type !== "mcq" ? r.type : "", r.type === "mcq" ? "multiple choice" : ""].filter(Boolean).join(" ");
  const from = r.chapters.length ? r.chapters.join(" and ") : r.subject || (r.words.length ? `matches for “${r.words.join(" ")}”` : "the whole syllabus");
  const code = state.chapter || (r.chapters.length === 1 ? info.chapters.find(c => c.name === r.chapters[0])?.code : ""), L = lessonData[state.cls].lessons[code];
  const has = !!L && (L.one.length || L.three.length || L.five.length || L.case.length || L.maps.length), lesson = !!has && state.tab === "lesson";
  $("#tip").hidden = !!code; $("#tabs").hidden = !has; $("#lesson").hidden = !lesson; $("#ans-box").hidden = !lesson; $("#done-box").hidden = lesson;
  $("#list").hidden = lesson; document.querySelector(".key").hidden = lesson || state.cls === 9;
  document.querySelectorAll("#tabs button").forEach(b => b.setAttribute("aria-pressed", (b.dataset.tab === "lesson") === lesson));
  if (lesson) { $("#more").hidden = true; drawLesson(L, r.chapters[0], r.marks || (r.type === "source" ? 4 : 0)); return; }
  $("#read").textContent = state.note || `${list.length} ${what} topic${list.length === 1 ? "" : "s"} from ${from}${r.marks ? ` for ${r.marks} mark${r.marks > 1 ? "s" : ""}` : ""}, most important first`.replace(/\s+/g, " ");
  $("#list").replaceChildren(...list.slice(0, state.shown).map((t, i) => row(t, i + 1)));
  $("#more").hidden = list.length <= state.shown;
}

function drawLesson(L, name, marks) {
  const open = $("#show-ans").checked, d = lessonData[state.cls], parts = [];
  const qa = (q, body) => el("li", {}, el("details", { className: "qa", open }, el("summary", { textContent: q }), body));
  const points = p => el("ol", { className: "points" }, ...p.map(x => el("li", { textContent: x })));
  const sec = (m, title, items) => { if (items.length && (!marks || marks === m)) parts.push(el("h3", { textContent: title }), el("ol", { className: "qas" }, ...items)); };
  sec(1, "1 mark questions", L.one.map(x => qa(x.q, el("p", { className: "short", textContent: x.a }))));
  sec(3, "3 mark questions", L.three.map(x => qa(x.q, points(x.points))));
  sec(5, "5 mark questions", L.five.map(x => qa(x.q, points(x.points))));
  sec(4, "Case-based questions (4 marks)", L.case.map(x => el("li", { className: "case" }, el("h4", { textContent: x.title }), el("p", { className: "passage", textContent: x.text }),
    ...x.parts.map((p, i) => el("details", { className: "qa", open }, el("summary", { textContent: `(${"abc"[i]}) ${p.q} (${p.marks} mark${p.marks > 1 ? "s" : ""})` }), p.points.length > 1 ? points(p.points) : el("p", { className: "short", textContent: p.points[0] }))))));
  if (L.maps.length && (!marks || marks === 2 || marks === 3)) parts.push(el("h3", { textContent: "Map work" }), el("p", { textContent: d.map_note }), ...L.maps.map(i => mapBlock(d, d.maps[i], open)));
  const n = L.one.length + L.three.length + L.five.length + L.case.length;
  $("#read").textContent = parts.length ? `${name}: ${marks ? `${marks} mark questions` : [n ? `${n} questions` : "", L.maps.length ? "map work" : ""].filter(Boolean).join(" and ")} with answers` : `No ${marks} mark questions here. Choose 1, 3, 4 or 5 marks, or see the past paper order.`;
  $("#lesson").replaceChildren(...parts);
}

function mapBlock(d, g, open) {
  const ns = "http://www.w3.org/2000/svg", [w, h] = d.size;
  const s = (tag, at, text) => { const n = document.createElementNS(ns, tag); for (const k in at) n.setAttribute(k, at[k]); if (text != null) n.textContent = text; return n; };
  const svg = s("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": `Outline map of India: ${g.title}` });
  svg.append(s("path", { d: d.outline, class: "land" }));
  g.places.forEach(p => svg.append(s("line", { x1: p.x, y1: p.y, x2: p.bx, y2: p.by, class: "lead" })));
  g.places.forEach((p, i) => svg.append(s("circle", { cx: p.x, cy: p.y, r: 3.5, class: "dot" }), s("circle", { cx: p.bx, cy: p.by, r: 11, class: "bub" }), s("text", { x: p.bx, y: p.by + 4.5 }, i + 1)));
  return el("section", { className: "mapwork" }, el("h4", { textContent: g.title }), el("div", { className: "mapgrid" }, svg,
    el("details", { className: "qa", open }, el("summary", { textContent: "Names of the numbered places" }), el("ol", { className: "places" }, ...g.places.map(p => el("li", {}, el("strong", { textContent: p.name }), ". " + p.note + "."))))));
}

const exam = (t, y) => t.asked.some(a => a.year === y && (a.kind === "board" || a.kind === "second"));

function row(t, n) {
  const lead = t.questions[0], years = state.cls === 9 ? [] : [2022, 2023, 2024, 2025, 2026, 2027];
  t.years.forEach(y => { if (state.cls === 10 && !years.includes(y)) years.unshift(y); }); years.sort();
  const strip = el("div", { className: "years" }, ...years.map(y => el("span", { className: !t.years.includes(y) ? "" : exam(t, y) ? "on" : "on sample", textContent: y })));
  strip.setAttribute("role", "img"); strip.setAttribute("aria-label", t.years.length ? t.asked.map(a => `${a.year} ${KIND[a.kind]}`).join(", ") : "Not asked in the papers so far");
  const src = lead ? `${lead.marks} mark${lead.marks > 1 ? "s" : ""}, ${lead.school || KIND[lead.kind]} ${lead.year}` : `Practice question, usually ${t.marks_seen.join(" or ")} mark${t.marks_seen.at(-1) > 1 ? "s" : ""}`;
  const box = el("input", { type: "checkbox", checked: t.done, onchange: async e => { t.done = e.target.checked; li.classList.toggle("isdone", t.done); await post(`/api/topics/${t.topic}/done`, { done: t.done }); if ($("#hide-done").checked) draw(); } });
  const li = el("li", { className: `${cls(t.subject)}${t.done ? " isdone" : ""}` },
    el("div", { className: "rank", textContent: n }),
    el("div", {}, el("p", { className: "ques", textContent: lead ? lead.text : t.practice }), el("p", { className: "where", textContent: `${t.name}. ${t.chapter_name}. ${src}.` })),
    el("div", { className: "side" }, strip, el("p", { className: "score" }, "Priority ", el("b", { textContent: t.score }), " of 100"), el("label", { className: "tick donebox" }, box, "Done")),
    more(t, lead));
  return li;
}

function more(t, lead) {
  const often = el("b"); often.style.width = `${100 * t.in_sets / Math.max(1, t.sets)}%`;
  const why = el("div", { className: "why" },
    el("span", { textContent: state.cls === 9 ? "Asked in practice papers" : "Asked in past sets" }), el("i", {}, often), el("span", { textContent: `${t.in_sets} of ${t.sets}` }),
    el("span", { textContent: "Marks to expect in one paper" }), el("i", { hidden: true }), el("span", { className: "wide", textContent: `about ${t.expected}` }),
    el("span", { textContent: "Average topic in this chapter" }), el("i", { hidden: true }), el("span", { className: "wide", textContent: `about ${t.chapter_avg}` }));
  const link = q => q.url ? el("a", { href: q.url, target: "_blank", rel: "noreferrer", textContent: "Open paper" }) : null;
  const ans = q => q.answer ? el("div", { className: "answer" }, el("strong", { textContent: "CBSE marking scheme" }), "\n" + q.answer) : null;
  const items = t.questions.slice(1).map(q => el("li", {}, q.text, el("small", {}, `${q.marks} mark${q.marks > 1 ? "s" : ""}, ${q.school || KIND[q.kind]} ${q.year} `, link(q)), ans(q)));
  const model = t.answer ? el("div", { className: "answer" }, el("strong", { textContent: "Answer" }), el("ol", { className: "points" }, ...t.answer.points.map(x => el("li", { textContent: x })))) : null;
  if (lead) items.push(el("li", {}, t.practice, el("small", { textContent: "Practice question" }), model));
  const mk = q => `${q.marks} mark${q.marks > 1 ? "s" : ""}`;
  const seen = hosted ? [...t.labels.reduce((m, q) => m.set(q.title, [...(m.get(q.title) || []), q]), new Map())].map(([title, qs]) => el("li", {}, title, el("small", {}, qs.map(q => `${q.where ? q.where + ", " : ""}question ${q.qno} (${mk(q)})`).join("; ") + ". ", link(qs[0]))))
    : t.labels.map(q => el("li", {}, q.text, el("small", {}, `${mk(q)}, question ${q.qno}, ${q.title.toLowerCase()} `, link(q))));
  return el("details", {}, el("summary", { textContent: lead ? `${items.length} more question${items.length === 1 ? "" : "s"}${lead.answer ? ", CBSE answer" : ""}${t.answer ? ", a model answer" : ""} and the reasons` : (t.answer ? "Answer, where it was asked, and the reasons" : "Where it was asked, and the reasons") }),
    lead ? ans(lead) : model, lead ? el("p", {}, link(lead)) : null, why, el("ul", { className: "more-q" }, ...items, ...seen));
}

async function papersView() {
  $("#view-questions").hidden = true; $("#view-papers").hidden = false; scrollTo(0, 0); await drawPapers(); poll();
}
async function drawPapers() {
  await overview();
  const have = Object.fromEntries(info.papers.filter(p => !p.starter).map(p => [p.id, p]));
  $("#sources").replaceChildren(...info.sources.map(s => el("label", { className: "src" }, el("input", { type: "checkbox", value: s.id, checked: !have[s.id] && (s.kind === "sample" || s.kind === "board" || s.kind === "practice") }), el("span", { textContent: s.title }), el("span", { textContent: have[s.id] ? "Added" : s.size }))));
  const t = info.test;
  $("#test").textContent = t ? `We hid the ${t.years.map(y => y.year).join(", ")} ${KIND[t.kind]} papers one year at a time and ranked topics using only older papers. The top ${t.top} of ${t.pool} topics covered ${t.share}% of the marks in a question paper on average (${t.years.map(y => `${y.year}: ${y.share}%`).join(", ")}). Picking ${t.top} topics at random covers about ${t.chance}%. Use this to decide what to study first, not what to skip.` : state.cls === 9 ? "This can't be tested for Class 9 yet, because no past exams exist for the new book. The order uses CBSE's teaching hours for each chapter, then how often practice papers ask each topic. Treat it as a study plan, not a forecast." : "Add papers from at least two years to test the order.";
  $("#papers").replaceChildren(...info.papers.map(p => el("div", { className: "pap" }, el("strong", { textContent: p.title }),
    hosted ? el("a", { href: p.url, target: "_blank", rel: "noreferrer", textContent: "Open" }) : p.starter ? null : el("button", { className: "quiet", textContent: "Remove", onclick: async () => { if (confirm(`Remove ${p.title} from this app?`)) { await api(`/api/papers/${encodeURIComponent(p.id)}`, { method: "DELETE" }); drawPapers(); } } }),
    el("small", { textContent: p.starter ? `${p.n} topics only. Fetch it to get the questions.` : `${p.n} questions from ${p.sets} set${p.sets > 1 ? "s" : ""}${p.hidden ? `, ${p.hidden} hidden because they are outside the 2027 board syllabus` : ""}. ${p.note || ""}` }))));
  const q = info.to_check ? await api("/api/check?cls=" + state.cls) : [];
  const opts = () => [el("option", { value: "", textContent: "Choose a topic" }), ...info.chapters.map(c => el("optgroup", { label: c.name }, ...info.topics.filter(x => x.chapter === c.code).map(x => el("option", { value: x.id, textContent: x.name }))))];
  $("#check").replaceChildren(...(q.length ? [el("h3", { textContent: `${info.to_check} question${info.to_check > 1 ? "s" : ""} to check` }), el("p", { textContent: "The app was unsure which topic these belong to. Pick the right one, or hide the question." }),
    ...q.map(x => { const s = el("select", {}, ...opts()); s.value = x.topic || ""; s.setAttribute("aria-label", "Topic");
      const go = topic => async () => { await post(`/api/questions/${x.id}`, { topic }); c.remove(); overview(); };
      const c = el("div", { className: "chk" }, el("p", { textContent: x.text }), el("div", {}, s, el("button", { textContent: "Save topic", onclick: () => s.value && go(s.value)() }), el("button", { className: "quiet", textContent: "Hide question", onclick: go(null) }))); return c; })] : []));
}
let polling = false;
async function poll() {
  if (polling) return; polling = true; let was = false;
  for (;;) {
    const j = await api("/api/job"); $("#job").textContent = j.running ? j.message || "Working" : "";
    document.querySelectorAll("#fetch button,#upload button").forEach(b => b.disabled = j.running);
    $("#log").replaceChildren(...j.log.map(l => el("p", { className: l.ok ? "" : "bad" }, l.text + " ", l.url ? el("a", { href: l.url, target: "_blank", rel: "noreferrer", textContent: "Open link" }) : null)));
    if (!j.running) break; was = true; await new Promise(r => setTimeout(r, 1000));
  }
  polling = false; if (was) drawPapers();
}
const fail = e => $("#log").replaceChildren(el("p", { className: "bad", textContent: e.message }));
$("#fetch").onsubmit = async e => { e.preventDefault(); try { await post("/api/fetch", { ids: [...document.querySelectorAll("#sources input:checked")].map(i => i.value) }); scrollTo(0, 0); poll(); } catch (x) { fail(x); scrollTo(0, 0); } };
$("#upload").onsubmit = async e => { e.preventDefault(); try { await api("/api/upload", { method: "POST", body: (() => { const f = new FormData(e.target); f.append("cls", state.cls); return f; })() }); scrollTo(0, 0); poll(); } catch (x) { fail(x); scrollTo(0, 0); } };
$("#ask").onsubmit = e => { e.preventDefault(); state.subject = state.chapter = ""; state.shown = 25; $("#marks").value = "0"; show(); };
document.querySelectorAll(".classes button").forEach(b => b.onclick = () => { state = { ...state, cls: +b.dataset.cls, subject: "", chapter: "", shown: 25 }; try { localStorage.setItem("cls", state.cls); } catch {} $("#q").value = ""; $("#marks").value = "0"; if ($("#view-papers").hidden) { show(); scrollTo(0, 0); } else drawPapers(); });
document.querySelectorAll("#tabs button").forEach(b => b.onclick = () => { state.tab = b.dataset.tab; draw(); });
$("#show-ans").onchange = () => document.querySelectorAll("#lesson .qa").forEach(d => d.open = $("#show-ans").checked);
$("#part").onchange = () => show();
$("#marks").onchange = () => show(); $("#hide-done").onchange = draw;
$("#more").onclick = () => { state.shown += 25; draw(); };
$("#print").onclick = () => print(); $("#open-papers").onclick = papersView; $("#back").onclick = show;
if (hosted) {
  $("#open-papers").textContent = $("#view-papers h2").textContent = "How this works";
  $("#view-papers .lead").textContent = "Topics are ordered by the marks each one is likely to carry in a question paper. The questions shown are practice questions written for this site. For the questions that were really asked, open the original papers linked under each topic. This site is not connected to CBSE, NCERT or Tiwari Academy.";
}
show();
