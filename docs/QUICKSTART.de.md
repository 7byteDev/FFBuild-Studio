# Schnellstart

~~~bash
chmod +x install.sh ffbuild
./install.sh
~~~

Sprache: Englisch (Standard), Deutsch oder Türkisch. Installiere bei Bedarf die erkannten Pakete. Docker-Daemon und Buildx werden überprüft. Im Menü kannst du Version (ab 8.0), Zielbetriebssystem, Architektur, Build-Profil, Static/Shared und optional einen individuellen Namen auswählen.

~~~bash
./ffbuild --lang de sync
./ffbuild --lang de versions
./ffbuild --lang de audit --version 8.1 --profile full
./ffbuild --lang de --yes build --version 8.1 --profile full --name medusa-ffmpeg
~~~

Ohne --name bleiben die originalen BtbN-Archivnamen erhalten. Die Version im Beispiel muss im konkreten Upstream verfügbar sein.

**Alpha-Status:** Alle 47 Full-Zusatzbibliotheken und die Hardware-Anforderungen sind verbindlich im Audit hinterlegt. Fehlende BtbN-Rezepte werden als offene Arbeit ausgewiesen. Eine real kompilierte Full-Matrix wurde noch nicht qualifiziert. Siehe [CAPABILITIES.md](CAPABILITIES.md), [OVERLAYS.md](OVERLAYS.md), [ROADMAP.md](ROADMAP.md).
