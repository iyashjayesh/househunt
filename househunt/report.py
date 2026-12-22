"""Write leads.html, leads.csv and leads.json; mark leads not seen in earlier runs.

leads.html is one self-contained page: every column sorts (click its header) and
filters (the box under it). Data is embedded as JSON and drawn by a small script.
"""

from __future__ import annotations

import csv
import datetime as dt
import html
import json
from pathlib import Path

from .models import Lead

_LIST_NAMES = {"leads": "Lead", "unclear_broker": "Unclear broker", "excluded": "Excluded"}
_POSTER = {"owner": "Owner", "outgoing_tenant": "Outgoing tenant", "broker": "Broker", "unclear": "Unclear"}


def _mark_new(buckets: dict[str, list[Lead]], out: Path) -> int:
    seen_file = out / "seen.json"
    seen = set(json.loads(seen_file.read_text())) if seen_file.exists() else set()
    new = 0
    for b in ("leads", "unclear_broker"):
        for l in buckets[b]:
            if l.url not in seen:
                l.flags.insert(0, "NEW since last run")
                new += 1
    all_urls = seen | {l.url for ls in buckets.values() for l in ls}
    seen_file.write_text(json.dumps(sorted(all_urls)))
    return new


def _how_to_contact(l: Lead) -> str:
    if l.phones or l.emails:
        return ""
    if l.source == "nobroker":
        return "Number not public: on the listing, 'Get Owner Details' (NoBroker paid plan)"
    if l.source == "magicbricks":
        return "Number not public: on the listing, 'Contact Owner' (MagicBricks login)"
    return "No number in the post: reply on the post"


def _row(list_key: str, l: Lead) -> dict:
    dep = int(l.deposit) if l.deposit.isdigit() else None
    return {
        "list": _LIST_NAMES[list_key],
        "dist": l.distance_km,
        "approx": l.distance_basis == "locality",
        "area": l.locality,
        "address": l.address,
        "lat": l.lat, "lon": l.lon,
        "bhk": l.bhk,
        "deal": "Lease" if l.deal == "lease" else "Rent",
        "rent": l.rent,
        "deposit": dep,
        "deposit_text": "" if dep is not None else l.deposit,
        "furnishing": l.furnishing,
        "available": l.available_from,
        "poster": _POSTER.get(l.poster_type, l.poster_type),
        "name": l.author,
        "phones": l.phones,
        "emails": l.emails,
        "how": _how_to_contact(l),
        "source": l.source,
        "url": l.url,
        "also": l.also_seen_at,
        "posted": l.posted_at[:16].replace("T", " "),
        "flags": l.flags,
        "text": l.text,
        "where": l.where,
    }


_PAGE = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Rental leads</title>
<style>
body{font:13px/1.4 -apple-system,system-ui,sans-serif;margin:16px;color:#1a1a1a}
h1{font-size:20px;margin:0 0 6px}
.bar{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:8px 0}
.fail{background:#fff3f3;border:1px solid #e0a0a0;padding:6px 10px;margin:8px 0}
.note{color:#555;margin:4px 0}
.wrap{overflow:auto;max-height:78vh;border:1px solid #ddd}
table{border-collapse:collapse;width:100%}
th,td{border-bottom:1px solid #e6e6e6;padding:5px 6px;vertical-align:top;text-align:left}
thead th{position:sticky;background:#f4f4f4;z-index:1}
thead tr.h th{top:0;cursor:pointer;user-select:none;white-space:nowrap}
thead tr.f th{top:29px;background:#fafafa}
thead th .arr{color:#999;font-size:10px}
thead input,thead select{width:100%;box-sizing:border-box;font:12px system-ui;padding:2px 3px}
td.num{text-align:right;white-space:nowrap}
tr.Excluded td{color:#888}
tr.Unclear\ broker td:first-child{border-left:3px solid #e8a300}
tr.Lead td:first-child{border-left:3px solid #2a9d3a}
small{color:#666}ul{margin:0;padding-left:14px}
pre{white-space:pre-wrap;max-width:380px;margin:4px 0}
a.btn{display:inline-block;padding:1px 6px;border:1px solid #ccc;border-radius:3px;text-decoration:none;margin:1px 2px 1px 0}
button{font:12px system-ui;padding:3px 8px}
</style></head><body>
<h1>Rental leads near __OFFICE__</h1>
<div class="note">__SUMMARY__</div>
<div class="fail"><b>Failures and skipped sources:</b> __FAILURES__</div>
<div class="note">Click a column header to sort (again to reverse). Type under a header to filter.
Number columns accept <code>&lt;30000</code>, <code>&gt;1.5</code>, <code>20000-35000</code> or an exact value.
Text columns match every word you type. Distances marked ≈ are to the centre of the area, not the flat.
Rent, deposit, BHK and dates from Facebook / X / Reddit are read from free text and may be wrong.</div>
<div class="bar"><span id="count"></span><button id="reset">Reset filters</button></div>
<div class="wrap"><table id="t"><thead><tr class="h"></tr><tr class="f"></tr></thead><tbody></tbody></table></div>
<script>
const DATA = __DATA__;
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const inr = n => n == null ? "" : "₹" + Number(n).toLocaleString("en-IN");
// key: field; type: num | text | select | date; get: value used to sort and filter; show: cell HTML
const COLS = [
  {k:"list", t:"select", label:"List"},
  {k:"dist", t:"num", label:"Km", show:r => r.dist == null ? "?" : r.dist + (r.approx ? " ≈" : "")},
  {k:"area", t:"text", label:"Location", get:r => r.area + " " + r.address,
   show:r => `<b>${esc(r.area || "?")}</b>${r.address ? "<br><small>" + esc(r.address) + "</small>" : ""}`
     + (r.lat != null ? `<br><a class="btn" target="_blank" href="https://www.google.com/maps?q=${r.lat},${r.lon}">map${r.approx ? " (area)" : ""}</a>` : "")},
  {k:"bhk", t:"select", label:"BHK", show:r => r.bhk ?? "?"},
  {k:"deal", t:"select", label:"Deal"},
  {k:"rent", t:"num", label:"Rent", show:r => r.rent ? inr(r.rent) : (r.deal === "Lease" ? "— (lease)" : "?")},
  {k:"deposit", t:"num", label:"Deposit", show:r => r.deposit != null ? inr(r.deposit) : esc(r.deposit_text || "?")},
  {k:"furnishing", t:"select", label:"Furnishing"},
  {k:"available", t:"date", label:"Available"},
  {k:"poster", t:"select", label:"Posted by"},
  {k:"name", t:"text", label:"Name"},
  {k:"contact", t:"text", label:"Number / contact", get:r => r.phones.join(" ") + " " + r.emails.join(" ") + " " + r.how,
   show:r => r.phones.map(p => `<a href="tel:+91${p}">${p}</a> <a class="btn" target="_blank" href="https://wa.me/91${p}">WhatsApp</a>`).join("<br>")
     + r.emails.map(e => `<br><a href="mailto:${esc(e)}">${esc(e)}</a>`).join("")
     + (r.how ? `<small>${esc(r.how)}</small>` : "")},
  {k:"source", t:"select", label:"Source",
   show:r => `<a target="_blank" href="${esc(r.url)}">open ${esc(r.source)}</a>` + r.also.map((u, i) => ` <a target="_blank" href="${esc(u)}">[${i + 2}]</a>`).join("")},
  {k:"posted", t:"date", label:"Posted"},
  {k:"flags", t:"text", label:"Flags", get:r => r.flags.join(" | "), show:r => "<ul>" + r.flags.map(f => `<li>${esc(f)}</li>`).join("") + "</ul>"},
  {k:"text", t:"text", label:"Post", get:r => r.text,
   show:r => `<details><summary>${esc(r.text.slice(0, 60))}…</summary><pre>${esc(r.text)}</pre><small>${esc(r.where)}</small></details>`},
];
const val = (c, r) => c.get ? c.get(r) : r[c.k];
const DEFAULT_LIST = "Lead + Unclear broker";
let sortCol = 1, sortDir = 1;
const filters = {};

function numMatch(q, v) {
  q = q.replace(/[,₹\s]/g, "").toLowerCase().replace(/(\d+(?:\.\d+)?)k/g, (_, n) => n * 1000).replace(/(\d+(?:\.\d+)?)l/g, (_, n) => n * 100000);
  if (!q) return true;
  if (v == null) return false;
  let m;
  if ((m = q.match(/^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)$/))) return v >= +m[1] && v <= +m[2];
  if ((m = q.match(/^(<=|>=|<|>|=)?(\d+(?:\.\d+)?)$/))) {
    const n = +m[2];
    return {"<": v < n, "<=": v <= n, ">": v > n, ">=": v >= n, "=": v == n, undefined: v == n}[m[1]];
  }
  return true;
}

function passes(r) {
  for (const [k, q] of Object.entries(filters)) {
    if (!q) continue;
    const c = COLS.find(c => c.k === k);
    const v = val(c, r);
    if (c.k === "list") { if (q === DEFAULT_LIST ? v === "Excluded" : (q !== "All" && v !== q)) return false; continue; }
    if (c.t === "num") { if (!numMatch(q, v)) return false; continue; }
    if (c.t === "select") { if (String(v ?? "?") !== q) return false; continue; }
    const hay = String(v ?? "").toLowerCase();
    if (!q.toLowerCase().split(/\s+/).every(w => hay.includes(w))) return false;
  }
  return true;
}

// Returns null for unknown values; those always sort last, in either direction.
function sortKey(c, r) {
  const v = val(c, r);
  if (c.t === "num" || c.k === "bhk") return v == null ? null : v;
  if (c.t === "date") return /^\d{4}-\d{2}-\d{2}/.test(v || "") ? v : (/immediate/i.test(v || "") ? "0000" : null);
  return String(v ?? "").toLowerCase() || null;
}

function draw() {
  const c = COLS[sortCol];
  const rows = DATA.filter(passes).sort((a, b) => {
    const x = sortKey(c, a), y = sortKey(c, b);
    if (x === null || y === null) return (x === null) - (y === null) || ((a.dist ?? 1e9) - (b.dist ?? 1e9));
    return (x < y ? -1 : x > y ? 1 : 0) * sortDir || ((a.dist ?? 1e9) - (b.dist ?? 1e9));
  });
  document.querySelector("#t tbody").innerHTML = rows.map(r =>
    `<tr class="${esc(r.list)}">` + COLS.map(c => `<td class="${c.t === "num" ? "num" : ""}">${c.show ? c.show(r) : esc(val(c, r) ?? "")}</td>`).join("") + "</tr>").join("");
  document.getElementById("count").textContent = `Showing ${rows.length} of ${DATA.length}`;
  document.querySelectorAll("tr.h th").forEach((th, i) => th.querySelector(".arr").textContent = i === sortCol ? (sortDir > 0 ? " ▲" : " ▼") : "");
}

const hr = document.querySelector("tr.h"), fr = document.querySelector("tr.f");
COLS.forEach((c, i) => {
  const th = document.createElement("th");
  th.innerHTML = esc(c.label) + '<span class="arr"></span>';
  th.onclick = () => { sortDir = sortCol === i ? -sortDir : 1; sortCol = i; draw(); };
  hr.appendChild(th);
  const fh = document.createElement("th");
  let el;
  if (c.t === "select") {
    el = document.createElement("select");
    let opts = [...new Set(DATA.map(r => String(val(c, r) ?? "?")))].sort();
    if (c.k === "list") opts = [DEFAULT_LIST, "All", ...opts];
    else opts = ["", ...opts];
    el.innerHTML = opts.map(o => `<option value="${esc(o)}">${esc(o || "all")}</option>`).join("");
  } else {
    el = document.createElement("input");
    el.placeholder = c.t === "num" ? "<30000" : "filter";
  }
  el.dataset.k = c.k;
  el.oninput = () => { filters[c.k] = el.value.trim(); draw(); };
  fh.appendChild(el);
  fr.appendChild(fh);
});
function reset() {
  fr.querySelectorAll("input,select").forEach(el => { el.value = el.dataset.k === "list" ? DEFAULT_LIST : ""; filters[el.dataset.k] = el.value; });
  sortCol = 1; sortDir = 1; draw();
}
document.getElementById("reset").onclick = reset;
reset();
</script></body></html>
"""


def write(buckets: dict[str, list[Lead]], failures: list[str], raw_count: int, cfg: dict, out: Path) -> dict:
    out.mkdir(exist_ok=True)
    new = _mark_new(buckets, out)
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    # JSON: everything.
    (out / "leads.json").write_text(json.dumps(
        {k: [l.to_dict() for l in v] for k, v in buckets.items()} | {"failures": failures, "generated": now},
        indent=1, ensure_ascii=False))

    # CSV: the two lead sections.
    cols = ["section", "distance_km", "distance_basis", "locality", "address", "lat", "lon", "bhk", "deal", "rent", "deposit",
            "furnishing", "available_from", "poster_type", "author", "phones", "emails", "source", "url",
            "also_seen_at", "posted_at", "flags", "text"]
    with (out / "leads.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for b in ("leads", "unclear_broker"):
            for l in buckets[b]:
                d = l.to_dict() | {"section": b}
                w.writerow([" | ".join(d[c]) if isinstance(d[c], list) else d[c] for c in cols])

    # HTML.
    rows = [_row(k, l) for k in ("leads", "unclear_broker", "excluded") for l in buckets[k]]
    data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    summary = (f"Generated {now}. {raw_count} posts read, {len(rows)} after removing duplicates: "
               f"<b>{len(buckets['leads'])}</b> leads, <b>{len(buckets['unclear_broker'])}</b> with unclear broker "
               f"involvement, {len(buckets['excluded'])} excluded. {new} new since the last run.")
    fails = "; ".join(html.escape(f) for f in failures) or "none"
    page = (_PAGE.replace("__OFFICE__", html.escape(cfg["office"]["name"]))
            .replace("__SUMMARY__", summary).replace("__FAILURES__", fails).replace("__DATA__", data))
    (out / "leads.html").write_text(page)
    return {"new": new}
