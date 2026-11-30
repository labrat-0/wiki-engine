#!/usr/bin/env bash
# Start the Wiki Engine: watches raw/ and builds the wiki as files arrive. Ctrl+C to stop.
cd "$(dirname "$0")" && exec python3 wiki.py watch
