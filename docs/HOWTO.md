# Build how-to

1. Run ./install.sh or ./ffbuild.
2. Choose English (default), Deutsch or Türkçe.
3. Review real system checks; repair prerequisites if needed.
4. Choose New FFmpeg Build.
5. Select 9.1 for Full or Full + NonFree; older locked releases offered for Essentials.
6. Select Linux, AMD64. Other targets are planned and disabled in this alpha.
7. Choose one of the three profiles.
8. Shared (default) or Static libav (only FFmpeg library linkage).
9. Optional custom build name (press Enter for default name). Enter kastix-ffmpeg to produce kastix-ffmpeg.tar.gz.
10. Keep debug symbols? No is default.
11. Review the build plan; choose Yes to start. The TUI temporarily returns to the real terminal so Docker's actual progress is visible.
12. Review result and history. PASS means compile-time capability checks and CPU smoke test passed, not physical GPU tests.

```bash
./ffbuild --workspace /srv/ffmpeg-builds plan --version 9.1 --profile nonfree --name kastix-ffmpeg
./ffbuild --workspace /srv/ffmpeg-builds build --version 9.1 --profile nonfree --name kastix-ffmpeg --jobs 4 --yes
```

## Source updates

Release/source locks are explicit. Obtain releases from https://ffmpeg.org/releases/, verify publication/signature, compute SHA-256, inspect the actual configure flags and update config/releases.json. For source integrations, resolve official release and commit, download archive, compute SHA-256, review instructions, update config/source-lock.json. Run a real Docker qualification before publishing. No automatic source-updater is implemented in this alpha.

## Cache

BuildKit caches completed layers and checksum-verified source archives. A failed build is not resumed at an arbitrary compiler instruction, but reruns reuse completed steps and downloads. Logs and artifact paths remain in session directories. Inspect Docker cache from the menu or docker system df.
