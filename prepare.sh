set -eu
python3 align.py "$1" model.gguf > offsets.txt
sha256sum "$1" model.gguf > input.txt
