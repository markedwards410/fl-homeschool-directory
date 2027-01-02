#!/usr/bin/env python3
"""Generate branded, printer-friendly US Letter PDFs for /printables/."""
from pathlib import Path
import weasyprint

OUT = Path(__file__).resolve().parent.parent / "printables"
OUT.mkdir(parents=True, exist_ok=True)

BASE_CSS = """
@page {
  size: letter portrait;
  margin: 0.55in 0.55in 0.65in 0.55in;
  @bottom-left {
    content: "Florida Homeschool Directory · floridahomeschooldirectory.com";
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    font-size: 8.5pt;
    color: #5b6b76;
  }
  @bottom-right {
    content: "Free Printable · For Personal & Family Use";
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
    font-size: 8.5pt;
    color: #5b6b76;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
  color: #1f2a33;
  font-size: 10pt;
  line-height: 1.38;
}
.hdr {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  border-bottom: 2.5px solid #12324a;
  padding-bottom: 8px;
  margin-bottom: 14px;
}
.brand-kicker {
  font-size: 8pt;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #0f766e;
  margin: 0 0 2px;
}
h1 {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 20pt;
  color: #12324a;
  margin: 0;
  line-height: 1.15;
}
.meta-fields {
  display: flex;
  gap: 14px;
  font-size: 9.5pt;
  color: #12324a;
  font-weight: 600;
}
.line-field {
  display: inline-block;
  border-bottom: 1px solid #8a99a4;
  min-width: 115px;
  height: 13px;
}
h2 {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 11.5pt;
  color: #12324a;
  margin: 12px 0 6px;
  border-left: 3.5px solid #f6b93b;
  padding-left: 7px;
}
table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 12px;
}
th {
  background: #12324a;
  color: #ffffff;
  font-size: 8.8pt;
  text-align: left;
  padding: 6px 7px;
  border: 1px solid #12324a;
}
td {
  border: 1px solid #cfd8de;
  padding: 6px 7px;
  vertical-align: top;
}
.two-col {
  display: flex;
  gap: 14px;
  margin-top: 6px;
}
.col {
  flex: 1;
}
.box {
  border: 1px solid #cfd8de;
  border-radius: 6px;
  padding: 9px 11px;
  background: #fffdf9;
  margin-bottom: 10px;
}
.chk-list {
  list-style: none;
  padding: 0;
  margin: 4px 0 0;
}
.chk-list li {
  margin-bottom: 5px;
  font-size: 9.5pt;
}
.sq {
  display: inline-block;
  width: 11px;
  height: 11px;
  border: 1.3px solid #12324a;
  border-radius: 2px;
  margin-right: 7px;
  vertical-align: -1px;
}
.write-line {
  border-bottom: 1px solid #d5dde3;
  height: 20px;
  margin-bottom: 4px;
}
.small-note {
  font-size: 8.3pt;
  color: #5b6b76;
  margin-top: 4px;
}
"""

def wrap_html(title, body):
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>{title}</title><style>{BASE_CSS}</style></head>
<body>{body}</body></html>"""

# 1. Weekly Homeschool Planner
days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
subjects = ["Math", "Reading / Language Arts", "Science", "History / Geography", "Elective / Enrichment", "Read-Aloud / Life Skills"]
planner_rows = "".join(
    f'<tr><td style="font-weight:700;color:#12324a;width:19%;background:#f7f9fa">{s}</td>'
    + "".join('<td style="height:46px;width:16.2%"></td>' for _ in days)
    + "</tr>"
    for s in subjects
)
planner_html = wrap_html("Weekly Homeschool Planner", f"""
<div class="hdr">
  <div>
    <p class="brand-kicker">Florida Homeschool Directory</p>
    <h1>Weekly Homeschool Planner</h1>
  </div>
  <div class="meta-fields">
    <span>Student: <span class="line-field"></span></span>
    <span>Week of: <span class="line-field" style="min-width:95px"></span></span>
  </div>
</div>

<table>
  <thead>
    <tr>
      <th>Subject / Block</th>
      {"".join(f"<th>{d}</th>" for d in days)}
    </tr>
  </thead>
  <tbody>
    {planner_rows}
  </tbody>
</table>

<div class="two-col">
  <div class="col">
    <h2>Weekly Learning Goals</h2>
    <div class="box">
      <div class="write-line"></div>
      <div class="write-line"></div>
      <div class="write-line"></div>
      <div class="write-line"></div>
    </div>
    <h2>Attendance &amp; Portfolio Check</h2>
    <div class="box">
      <ul class="chk-list">
        <li><span class="sq"></span>Mon &nbsp;<span class="sq"></span>Tue &nbsp;<span class="sq"></span>Wed &nbsp;<span class="sq"></span>Thu &nbsp;<span class="sq"></span>Fri</li>
        <li><span class="sq"></span>Saved 1–2 dated work samples for annual portfolio</li>
        <li><span class="sq"></span>Logged books read on reading log</li>
      </ul>
    </div>
  </div>
  <div class="col">
    <h2>Field Trips, Co-op &amp; Appointments</h2>
    <div class="box">
      <div class="write-line"></div>
      <div class="write-line"></div>
      <div class="write-line"></div>
      <div class="write-line"></div>
    </div>
    <h2>Supplies &amp; Library Holds</h2>
    <div class="box">
      <div class="write-line"></div>
      <div class="write-line"></div>
      <div class="write-line"></div>
    </div>
  </div>
</div>
<p class="small-note">Tip for Florida Home Education families (s. 1002.41, F.S.): keeping dated weekly plans and reading logs makes your annual portfolio evaluation quick and stress-free.</p>
""")

# 2. Reading Log
reading_rows = "".join(
    '<tr><td style="width:12%;height:26px"></td><td style="width:33%"></td><td style="width:22%"></td><td style="width:11%"></td><td style="width:22%;color:#b0bcc4;text-align:center">&#9734; &#9734; &#9734; &#9734; &#9734;</td></tr>'
    for _ in range(18)
)
reading_html = wrap_html("Homeschool Reading Log", f"""
<div class="hdr">
  <div>
    <p class="brand-kicker">Florida Homeschool Directory</p>
    <h1>Homeschool Reading Log</h1>
  </div>
  <div class="meta-fields">
    <span>Reader: <span class="line-field"></span></span>
    <span>Term / Year: <span class="line-field" style="min-width:85px"></span></span>
  </div>
</div>

<p style="margin:0 0 10px;font-size:9.5pt;color:#33424d;">Track independent reading, family read-alouds, audiobooks, and living books for your Florida homeschool portfolio. Color in the stars to rate each book.</p>

<table>
  <thead>
    <tr>
      <th>Date Finished</th>
      <th>Book Title</th>
      <th>Author</th>
      <th>Pages / Mins</th>
      <th>Rating &amp; Notes</th>
    </tr>
  </thead>
  <tbody>
    {reading_rows}
  </tbody>
</table>

<div class="two-col" style="margin-top:8px">
  <div class="col box">
    <strong style="color:#12324a">Favorite Book on This Page:</strong>
    <div class="write-line" style="margin-top:4px"></div>
  </div>
  <div class="col box">
    <strong style="color:#12324a">Next Book I Want to Read:</strong>
    <div class="write-line" style="margin-top:4px"></div>
  </div>
</div>
""")

# 3. Field Trip Checklist
fieldtrip_html = wrap_html("Florida Field Trip Checklist & Log", f"""
<div class="hdr">
  <div>
    <p class="brand-kicker">Florida Homeschool Directory</p>
    <h1>Florida Field Trip Checklist &amp; Log</h1>
  </div>
  <div class="meta-fields">
    <span>Date: <span class="line-field" style="min-width:95px"></span></span>
    <span>County: <span class="line-field" style="min-width:95px"></span></span>
  </div>
</div>

<div class="box" style="margin-bottom:10px">
  <table style="margin:0">
    <tr>
      <td style="border:none;padding:3px 6px;width:55%"><strong>Destination / Venue:</strong> <span class="line-field" style="min-width:210px"></span></td>
      <td style="border:none;padding:3px 6px;width:45%"><strong>Arrival / Program Time:</strong> <span class="line-field" style="min-width:120px"></span></td>
    </tr>
    <tr>
      <td style="border:none;padding:3px 6px"><strong>Subject Tie-In:</strong> <span class="line-field" style="min-width:230px"></span></td>
      <td style="border:none;padding:3px 6px"><strong>Group / Co-op Contact:</strong> <span class="line-field" style="min-width:120px"></span></td>
    </tr>
  </table>
</div>

<div class="two-col">
  <div class="col">
    <h2>Before You Go</h2>
    <div class="box">
      <ul class="chk-list">
        <li><span class="sq"></span>Confirmed hours, parking &amp; homeschool rate</li>
        <li><span class="sq"></span>Completed registration / waiver if required</li>
        <li><span class="sq"></span>Checked weather &amp; Florida heat/rain forecast</li>
        <li><span class="sq"></span>Downloaded trail map or museum educator guide</li>
        <li><span class="sq"></span>Step Up families: checked EMA eligibility &amp; receipt rules</li>
      </ul>
    </div>
    <h2>Packing Essentials</h2>
    <div class="box">
      <ul class="chk-list">
        <li><span class="sq"></span>Refillable water bottles &amp; packed lunch/snacks</li>
        <li><span class="sq"></span>Sunscreen, hats, bug spray &amp; rain ponchos</li>
        <li><span class="sq"></span>Comfortable walking shoes &amp; extra clothes</li>
        <li><span class="sq"></span>Clipboards, pencils &amp; nature/sketch notebooks</li>
        <li><span class="sq"></span>Binoculars, magnifying glass or Junior Ranger book</li>
        <li><span class="sq"></span>First-aid basics, wipes &amp; hand sanitizer</li>
      </ul>
    </div>
  </div>
  <div class="col">
    <h2>Student Reflection &amp; Portfolio Notes</h2>
    <div class="box">
      <p style="margin:0 0 4px;font-weight:700;color:#12324a;font-size:9.3pt">Three new things we saw or learned:</p>
      <div class="write-line"></div>
      <div class="write-line"></div>
      <div class="write-line"></div>
      <p style="margin:8px 0 4px;font-weight:700;color:#12324a;font-size:9.3pt">A question we want to research at home:</p>
      <div class="write-line"></div>
      <div class="write-line"></div>
      <p style="margin:8px 0 4px;font-weight:700;color:#12324a;font-size:9.3pt">Sketch or highlight from the day:</p>
      <div style="border:1px dashed #b8c4cc;border-radius:4px;height:128px;background:#ffffff;margin-top:4px"></div>
    </div>
    <h2>After the Trip</h2>
    <div class="box">
      <ul class="chk-list">
        <li><span class="sq"></span>Filed itemized receipt (if submitting in Step Up EMA)</li>
        <li><span class="sq"></span>Added photo, brochure or reflection to portfolio</li>
        <li><span class="sq"></span>Read a related library book or watched a follow-up video</li>
      </ul>
    </div>
  </div>
</div>
""")


agreement_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>{BASE_CSS}
.promise {{ margin: 0 0 8px; padding: 8px 10px 8px 12px; border: 1px solid #cfd8de; border-radius: 6px; background: #fffdf9; }}
.promise strong {{ color: #12324a; }}
.sign {{ display: flex; gap: 28px; margin-top: 18px; }}
.sign div {{ flex: 1; }}
.sign .rule {{ border-bottom: 1px solid #8a99a4; height: 28px; margin-bottom: 4px; }}
.note {{ font-size: 9pt; color: #3d4c57; }}
</style></head><body>
<div class="hdr">
  <div>
    <p class="brand-kicker">Florida Homeschool Directory</p>
    <h1>Family AI Agreement</h1>
  </div>
  <div class="meta-fields">Date: <span class="line-field"></span></div>
</div>
<p>We are learning to use AI together. A parent and child read this agreement and sign it together.</p>
<h2>Our promises</h2>
<div class="promise"><strong>1. A parent stays involved.</strong> I use AI with a parent present, or I show a parent what I asked and what the AI answered.</div>
<div class="promise"><strong>2. I don&rsquo;t share personal information.</strong> I don&rsquo;t give an AI assistant my full name, address, school, phone number, passwords, or photos of myself or my family.</div>
<div class="promise"><strong>3. AI helps me learn. It doesn&rsquo;t do the work for me.</strong> I can ask for an explanation, a quiz, or a hint. I still do the thinking and the work myself.</div>
<div class="promise"><strong>4. I check the answers.</strong> AI can be wrong. I check facts with a book, a parent, or another reliable source.</div>
<div class="promise"><strong>5. I ask a parent if something feels off.</strong> If an answer is confusing, unkind, scary, or doesn&rsquo;t seem right, I stop and tell a parent.</div>
<div class="promise"><strong>6. We follow the tool&rsquo;s age rules.</strong> We check the minimum age and parental settings before a child uses an AI tool.</div>
<h2>Something we want to add</h2>
<div class="box" style="height:70px"></div>
<div class="sign">
  <div><div class="rule"></div>Child&rsquo;s signature</div>
  <div><div class="rule"></div>Parent&rsquo;s signature</div>
</div>
<p class="note" style="margin-top:16px">This agreement is a conversation starter for families. It is not a guarantee that any AI tool is safe.</p>
</body></html>"""

files = [
    ("weekly-homeschool-planner.pdf", planner_html),
    ("homeschool-reading-log.pdf", reading_html),
    ("field-trip-checklist.pdf", fieldtrip_html),
    ("family-ai-agreement.pdf", agreement_html),
]

for fname, doc_html in files:
    out_path = OUT / fname
    weasyprint.HTML(string=doc_html).write_pdf(str(out_path))
    print(f"Wrote {out_path.name}: {out_path.stat().st_size} bytes")
