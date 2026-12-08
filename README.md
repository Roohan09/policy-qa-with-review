# Motor Insurance Policy Q&A

A Python CLI for a fictional motor insurance policy. Gemini classifies a question by topic, TF-IDF retrieves policy clauses, and Gemini answers from those clauses with citations. Python validates that cited IDs were supplied to the model. When the retrieved clauses cannot answer an insurance question, the app checks the full sample policy before creating a human-review ticket. Unrelated questions produce no terminal output and create no ticket.

## Setup on Windows

1. Extract the ZIP. Open the extracted folder that directly contains `app.py` and `requirements.txt`. If Windows created two folders named `insurance-policy-qa`, open the inner one.
2. Open **Command Prompt (CMD)** in that folder. Use Python 3.11 or newer. Run:

```cmd
dir app.py requirements.txt
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If you already have a working `.venv` in this folder, skip the environment creation command. These commands call the environment's Python directly.

3. Create an API key in [Google AI Studio](https://aistudio.google.com/apikey). Set it and run the diagnostic in the same CMD window:

```cmd
set "GEMINI_API_KEY=YOUR_NEW_KEY"
.\.venv\Scripts\python.exe app.py doctor
```

Replace `YOUR_NEW_KEY` with the actual key. Repeat the `set` command for each new CMD session. Keep the key out of source files and shared terminal output. The diagnostic makes one real Gemini request and should print `Gemini check passed (gemini-3.5-flash-lite).`

## Demo

```cmd
.\.venv\Scripts\python.exe app.py ask "What is the collision deductible?"
.\.venv\Scripts\python.exe app.py ask "Does this policy cover flood damage?"
.\.venv\Scripts\python.exe app.py ask "Write me a Java program."
```

The first question should cite P01 and give INR 5,000. The second should print a request ID. The third should return to the CMD prompt silently.

Review the request in the terminal. Replace `1` with the actual request ID printed above.

```cmd
.\.venv\Scripts\python.exe app.py pending
.\.venv\Scripts\python.exe app.py resolve 1 "The sample policy does not specify flood coverage."
.\.venv\Scripts\python.exe app.py status 1
```

The `--db` flag before a command selects a different database file.

## Troubleshooting

- If `dir app.py requirements.txt` does not show both files, change to the extracted folder that contains them.
- If CMD reports a filename syntax error when setting the key, use the `set` syntax above. In PowerShell, use `$env:GEMINI_API_KEY = "YOUR_NEW_KEY"`.
- Each Gemini attempt has a 20-second HTTP timeout. The app allows one retry for transient failures. Asking a question may use multiple requests. Run `doctor` to isolate the first API call.
- To check basic connectivity without a key, run `curl.exe -I --max-time 15 https://generativelanguage.googleapis.com`. Any HTTP response confirms the host was reached. Run `doctor` to test the key and model.
- HTTP 429 indicates a quota or rate limit issue. Check your Gemini API project before retrying. For HTTP 404, check the model available to your project. If needed, set `GEMINI_MODEL` in CMD using `set "GEMINI_MODEL=YOUR_MODEL_ID"`.

## Implementation

- `policy.md` contains numbered fictional clauses.
- `assistant.py` handles retrieval, Gemini calls, citation checks, and routing.
- `review.py` handles ticket persistence and the pending-to-resolved update.
- `app.py` is the command-line entry point.

The CLI is a local demo using a single trusted SQLite database. Use fictional questions and policy text, since questions and supporting clauses are sent to Gemini. API failures leave the review queue untouched.

## Offline tests

```cmd
.\.venv\Scripts\python.exe -m unittest -v
```

The tests use controlled model responses and a temporary SQLite database. Try the demo questions with a Gemini key to evaluate the model's live classifications and answers.
