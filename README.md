# RAN-NEETI — Sports × Anime & Fictional Matchup Intelligence

A dark futuristic Streamlit dashboard with two separate comparison workspaces:
- **Real Sports Lab** — choose from 78 sport categories, verify Side A vs Side B candidates via Wikipedia, preview the live VS arena, and generate a search-grounded tactical report.
- **Anime & Fictional Battles** — compare anime fighters, anime sports teams, video game characters, or comic icons with live AniList + Jikan + Wikipedia portrait lookup and candidate switching.
- **Major Moves & What-If Analysis** — structured reports covering probability splits, strengths/weaknesses, 3–5 decisive moves + counters per side, turning points, what-if scenarios, win conditions, uncertainty, and source links.
- **Recent Reports** — session history with Markdown (`.md`) and printable HTML (`.html`) downloads.
- **Built-in API Connection Tester** — sidebar diagnostics to verify `GEMINI_API_KEY`, model access (`gemini-2.5-flash`), and Google Search grounding.

## Deploy Online (GitHub + Streamlit Community Cloud)
1. Create a **Public** GitHub repository (e.g., `ran-neeti-ai`) and upload all files/folders from this project (`app.py`, `ran_neeti_core.py`, `requirements.txt`, `README.md`, `.gitignore`, `.streamlit/`, `static/`, `assets/`).
2. Open [Streamlit Community Cloud](https://share.streamlit.io/) and click **Create app**.
3. Select your repository, branch `main`, and main file path `app.py`.
4. Open **Advanced settings → Secrets** and paste (replace with your real key from [Google AI Studio](https://aistudio.google.com/)):
   ```toml
   GEMINI_API_KEY = "YOUR_ACTUAL_GEMINI_API_KEY"
   GEMINI_MODEL = "gemini-2.5-flash"
   ```
5. Click **Deploy**, then test with the sidebar **TEST API CONNECTION** button.

## Local Run (Optional)
```bash
pip install -r requirements.txt
streamlit run app.py
```
You can also place `GEMINI_API_KEY=...` in a local `.env` file or paste a temporary key directly in the sidebar's **Session API Key** input.

## Important Limitations
- Public APIs (AniList, Jikan, and MediaWiki/Wikipedia) can be rate-limited or return ambiguous results; use the candidate selector beneath each card to pick the right match.
- Gemini access and Google Search grounding depend on your API key, model availability (`gemini-2.5-flash`), quota, and Google terms.
- AI-generated probabilities are qualitative estimates or subjective feat interpretations unless explicitly backed by a separately trained and evaluated statistical model.
