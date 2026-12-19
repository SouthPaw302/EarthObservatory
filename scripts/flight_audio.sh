#!/usr/bin/env bash
# Run the authoritative GodRender audio specialist on one fixed public brief.
set -euo pipefail
PIN=794f891e87d560ffd22c67d5b6b879a8c5592407
root=$(pwd)
engine=$1
provider=$2
out=$3
[[ "$(git -C "$engine" rev-parse HEAD)" == "$PIN" ]]
[[ "$provider" == ace-step || "$provider" == qwen-tts ]]
cd "$engine"
export PYTHONPATH=. HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_DISABLE_TELEMETRY=1 OMP_NUM_THREADS=4
project=observatory-terrain-proof
export PROJECT="$project" PROVIDER="$provider"
dir=projects/$project
mkdir -p "$dir"
if [[ "$provider" == ace-step ]]; then
    cp "$root/media/terrain-flight/score.txt" "$dir/source.txt"
    sudo apt-get update -qq
    sudo apt-get install -y --no-install-recommends libopenblas-dev ffmpeg
    python -m pip install huggingface-hub==0.36.0 numpy==1.26.4
    ACE_REVISION=$(python -c 'from general.reusable.tools.specialist_contract import provider; print(provider("ace-step")["engine_revision"])')
    src="$RUNNER_TEMP/ace-cpu"
    git init "$src"
    git -C "$src" remote add origin https://github.com/ServeurpersoCom/acestep.cpp.git
    git -C "$src" fetch --depth=1 origin "$ACE_REVISION"
    git -C "$src" checkout --detach FETCH_HEAD
    [[ "$(git -C "$src" rev-parse HEAD)" == "$ACE_REVISION" ]]
    git -C "$src" submodule update --init --recursive
    cmake -S "$src" -B "$src/build" -DCMAKE_BUILD_TYPE=Release -DGGML_BLAS=ON -DGGML_BLAS_VENDOR=OpenBLAS -DGGML_CUDA=OFF -DGGML_VULKAN=OFF -DGGML_HIP=OFF -DGGML_SYCL=OFF
    cmake --build "$src/build" --config Release -j 4 --target ace-lm ace-synth
    export ACE_BIN="$src/build" ACE_REVISION
else
    cp "$root/media/terrain-flight/narration.txt" "$dir/source.txt"
    python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1 torchaudio==2.9.1
    python -m pip install qwen-tts==0.1.1 transformers==4.57.3 accelerate==1.12.0 soundfile==0.13.1
fi
python - <<'PY'
import json,os
from pathlib import Path
from general.reusable.tools.specialist_contract import JOB_SCHEMA,sha
project=os.environ["PROJECT"]
provider=os.environ["PROVIDER"]
folder=Path("projects")/project
src=folder/"source.txt"
settings={"bpm":64,"keyscale":"D minor"} if provider=="ace-step" else {"language":"English"}
(folder/"job.json").write_text(json.dumps({
    "schema":JOB_SCHEMA,"project_id":project,"provider":provider,
    "public_input_and_outputs_approved":True,"source":{"path":src.as_posix(),"sha256":sha(src)},**settings}))
PY
python scripts/run_audio_specialist.py --provider "$provider" --project "$project" --manifest "$dir/job.json" --request "$(python -c 'import uuid;print(uuid.uuid4().hex)')" --out "$out"
python - "$out" <<'PY'
import json,sys
from pathlib import Path
from general.reusable.tools.specialist_contract import verify_receipt
root=Path(sys.argv[1])
receipt=json.loads((root/"receipt.json").read_bytes())
verify_receipt(receipt,receipt,root)
PY
