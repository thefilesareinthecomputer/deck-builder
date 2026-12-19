#!/bin/bash
# Probe PowerPoint for Mac automation for deck-builder (spec section 9.2).
# Usage: ./probe_powerpoint.sh path/to/deck.pptx
# Unverified against current PowerPoint; that's what this is for. Report what it prints.
set -euo pipefail

[[ $# == 1 && -f "$1" ]] || { echo "Usage: $0 path/to/example.pptx" >&2; exit 2; }
for tool in pdfinfo pdffonts; do
  command -v "$tool" >/dev/null || { echo "FAIL: install poppler for $tool" >&2; exit 2; }
done
DECK="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
APP="/Applications/Microsoft PowerPoint.app"
BOX="${PROBE_DIR:-$(cd "$(dirname "$0")/.." && pwd)/tasks/powerpoint/probe}"

[ -d "$APP" ] || { echo "FAIL: PowerPoint not found at $APP"; exit 2; }
if ! mkdir -p "$BOX" || ! RUN=$(cd "$BOX" && mktemp -d "$PWD/run.XXXXXX"); then
  echo "FAIL: cannot stage in $BOX. Set PROBE_DIR to a writable folder PowerPoint can open." >&2
  exit 1
fi
BOX="$RUN"
cp "$DECK" "$BOX/probe.pptx"

WAS_RUNNING=$(osascript -e 'application "Microsoft PowerPoint" is running')
echo "PowerPoint already running: $WAS_RUNNING"

START=$(date +%s)
set +e
OUT=$(osascript - "$BOX/probe.pptx" "$BOX/probe.pdf" "$WAS_RUNNING" <<'APPLESCRIPT' 2>&1
on run argv
	set deckPath to item 1 of argv
	set pdfPath to item 2 of argv
	set wasRunning to item 3 of argv
	tell application "Microsoft PowerPoint"
		open (POSIX file deckPath)
		set pres to active presentation
		set n to count of slides of pres
		save pres in ((POSIX file pdfPath) as text) as save as PDF
		close pres saving no
		if wasRunning is "false" then quit
	end tell
	return "slides=" & n
end run
APPLESCRIPT
)
RC=$?
set -e
echo "osascript exit=$RC elapsed=$(( $(date +%s) - START ))s"
echo "$OUT"

case "$OUT" in
  *-1743*) echo "FAIL: Automation permission denied. System Settings > Privacy & Security > Automation, allow this terminal to control Microsoft PowerPoint." ;;
esac

[[ "$RC" == 0 && -s "$BOX/probe.pdf" ]] || {
  echo "FAIL: export failed. Check the PowerPoint messages above and any open dialog." >&2
  exit 1
}
echo "PDF written: $BOX/probe.pdf"
PAGES=$(pdfinfo "$BOX/probe.pdf" | awk '/^Pages:/ {print $2}')
[[ "$PAGES" =~ ^[1-9][0-9]*$ && "$OUT" == "slides=$PAGES" ]] || {
  echo "FAIL: PDF pages=$PAGES, PowerPoint reported $OUT. Inspect the exported slides." >&2
  exit 1
}
echo "Pages: $PAGES"
pdffonts "$BOX/probe.pdf"
echo "Confirm the original slide count, absence of dialogs and final application state."
