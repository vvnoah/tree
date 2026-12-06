#!/bin/bash

# List of pages to check
PAGES=("birdhouse/" "woordbord/" "woordzoeker/" "roodkapje/" "design/" "mausebunker/" "peukenneuker/")

# Function to check HTTP status
check_status() {
  local url=$1
  local branch=$2
  local status=$(curl -s -o /dev/null -w "%{http_code}" "$url")
  if [ "$status" -eq 200 ]; then
    echo "$url ($branch) is up"
  else
    echo "$url ($branch) is down with status $status"
    exit 1
  fi
}

# Check each page on live, stage, and dev branches
for page in "${PAGES[@]}"; do
  check_status "https://vvnoah.github.io/fcad/$page" "live"
  check_status "https://vvnoah.github.io/fcad/stage/$page" "stage"
  check_status "https://vvnoah.github.io/fcad/dev/$page" "dev"
done
