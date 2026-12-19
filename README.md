# Master Anki Generator

Create an Anki deck from a lecture PDF. Choose Conceptual for explanations and predictions, Balanced for a mix, or Rapid recall for short factual questions.

## Run locally

Use Python 3.13 or 3.14. From this directory on macOS or Linux, run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Preview works without a key. For generation, set OPENAI_API_KEY in your environment or create a private .streamlit/secrets.toml file with the following content and restart the app.

```toml
OPENAI_API_KEY = "replace-with-your-key"
OPENAI_MODEL = "gpt-6-luna"
```

The model setting is optional. Existing GPT-4o mini settings automatically use gpt-6-luna. Use a Chat Completions model supporting images and structured outputs. Never commit secrets.

## Deploy from GitHub

1. Push the project files, including .streamlit/config.toml and requirements.txt, to a GitHub repository. Keep the files at the repository root.
2. In Streamlit Community Cloud, create an app from the repository, choose the branch and set the entry point to app.py. Choose Python 3.13 if available.
3. Paste the TOML settings above with your actual key into the app's advanced secrets settings. Deploy and check the build logs.
4. Restrict access to trusted users. Every visitor with generation access can spend your API budget. This app does not implement user accounts or rate limits.

## Study workflow

Select pages across groups of eight. Clearing the selection disables generation. Uploads are limited to 50 MB. Begin with a few pages to assess quality and cost.

The app summarizes selected text excerpts (up to 450 characters per page and 60,000 total), then drafts and checks cards in groups of four selected pages. The slider sets a ceiling per group. Direct reasoning across slides is limited to the group. Image analysis sends rendered pages for visual reading, including scans, without a separate OCR installation. With images off, pages without text are skipped. Scan-only lectures have no text outline.

Allow up to one outline call and two calls per group before automatic retries. Regenerating one card uses its cited pages and up to two calls. Selected content goes to OpenAI. Only upload material you are authorized to share. Review the uncited pages and verify answers against the original, especially for clinical content. A second model pass can still miss errors.

Save edits before changing cards. Exclude unwanted cards and build the deck, then download and import the .apkg in Anki. Slides are optional on the back. Unchanged questions from the same PDF have stable note IDs. Rewording a question can create a new note. Download before refreshing, replacing the PDF or generating another deck. Work is session-only.

## Tests

Run `.venv/bin/python -m unittest`. The Streamlit test uses a synthetic PDF and mocked AI responses, then checks the packaged SQLite notes and JPEG media. No API key or paid call is needed. GitHub Actions runs the tests on pushes and pull requests.
