// Answers the page's requests from data.json, so the web copy needs no server. Same rules as app.py.
(() => {
  const data = fetch("/data.json").then(r => { if (!r.ok) throw new Error("Could not load the questions. Reload the page."); return r.json(); });
  const store = { get: () => { try { return JSON.parse(localStorage.getItem("done") || "[]"); } catch { return []; } }, set: v => { try { localStorage.setItem("done", JSON.stringify(v)); } catch {} } };
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const TYPES = [[/\b(mcqs?|multiple choice|objective|assertion)\b/g, "mcq"], [/\b(source|case)( based| study)?\b/g, "source"], [/\bmaps?( work| based| pointing)?\b/g, "map"], [/\blong( answers?)?\b/g, "long"], [/\bvery short( answers?)?\b/g, "very short"], [/\bshort( answers?)?\b/g, "short"]];

  function understand(text, d, chapters) {
    let t = (" " + text.toLowerCase().replaceAll("&", "and").replace(/[^a-z0-9\- ]+/g, " ") + " ").replace(/\s+/g, " "), m;
    const out = { chapters: [], subject: null, marks: null, type: null, limit: null, words: [] };
    if (m = t.match(/\b([1-5])\s*-?\s*(?:marks?|markers?)\b/)) { out.marks = +m[1]; t = t.replaceAll(m[0], " "); }
    if (m = t.match(/\b(?:top|first|best)\s+(\d{1,3})\b/) || t.match(/\b(\d{1,3})\s+(?:important\s+|top\s+|most\s+)*questions?\b/)) { out.limit = Math.max(1, +m[1]); t = t.replaceAll(m[0], " "); }
    for (const [rx, ty] of TYPES) if (t.search(rx) >= 0) { out.type = ty; t = t.replace(rx, " "); break; }
    let subject = null;
    for (const [w, s] of Object.entries(d.subject_words)) if (t.includes(` ${w} `)) { subject = s; t = t.replaceAll(` ${w} `, " "); }
    const names = chapters.flatMap(c => c.names.map(n => [n, c.code])).sort((a, b) => b[0].length - a[0].length);
    for (const [n, code] of names) if (n.length > 3 && t.includes(` ${n} `) && !out.chapters.includes(code)) { out.chapters.push(code); t = t.replaceAll(` ${n} `, " "); }
    if (!out.chapters.length) out.subject = subject;
    out.words = t.split(/\s+/).filter(w => w.length > 2 && !d.filler.includes(w));
    return out;
  }

  function questions(p, d) {
    const k = d.classes[p.get("cls") || 10], chs = k.overview.chapters, u = understand(p.get("q") || "", d, chs);
    const chapters = p.get("chapter") ? [p.get("chapter")] : u.chapters, subject = p.get("subject") || (chapters.length ? "" : u.subject || "");
    const marks = +p.get("marks") || u.marks, type = u.type, part = +p.get("part") || 0, done = store.get();
    const fits = q => (!marks || q.marks === marks) && (!type || q.type === type);
    const results = [];
    for (const t of k.topics) {
      if (chapters.length && !chapters.includes(t.chapter) || subject && t.subject !== subject || part && t.part !== part && !chapters.length) continue;
      const hit = t.labels.filter(fits);
      if ((marks || type) && !hit.length && !fits({ marks: t.usual, type: t.usual_type })) continue;
      if (u.words.length) {
        const blob = [t.name, t.chapter_name, t.practice || "", ...t.keywords].join(" ").toLowerCase();
        if (u.words.filter(w => new RegExp("\\b" + esc(w.replace(/s+$/, ""))).test(blob)).length < Math.max(1, Math.floor((u.words.length + 1) / 2))) continue;
      }
      results.push({ ...t, labels: hit, done: done.includes(t.topic) });
    }
    const info = c => chs.find(x => x.code === c);
    let note = u.words.length && !results.length ? `Nothing matches ${u.words.join(" ")}. Try a chapter name, or pick one from the list.` : "";
    for (const c of chapters) if (!info(c).board) note = `${info(c).name} is not in the 2027 board paper. Schools assess it through a project or periodic test.`;
    return { read: { chapters: chapters.map(c => info(c).name), subject, marks, type, limit: u.limit, words: u.words }, results: u.limit ? results.slice(0, u.limit) : results, note };
  }

  window.HOSTED_API = async (url, opt) => {
    const d = await data, u = new URL(url, location.origin);
    if (u.pathname === "/api/questions") return questions(u.searchParams, d);
    if (u.pathname === "/api/overview") return d.classes[u.searchParams.get("cls") || 10].overview;
    if (u.pathname === "/api/lessons") return d.classes[u.searchParams.get("cls") || 10].lessons;
    if (u.pathname === "/api/job") return { running: false, log: [] };
    const m = u.pathname.match(/^\/api\/topics\/(.+)\/done$/);
    if (m) { const rest = store.get().filter(x => x !== m[1]); store.set(JSON.parse(opt.body).done ? [...rest, m[1]] : rest); return { ok: true }; }
    throw new Error("This is only available in the version on your own computer.");
  };
})();
