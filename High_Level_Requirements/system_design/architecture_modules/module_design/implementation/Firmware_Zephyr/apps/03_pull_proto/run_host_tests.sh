#!/bin/sh
# SGC host unit tests - the founding suite (store flash layout arithmetic).
# Tries a local gcc first; falls back to a gcc:13 docker container.
# NOTE: the docker branch needs the repo path to be valid ON THE DOCKER HOST
# (on the OpenClaw gateway use the /var/lib/openclaw/workspace lane instead).
# Exit code 0 = all green. CI (sgc-tests.yml) runs this on every push.
set -e
cd "$(dirname "$0")"
mkdir -p build
if command -v gcc >/dev/null 2>&1; then
    echo "== local gcc =="
    gcc -Wall -Wextra -Werror -Isrc tests/test_layout.c -o build/test_layout
    ./build/test_layout
else
    echo "== docker gcc:13 =="
    APP_DIR="$(pwd)"
    docker run --rm -v "$APP_DIR":/w -w /w gcc:13         sh -c "gcc -Wall -Wextra -Werror -Isrc tests/test_layout.c -o /tmp/tl && /tmp/tl"
fi
