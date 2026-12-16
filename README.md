# Chat Studio
An independent chat demo with streaming replies, a sidebar for multiple conversations, and Markdown export. This public Streamlit edition uses the OpenAI Responses API and does not use a shared API key. It is not ChatGPT.

## Run
Install requirements.txt, then run python -m streamlit run app.py. In the app, enter your own OpenAI API key in the masked sidebar field and choose a model your key can access. API charges are separate from ChatGPT subscriptions.

## Data handling
The key is provided to the app server in the current browser session and used to call the OpenAI API. Prompts and relevant conversation context are sent to OpenAI; API storage is disabled in the request. The app writes neither conversations nor keys to its own files or database. Download or delete a chat from the interface. Do not enter confidential data or keys into deployments you do not trust. Use a restricted project key where appropriate.
