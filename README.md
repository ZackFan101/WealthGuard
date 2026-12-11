[README.md](https://github.com/user-attachments/files/36233826/README.md)
# WealthGuard

**AI-assisted compliance screening for wealth management**  
IBM AI Builders Challenge North America 2026 | Team project | Working prototype

WealthGuard is a collaborative project developed by Zack Fan, Brook, and Andy for the IBM AI Builders Challenge North America 2026. This repository documents our shared work, not an individually developed application.

WealthGuard compares a client's Know Your Client (KYC) profile with an advisor's meeting notes to identify potential suitability issues and missing disclosure records. It helps human compliance reviewers prioritize follow-up rather than automatically approve or reject investment advice.

## Team

Developed collaboratively by **Zack Fan, Brook, and Andy**. Credit for WealthGuard belongs to the entire team. This repository is maintained by Zack Fan for project documentation and portfolio purposes.

## Quick demo

Once the application is running:

1. Select **Load Classic Case** to load the fictional Katlyn Wilson case, or **Generate Demo Case** to create a new fictional scenario using AI.
2. Review or edit the client profile and advisor meeting notes. You can also paste text or upload text-based PDFs.
3. Select **Run Compliance Screening** to generate a risk-rated report.
4. Explore the four categories, supporting evidence, explanations and recommended actions.
5. Edit either document and run the screening again to compare results and see the highlighted text changes.
6. Select **Download PDF Report** to export the current report.

The classic case involves a conservative retiree being recommended a leveraged ETF. It is designed to demonstrate potential suitability and risk-disclosure concerns.

## Key features

| Feature | Description |
| --- | --- |
| Four-category screening | Investment Suitability, Risk Disclosure, Fee Disclosure and Documentation Completeness |
| Traffic-light ratings | Red: High Risk; Yellow: Needs Review; Green: No Issues Detected |
| Evidence-backed findings | Source quotes are checked against the supplied documents; unmatched quotes are removed |
| Actionable reporting | Findings, explanations and recommended actions for human review |
| Iterative review | Before/after rating comparison and highlighted document changes |
| PDF export | Downloadable screening report |

## How it works

The Streamlit interface sends the two documents to a configured Gemini or Claude model. The model returns structured JSON findings. Python checks quoted evidence against the source text using normalization (including case, whitespace and punctuation), then calculates each category's rating from its most severe finding and the overall rating from its most severe category. The application renders the findings and generates a PDF report.

Screening uses temperature 0. Demo-case generation is a separate AI request; its hidden scenario is not passed to the screening step. These measures support consistency but do not guarantee accurate or identical model outputs.

## Run locally

This repository contains a locally runnable web application, not a hosted public service. The interface opens in a browser after starting the Python application.

**Prerequisites:** Python 3.11 or 3.12 (recommended), internet access, and a valid Gemini API key with access to the configured model. Claude is also supported as an alternative.

Download or clone this repository, then open a terminal in the folder containing `app.py` and `requirements.txt`.

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export GEMINI_API_KEY="YOUR_API_KEY"
export GEMINI_MODEL="gemini-3.5-flash-lite"
python -m streamlit run app.py
```

### Windows (Command Prompt / cmd)

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
set "GEMINI_API_KEY=YOUR_API_KEY"
set "GEMINI_MODEL=gemini-3.5-flash-lite"
python -m streamlit run app.py
```

Replace `YOUR_API_KEY` with your own key from [Google AI Studio](https://aistudio.google.com/apikey). Open [http://localhost:8501](http://localhost:8501) if the browser does not open automatically. Keep the terminal running while using the app; press Ctrl+C to stop it.

The model identifier above matches the supplied application configuration. If your account does not support it, set `GEMINI_MODEL` to a compatible Gemini model available to your account. API usage is subject to the provider's quota and billing terms. Loading the classic case does not require an API call, but screening and random case generation do.

### Alternative configuration

Instead of environment variables, create `.streamlit/secrets.toml` locally with:

```toml
GEMINI_API_KEY = "YOUR_API_KEY"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

For Claude, use `ANTHROPIC_API_KEY` and `ANTHROPIC_MODEL` with a model available to your account. If both provider keys are configured, the application uses Claude first.

**Never commit API keys or `.streamlit/secrets.toml` to GitHub.**

## Optional cloud deployment

The application can also be deployed to [Streamlit Community Cloud](https://share.streamlit.io/) using this repository and `app.py` as the entry point. Configure the API key and model in the application's Secrets settings, not in the source code. A hosted deployment is optional for running this prototype.

## Repository structure

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit interface, document inputs, report display and comparison workflow |
| `core.py` | AI integration, screening prompts, evidence verification, rating aggregation and PDF export |
| `cases.py` | Fictional classic demonstration case |
| `requirements.txt` | Python dependencies |
| `README.md` | Project overview and setup instructions |

## Limitations and responsible use

- This is a demonstration prototype for human compliance review, not an automated approval system or legal or investment advice.
- A green rating means no issue was detected in the supplied documents; it is not a formal compliance approval. Missing documentation does not prove a disclosure never occurred.
- Source matching checks the presence of quoted text, not the correctness of every AI interpretation. Findings require human verification.
- Scanned or image-only PDFs are not supported; paste extracted text instead.
- All built-in demo data is fictional. Uploaded text is sent to the configured external AI provider; use fictional or appropriately authorized data only.
- The prototype depends on valid API credentials, model availability and provider quotas. It does not currently implement application-level authentication or per-user usage limits.
