"""WealthGuard core logic: AI calls, evidence verification, rating aggregation, PDF export.

Design rule: the AI analyses and writes findings; the code decides the ratings
(category = worst finding, overall = worst category) and checks that every quoted
piece of evidence really appears in the input documents.
"""

import io
import json
import os
import random
import re
from datetime import datetime
from xml.sax.saxutils import escape

# ---------------------------------------------------------------------------
# Categories and ratings
# ---------------------------------------------------------------------------

CATEGORIES = [
    ("investment_suitability", "Investment Suitability"),
    ("risk_disclosure", "Risk Disclosure"),
    ("fee_disclosure", "Fee Disclosure"),
    ("documentation_completeness", "Documentation Completeness"),
]

RATING_ORDER = {"green": 0, "yellow": 1, "red": 2}
RATING_LABEL = {"red": "HIGH RISK", "yellow": "NEEDS REVIEW", "green": "NO ISSUES DETECTED"}
RATING_COLOR = {"red": "#D64545", "yellow": "#E0A100", "green": "#1F9D74"}

SOURCES = {"client_profile": "Client Profile", "meeting_notes": "Advisor Meeting Notes"}

# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

SCREENING_PROMPT = """You are a compliance screening assistant for a wealth management firm.
You compare a CLIENT PROFILE with the ADVISOR MEETING NOTES and flag potential issues
for a human compliance reviewer. You do not approve or reject anything.

Check four categories:
1. investment_suitability: Do the recommendations fit the client's risk tolerance, risk capacity,
   objective, time horizon, liquidity needs, investment knowledge and overall allocation?
   Consider product features (e.g. daily-reset leveraged ETFs are generally designed for short
   holding periods and can lose value over longer periods through compounding).
2. risk_disclosure: Is there a record that the relevant product risks (including leverage risk
   where applicable) were disclosed for EVERY recommended product?
3. fee_disclosure: Is there a record of management fees, transaction fees/commissions, advisor
   compensation and other applicable costs?
4. documentation_completeness: Are core client information, meeting date, identities of advisor
   and client, and the recommended products recorded?

Severity of each finding:
- "red": a clear, material potential problem.
- "yellow": information is insufficient or unclear and must be verified.
Only report real issues. If a category has no issue, return an empty findings list for it.

Hard rules:
- Never invent facts. Use only the two documents.
- A missing record does NOT prove the disclosure never happened. Treat a missing record as
  "yellow" (needs verification) unless other text makes the problem clear.
- Every evidence quote must be copied EXACTLY, word for word, from one document
  (a short phrase or sentence, max 40 words). Do not paraphrase inside quotes.
- If the finding is about something that is absent, quote the most relevant text that IS present.
- Write in clear professional English.
- Do not state an overall rating in the summary; ratings are computed separately.

Return ONLY valid JSON, no markdown, in exactly this shape:
{
  "summary": "2-3 sentences describing the client, the recommendation and the main concerns.",
  "categories": {
    "investment_suitability": {
      "checked": "One sentence on what was checked.",
      "findings": [
        {
          "severity": "red or yellow",
          "finding": "Short title of the issue.",
          "evidence": [{"source": "client_profile or meeting_notes", "quote": "exact text"}],
          "explanation": "Why this is a potential issue.",
          "recommended_action": "What the human reviewer should do."
        }
      ]
    },
    "risk_disclosure": {"checked": "...", "findings": []},
    "fee_disclosure": {"checked": "...", "findings": []},
    "documentation_completeness": {"checked": "...", "findings": []}
  }
}

CLIENT PROFILE:
<<<
{profile}
>>>

ADVISOR MEETING NOTES:
<<<
{notes}
>>>
"""

DEMO_SCENARIOS = [
    "The recommendation fits the client well and all risks and fees are clearly documented.",
    "The recommendation fits the client, but the notes do not mention fees or advisor compensation.",
    "A growth-oriented client with high risk tolerance receives a suitable equity-heavy portfolio, fully documented.",
    "A client with high liquidity needs is recommended a large position in an illiquid product such as a private real estate fund or a long-term GIC with early-redemption penalties.",
    "The client profile is missing key fields (for example risk tolerance or time horizon), so suitability cannot be confirmed.",
    "Options or structured notes are recommended, and the notes discuss returns but record little about the product risks.",
    "A young client with moderate risk tolerance gets a reasonable balanced portfolio, but the meeting date and advisor name are missing.",
    "A conservative retiree is recommended a concentrated position in a single high-volatility technology stock.",
]

DEMO_PROMPT = """Write a realistic but completely FICTIONAL test case for a wealth-management
compliance screening tool (Canadian context, amounts in CAD).

Scenario to depict (do not mention the scenario, ratings, or compliance conclusions in the documents):
{scenario}

Produce two documents in plain text:
1. A client profile in this style (one field per line): Client ID, Name, Age; employment status,
   Investable assets, Risk tolerance; risk capacity, Investment objective, Time horizon,
   Investment knowledge; liquidity needs, Current portfolio.
2. Advisor meeting notes (120-220 words): date, advisor, client, the client's goals,
   recommended portfolio with percentages, what was explained about risks and fees,
   and next steps. Write them neutrally, like a real advisor's notes.

Use invented names ({name_hint}). Return ONLY valid JSON, no markdown:
{{"client_profile": "...", "meeting_notes": "..."}}
"""

NAME_HINTS = [
    "e.g. a first name like Priya, Marcus, Elena, Tom, Aiko, Daniel or Fatima",
    "pick any uncommon first and last name",
    "use a name that has not appeared in previous examples",
]

# ---------------------------------------------------------------------------
# AI provider
# ---------------------------------------------------------------------------


class AIError(Exception):
    pass


def get_setting(name, default=None):
    """Read a setting from Streamlit secrets first, then the environment."""
    try:
        import streamlit as st

        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return os.environ.get(name, default)


def provider_name():
    if get_setting("ANTHROPIC_API_KEY"):
        return "Claude"
    if get_setting("GEMINI_API_KEY"):
        return "Gemini"
    return None


def call_ai(prompt, temperature=0.0, max_tokens=4000):
    """Send one prompt to whichever AI provider is configured and return its text."""
    anthropic_key = get_setting("ANTHROPIC_API_KEY")
    gemini_key = get_setting("GEMINI_API_KEY")
    try:
        if anthropic_key:
            import anthropic

            client = anthropic.Anthropic(api_key=anthropic_key)
            msg = client.messages.create(
                model=get_setting("ANTHROPIC_MODEL", "claude-sonnet-5-5"),
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[{"role": "user", "content": prompt}],
            )
            return "".join(block.text for block in msg.content if getattr(block, "type", "") == "text")
        if gemini_key:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=gemini_key)
            resp = client.models.generate_content(
                model=get_setting("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                    response_mime_type="application/json",
                ),
            )
            return resp.text or ""
    except Exception as exc:  # network, auth, quota, bad model name...
        raise AIError(f"The AI service returned an error: {exc}") from exc
    raise AIError("No API key found. Add ANTHROPIC_API_KEY or GEMINI_API_KEY to .streamlit/secrets.toml.")


def parse_json(text):
    """Pull the first JSON object out of a model reply."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise AIError("The AI reply did not contain JSON.")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise AIError(f"The AI reply was not valid JSON: {exc}") from exc


def call_ai_json(prompt, temperature=0.0, retries=2):
    last = None
    for _ in range(retries + 1):
        try:
            return parse_json(call_ai(prompt, temperature=temperature))
        except AIError as exc:
            last = exc
    raise last


# ---------------------------------------------------------------------------
# Evidence verification and rating aggregation (done in code, not by the AI)
# ---------------------------------------------------------------------------


def normalize(text):
    text = text.lower()
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = text.replace("–", "-").replace("—", "-")
    text = re.sub(r"\s+", " ", text)
    return text.strip().strip(".").strip()


def verify_quote(quote, source, docs):
    """Return the source key where the quote really appears, or None."""
    q = normalize(quote)
    if len(q) < 3:
        return None
    if source in docs and q in normalize(docs[source]):
        return source
    for key, body in docs.items():  # AI named the wrong document
        if q in normalize(body):
            return key
    return None


def build_report(raw, profile, notes):
    """Turn the AI's raw JSON into a verified report with code-computed ratings."""

    # Validate AI response before assigning compliance ratings.
    if not isinstance(raw, dict):
        raise AIError("Invalid AI response. Please run the screening again.")

    raw_cats = raw.get("categories")
    if not isinstance(raw_cats, dict):
        raise AIError("Missing screening categories. Please try again.")

    for key, title in CATEGORIES:
        category = raw_cats.get(key)
        if not isinstance(category, dict):
            raise AIError(f"Incomplete screening: {title}. Please try again.")
        if not isinstance(category.get("findings"), list):
            raise AIError(f"Invalid findings for {title}. Please try again.")

    docs = {"client_profile": profile, "meeting_notes": notes}
    categories = []
    removed_quotes = 0

    for key, title in CATEGORIES:
        rc = raw_cats.get(key, {}) or {}
        findings = []
        for f in rc.get("findings", []) or []:
            sev = str(f.get("severity", "yellow")).lower().strip()
            if sev not in ("red", "yellow"):
                sev = "yellow"
            evidence = []
            for ev in f.get("evidence", []) or []:
                quote = str(ev.get("quote", "")).strip()
                where = verify_quote(quote, str(ev.get("source", "")), docs)
                if where:
                    evidence.append({"source": SOURCES[where], "quote": quote})
                elif quote:
                    removed_quotes += 1
            findings.append(
                {
                    "severity": sev,
                    "finding": str(f.get("finding", "")).strip() or "Potential issue",
                    "evidence": evidence,
                    "explanation": str(f.get("explanation", "")).strip(),
                    "recommended_action": str(f.get("recommended_action", "")).strip(),
                }
            )
        findings.sort(key=lambda x: -RATING_ORDER[x["severity"]])
        rating = max((f["severity"] for f in findings), key=RATING_ORDER.get, default="green")
        categories.append(
            {
                "key": key,
                "title": title,
                "rating": rating,
                "checked": str(rc.get("checked", "")).strip(),
                "findings": findings,
            }
        )

    overall = max((c["rating"] for c in categories), key=RATING_ORDER.get)
    return {
        "overall": overall,
        "summary": str(raw.get("summary", "")).strip(),
        "categories": categories,
        "counts": {r: sum(c["rating"] == r for c in categories) for r in ("red", "yellow", "green")},
        "removed_quotes": removed_quotes,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


def run_screening(profile, notes):
    prompt = SCREENING_PROMPT.replace("{profile}", profile).replace("{notes}", notes)
    raw = call_ai_json(prompt, temperature=0.0)
    return build_report(raw, profile, notes)


def generate_demo_case():
    """Create a new fictional case. The scenario is NOT passed to the screening step."""
    prompt = DEMO_PROMPT.format(scenario=random.choice(DEMO_SCENARIOS), name_hint=random.choice(NAME_HINTS))
    data = call_ai_json(prompt, temperature=1.0)
    profile, notes = str(data.get("client_profile", "")).strip(), str(data.get("meeting_notes", "")).strip()
    if not profile or not notes:
        raise AIError("The AI did not return both documents.")
    return profile, notes


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]


def text_diff(old, new):
    """Sentence-level diff: list of (kind, sentence) with kind in {'same','added','removed'}."""
    import difflib

    a, b = split_sentences(old), split_sentences(new)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag == "equal":
            out += [("same", s) for s in a[i1:i2]]
        else:
            out += [("removed", s) for s in a[i1:i2]]
            out += [("added", s) for s in b[j1:j2]]
    return out


# ---------------------------------------------------------------------------
# PDF input and output
# ---------------------------------------------------------------------------


def extract_pdf_text(file_bytes):
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(file_bytes))
    return "\n".join((page.extract_text() or "") for page in reader.pages).strip()


def report_pdf(report):
    """Render the same report content as a PDF and return the bytes."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    navy, teal = colors.HexColor("#0B2545"), colors.HexColor("#13A89E")
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], textColor=navy, fontSize=20, alignment=0)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=navy, spaceBefore=12)
    h3 = ParagraphStyle("h3", parent=ss["Heading4"], textColor=navy, spaceBefore=6)
    body = ParagraphStyle("body", parent=ss["BodyText"], fontSize=9.5, leading=13)
    quote = ParagraphStyle("quote", parent=body, leftIndent=12, textColor=colors.HexColor("#333333"), fontName="Helvetica-Oblique")
    small = ParagraphStyle("small", parent=body, fontSize=8, textColor=colors.grey)

    def badge(r):
        return f'<font color="{RATING_COLOR[r]}"><b>{RATING_LABEL[r]}</b></font>'

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.7 * inch, bottomMargin=0.7 * inch, title="WealthGuard Compliance Screening Report")
    s = [
        Paragraph("WealthGuard Compliance Screening Report", h1),
        Paragraph(f"Generated {escape(report['generated_at'])}", small),
        Spacer(1, 10),
        Paragraph(f"Overall rating: {badge(report['overall'])}", ParagraphStyle("ov", parent=body, fontSize=13, leading=17)),
        Spacer(1, 6),
        Paragraph("Summary", h2),
        Paragraph(escape(report["summary"]), body),
        Paragraph("Results by category", h2),
    ]
    rows = [["Category", "Rating", "Findings"]]
    for c in report["categories"]:
        rows.append([c["title"], Paragraph(badge(c["rating"]), body), str(len(c["findings"]))])
    t = Table(rows, colWidths=[2.8 * inch, 2.2 * inch, 1.0 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D3DD")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6F9")]),
    ]))
    s += [t, Paragraph("Category details", h2)]

    for c in report["categories"]:
        s.append(Paragraph(f"{escape(c['title'])} &nbsp; {badge(c['rating'])}", h3))
        if c["checked"]:
            s.append(Paragraph(f"<b>Checked:</b> {escape(c['checked'])}", body))
        if not c["findings"]:
            s.append(Paragraph("No issues detected in this category.", body))
        for i, f in enumerate(c["findings"], 1):
            block = [Paragraph(f"<b>{i}. Finding</b> ({badge(f['severity'])}): {escape(f['finding'])}", body)]
            if f["evidence"]:
                block.append(Paragraph("<b>Evidence</b>", body))
                for ev in f["evidence"]:
                    block.append(Paragraph(f"[{escape(ev['source'])}] “{escape(ev['quote'])}”", quote))
            else:
                block.append(Paragraph("<b>Evidence:</b> No direct quote; the finding is based on the absence of a record.", body))
            block.append(Paragraph(f"<b>Explanation:</b> {escape(f['explanation'])}", body))
            block.append(Paragraph(f"<b>Recommended action:</b> {escape(f['recommended_action'])}", body))
            block.append(Spacer(1, 6))
            s.append(KeepTogether(block))

    s += [
        Spacer(1, 14),
        Paragraph(
            "This report is an AI-assisted screening aid for human compliance review. A green rating means no issue "
            "was detected in the documents provided; it is not a formal compliance approval. A missing record does "
            "not prove that a disclosure did not take place. Every quoted piece of evidence was checked against the "
            "source documents by the application.",
            small,
        ),
    ]
    doc.build(s)
    return buf.getvalue()
