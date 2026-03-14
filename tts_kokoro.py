#!/usr/bin/env python3
"""
Kokoro-82M Local TTS Inference Script
Updated directories: Inputs from ./files, Outputs to ./audios
"""

import argparse
import subprocess
import os
import time
import sys
import warnings
from pathlib import Path
import shutil

# --- HARDCODED DIRECTORIES ---
# Adjust base path if script is moved, currently assumes script is in TTS-model
BASE_DIR = Path("/home/bnet/hillelch/TTS-model")
INPUT_DIR_DEFAULT = BASE_DIR / "files"
OUTPUT_DIR_DEFAULT = BASE_DIR / "audios"

# --- CRITICAL FIX: Link espeakng-loader ---
try:
    import espeakng_loader
    os.environ["PHONEMIZER_ESPEAK_LIBRARY"] = espeakng_loader.get_library_path()
except ImportError:
    print("Warning: espeakng-loader not found. Please run: pip install espeakng-loader")

# Suppress warnings
warnings.filterwarnings("ignore")

try:
    import soundfile as sf
    import torch
    import numpy as np
    from kokoro import KPipeline
except ImportError as e:
    print(f"Critical Error: Missing dependency. {e}")
    sys.exit(1)

# Monkey-patch shutil.rmtree to ignore errors during cleanup
original_rmtree = shutil.rmtree
def safe_rmtree(path, ignore_errors=False, onerror=None):
    try:
        original_rmtree(path, ignore_errors=True, onerror=None)
    except OSError:
        pass 
shutil.rmtree = safe_rmtree

def extract_text(file_path):
    """Extracts text from .txt or .pdf files."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")

    text = ""
    if path.suffix.lower() == '.pdf':
        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
        except ImportError:
            print("Error: 'pypdf' is required for PDF processing.")
            sys.exit(1)
        except Exception as e:
            print(f"Error reading PDF: {e}")
            sys.exit(1)
    else:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                text = f.read()
        except UnicodeDecodeError:
            with open(path, 'r', encoding='latin-1') as f:
                text = f.read()

    lines = [line.strip() for line in text.split('\n')]
    cleaned_text = ' '.join([l for l in lines if l])
    
    if not cleaned_text:
        print("Warning: No text extracted from file.")
        sys.exit(1)
        
    return cleaned_text
def main():
    parser = argparse.ArgumentParser(description="Local TTS using Kokoro-82M")
    parser.add_argument("filename", help="Filename (e.g., paper.pdf) inside 'files/' folder, or full path")
    parser.add_argument("--lang", default="a", help="Language code (default: 'a')")
    parser.add_argument("--voice", default="af_heart", help="Voice ID (default: 'af_heart')")
    
    args = parser.parse_args()

    # --- 1. RESOLVE INPUT PATH ---
    input_candidate = Path(args.filename)
    if input_candidate.exists():
        input_path = input_candidate
    else:
        input_path = INPUT_DIR_DEFAULT / args.filename
    
    if not input_path.exists():
        print(f"Error: Input file not found at: {input_path}")
        print(f"       Checked full path and: {INPUT_DIR_DEFAULT}")
        sys.exit(1)

    # --- 2. PREPARE OUTPUT PATH ---
    OUTPUT_DIR_DEFAULT.mkdir(parents=True, exist_ok=True)
    output_filename = input_path.stem + ".wav"
    output_path = OUTPUT_DIR_DEFAULT / output_filename

    # --- 3. PROCESS ---
    print(f"Input:  {input_path}")
    print(f"Output: {output_path}")
    
    try:
        text = extract_text(input_path)
    except Exception as e:
        print(f"Error extracting text: {e}")
        sys.exit(1)
        
    print(f"Extracted {len(text)} characters.")

    print("Initializing Kokoro pipeline...")
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"Device: {device}")
    
    try:
        pipeline = KPipeline(lang_code=args.lang, device=device) 
    except Exception as e:
        print(f"Error initializing pipeline: {e}")
        sys.exit(1)

    print(f"Generating audio using voice '{args.voice}'...")
    
    # --- TIMING START ---
    start_time = time.time()
    
    audio_segments = []
    # Note: 'split_pattern' helps handle long texts by splitting on newlines
    generator = pipeline(text, voice=args.voice, speed=1, split_pattern=r'\n+')
    
    for i, (gs, ps, audio) in enumerate(generator):
        if audio is not None:
            audio_segments.append(audio)
            print(f"  Processed segment {i+1}...", end='\r')
            
    print("\nGeneration complete.")
    
    if not audio_segments:
        print("Error: No audio generated.")
        sys.exit(1)

    final_audio = np.concatenate(audio_segments)
    
    # --- FIX IS HERE: Stop the clock before calculating duration ---
    end_time = time.time()
    duration = end_time - start_time

    sf.write(output_path, final_audio, 24000)
    
    print(f"Success! Audio saved to: {output_path}")
    print(f"Processing time: {duration:.2f} seconds")

    # Open the audio file automatically
    print(f"Opening audio file...")
    subprocess.Popen(["xdg-open", str(output_path)])
    
if __name__ == "__main__":
    main()