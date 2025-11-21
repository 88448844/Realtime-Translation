# Real-time Bidirectional Translator

This project implements a real-time bidirectional translator using the Gemini Live API.

## Prerequisites

- Python 3.10+
- A Google Cloud Project with the Gemini API enabled
- An API Key

## Setup

1.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
    *Note: If `pyaudio` fails to install, you may need to install it from a wheel or install PortAudio.*

2.  **Environment Variables:**
    The `.env` file is already configured with your API key.
    ```
    GOOGLE_API_KEY=...
    ```

## Running the Translator

1.  **Connect Headphones:**
    **CRITICAL:** You MUST wear headphones. If you use speakers, the microphone will pick up the translation and create a feedback loop.

2.  **Run the Script:**
    ```bash
    python live_translator.py
    ```

3.  **Speak:**
    - Speak in **English**, and it will translate to **Spanish**.
    - Speak in **Spanish**, and it will translate to **English**.

## Troubleshooting

- **Audio Issues:** Ensure your default microphone and speakers are correctly set in your OS settings.
- **API Errors:** Check your API key and internet connection.
- **Latency:** This script runs locally for best performance.
