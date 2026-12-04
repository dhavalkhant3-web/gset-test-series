const fs = require("fs");
const data = JSON.parse(fs.readFileSync(process.argv[2]));
const els = {};
global.document = { getElementById: id => (els[id] ??= { id, value: id === "subject" ? "04" : "", innerHTML: "", textContent: "" }) };
const calls = [];
global.fetch = async (url, opts) => { calls.push([opts?.method || "GET", url]);
  const body = url.startsWith("/api/review/dashboard") ? data.dash : url.startsWith("/api/documents") ? data.docs
    : url === "/api/recheck" ? { after: data.dash.counts, db_changes: 0, backup: null } : { ok: true };
  return { ok: true, text: async () => JSON.stringify(body) }; };
global.FormData = class { append() {} };
const src = process.argv[3] + "\n;globalThis.__recheck = recheck; globalThis.__load = load;";
eval(src);
(async () => {
  await new Promise(r => setTimeout(r, 50));
  await globalThis.__recheck();
  const reviewRows = (els.review.innerHTML.match(/<tr>/g) || []).length;
  const wsRows = (els.ws.innerHTML.match(/<tr>/g) || []).length;
  const docRows = (els.docs.innerHTML.match(/<tr>/g) || []).length;
  console.log(JSON.stringify({ msg: els.msg.textContent, reviewRows, wsRows, docRows,
    cards: (els.cards.innerHTML.match(/class="card"/g) || []).length,
    p2Tags: (els.ws.innerHTML.match(/tag p2/g) || []).length, p3Tags: (els.ws.innerHTML.match(/tag p3/g) || []).length,
    exportButtons: (els.exports.innerHTML.match(/<button>/g) || []).length, calls: calls.map(c => c.join(" ")) }, null, 1));
  if (reviewRows !== 2 || wsRows !== Number(process.argv[4]) || !els.msg.textContent.startsWith("Loaded")) process.exit(1);
})();
