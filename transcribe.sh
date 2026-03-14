#!/bin/bash

# 1. Check if the user provided an argument
if [ -z "$1" ]; then
    echo "❌ Error: No file path provided."
    echo "Usage: ./submit_tts.sh <path_to_file>"
    exit 1
fi

INPUT_PATH="$1"

# 2. Check if the file actually exists on the filesystem
if [ ! -f "$INPUT_PATH" ]; then
    echo "❌ Error: File not found at: $INPUT_PATH"
    echo "   Please check the spelling or path."
    exit 1
fi

# 3. Convert to Absolute Path
# This is crucial because the compute node might interpret relative paths differently
ABS_PATH=$(realpath "$INPUT_PATH")

# 4. Submit the job
echo "✅ File found: $ABS_PATH"
echo "🚀 Submitting to Slurm..."

# We pass the ABSOLUTE path to the Slurm script
JOB_ID=$(sbatch run_tts.slurm "$ABS_PATH" | awk '{print $4}')

echo "🎉 Job submitted! ID: $JOB_ID"
echo "   To monitor: squeue -j $JOB_ID"