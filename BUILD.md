Building plugin.video.elementum for release:

```
export GITHUB_TOKEN=aaaaaaaaaaaaaaaaaaaaaaaaaaa # This is an access token from Github, only needed for the upload
export PATH=$HOME/go/bin:$PATH # Path to github-release

bash release.sh
```

`release.sh` downloads the binaries and `platform_detect`, runs the checks and builds all zip files. If the current commit has a tag, it also uploads them to the Github release. The description of the release is the section of its version in `whatsnew.txt`.
