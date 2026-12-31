#!/bin/bash
# Prints the changes of a version from whatsnew.txt as Markdown, for the GitHub release: scripts/release_notes.sh 0.1.125

set -eo pipefail

cd "$(dirname "$0")/.."

# A heading has one version or a range: 0.1.125, 0.1.110-0.1.111, 0.1.79-82
sed -E 's/\[\/?(B|I|COLOR)( [^]]*)?\]//g' whatsnew.txt | awk -v version="${1#v}" '
	/^v?[0-9]+\.[0-9]+\.[0-9]+(-[0-9.]+)? - / {
		sub(/^v/, "")
		split($1, range, "-")
		split(version, v, ".")
		split(range[1], first, ".")
		last = range[2] ? range[2] : range[1]
		sub(/.*\./, "", last)
		found = v[1] == first[1] && v[2] == first[2] && v[3] >= first[3] + 0 && v[3] <= last + 0
	}
	found && sub(/^ +- /, "- ") { print; printed = 1 }
	END {
		if (!printed) {
			print "No changes of " version " in whatsnew.txt" > "/dev/stderr"
			exit 1
		}
	}
'
