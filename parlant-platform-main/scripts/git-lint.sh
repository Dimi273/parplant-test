#!/bin/bash

msgfile="$1"

if [ -z "$msgfile" ]; then
  echo "No commit message file supplied"
  exit 1
fi

gitlint --config .gitlint --extra-path scripts/commit_rules.py --msg-filename "$msgfile"
