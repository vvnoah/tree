# Write a bash script check-site.sh that checks every fcad page answers HTTP 200 on live (https://vvnoah.github.io/fcad/), stage (.../fcad/stage/) and dev (.../fcad/dev/). Take the page folders from the PAGES list in nav.js. Print one line per page per branch, and exit 1 if any page fails.

lang: bash
files: nav.js
