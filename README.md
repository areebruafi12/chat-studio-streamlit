# Chat Studio
An independent Streamlit chat demo with streamed replies, separate conversations for each provider, and Markdown export. Conversation history lasts only for the browser session. It is not ChatGPT.

## Chat on the hosted app
Choose **Ollama · Cloud** and enter your own Ollama Cloud API key, or choose **OpenAI** and enter your own OpenAI API key. The app sends prompts and context to the selected provider. The app does not write conversations or API keys to its own files or database. Usage and model availability depend on your account. Do not enter API keys in messages, commits, or deployments you do not trust.

- [Ollama Cloud API authentication](https://docs.ollama.com/api/authentication)
- [Ollama Cloud model library](https://ollama.com/search?c=cloud)

## Chat locally with Ollama
Install and run Ollama, then open PowerShell in this folder and run:

    ollama pull qwen2.5:3b
    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 -- --local

Choose **Ollama · Local** and a locally installed model. No API key is required. The public Streamlit host cannot reach your laptop's Ollama server. The local flag is intentionally off for the public deployment.

## Streamlit deploy
Deploy app.py from the repo root. No shared key or secret is needed.
