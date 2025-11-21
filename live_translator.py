import asyncio
import pyaudio
import sys
from google import genai
from google.genai import types
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# --- Configuration ---
# API Key setup (Ensure GOOGLE_API_KEY is set in your environment variables)
client = genai.Client(http_options={'api_version': 'v1alpha'})

# Model from your snippet
MODEL = "gemini-2.5-flash-native-audio-preview-09-2025"

# Audio formats
CHANNELS = 1
INPUT_RATE = 16000  # Gemini requires 16kHz input
OUTPUT_RATE = 24000 # Gemini returns 24kHz output
CHUNK_SIZE = 1024

# Define the languages for translation
LANG_A = "English"
LANG_B = "Spanish"

# System prompt to enforce the "Interpreter" behavior
SYSTEM_INSTRUCTION = f"""
You are a professional simultaneous interpreter. 
Your task is to listen to the audio stream and perform bidirectional translation in real-time.

1. If you hear {LANG_A}, translate it immediately into spoken {LANG_B}.
2. If you hear {LANG_B}, translate it immediately into spoken {LANG_A}.
3. Do not reply to the content of the conversation. Do not act as an assistant. 
4. If there is silence or background noise, remain silent.
5. Keep your tone professional and match the emotion of the speaker.
"""

config = {
    "response_modalities": ["AUDIO"],
    "system_instruction": SYSTEM_INSTRUCTION,
    "speech_config": {
        "voice_config": {
            "prebuilt_voice_config": {
                "voice_name": "Puck" # deep, clear voice good for translation
            }
        }
    },
    "input_audio_transcription": {},
    "output_audio_transcription": {}
}

class AudioLoop:
    def __init__(self):
        self.p = pyaudio.PyAudio()
        self.out_stream = None
        self.in_stream = None

    def start_streams(self):
        # Setup Microphone Stream (Input)
        self.in_stream = self.p.open(
            format=pyaudio.paInt16,
            channels=CHANNELS,
            rate=INPUT_RATE,
            input=True,
            frames_per_buffer=CHUNK_SIZE
        )

        # Setup Speaker Stream (Output)
        self.out_stream = self.p.open(
            format=pyaudio.paInt16,
            channels=CHANNELS,
            rate=OUTPUT_RATE,
            output=True
        )

    def close_streams(self):
        if self.in_stream:
            self.in_stream.stop_stream()
            self.in_stream.close()
        if self.out_stream:
            self.out_stream.stop_stream()
            self.out_stream.close()
        self.p.terminate()

async def send_audio(session, audio_loop):
    """Reads from Mic and sends to Gemini"""
    print(f"🎤 Listening... Speak {LANG_A} or {LANG_B}")
    try:
        while True:
            # Read raw bytes from microphone
            # exception_on_overflow=False prevents crash if CPU is busy
            if audio_loop.in_stream.is_active():
                data = audio_loop.in_stream.read(CHUNK_SIZE, exception_on_overflow=False)
                
                await session.send_realtime_input(
                    audio=types.Blob(data=data, mime_type="audio/pcm;rate=16000")
                )
            # Small sleep to yield control to the event loop
            await asyncio.sleep(0.001) 
    except asyncio.CancelledError:
        pass
    except Exception as e:
        print(f"Error sending audio: {e}")

async def receive_audio(session, audio_loop):
    """Receives from Gemini and plays to Speaker"""
    try:
        async for response in session.receive():
            # We expect raw PCM audio data
            if response.server_content:
                if response.server_content.model_turn:
                    parts = response.server_content.model_turn.parts
                    for p in parts:
                        if p.inline_data:
                            audio_loop.out_stream.write(p.inline_data.data)
                        if p.text:
                             print(f"Model thought: {p.text}")

                # Handle Transcriptions (Captions)
                if response.server_content.output_transcription:
                    print(f"\n🤖 Gemini: {response.server_content.output_transcription.text}")
                
                if response.server_content.input_transcription:
                    print(f"\n👤 You: {response.server_content.input_transcription.text}")

    except asyncio.CancelledError:
        pass
    except Exception as e:
        print(f"Error receiving audio: {e}")

async def main():
    audio_loop = AudioLoop()
    audio_loop.start_streams()

    print("--- Connecting to Gemini Live API ---")
    
    try:
        async with client.aio.live.connect(model=MODEL, config=config) as session:
            # Create tasks for bidirectional streaming
            send_task = asyncio.create_task(send_audio(session, audio_loop))
            receive_task = asyncio.create_task(receive_audio(session, audio_loop))

            # Keep running until user presses Ctrl+C
            await asyncio.gather(send_task, receive_task)

    except KeyboardInterrupt:
        print("\nStopping...")
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        audio_loop.close_streams()
        print("Disconnected.")

if __name__ == "__main__":
    # Fix for Windows specific asyncio loop policy if needed
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
