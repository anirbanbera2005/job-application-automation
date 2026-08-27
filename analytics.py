import json
import os
import time
from typing import Any, Dict, List

import pandas as pd

from constants import ANALYTICS_DIR, DICE_HISTORY_CSV, HISTORY_CSV
from logger import sys_logger


class AnalyticsGenerator:
    """Builds a self-contained, animated, searchable outreach/application dashboard."""

    @staticmethod
    def _clean(value: Any, default: Any = "") -> Any:
        if value is None:
            return default
        try:
            if pd.isna(value):
                return default
        except (TypeError, ValueError):
            pass
        if isinstance(value, (int, float, bool)):
            return value
        return str(value)

    @staticmethod
    def _integer(value: Any, default: int = 0) -> int:
        numeric = pd.to_numeric(value, errors="coerce")
        return default if pd.isna(numeric) else int(numeric)

    @classmethod
    def _load_records(cls) -> List[Dict[str, Any]]:
        records = []
        if os.path.exists(HISTORY_CSV):
            try:
                history = pd.read_csv(HISTORY_CSV)
                for _, row in history.iterrows():
                    replied = cls._integer(row.get("replied", 0))
                    records.append(
                        {
                            "type": "Outreach Email",
                            "platform": cls._clean(row.get("platform"), "LinkedIn"),
                            "timestamp": cls._clean(row.get("timestamp")),
                            "candidate": cls._clean(row.get("candidate")),
                            "candidate_key": cls._clean(row.get("candidate_key")),
                            "role": cls._clean(row.get("role")),
                            "recruiter": cls._clean(row.get("recruiter_name")),
                            "email": cls._clean(row.get("recruiter_email")),
                            "company": "",
                            "status": cls._clean(row.get("email_sent_status"), "sent"),
                            "replied": replied == 1,
                            "replied_at": cls._clean(row.get("replied_at")),
                            "reply_from": cls._clean(row.get("reply_from")),
                            "reply_subject": cls._clean(row.get("reply_subject")),
                            "followup_count": cls._integer(row.get("followup_count", 0)),
                            "last_followup_at": cls._clean(row.get("last_followup_at")),
                            "subject": cls._clean(row.get("subject")),
                            "url": cls._clean(row.get("post_url")),
                            "attachment": cls._clean(row.get("attachment_path")),
                            "match_score": "",
                            "notes": "",
                        }
                    )
            except Exception as exc:
                sys_logger.error(f"Could not load email analytics: {exc}")

        if os.path.exists(DICE_HISTORY_CSV):
            try:
                dice_history = pd.read_csv(DICE_HISTORY_CSV)
                for _, row in dice_history.iterrows():
                    records.append(
                        {
                            "type": "Job Application",
                            "platform": "Dice",
                            "timestamp": cls._clean(row.get("applied_at")),
                            "candidate": cls._clean(row.get("candidate")),
                            "candidate_key": cls._clean(row.get("candidate_key")),
                            "role": cls._clean(row.get("job_title")),
                            "recruiter": "",
                            "email": "",
                            "company": cls._clean(row.get("company")),
                            "status": cls._clean(row.get("status")),
                            "replied": False,
                            "replied_at": "",
                            "reply_from": "",
                            "reply_subject": "",
                            "followup_count": 0,
                            "last_followup_at": "",
                            "subject": "",
                            "url": cls._clean(row.get("job_url")),
                            "attachment": cls._clean(row.get("resume_path")),
                            "match_score": cls._clean(row.get("match_score")),
                            "notes": cls._clean(row.get("notes")),
                        }
                    )
            except Exception as exc:
                sys_logger.error(f"Could not load Dice analytics: {exc}")
        return records

    @classmethod
    def generate_report(cls) -> str:
        records = cls._load_records()
        if not records:
            sys_logger.warning("No outreach or application history found to generate analytics.")
            return ""

        os.makedirs(ANALYTICS_DIR, exist_ok=True)
        generated_at = time.strftime("%Y-%m-%d %H:%M:%S")
        payload = json.dumps(records, ensure_ascii=True).replace("</", "<\\/")
        html_content = cls._template().replace("__DATA__", payload).replace(
            "__GENERATED_AT__", generated_at
        )
        output_file = os.path.abspath(os.path.join(ANALYTICS_DIR, "analytics_report.html"))
        with open(output_file, "w", encoding="utf-8") as stream:
            stream.write(html_content)
        sys_logger.info(f"Analytics report generated: {output_file}")
        return output_file

    @staticmethod
    def _template() -> str:
        return r'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Recruitment Automation Analytics</title>
  <style>
    :root{--bg:#07111f;--panel:#0d1b2d;--panel2:#12233a;--line:#243b57;--text:#e8f0fa;--muted:#8fa7c2;--cyan:#32d6ff;--green:#45e39a;--yellow:#ffd166;--pink:#ff6fb5}
    *{box-sizing:border-box} body{margin:0;background:radial-gradient(circle at 12% 8%,#123358 0,transparent 30%),var(--bg);color:var(--text);font:14px/1.5 Inter,Segoe UI,Arial,sans-serif;min-height:100vh}
    .shell{max-width:1600px;margin:auto;padding:28px}.hero{display:flex;justify-content:space-between;gap:20px;align-items:end;margin-bottom:20px;animation:rise .55s ease both}.hero h1{font-size:clamp(25px,4vw,46px);margin:0;letter-spacing:-.04em}.hero p{margin:7px 0 0;color:var(--muted)}
    .live{display:flex;align-items:center;gap:8px;color:var(--green);font-weight:700}.pulse{width:10px;height:10px;border-radius:50%;background:var(--green);box-shadow:0 0 0 0 #45e39a88;animation:pulse 1.7s infinite}
    .filters,.cards,.split,.table-wrap{background:#0d1b2de8;border:1px solid var(--line);border-radius:18px;box-shadow:0 18px 50px #0006}.filters{padding:16px;display:grid;grid-template-columns:repeat(8,minmax(120px,1fr));gap:12px;margin-bottom:16px;animation:rise .65s ease both}.filters label{display:grid;gap:5px;color:var(--muted);font-size:12px}.filters .wide{grid-column:span 2}
    input,select,button{width:100%;border:1px solid var(--line);background:#081626;color:var(--text);border-radius:10px;padding:10px 11px;outline:none}input:focus,select:focus{border-color:var(--cyan);box-shadow:0 0 0 3px #32d6ff18}button{cursor:pointer;background:linear-gradient(135deg,#1b78d0,#714be8);border:0;font-weight:700;align-self:end}
    .cards{display:grid;grid-template-columns:repeat(6,1fr);gap:1px;overflow:hidden;margin-bottom:16px}.card{padding:18px;background:var(--panel);animation:rise .75s ease both}.value{font-size:30px;font-weight:800;color:var(--cyan)}.label{color:var(--muted)}
    .split{display:grid;grid-template-columns:1fr 1fr;gap:18px;padding:18px;margin-bottom:16px}.split h3{margin:0 0 12px}.bar-row{display:grid;grid-template-columns:160px 1fr 45px;gap:10px;align-items:center;margin:9px 0}.bar-track{height:9px;background:#07111f;border-radius:9px;overflow:hidden}.bar{height:100%;background:linear-gradient(90deg,var(--cyan),#7b61ff);border-radius:9px;animation:grow .8s ease both}
    .table-wrap{overflow:hidden}.table-head{display:flex;justify-content:space-between;align-items:center;padding:15px 18px;border-bottom:1px solid var(--line)}.table-scroll{overflow:auto;max-height:64vh}table{border-collapse:collapse;width:100%;min-width:1450px}th{position:sticky;top:0;background:#132743;color:#bcd0e6;text-align:left;padding:11px;border-bottom:1px solid var(--line);z-index:2}td{padding:11px;border-bottom:1px solid #1a3049;vertical-align:top}tr{transition:.16s}tbody tr:hover{background:#132743}.badge{display:inline-block;padding:3px 8px;border-radius:999px;background:#243b57;font-size:12px}.yes{background:#174934;color:#75f0b4}.no{background:#49371a;color:#ffd166}a{color:var(--cyan)}
    .pager{display:flex;align-items:center;gap:8px;padding:12px 18px}.pager button{width:auto;padding:8px 14px}.pager span{color:var(--muted)}.empty{text-align:center;color:var(--muted);padding:40px}
    @keyframes rise{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}@keyframes grow{from{width:0}}@keyframes pulse{70%{box-shadow:0 0 0 12px transparent}}
    @media(max-width:1100px){.filters{grid-template-columns:repeat(4,1fr)}.cards{grid-template-columns:repeat(3,1fr)}}@media(max-width:700px){.shell{padding:14px}.filters{grid-template-columns:1fr 1fr}.filters .wide{grid-column:span 2}.cards{grid-template-columns:1fr 1fr}.split{grid-template-columns:1fr}.hero{display:block}.live{margin-top:8px}}
  </style>
</head>
<body>
<main class="shell">
  <header class="hero"><div><h1>Pipeline Intelligence</h1><p>Outreach, replies, follow-ups, and platform applications • Generated __GENERATED_AT__</p></div><div class="live"><span class="pulse"></span>Interactive report</div></header>
  <section class="filters">
    <label>From date<input id="from" type="date"></label><label>To date<input id="to" type="date"></label>
    <label>Candidate<select id="candidate"><option value="">All candidates</option></select></label><label>Platform<select id="platform"><option value="">All platforms</option></select></label>
    <label>Recruiter / company<input id="recruiter" placeholder="Name or company"></label><label>Recruiter email<input id="email" placeholder="name@company.com"></label>
    <label>Reply<select id="reply"><option value="">Any</option><option value="yes">Replied</option><option value="no">No reply</option></select></label><label>Status<select id="status"><option value="">All statuses</option></select></label>
    <label class="wide">Search everything<input id="search" placeholder="Role, subject, URL, notes, candidate..."></label><button id="reset">Reset filters</button>
  </section>
  <section class="cards"><div class="card"><div id="total" class="value">0</div><div class="label">All activities</div></div><div class="card"><div id="outreach" class="value">0</div><div class="label">Outreach emails</div></div><div class="card"><div id="applications" class="value">0</div><div class="label">Applications</div></div><div class="card"><div id="replies" class="value">0</div><div class="label">Replies</div></div><div class="card"><div id="rate" class="value">0%</div><div class="label">Email reply rate</div></div><div class="card"><div id="followups" class="value">0</div><div class="label">Follow-ups sent</div></div></section>
  <section class="split"><div><h3>Activity by platform</h3><div id="platformBars"></div></div><div><h3>Activity by candidate</h3><div id="candidateBars"></div></div></section>
  <section class="table-wrap"><div class="table-head"><strong>Complete activity log</strong><span id="resultCount"></span></div><div class="table-scroll"><table><thead><tr><th>Time</th><th>Type</th><th>Platform</th><th>Candidate</th><th>Role</th><th>Recruiter / Company</th><th>Email</th><th>Status</th><th>Reply</th><th>Reply details</th><th>Follow-up</th><th>Match</th><th>Subject / Notes</th><th>Link</th><th>Resume</th></tr></thead><tbody id="rows"></tbody></table></div><div class="pager"><button id="prev">Previous</button><span id="pageInfo"></span><button id="next">Next</button></div></section>
</main>
<script>
const data=__DATA__; const pageSize=50; let page=1, filtered=[];
const $=id=>document.getElementById(id); const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const values=key=>[...new Set(data.map(r=>r[key]).filter(Boolean))].sort((a,b)=>String(a).localeCompare(String(b)));
function fill(id,key){values(key).forEach(v=>$(id).insertAdjacentHTML('beforeend',`<option>${esc(v)}</option>`))} fill('candidate','candidate');fill('platform','platform');fill('status','status');
function filters(){return{from:$('from').value,to:$('to').value,candidate:$('candidate').value.toLowerCase(),platform:$('platform').value.toLowerCase(),recruiter:$('recruiter').value.toLowerCase(),email:$('email').value.toLowerCase(),reply:$('reply').value,status:$('status').value.toLowerCase(),search:$('search').value.toLowerCase()}}
function apply(){const f=filters();filtered=data.filter(r=>{const d=(r.timestamp||'').slice(0,10),who=`${r.recruiter||''} ${r.company||''}`.toLowerCase(),blob=Object.values(r).join(' ').toLowerCase();return(!f.from||d>=f.from)&&(!f.to||d<=f.to)&&(!f.candidate||String(r.candidate).toLowerCase()===f.candidate)&&(!f.platform||String(r.platform).toLowerCase()===f.platform)&&(!f.recruiter||who.includes(f.recruiter))&&(!f.email||String(r.email).toLowerCase().includes(f.email))&&(!f.reply||(f.reply==='yes')===Boolean(r.replied))&&(!f.status||String(r.status).toLowerCase()===f.status)&&(!f.search||blob.includes(f.search))});page=1;render()}
function bars(id,key){const counts={};filtered.forEach(r=>{const k=r[key]||'Unknown';counts[k]=(counts[k]||0)+1});const max=Math.max(1,...Object.values(counts));$(id).innerHTML=Object.entries(counts).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`<div class="bar-row"><span>${esc(k)}</span><div class="bar-track"><div class="bar" style="width:${v/max*100}%"></div></div><b>${v}</b></div>`).join('')||'<span class="label">No matching records</span>'}
function render(){const outreach=filtered.filter(r=>r.type==='Outreach Email'),apps=filtered.filter(r=>r.type==='Job Application'),replies=outreach.filter(r=>r.replied);$('total').textContent=filtered.length;$('outreach').textContent=outreach.length;$('applications').textContent=apps.filter(r=>r.status==='applied').length;$('replies').textContent=replies.length;$('rate').textContent=(outreach.length?replies.length/outreach.length*100:0).toFixed(1)+'%';$('followups').textContent=outreach.reduce((s,r)=>s+(Number(r.followup_count)||0),0);bars('platformBars','platform');bars('candidateBars','candidate');
 const pages=Math.max(1,Math.ceil(filtered.length/pageSize));page=Math.min(page,pages);const slice=filtered.slice((page-1)*pageSize,page*pageSize);$('rows').innerHTML=slice.map(r=>`<tr><td>${esc(r.timestamp||'-')}</td><td>${esc(r.type)}</td><td>${esc(r.platform)}</td><td>${esc(r.candidate)}</td><td>${esc(r.role)}</td><td>${esc(r.recruiter||r.company||'-')}</td><td>${esc(r.email||'-')}</td><td><span class="badge">${esc(r.status||'-')}</span></td><td><span class="badge ${r.replied?'yes':'no'}">${r.replied?'Replied':'No reply'}</span></td><td>${esc([r.reply_subject,r.replied_at,r.reply_from].filter(Boolean).join(' • ')||'-')}</td><td>${esc(r.last_followup_at||r.followup_count||'-')}</td><td>${esc(r.match_score===''?'-':r.match_score+'%')}</td><td>${esc(r.subject||r.notes||'-')}</td><td>${r.url?`<a href="${esc(r.url)}" target="_blank" rel="noopener">Open</a>`:'-'}</td><td>${esc(r.attachment?r.attachment.split(/[\\/]/).pop():'-')}</td></tr>`).join('')||'<tr><td class="empty" colspan="15">No records match these filters.</td></tr>';$('resultCount').textContent=`${filtered.length} matching record${filtered.length===1?'':'s'}`;$('pageInfo').textContent=`Page ${page} of ${pages}`;$('prev').disabled=page<=1;$('next').disabled=page>=pages}
document.querySelectorAll('.filters input,.filters select').forEach(el=>el.addEventListener(el.tagName==='INPUT'?'input':'change',apply));$('reset').onclick=()=>{document.querySelectorAll('.filters input,.filters select').forEach(el=>el.value='');apply()};$('prev').onclick=()=>{if(page>1){page--;render()}};$('next').onclick=()=>{if(page<Math.ceil(filtered.length/pageSize)){page++;render()}};filtered=[...data].sort((a,b)=>String(b.timestamp).localeCompare(String(a.timestamp)));render();
</script>
</body></html>'''
