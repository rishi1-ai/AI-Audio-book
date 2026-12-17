import pdfplumber
import subprocess
import os

# --- CONFIGURATION (EDIT THESE) ---
pdf_path = r'E:\\pdf\\Chanakya Neeti - PDF.pdf'
output_audio_name = "Chanakya_Neeti_Audiobook.mp3"
voice_id = "hi-IN-SwaraNeural"  # The Indian accent you selected

# YOUR MARGINS (From the visual debugger step)
# If you didn't check, 50 is a safe default, but checking is better.
top_margin = 60
bottom_margin = 60

def create_audiobook():
    # 1. SETUP PATHS
    temp_text_file = "temp_book_content.txt"
    
    # 2. EXTRACT TEXT
    print(f"Step 1: Extracting text from {pdf_path}...")
    full_text = ""
    
    try:
        with pdfplumber.open(pdf_path) as pdf:
            total_pages = len(pdf.pages)
            print(f"Found {total_pages} pages. Processing...")
            
            for i, page in enumerate(pdf.pages):
                # Progress indicator
                if i % 10 == 0: print(f"  - Reading page {i+1}...", end='\r')
                
                # Crop logic
                width = page.width
                height = page.height
                crop_box = (0, top_margin, width, height - bottom_margin)
                
                try:
                    cropped = page.crop(crop_box)
                    text = cropped.extract_text()
                    if text:
                        # Clean up hyphenated words at end of lines (optional improvement)
                        text = text.replace('-\n', '') 
                        full_text += text + "\n\n"
                except:
                    continue
                    
    except Exception as e:
        print(f"\nError reading PDF: {e}")
        return

    print(f"\nExtraction complete. Saving text to {temp_text_file}...")
    
    # 3. SAVE TEXT TO FILE (Required for the CLI tool)
    with open(temp_text_file, "w", encoding="utf-8") as f:
        f.write(full_text)
        
    # 4. GENERATE AUDIO (Using System Command)
    print("Step 2: Sending text to AI Voice Engine (this may take time)...")
    
    # We use --file to read from the text file directly. 
    # This avoids command line length limits on Windows.
    command = f'edge-tts --file "{temp_text_file}" --write-media "{output_audio_name}" --voice "{voice_id}"'
    
    try:
        # Run the command and wait for it to finish
        subprocess.run(command, shell=True, check=True)
        print("\n------------------------------------------------")
        print(f"SUCCESS! Audiobook saved as: {output_audio_name}")
        print("------------------------------------------------")
        
        # Cleanup: Delete the temp text file to keep folder clean
        if os.path.exists(temp_text_file):
            os.remove(temp_text_file)
            
    except subprocess.CalledProcessError:
        print("Error: The voice engine failed. Check your internet connection.")

if __name__ == "__main__":
    create_audiobook()