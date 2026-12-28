#!/bin/sh
# Explicit bounded official producer downloads to scratch only; no credentials/paid inference.
set -eu
D="${LABSCOPE_MODEL_DIR:-/tmp/labscope-model}"; R=/tmp/labscope-runtime; W=/tmp/labscope-wheels
mkdir -p "$D" "$R" "$W"
BASE=https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/12fd25f77366fa6b3b4b768ec3050bf629380bac
curl -fL --max-time 100 --max-filesize 140000000 -o "$D/model_int8.onnx" "$BASE/onnx/model_int8.onnx"
for f in tokenizer.json config.json tokenizer_config.json; do curl -fsSL --max-time 20 --max-filesize 3000000 -o "$D/$f" "$BASE/$f"; done
(cd "$D"; sha256sum -c <<'EOF'
a7c33f9ef85d06734cc9d1f943f7e2ba57c77e769df727f4d3e217d9f672b0cc  model_int8.onnx
8eb740e8bbe4cff95ea7b4588d17a2432deb16e8075bc5828ff7ba9be94d982a  config.json
9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c  tokenizer.json
4ec77d44f62efeb38d7e044a1db318f6a939438425312dfa333b8382dbad98df  tokenizer_config.json
EOF
)
ORT=onnxruntime-1.23.2-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl
TOK=tokenizers-0.22.2-cp39-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
curl -fsSL --max-time 25 --max-filesize 30000000 -o "$W/$ORT" "https://files.pythonhosted.org/packages/ef/88/9cc25d2bafe6bc0d4d3c1db3ade98196d5b355c0b273e6a5dc09c5d5d0d5/$ORT"
curl -fsSL --max-time 25 --max-filesize 6000000 -o "$W/$TOK" "https://files.pythonhosted.org/packages/2e/76/932be4b50ef6ccedf9d3c6639b056a967a86258c6d9200643f01269211ca/$TOK"
(cd "$W"; sha256sum -c <<'EOF'
0f9b4ae77f8e3c9bee50c27bc1beede83f786fe1d52e99ac85aa8d65a01e9b77  onnxruntime-1.23.2-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl
369cc9fc8cc10cb24143873a0d95438bb8ee257bb80c71989e3ee290e8d72c67  tokenizers-0.22.2-cp39-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
EOF
)
python -m pip install --no-deps --no-index --target "$R" "$W/$ORT" "$W/$TOK"
