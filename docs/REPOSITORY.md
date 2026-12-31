# Publishing the repository

The project is ready to import into a new Git repository. Its alpha status and pending real-build qualification should remain visible until tested.

~~~bash
cd FFBuild-Studio
git init -b main
git add .
git commit -m "Initial FFBuild Studio alpha"
~~~

Create an empty repository under your chosen GitHub account, for example **7byteDev/ffbuild-studio**. No such repository is assumed to exist yet.

~~~bash
# Substitute the real URL of the newly created repository.
git remote add origin https://github.com/7byteDev/ffbuild-studio.git
git push -u origin main
~~~

Suggested project description:

> Multilingual, Docker-powered FFmpeg build orchestrator based on BtbN with strict library and hardware validation, Linux/Windows build matrices, custom artifact labels and reproducible build evidence.

Suggested topics: ffmpeg, ffmpeg-builds, docker, bash, streaming, transcoding, nvenc, qsv, amf, onevpl, cross-compilation.

Review the selected MIT license, repository name, developer attribution and alpha release notes before public publication. The code receives no ownership claim over FFmpeg/BtbN or external dependencies. The bundled CI uses mock checks only; do not create a production binary release until real build qualification is complete.
