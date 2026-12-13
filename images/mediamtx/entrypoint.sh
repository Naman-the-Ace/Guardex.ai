#!/bin/sh
# Substitute ${VARS} from the environment into the config template, then start.
set -e
if [ -f /mediamtx.yml.in ]; then
  envsubst < /mediamtx.yml.in > /mediamtx.runtime.yml
  exec /mediamtx /mediamtx.runtime.yml
fi
exec /mediamtx "$@"
