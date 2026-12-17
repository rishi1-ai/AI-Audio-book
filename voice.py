import asyncio
import edge_tts
import os

# --- SPYDER FIX ---
# This patches the event loop to allow nested execution in IDEs
import nest_asyncio
nest_asyncio.apply()
# ------------------

VOICES_TO_TEST = [
    "en-US-GuyNeural",      # Male, Professional
    "en-US-JennyNeural",    # Female, Soft
    "en-GB-SoniaNeural",    # British, Formal
    "hi-IN-SwaraNeural"     # Hindi, Natural
]

TEXT_SAMPLE = "Hello! This is a test to see if I am the right voice for your audiobook. Listening to books should be a pleasant experience."

async def generate_samples():
    print("Generating voice samples...")
    
    for voice in VOICES_TO_TEST:
        output_file = f"sample_{voice}.mp3"
        print(f"Creating {output_file}...", end=" ")
        
        try:
            communicate = edge_tts.Communicate(TEXT_SAMPLE, voice)
            await communicate.save(output_file)
            
            # Check if file was actually written
            if os.path.exists(output_file):
                size = os.path.getsize(output_file)
                if size > 0:
                    print(f"Success! ({size} bytes)")
                else:
                    print("Failed (0 bytes).")
            else:
                print("Failed (File not found).")
                
        except Exception as e:
            print(f"\nError generating {voice}: {e}")
        
    print("\nDone! Check your folder.")

if __name__ == "__main__":
    # With nest_asyncio applied, we can just use run() safely everywhere
    asyncio.run(generate_samples())
