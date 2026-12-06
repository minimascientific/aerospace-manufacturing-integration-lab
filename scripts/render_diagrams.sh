#!/usr/bin/env bash
# Render every Mermaid diagram in the docs to SVG under build/diagrams/, failing on any error.
# Needs Node.js 18+. First run downloads @mermaid-js/mermaid-cli and a headless browser.
#   ./scripts/render_diagrams.sh
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/diagrams
rm -rf "$out" && mkdir -p "$out"
python3 - "$out" <<'PY'
import pathlib, sys
out = pathlib.Path(sys.argv[1])
for md in sorted(pathlib.Path(".").rglob("*.md")):
    if any(p in {".git", "node_modules", "build"} for p in md.parts):
        continue
    lines, n, i = md.read_text(encoding="utf-8").splitlines(), 0, 0
    while i < len(lines):
        if lines[i].strip() == "```mermaid":
            j = i + 1
            while lines[j].strip() != "```":
                j += 1
            n += 1
            name = "_".join(md.with_suffix("").parts) + f"_{n:02d}.mmd"
            (out / name).write_text("\n".join(lines[i + 1:j]) + "\n", encoding="utf-8")
            i = j
        i += 1
PY
count=0
for f in "$out"/*.mmd; do
  npx --yes @mermaid-js/mermaid-cli@11 -q -i "$f" -o "${f%.mmd}.svg" ${PUPPETEER_CONFIG:+-p "$PUPPETEER_CONFIG"}
  count=$((count + 1))
done
echo "OK: rendered $count diagrams to $out"
