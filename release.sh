#!/bin/bash

set -eo pipefail
set -x

TAG=$(git describe --tags)

# git checkout master

# Get latest Elementum binaries, from the elementum build next to this one if it has them, to save the download
BINARIES=https://github.com/elgatito/elementum-binaries
LOCAL=../elementum/binaries
if [[ $(git ls-remote $BINARIES refs/heads/master | cut -f1) == $(git -C $LOCAL rev-parse HEAD) ]]
then
	git -C $LOCAL archive HEAD | tar -x -C resources/bin
else
	wget -nv -O- $BINARIES/archive/master.tar.gz | tar -xz --strip-components=1 -C resources/bin
fi

sudo -S true

# Install Python dependencies
pip3 install -r requirements.txt

# Run linting
python3 -m flake8
./scripts/xgettext.sh

# Get platform_detect library
make deps

# Compile zip artifacts
make
make zipfiles

# Run artifact uploads if we are on the tag
if [[ $TAG != *-* ]]
then
	make upload
fi
