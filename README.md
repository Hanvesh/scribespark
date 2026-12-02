# ScribeSpark

**A local-first AI writing assistant for Ubuntu Wayland.**

Select text in any application, invoke an Ubuntu custom keyboard shortcut, and optimize it with a local Ollama model. ScribeSpark does not use ChatGPT, OpenAI API keys, cloud inference, or paid API services.

## Features

- Wayland-first selection capture using `wl-paste` and the Wayland primary selection.
- Ubuntu GNOME custom keyboard shortcut integration.
- Local inference through Ollama.
- Writing modes: Professional, Concise, Technical, Grammar, Jira, and Casual.
- Copy optimized text for pasting back into the original application.
- Standalone mode: paste text into ScribeSpark and optimize it.
- No text history or database by default.
- No API keys or cloud service configuration.

## Wayland behavior and limitation

ScribeSpark reads the Wayland **primary selection** using `wl-paste --primary`. If that is empty, it falls back to the regular clipboard. `wl-clipboard` provides `wl-copy` and `wl-paste` for Wayland clipboard operations.

Wayland intentionally restricts arbitrary applications from reading global keyboard events, focusing other windows, or injecting keystrokes. Therefore, ScribeSpark does **not** pretend to perform silent cross-application replacement. Instead, the **Copy optimized text** action puts the result on the clipboard; return to the original application and press `Ctrl+V`.

The custom shortcut launches ScribeSpark with the selected text piped through standard input. This avoids placing selected text in process arguments.

## Requirements

- Ubuntu running Wayland.
- Python 3.10+.
- Ollama.
- Internet access only for installing dependencies and downloading the model.
- Suggested starting point: 16 GB RAM. Model performance depends on hardware.

## 1. Install system dependencies

From the project directory:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip wl-clipboard
```

Confirm Wayland:

```bash
echo "$XDG_SESSION_TYPE"
```

Expected output:

```text
wayland
```

## 2. Install Ollama and download a model

Install Ollama if it is not already installed:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Start/check the service:

```bash
sudo systemctl enable --now ollama
```

Download the default model:

```bash
ollama pull qwen3:4b
```

Check:

```bash
ollama list
curl http://localhost:11434/api/tags
```

If your computer has limited memory, try a smaller model supported by Ollama, then update `DEFAULT_MODEL` in `config.py`.

## 3. Install ScribeSpark

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Run the desktop application

```bash
./run.sh
```

Paste text into the Original text field, choose a writing mode, and click **Optimize**.

## 5. Configure the Ubuntu Wayland shortcut

ScribeSpark includes a selection launcher:

```text
scripts/optimize-selection.sh
```

Find the absolute project path:

```bash
realpath scripts/optimize-selection.sh
```

In Ubuntu GNOME:

1. Open **Settings → Keyboard**.
2. Open **View and Customize Shortcuts**.
3. Select **Custom Shortcuts**.
4. Add a shortcut:
   - Name: `ScribeSpark – Optimize selected text`
   - Command: the absolute path printed above
   - Shortcut: `Ctrl + Shift + O`

Now select text in an application and press `Ctrl+Shift+O`. ScribeSpark should open with the selected text loaded. It optimizes immediately when launched with a selection.

### How selection capture works

The launcher tries, in order:

1. Wayland primary selection (`wl-paste --primary --no-newline`).
2. Regular clipboard (`wl-paste --no-newline`).

If both are empty, it shows a desktop notification and exits. Primary selection support depends on the application and compositor. If a particular application does not expose selected text through the primary selection, copy the text with `Ctrl+C` and invoke the shortcut again.

## 6. Copy / replace the selected text

After optimization:

- **Copy optimized text** places the result on the Wayland clipboard.
- Return to the original application and press `Ctrl+V` to replace the selected text.
- **Copy & close** copies the result and closes ScribeSpark.

This manual paste step is intentional: standard Wayland does not provide unrestricted cross-application keystroke injection or window activation. ScribeSpark does not install privileged input drivers or request root access for synthetic keyboard input.

## 7. Project structure

```text
scribespark/
├── app.py
├── config.py
├── requirements.txt
├── run.sh
├── install.sh
├── .gitignore
├── LICENSE
├── README.md
├── core/
│   ├── __init__.py
│   ├── ai_engine.py
│   └── clipboard.py
├── desktop/
│   ├── __init__.py
│   ├── main_window.py
│   └── worker.py
└── scripts/
    └── optimize-selection.sh
```

## 8. Troubleshooting

### `wl-paste` is not found

```bash
sudo apt install wl-clipboard
```

### No selected text is detected

Check whether the selected text is exposed as a primary selection:

```bash
wl-paste --primary --no-newline
```

If it prints nothing, copy the text using `Ctrl+C`, then run the shortcut again. Some applications do not publish a primary selection.

### Ollama connection error

```bash
sudo systemctl status ollama
sudo systemctl restart ollama
ollama pull qwen3:4b
```

### Model is slow

Try a smaller model available in Ollama and change `DEFAULT_MODEL` in `config.py`. The first request may take longer while the model loads into memory.

## Privacy

- ScribeSpark sends prompts only to the local Ollama endpoint at `http://127.0.0.1:11434`.
- No OpenAI or ChatGPT integration exists in this project.
- No API keys, tokens, or credentials are required.
- Text is not persisted by ScribeSpark.
- The selection launcher pipes text through standard input rather than putting it in command-line arguments.

## Development

```bash
source .venv/bin/activate
python -m compileall app.py core desktop
```

## Publish to GitHub

Suggested repository:

`https://github.com/Hanvesh/scribespark`

Create an empty repository named `scribespark` under your GitHub account, then from this project directory:

```bash
git init
git add .
git commit -m "Initial ScribeSpark Wayland desktop assistant"
git branch -M main
git remote add origin https://github.com/Hanvesh/scribespark.git
git push -u origin main
```

Do not commit `.venv`, local model files, API keys, or personal settings. The included `.gitignore` excludes common local artifacts.
