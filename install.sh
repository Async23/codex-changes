#!/usr/bin/env sh
set -eu

REPO="${CODEX_CHANGES_REPO:-Async23/codex-changes}"
VERSION="${VERSION:-latest}"
INSTALL_DIR="${INSTALL_DIR:-$HOME/.local/bin}"
DOWNLOAD_BASE_URL="${CODEX_CHANGES_DOWNLOAD_BASE_URL:-}"
BIN_NAME="codex-changes"

die() {
  printf 'codex-changes install error: %s\n' "$*" >&2
  exit 1
}

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || die "missing required command: $1"
}

detect_os() {
  case "$(uname -s)" in
    Darwin) printf 'darwin' ;;
    Linux)  printf 'linux' ;;
    *)      die "unsupported OS: $(uname -s) (use 'go install github.com/${REPO}/cmd/codex-changes@latest' instead)" ;;
  esac
}

detect_arch() {
  case "$(uname -m)" in
    x86_64|amd64)  printf 'amd64' ;;
    arm64|aarch64) printf 'arm64' ;;
    *)             die "unsupported architecture: $(uname -m) (use 'go install github.com/${REPO}/cmd/codex-changes@latest' instead)" ;;
  esac
}

download() {
  url="$1"
  dest="$2"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL --retry 3 --retry-delay 1 -o "$dest" "$url"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$dest" "$url"
  else
    die "missing required downloader: curl or wget"
  fi
}

sha256_file() {
  file="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$file" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$file" | awk '{print $1}'
  else
    die "missing required checksum tool: sha256sum or shasum"
  fi
}

main() {
  need_cmd tar
  os="$(detect_os)"
  arch="$(detect_arch)"
  archive="${BIN_NAME}_${os}_${arch}.tar.gz"

  if [ -n "$DOWNLOAD_BASE_URL" ]; then
    base_url="${DOWNLOAD_BASE_URL%/}"
  elif [ "$VERSION" = "latest" ]; then
    base_url="https://github.com/${REPO}/releases/latest/download"
  else
    case "$VERSION" in
      v*) tag="$VERSION" ;;
      *)  tag="v${VERSION}" ;;
    esac
    base_url="https://github.com/${REPO}/releases/download/${tag}"
  fi

  tmpdir="$(mktemp -d "${TMPDIR:-/tmp}/codex-changes-install.XXXXXX")"
  trap 'rm -rf "$tmpdir"' EXIT INT TERM

  archive_path="${tmpdir}/${archive}"
  checksums_path="${tmpdir}/checksums.txt"

  printf 'Downloading %s (%s/%s)...\n' "$BIN_NAME" "$os" "$arch"
  download "${base_url}/${archive}" "$archive_path"
  download "${base_url}/checksums.txt" "$checksums_path"

  expected="$(awk -v target="$archive" '$2 == target || $2 == ("*" target) { print $1; exit }' "$checksums_path")"
  [ -n "$expected" ] || die "checksum entry not found for ${archive} in checksums.txt"

  actual="$(sha256_file "$archive_path")"
  [ "$actual" = "$expected" ] || die "SHA-256 mismatch for ${archive}: expected ${expected}, got ${actual}"
  printf 'Verified SHA-256: %s\n' "$actual"

  tar -xzf "$archive_path" -C "$tmpdir"
  [ -f "${tmpdir}/${BIN_NAME}" ] || die "archive did not contain ${BIN_NAME}"

  mkdir -p "$INSTALL_DIR"
  staged="${INSTALL_DIR}/.${BIN_NAME}.tmp.$$"
  cp "${tmpdir}/${BIN_NAME}" "$staged"
  chmod 755 "$staged"
  mv -f "$staged" "${INSTALL_DIR}/${BIN_NAME}"

  installed="${INSTALL_DIR}/${BIN_NAME}"
  printf 'Installed %s to %s\n' "$("$installed" --version 2>/dev/null || printf '%s' "$BIN_NAME")" "$installed"

  case ":${PATH:-}:" in
    *":${INSTALL_DIR}:"*) ;;
    *)
      printf '\nNote: %s is not in your PATH. Add it to your shell profile:\n' "$INSTALL_DIR"
      printf '  export PATH="%s:$PATH"\n' "$INSTALL_DIR"
      ;;
  esac

  printf '\nTry it without Codex installed:\n  %s --demo\n' "$BIN_NAME"
}

main "$@"
