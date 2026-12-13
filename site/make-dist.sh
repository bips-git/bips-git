#!/bin/sh
# Build the folder to upload to Cloudflare Pages: only the files the site serves,
# plus _headers (security + privacy headers Cloudflare sends with every page).
# Usage: ./make-dist.sh   -> ~/Projects/portfolio-dist (replaced each time)
set -eu
src=$(cd "$(dirname "$0")" && pwd)
out="$HOME/Projects/portfolio-dist"
rm -rf "$out"
mkdir -p "$out"
cp "$src/index.html" "$src/style.css" "$src/app.js" "$src/favicon.svg" "$out/"
cp -r "$src/art" "$src/fonts" "$out/"
# keep only what the page uses from art/ (the *-light.svg variants are for the GitHub README)
rm -f "$out"/art/*-light.svg "$out"/art/*.png
cat > "$out/_headers" <<'EOF'
/*
  Content-Security-Policy: default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
  Strict-Transport-Security: max-age=31536000
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: no-referrer
  Cross-Origin-Opener-Policy: same-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), browsing-topics=(), interest-cohort=()

/fonts/*
  Cache-Control: public, max-age=31536000, immutable
EOF
echo "Built $out:"
(cd "$out" && find . -type f | sort)
