#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
pkg_dir=$(mktemp -d)
trap 'rm -rf "$pkg_dir"' EXIT
cd "$pkg_dir"
# npm pack verifies the registry integrity; only browser distribution files are used.
archive=$(npm pack --cache "$pkg_dir/cache" --ignore-scripts --silent @huggingface/transformers@3.5.2)
tar -xzf "$archive"
cd - >/dev/null
node scripts/build_guide_model.mjs "$pkg_dir/package/dist"
