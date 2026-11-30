#!/usr/bin/env sh
set -eu

VERSION="${1:-dev}"
OUT_DIR="${2:-dist/release}"
BIN_NAME="codex-changes"
TARGETS="darwin/arm64 darwin/amd64 linux/amd64 linux/arm64"

sha256_entries() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$@"
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$@"
  else
    printf 'error: sha256sum or shasum is required\n' >&2
    exit 1
  fi
}

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"

for target in $TARGETS; do
  os="${target%/*}"
  arch="${target#*/}"
  stage="${OUT_DIR}/stage_${os}_${arch}"
  archive="${BIN_NAME}_${os}_${arch}.tar.gz"

  mkdir -p "$stage"
  printf 'Building %s for %s/%s (%s)...\n' "$BIN_NAME" "$os" "$arch" "$VERSION"
  CGO_ENABLED=0 GOOS="$os" GOARCH="$arch" \
    go build -trimpath -ldflags "-s -w -X main.version=${VERSION}" \
    -o "${stage}/${BIN_NAME}" ./cmd/codex-changes

  cp LICENSE README.md "${stage}/"
  if [ -f README.zh-CN.md ]; then
    cp README.zh-CN.md "${stage}/"
  fi

  tar -czf "${OUT_DIR}/${archive}" -C "$stage" .
  rm -rf "$stage"
done

(
  cd "$OUT_DIR"
  sha256_entries ./*.tar.gz | sed 's|  \./|  |' > checksums.txt
)

printf 'Release artifacts ready in %s:\n' "$OUT_DIR"
ls -lh "$OUT_DIR"
