# Recording a Demo GIF

A short demo GIF in the README dramatically increases click-through on a resume link. Here's a
quick, repeatable script to record one.

## Tools
- **macOS:** [Kap](https://getkap.co/) (free, exports GIF directly) or QuickTime + `gifski`
- **Windows:** [ScreenToGif](https://www.screentogif.com/) (free, purpose-built for this)
- **Linux:** [Peek](https://github.com/phw/peek)

Target: **10–15 seconds, under 5MB**, cropped tightly to the browser window.

## Steps

1. Start the app: `uvicorn app.main:app --reload` and open `http://127.0.0.1:8000`.
2. Open your recorder and select just the browser window/tab area (not your whole desktop).
3. Start recording, then:
   - Paste the contents of `sample_code/buggy_example.py` into the textarea (have it copied
     to your clipboard beforehand so this is instant).
   - Select **Python** from the language dropdown.
   - Click **Review Code**.
   - Wait for results to appear (2–5 seconds).
   - Scroll down briefly to show the issues list and complexity estimate.
   - Click **Download PDF Report** once to show that flow.
4. Stop recording.
5. Trim dead air from the start/end.
6. Export as GIF, aiming for **under 5MB** so it loads fast on GitHub (reduce frame rate to
   10–12fps and scale to ~1000px wide if it's too large).
7. Save it as `docs/demo.gif` in the repo.
8. Add it to `README.md` right under the banner:

   ```markdown
   ![Demo](docs/demo.gif)
   ```

## Tip
If you don't want to wait on real API calls while recording, you can temporarily hardcode a
sample response in `llm_service.review_code()` to make the demo instant and deterministic —
just remember to revert it before committing.
