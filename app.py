"""WealthGuard: AI compliance screening for wealth-management advice.

Run locally:  streamlit run app.py
"""

import hashlib
import html
from pathlib import Path

import streamlit as st

import core
from cases import CLASSIC_NOTES, CLASSIC_PROFILE

st.set_page_config(page_title="WealthGuard · Compliance Screening", page_icon="🛡️", layout="wide",
                   initial_sidebar_state="collapsed")

NAVY, NAVY2, TEAL, INK, MUTED, LINE, BG = "#0B2545", "#13315C", "#13A89E", "#0B2545", "#5B6B7B", "#DCE4EC", "#F5F8FB"
RC = core.RATING_COLOR
RATING_ORDER = core.RATING_ORDER
SOFT = {"red": "#FDECEC", "yellow": "#FFF6DD", "green": "#E6F6F0"}
ICON = {"red": "⛔", "yellow": "⚠️", "green": "✅"}
MEANING = {
    "red": "Material potential issues found. Prioritise human review before any trade.",
    "yellow": "Some records are missing or unclear. Verify with the advisor.",
    "green": "No issues detected in the documents provided. This is not a formal approval.",
}

st.markdown(
    f"""
<style>
#MainMenu, footer, header [data-testid="stToolbar"], [data-testid="stDecoration"] {{display:none !important;}}
header[data-testid="stHeader"] {{background:transparent; height:0;}}
.stApp {{background:{BG};}}
.block-container {{padding-top:1.2rem; padding-bottom:3rem; max-width:1180px;}}
h1,h2,h3,h4 {{color:{INK};}}

.hero {{background:linear-gradient(120deg,{NAVY} 0%,{NAVY2} 60%,#0F4C5C 100%); border-radius:18px;
  padding:26px 30px; color:white; margin-bottom:18px; position:relative; overflow:hidden;}}
.hero:after {{content:""; position:absolute; right:-60px; top:-60px; width:240px; height:240px;
  border-radius:50%; background:radial-gradient(circle, rgba(19,168,158,.45), rgba(19,168,158,0) 70%);}}
.hero .row {{display:flex; align-items:center; gap:14px;}}
.hero .logo {{width:48px; height:48px; border-radius:12px; background:{TEAL}; color:{NAVY};
  display:flex; align-items:center; justify-content:center; font-weight:900; font-size:26px;}}
.hero .name {{font-size:30px; font-weight:800; letter-spacing:.3px;}}
.hero .tag {{font-size:15.5px; opacity:.88; margin-top:10px; max-width:760px; line-height:1.5;}}
.hero .pills {{margin-top:14px; display:flex; gap:8px; flex-wrap:wrap;}}
.hero .pill {{font-size:12px; padding:4px 10px; border-radius:999px; background:rgba(255,255,255,.12);
  border:1px solid rgba(255,255,255,.22);}}

.steps {{display:flex; gap:10px; margin:4px 0 14px 0;}}
.step {{flex:1; background:white; border:1px solid {LINE}; border-radius:12px; padding:10px 14px;
  display:flex; align-items:center; gap:10px; color:{MUTED}; font-size:14px;}}
.step .n {{width:26px; height:26px; border-radius:50%; background:{LINE}; color:{NAVY};
  display:flex; align-items:center; justify-content:center; font-weight:700; font-size:13px;}}
.step.on {{border-color:{TEAL}; color:{INK}; box-shadow:0 2px 10px rgba(19,168,158,.12);}}
.step.on .n {{background:{TEAL}; color:white;}}
.step.done .n {{background:{NAVY}; color:white;}}

.panel-h {{display:flex; align-items:baseline; justify-content:space-between; margin:6px 0 4px 0;}}
.panel-h .t {{font-size:19px; font-weight:750; color:{INK};}}
.panel-h .c {{font-size:12px; color:{MUTED};}}
.panel-sub {{font-size:13px; color:{MUTED}; margin-bottom:6px;}}

div[data-testid="stTextArea"] textarea {{background:white; border-radius:12px; font-size:14px; line-height:1.55;}}
div[data-testid="stFileUploader"] section {{background:white; border-radius:12px; padding:8px 12px;}}
div.stButton > button {{border-radius:10px; font-weight:600; border:1px solid {LINE}; background:white; height:44px;}}
div.stButton > button:hover {{border-color:{TEAL}; color:{TEAL};}}
div.stButton > button[kind="primary"] {{background:{TEAL}; color:white; border:none; height:52px; font-size:16px;
  box-shadow:0 6px 18px rgba(19,168,158,.25);}}
div.stButton > button[kind="primary"]:hover {{background:#0F9188; color:white;}}
div[data-testid="stDownloadButton"] > button {{border-radius:10px; font-weight:700; background:{NAVY}; color:white;
  border:none; height:48px;}}
div[data-testid="stDownloadButton"] > button:hover {{background:{NAVY2}; color:white;}}

.overall {{border-radius:16px; padding:20px 24px; display:flex; align-items:center; gap:18px; margin:6px 0 14px 0;}}
.overall .ic {{font-size:40px;}}
.overall .k {{font-size:12px; letter-spacing:1.5px; font-weight:700; opacity:.8;}}
.overall .v {{font-size:28px; font-weight:850; line-height:1.15;}}
.overall .m {{font-size:14px; margin-top:4px; opacity:.9;}}

.card {{background:white; border:1px solid {LINE}; border-radius:14px; padding:16px 18px;}}
.summary .t {{font-size:13px; letter-spacing:1px; font-weight:700; color:{MUTED}; margin-bottom:6px;}}
.summary .b {{font-size:15px; color:{INK}; line-height:1.6;}}

.cat {{background:white; border:1px solid {LINE}; border-radius:14px; padding:14px 16px; height:100%;
  border-top:5px solid var(--c);}}
.cat .t {{font-weight:750; color:{INK}; font-size:15px; min-height:42px;}}
.cat .r {{display:inline-block; margin-top:8px; padding:3px 10px; border-radius:999px; font-size:12px;
  font-weight:800; color:var(--c); background:var(--s);}}
.cat .n {{color:{MUTED}; font-size:13px; margin-top:8px;}}

.badge {{display:inline-block; padding:3px 10px; border-radius:999px; font-weight:800; font-size:11.5px;
  letter-spacing:.3px;}}
.finding {{background:white; border:1px solid {LINE}; border-left:5px solid var(--c); border-radius:12px;
  padding:14px 18px; margin:10px 0;}}
.finding .h {{display:flex; align-items:center; gap:10px; font-weight:750; font-size:15.5px; color:{INK};}}
.finding .lab {{font-size:11.5px; letter-spacing:1px; font-weight:800; color:{MUTED}; margin:12px 0 4px 0;}}
.finding .tx {{font-size:14.5px; color:#1F2D3D; line-height:1.55;}}
.quote {{background:#F3F8F8; border-left:3px solid {TEAL}; border-radius:6px; padding:8px 12px; margin:6px 0;
  font-size:14px; color:#1F2D3D;}}
.quote .src {{display:flex; justify-content:space-between; font-size:11.5px; font-weight:700; color:{MUTED};
  margin-bottom:3px;}}
.quote .ok {{color:{TEAL};}}
.checked {{font-size:13px; color:{MUTED}; margin:4px 0 6px 0;}}
.clean {{background:{SOFT["green"]}; color:#14684E; border-radius:10px; padding:10px 14px; font-size:14px;}}
.note {{font-size:12.5px; color:{MUTED}; margin-top:10px;}}
.how {{display:grid; grid-template-columns:repeat(4,1fr); gap:12px;}}
.how .card .t {{font-weight:750; color:{INK}; margin-bottom:4px;}}
.how .card .b {{font-size:13.5px; color:{MUTED}; line-height:1.5;}}
.cmp {{background:white; border:1px solid {LINE}; border-radius:14px; padding:16px 18px; margin:14px 0;}}
.cmp .t {{font-size:13px; letter-spacing:1px; font-weight:700; color:{MUTED}; margin-bottom:10px;}}
.cmp table {{width:100%; border-collapse:collapse; font-size:14px;}}
.cmp td {{padding:7px 6px; border-bottom:1px solid #EEF2F6;}}
.cmp td.arrow {{color:{MUTED}; text-align:center; width:30px;}}
.chg {{font-size:12px; font-weight:800; padding:2px 8px; border-radius:999px;}}
.diff {{font-size:14px; line-height:1.6; max-height:320px; overflow:auto; padding:4px 2px;}}
.diff .add {{background:#E3F5EC; color:#14684E; border-radius:4px; padding:1px 4px; display:block; margin:3px 0;}}
.diff .rem {{background:#FBE7E7; color:#A33A3A; text-decoration:line-through; border-radius:4px; padding:1px 4px; display:block; margin:3px 0;}}
.diff .same {{color:#7A8896; display:block; margin:3px 0;}}
.next {{background:linear-gradient(120deg,#E8F6F5,#F4FAFF); border:1px dashed {TEAL}; border-radius:14px; padding:14px 18px; margin-top:14px;}}
.next .t {{font-weight:750; color:{INK};}}
.next .b {{font-size:13.5px; color:{MUTED}; margin-top:4px;}}
.foot {{text-align:center; font-size:12px; color:{MUTED}; margin-top:24px;}}
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- state
for key, default in {"profile_text": "", "notes_text": "", "report": None, "report_hash": None, "error": None,
                     "report_inputs": None, "prev_report": None, "prev_inputs": None}.items():
    st.session_state.setdefault(key, default)


def do_screening():
    """Run the screening on the current inputs and keep the previous report for comparison."""
    profile, notes = st.session_state.profile_text, st.session_state.notes_text
    new = core.run_screening(profile, notes)
    old = st.session_state.report
    if old is not None and st.session_state.report_inputs != (profile, notes):
        st.session_state.prev_report = old
        st.session_state.prev_inputs = st.session_state.report_inputs
    st.session_state.report = new
    st.session_state.report_inputs = (profile, notes)
    st.session_state.report_hash = inputs_hash()
    st.session_state.error = None


def inputs_hash():
    raw = (st.session_state.profile_text + "\x00" + st.session_state.notes_text).encode()
    return hashlib.sha256(raw).hexdigest()


def esc(text):
    return html.escape(str(text))


def badge(rating):
    return (f'<span class="badge" style="color:{RC[rating]};background:{SOFT[rating]}">'
            f'{core.RATING_LABEL[rating]}</span>')


def handle_upload(uploader_key, target_key):
    file = st.session_state.get(uploader_key)
    if file is None:
        return
    try:
        text = core.extract_pdf_text(file.getvalue())
    except Exception:
        text = ""
    if text:
        st.session_state[target_key] = text
        st.session_state.error = None
    else:
        st.session_state.error = (f"Could not extract text from {file.name}. Scanned/image PDFs are not "
                                  "supported; please paste the text instead.")


def reset_history():
    st.session_state.prev_report = None
    st.session_state.prev_inputs = None


def load_classic():
    st.session_state.profile_text = CLASSIC_PROFILE
    st.session_state.notes_text = CLASSIC_NOTES
    st.session_state.error = None
    reset_history()


# ---------------------------------------------------------------- hero
logo = Path(__file__).parent / "assets" / "logo.png"
if logo.exists():
    import base64

    logo_html = (f'<img src="data:image/png;base64,{base64.b64encode(logo.read_bytes()).decode()}" '
                 'style="width:48px;height:48px;border-radius:12px;object-fit:contain;background:white">')
else:
    logo_html = '<div class="logo">W</div>'
st.markdown(
    f"""
<div class="hero">
  <div class="row">{logo_html}<div class="name">WealthGuard</div></div>
  <div class="tag">AI-assisted suitability and disclosure screening for compliance teams. Compare a client profile
  with an advisor's meeting notes and get an evidence-backed review in seconds.</div>
  <div class="pills"><span class="pill">🎯 Suitability</span><span class="pill">⚖️ Risk disclosure</span>
  <span class="pill">💲 Fee disclosure</span><span class="pill">📋 Documentation</span>
  <span class="pill">🔎 Every quote verified against source</span></div>
</div>
""",
    unsafe_allow_html=True,
)

if not core.provider_name():
    st.warning("No AI key configured. Add ANTHROPIC_API_KEY or GEMINI_API_KEY (as a secret or environment variable).")

report = st.session_state.report
fresh = bool(report) and st.session_state.report_hash == inputs_hash()
ready = bool(st.session_state.profile_text.strip() and st.session_state.notes_text.strip())
s1 = "done" if ready else "on"
s2 = "done" if fresh else ("on" if ready else "")
s3 = "on" if fresh else ""
st.markdown(
    f"""<div class="steps">
<div class="step {s1}"><div class="n">1</div>Add the client profile and meeting notes</div>
<div class="step {s2}"><div class="n">2</div>Run the compliance screening</div>
<div class="step {s3}"><div class="n">3</div>Review findings and download the PDF</div></div>""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- inputs
b1, b3, _ = st.columns([1, 1, 1.6])
b1.button("📂  Load Classic Case", on_click=load_classic, use_container_width=True,
          help="Katlyn Wilson: a conservative retiree recommended a leveraged ETF.")
if b3.button("✨  Generate Demo Case", use_container_width=True, help="AI writes a brand-new fictional case."):
    with st.spinner("Writing a new fictional case..."):
        try:
            p, n = core.generate_demo_case()
            st.session_state.profile_text, st.session_state.notes_text = p, n
            st.session_state.error = None
            reset_history()
            st.rerun()
        except core.AIError as exc:
            st.session_state.error = f"Demo case generation failed. Please try again. ({exc})"
st.markdown(f'<div class="panel-sub" style="margin-top:6px">Both boxes are fully editable. Change any line and run '
            'the screening again to see what changed.</div>', unsafe_allow_html=True)

left, right = st.columns(2, gap="large")
with left:
    st.markdown(f'<div class="panel-h"><span class="t">👤 Client Profile</span>'
                f'<span class="c">{len(st.session_state.profile_text):,} characters</span></div>'
                '<div class="panel-sub">KYC record: risk tolerance, objectives, horizon, liquidity, knowledge.</div>',
                unsafe_allow_html=True)
    st.file_uploader("Upload client profile PDF", type=["pdf"], key="profile_pdf", label_visibility="collapsed",
                     on_change=handle_upload, args=("profile_pdf", "profile_text"))
    st.text_area("Client profile text", key="profile_text", height=300, label_visibility="collapsed",
                 placeholder="Paste the client profile here, or upload a text-based PDF.")
with right:
    st.markdown(f'<div class="panel-h"><span class="t">📝 Advisor Meeting Notes</span>'
                f'<span class="c">{len(st.session_state.notes_text):,} characters</span></div>'
                '<div class="panel-sub">What was recommended, and what risks and fees were explained.</div>',
                unsafe_allow_html=True)
    st.file_uploader("Upload meeting notes PDF", type=["pdf"], key="notes_pdf", label_visibility="collapsed",
                     on_change=handle_upload, args=("notes_pdf", "notes_text"))
    st.text_area("Meeting notes text", key="notes_text", height=300, label_visibility="collapsed",
                 placeholder="Paste the advisor's meeting notes here, or upload a text-based PDF.")

if st.button("🛡️  Run Compliance Screening", type="primary", disabled=not ready, use_container_width=True):
    with st.spinner("Screening suitability, risk disclosure, fees and documentation..."):
        try:
            do_screening()
            st.rerun()
        except core.AIError as exc:
            st.session_state.error = f"Screening failed. Please click Run Compliance Screening again. ({exc})"

if st.session_state.error:
    st.error(st.session_state.error)

# ---------------------------------------------------------------- report
if report and not fresh:
    st.info("The inputs have changed since the last screening. Run Compliance Screening again to update the report.")
elif report:
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    head_l, head_r = st.columns([3, 1])
    head_l.markdown("## Screening Report")
    head_r.markdown(f"<div style='text-align:right;color:{MUTED};font-size:13px;padding-top:22px'>"
                    f"Generated {esc(report['generated_at'])}</div>", unsafe_allow_html=True)

    o = report["overall"]
    st.markdown(
        f'<div class="overall" style="background:{SOFT[o]};border:1px solid {RC[o]}33">'
        f'<div class="ic">{ICON[o]}</div><div><div class="k" style="color:{RC[o]}">OVERALL RATING</div>'
        f'<div class="v" style="color:{RC[o]}">{core.RATING_LABEL[o]}</div>'
        f'<div class="m" style="color:{INK}">{MEANING[o]}</div></div></div>',
        unsafe_allow_html=True,
    )
    st.markdown(f'<div class="card summary"><div class="t">SUMMARY</div><div class="b">{esc(report["summary"])}</div></div>',
                unsafe_allow_html=True)

    prev = st.session_state.prev_report
    if prev:
        rows = ""
        pairs = [("Overall", prev["overall"], report["overall"])] + [
            (c["title"], pc["rating"], c["rating"]) for pc, c in zip(prev["categories"], report["categories"])]
        for name, a, b in pairs:
            move = RATING_ORDER[b] - RATING_ORDER[a]
            tag = ('<span class="chg" style="background:#E6F6F0;color:#14684E">IMPROVED</span>' if move < 0 else
                   '<span class="chg" style="background:#FDECEC;color:#B23B3B">WORSE</span>' if move > 0 else
                   '<span class="chg" style="background:#EEF2F6;color:#5B6B7B">NO CHANGE</span>')
            weight = "font-weight:750;" if name == "Overall" else ""
            rows += (f'<tr><td style="{weight}">{esc(name)}</td><td>{badge(a)}</td><td class="arrow">→</td>'
                     f'<td>{badge(b)}</td><td style="text-align:right">{tag}</td></tr>')
        st.markdown(f'<div class="cmp"><div class="t">BEFORE → AFTER (COMPARED WITH THE PREVIOUS SCREENING)</div>'
                    f'<table>{rows}</table></div>', unsafe_allow_html=True)
        with st.expander("See what changed in the text"):
            old_p, old_n = st.session_state.prev_inputs
            new_p, new_n = st.session_state.report_inputs
            for label, a, b in (("Client Profile", old_p, new_p), ("Advisor Meeting Notes", old_n, new_n)):
                if a == b:
                    continue
                body = "".join(f'<span class="{ {"added": "add", "removed": "rem"}.get(k, "same") }">'
                               f'{"+ " if k == "added" else "− " if k == "removed" else ""}{esc(t)}</span>'
                               for k, t in core.text_diff(a, b))
                st.markdown(f"**{label}**")
                st.markdown(f'<div class="diff">{body}</div>', unsafe_allow_html=True)

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    cols = st.columns(4)
    for col, c in zip(cols, report["categories"]):
        r = c["rating"]
        n = len(c["findings"])
        col.markdown(
            f'<div class="cat" style="--c:{RC[r]};--s:{SOFT[r]}"><div class="t">{esc(c["title"])}</div>'
            f'<div class="r">{ICON[r]} {core.RATING_LABEL[r]}</div>'
            f'<div class="n">{n} finding{"s" if n != 1 else ""}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Category details")
    tabs = st.tabs([f'{ICON[c["rating"]]} {c["title"]}' for c in report["categories"]])
    for tab, c in zip(tabs, report["categories"]):
        with tab:
            if c["checked"]:
                st.markdown(f'<div class="checked"><b>What was checked:</b> {esc(c["checked"])}</div>',
                            unsafe_allow_html=True)
            if not c["findings"]:
                st.markdown('<div class="clean">✅ No issues detected in this category.</div>', unsafe_allow_html=True)
            for i, f in enumerate(c["findings"], 1):
                if f["evidence"]:
                    ev = "".join(
                        f'<div class="quote"><div class="src"><span>{esc(e["source"])}</span>'
                        f'<span class="ok">✓ verified in source</span></div>“{esc(e["quote"])}”</div>'
                        for e in f["evidence"]
                    )
                else:
                    ev = '<div class="tx" style="color:#5B6B7B">No direct quote; the finding is based on the absence of a record.</div>'
                st.markdown(
                    f'<div class="finding" style="--c:{RC[f["severity"]]}">'
                    f'<div class="h">{badge(f["severity"])} <span>{i}. {esc(f["finding"])}</span></div>'
                    f'<div class="lab">EVIDENCE</div>{ev}'
                    f'<div class="lab">EXPLANATION</div><div class="tx">{esc(f["explanation"])}</div>'
                    f'<div class="lab">RECOMMENDED ACTION (HUMAN REVIEW)</div><div class="tx">{esc(f["recommended_action"])}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

    note = "Every quote above was checked word-for-word against the source documents."
    if report["removed_quotes"]:
        note += f' {report["removed_quotes"]} AI-suggested quote(s) could not be found and were removed.'
    st.markdown(f'<div class="note">🔎 {note} Green means no issue was detected; it is not a formal compliance approval.</div>',
                unsafe_allow_html=True)
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    st.download_button("⬇️  Download PDF Report", data=core.report_pdf(report),
                       file_name="WealthGuard_Screening_Report.pdf", mime="application/pdf", use_container_width=True)

# ---------------------------------------------------------------- how it works
st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
with st.expander("How WealthGuard works"):
    st.markdown(
        """<div class="how">
<div class="card"><div class="t">1 · Read</div><div class="b">An LLM reads the client profile and the advisor's notes side by side.</div></div>
<div class="card"><div class="t">2 · Screen</div><div class="b">It checks four areas and returns structured findings with quoted evidence.</div></div>
<div class="card"><div class="t">3 · Verify</div><div class="b">Code checks every quote against the source and removes anything it cannot find.</div></div>
<div class="card"><div class="t">4 · Rate</div><div class="b">Code, not the AI, sets each rating: a category takes its worst finding, the report takes its worst category.</div></div>
</div>""",
        unsafe_allow_html=True,
    )

st.markdown(f'<div class="foot">WealthGuard is a screening aid for human compliance reviewers · Demo data is fictional · '
            f'AI provider: {esc(core.provider_name() or "not configured")}</div>', unsafe_allow_html=True)
