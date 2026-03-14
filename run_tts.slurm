#!/bin/bash
#SBATCH --job-name=kokoro_tts
#SBATCH --output=logs/tts_%j.out
#SBATCH --error=logs/tts_%j.err
#SBATCH --partition=gpu-roded
#SBATCH --gres=gpu:1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:30:00

# 1. Check if user provided a file path
if [ -z "$1" ]; then
  echo "Error: No input file provided."
  echo "Usage: sbatch run_tts.slurm /path/to/file.pdf"
  exit 1
fi

INPUT_FILE="$1"

# 2. Create logs directory
mkdir -p logs

# 3. Go to TTS project directory (MOVED UP)
# We must do this BEFORE activating the local environment
cd /home/bnet/hillelch/TTS-model || exit

# 4. Activate the uv Environment (CHANGED)
# This replaces "conda activate"
source .venv/bin/activate

echo "Job ID: $SLURM_JOB_ID"
echo "Node: $SLURMD_NODENAME"
echo "Date: $(date)"

# --- Configuration ---
VOICE="af_heart"
CUSTOM_LOG="logs/inference_${SLURM_JOB_ID}.out"

echo "=========================================================="
echo "Starting Kokoro TTS Inference on GPU"
echo "Input: $INPUT_FILE"
echo "Voice: $VOICE"
echo "Python: $(which python)"
echo "=========================================================="

# Run python script
# We pass "$INPUT_FILE" (which is $1) directly to Python
python -u tts_kokoro.py "$INPUT_FILE" --voice "$VOICE" | tee "$CUSTOM_LOG"

if [ ${PIPESTATUS[0]} -ne 0 ]; then
    echo "TTS Inference FAILED. Exiting."
    exit 1
fi

echo "=========================================================="
echo "Pipeline Finished Successfully at $(date)"
echo "=========================================================="