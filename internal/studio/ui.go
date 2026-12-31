package studio

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"

	"github.com/charmbracelet/bubbles/textinput"
	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/lipgloss"
)

type entry struct {
	title, detail string
	disabled      bool
}
type statusMsg Status
type actionDone struct {
	err      error
	repaired bool
}
type model struct {
	cfg            Config
	plan           Plan
	page           string
	selected       int
	width, height  int
	languageOnly   bool
	chosenLanguage string
	status         Status
	checked        bool
	input          textinput.Model
	note           string
	detail         string
}

func NewUI(c Config, only bool) *model {
	i := textinput.New()
	i.Placeholder = ""
	i.CharLimit = 64
	i.Width = 40
	i.Prompt = "> "
	m := &model{cfg: c, plan: Plan{Target: "linux/amd64", Profile: "full", Linkage: "shared", Jobs: DefaultJobs()}, page: "lang", width: 100, height: 32, input: i, languageOnly: only}
	if c.Lang != "" && !only {
		m.page = "menu"
	}
	return m
}
func (m *model) Language() string { return m.chosenLanguage }
func (m *model) t(en, de, tr string) string {
	switch m.cfg.Lang {
	case "de":
		return de
	case "tr":
		return tr
	}
	return en
}
func (m *model) Init() tea.Cmd {
	if m.languageOnly {
		return nil
	}
	return func() tea.Msg { return statusMsg(Doctor(m.cfg)) }
}
func (m *model) goPage(page string, selected int) {
	m.page = page
	m.selected = selected
	m.note = ""
	if page == "name" {
		m.input.SetValue(m.plan.Name)
		m.input.Focus()
	} else {
		m.input.Blur()
	}
}
func (m *model) heading() string {
	switch m.page {
	case "lang":
		return "Select language / Sprache wählen / Dil seçin"
	case "menu":
		return m.t("MAIN MENU", "HAUPTMENÜ", "ANA MENÜ")
	case "preset":
		return m.t("BUILD PRESETS", "BUILD-VORLAGEN", "DERLEME ŞABLONLARI")
	case "version":
		return m.t("01  FFmpeg version", "01  FFmpeg-Version", "01  FFmpeg sürümü")
	case "os":
		return m.t("02  Target operating system", "02  Zielbetriebssystem", "02  Hedef işletim sistemi")
	case "arch":
		return m.t("03  Target architecture", "03  Zielarchitektur", "03  Hedef mimari")
	case "profile":
		return m.t("04  Build profile", "04  Build-Profil", "04  Derleme profili")
	case "link":
		return m.t("05  Linkage", "05  Link-Modus", "05  Bağlama türü")
	case "name":
		return m.t("Optional custom build name (press Enter for default name)", "Optionaler Build-Name (Enter für Standardnamen)", "İsteğe bağlı özel ad (varsayılan ad için Enter)")
	case "debug":
		return m.t("Keep debug symbols?", "Debug-Symbole behalten?", "Hata ayıklama sembolleri korunsun mu?")
	case "confirm":
		return m.t("BUILD PLAN", "BUILD-PLAN", "DERLEME PLANI")
	case "doctor":
		return m.t("SYSTEM CHECK & REPAIR", "SYSTEMPRÜFUNG & REPARATUR", "SİSTEM KONTROLÜ VE ONARIM")
	case "history":
		return m.t("BUILD HISTORY & ARTIFACTS", "BUILD-VERLAUF & ARTEFAKTE", "DERLEME GEÇMİŞİ VE ÇIKTILAR")
	case "cache":
		return m.t("CACHE & WORKSPACE", "CACHE & ARBEITSBEREICH", "ÖNBELLEK VE ÇALIŞMA ALANI")
	case "sources":
		return m.t("LIBRARY SOURCES", "BIBLIOTHEKSQUELLEN", "KÜTÜPHANE KAYNAKLARI")
	case "done":
		return m.t("BUILD RESULT", "BUILD-ERGEBNIS", "DERLEME SONUCU")
	}
	return ""
}
func (m *model) entries() []entry {
	l := func(a, b, c, d, e, f string) entry { return entry{m.t(a, b, c), m.t(d, e, f), false} }
	switch m.page {
	case "lang":
		return []entry{{"English (Default)", "", false}, {"Deutsch", "", false}, {"Türkçe", "", false}}
	case "menu":
		return []entry{
			l("New FFmpeg Build", "Neuer FFmpeg-Build", "Yeni FFmpeg derlemesi", "Start interactive build wizard", "Interaktiven Build-Assistenten starten", "Etkileşimli derleme sihirbazını başlat"),
			l("System Check & Repair", "Systemprüfung & Reparatur", "Sistem kontrolü ve onarım", "Verify Docker and repair prerequisites", "Docker prüfen und Voraussetzungen reparieren", "Docker ve gereksinimleri doğrula"),
			l("Build Presets", "Build-Vorlagen", "Derleme şablonları", "Load a streaming configuration", "Streaming-Konfiguration laden", "Yayın yapılandırması yükle"),
			l("Build History & Artifacts", "Build-Verlauf & Artefakte", "Derleme geçmişi ve çıktılar", "Inspect recorded builds", "Erfasste Builds anzeigen", "Kayıtlı derlemeleri incele"),
			l("Cache & Workspace", "Cache & Arbeitsbereich", "Önbellek ve çalışma alanı", "View workspace and Docker cache", "Arbeitsbereich und Docker-Cache anzeigen", "Çalışma alanı ve Docker önbelleğini görüntüle"),
			l("Library Sources", "Bibliotheksquellen", "Kütüphane kaynakları", "Inspect pinned upstream sources", "Verifizierte Upstream-Quellen anzeigen", "Sabitlenmiş kaynakları incele"),
			l("Change language", "Sprache ändern", "Dili değiştir", "", "", ""),
			l("Exit", "Beenden", "Çıkış", "", "", "")}
	case "version":
		var es []entry
		for i, v := range m.cfg.Versions() {
			desc := m.t("SHA-256 locked release", "SHA-256-verifizierter Release", "SHA-256 sabitlenmiş sürüm")
			if i == 0 {
				desc = m.t("Latest locked source candidate", "Neuester verifizierter Quellcode-Kandidat", "En yeni doğrulanmış kaynak adayı")
			}
			es = append(es, entry{v, desc, false})
		}
		return es
	case "os":
		return []entry{{"Linux", m.t("Available in this alpha", "In dieser Alpha verfügbar", "Bu alfada mevcut"), false}, {"Windows", m.t("Planned – not yet implemented", "Geplant – noch nicht implementiert", "Planlandı – henüz uygulanmadı"), true}, {"Multi OS", m.t("Planned – cross-toolchains required", "Geplant – Cross-Toolchains erforderlich", "Planlandı – çapraz araç zinciri gerekli"), true}}
	case "arch":
		return []entry{{"AMD64 (x86_64)", "Linux AMD64", false}, {"ARM64 (AArch64)", m.t("Planned – architecture qualification required", "Geplant – Architekturtests erforderlich", "Planlandı – mimari doğrulama gerekli"), true}}
	case "profile", "preset":
		return []entry{
			l("Essentials", "Essentials", "Essentials", "Standard streaming libraries + GPU", "Standard-Streamingbibliotheken + GPU", "Standart yayın kütüphaneleri + GPU"),
			l("Full", "Full", "Full", "Essentials + all 47 requested libraries + GPU", "Essentials + alle 47 geforderten Bibliotheken + GPU", "Essentials + istenen 47 kütüphane + GPU"),
			l("Full + NonFree", "Full + NonFree", "Full + NonFree", "Full + FDK-AAC, xHE-AAC, MPEG-H + GPU", "Full + FDK-AAC, xHE-AAC, MPEG-H + GPU", "Full + FDK-AAC, xHE-AAC, MPEG-H + GPU")}
	case "link":
		return []entry{{"Shared", m.t("Shared FFmpeg & external libraries", "Dynamische FFmpeg- und externe Bibliotheken", "Paylaşımlı FFmpeg ve harici kütüphaneler"), false}, {"Static libav", m.t("FFmpeg libs static; external libs dynamic", "FFmpeg statisch, externe Bibliotheken dynamisch", "FFmpeg statik, harici kütüphaneler dinamik"), false}}
	case "debug", "confirm":
		return []entry{{m.t("No (Default)", "Nein (Standard)", "Hayır (Varsayılan)"), "", false}, {m.t("Yes", "Ja", "Evet"), "", false}}
	}
	return nil
}
func (m *model) back() tea.Cmd {
	switch m.page {
	case "lang":
		if m.languageOnly {
			return tea.Quit
		}
		if m.cfg.Lang != "" {
			m.goPage("menu", 0)
		} else {
			return tea.Quit
		}
	case "menu":
		return tea.Quit
	case "version", "preset", "doctor", "history", "cache", "sources", "done":
		m.goPage("menu", 0)
	case "os":
		m.goPage("version", 0)
	case "arch":
		m.goPage("os", 0)
	case "profile":
		m.goPage("arch", 0)
	case "link":
		m.goPage("profile", 1)
	case "name":
		m.goPage("link", 0)
	case "debug":
		m.goPage("name", 0)
	case "confirm":
		m.goPage("debug", 0)
	}
	return nil
}
func (m *model) accept() tea.Cmd {
	entries := m.entries()
	if len(entries) > 0 && m.selected < len(entries) && entries[m.selected].disabled {
		m.note = m.t("Not implemented in this release.", "In dieser Version noch nicht implementiert.", "Bu sürümde henüz uygulanmadı.")
		return nil
	}
	switch m.page {
	case "lang":
		m.cfg.Lang = []string{"en", "de", "tr"}[m.selected]
		m.chosenLanguage = m.cfg.Lang
		if m.languageOnly {
			return tea.Quit
		}
		m.goPage("menu", 0)
	case "menu":
		switch m.selected {
		case 0:
			m.plan = Plan{Target: "linux/amd64", Profile: "full", Linkage: "shared", Jobs: DefaultJobs()}
			m.goPage("version", 0)
		case 1:
			m.goPage("doctor", 0)
			return func() tea.Msg { return statusMsg(Doctor(m.cfg)) }
		case 2:
			m.goPage("preset", 1)
		case 3:
			m.detail = m.cfg.History()
			m.goPage("history", 0)
		case 4:
			m.detail = m.cfg.Workspace + "\n" + m.t("Press C to show Docker cache usage.", "C: Docker-Cache anzeigen.", "C: Docker önbellek kullanımını göster.")
			m.goPage("cache", 0)
		case 5:
			m.detail = m.t("The recipe catalog is in config/libraries.json.\nOfficial source URLs, release commits and SHA-256 hashes:\nconfig/source-lock.json\nVerified feature policy: config/policy.json.", "Rezeptkatalog: config/libraries.json\nOffizielle Quellen, Release-Commits und SHA-256: config/source-lock.json\nAnforderungen: config/policy.json", "Tarif kataloğu: config/libraries.json\nResmî kaynaklar, sürüm commit'leri ve SHA-256: config/source-lock.json\nGereksinimler: config/policy.json")
			m.goPage("sources", 0)
		case 6:
			m.goPage("lang", 0)
		case 7:
			return tea.Quit
		}
	case "preset":
		m.plan = Plan{Target: "linux/amd64", Profile: []string{"essentials", "full", "nonfree"}[m.selected], Linkage: "shared", Jobs: DefaultJobs()}
		m.goPage("version", 0)
	case "version":
		m.plan.Version = m.cfg.Versions()[m.selected]
		m.goPage("os", 0)
	case "os":
		m.goPage("arch", 0)
	case "arch":
		n := 1
		if m.plan.Profile == "essentials" {
			n = 0
		} else if m.plan.Profile == "nonfree" {
			n = 2
		}
		m.goPage("profile", n)
	case "profile":
		m.plan.Profile = []string{"essentials", "full", "nonfree"}[m.selected]
		if reason := m.cfg.Releases[m.plan.Version].Profiles[m.plan.Profile]; reason != "" && reason != "supported-flags" {
			m.note = reason
			return nil
		}
		m.goPage("link", 0)
	case "link":
		m.plan.Linkage = []string{"shared", "static-libav"}[m.selected]
		m.goPage("name", 0)
		return textinput.Blink
	case "name":
		if !ValidName(m.input.Value()) {
			m.note = m.t("Invalid name (max 64 ASCII characters).", "Ungültiger Name (max. 64 ASCII-Zeichen).", "Geçersiz ad (en fazla 64 ASCII karakter).")
			return nil
		}
		m.plan.Name = m.input.Value()
		m.goPage("debug", 0)
	case "debug":
		m.plan.Debug = m.selected == 1
		m.goPage("confirm", 0)
	case "confirm":
		if m.selected == 0 {
			m.goPage("menu", 0)
			return nil
		}
		if m.checked && !m.status.Ready {
			m.note = m.t("System check failed. Open System Check & Repair.", "Systemprüfung fehlgeschlagen. Bitte Systemprüfung & Reparatur öffnen.", "Sistem kontrolü başarısız. Sistem kontrolü ve onarımı açın.")
			return nil
		}
		if err := m.cfg.Validate(m.plan); err != nil {
			m.note = err.Error()
			return nil
		}
		binary, _ := os.Executable()
		args := []string{"--root", m.cfg.Root, "--workspace", m.cfg.Workspace, "--lang", m.cfg.Lang, "build", "--version", m.plan.Version, "--profile", m.plan.Profile, "--target", m.plan.Target, "--linkage", m.plan.Linkage, "--jobs", fmt.Sprint(m.plan.Jobs), "--yes"}
		if m.plan.Name != "" {
			args = append(args, "--name", m.plan.Name)
		}
		if m.plan.Debug {
			args = append(args, "--debug")
		}
		return tea.ExecProcess(exec.Command(binary, args...), func(err error) tea.Msg { return actionDone{err: err} })
	case "doctor", "history", "cache", "sources", "done":
		m.goPage("menu", 0)
	}
	return nil
}
func (m *model) Update(msg tea.Msg) (tea.Model, tea.Cmd) {
	switch v := msg.(type) {
	case tea.WindowSizeMsg:
		m.width = v.Width
		m.height = v.Height
		return m, nil
	case statusMsg:
		m.status = Status(v)
		m.checked = true
		return m, nil
	case actionDone:
		if v.repaired {
			m.goPage("doctor", 0)
			if v.err != nil {
				m.note = v.err.Error()
			}
			return m, func() tea.Msg { return statusMsg(Doctor(m.cfg)) }
		}
		m.goPage("done", 0)
		if v.err != nil {
			m.detail = m.t("Build FAILED. See the build log and session history.", "Build FEHLGESCHLAGEN. Build-Log und Verlauf prüfen.", "Derleme BAŞARISIZ. Günlüğü ve geçmişi kontrol edin.") + "\n" + v.err.Error()
		} else {
			m.detail = m.t("Build PASS. Compile-time checks passed; GPU runtime not tested.", "Build PASS. Kompilierprüfung bestanden; GPU-Laufzeit nicht getestet.", "Derleme PASS. Derleme doğrulandı; GPU çalışma zamanı test edilmedi.")
		}
		m.detail += "\n\n" + m.cfg.Workspace
		return m, nil
	case tea.KeyMsg:
		if v.String() == "ctrl+c" {
			return m, tea.Quit
		}
		if v.String() == "esc" {
			return m, m.back()
		}
		if m.page == "name" {
			if v.String() == "enter" {
				return m, m.accept()
			}
			var cmd tea.Cmd
			m.input, cmd = m.input.Update(v)
			return m, cmd
		}
		if m.page == "doctor" && v.String() == "r" {
			return m, tea.ExecProcess(exec.Command("bash", filepath.Join(m.cfg.Root, "install.sh"), "--lang", m.cfg.Lang, "--no-launch"), func(e error) tea.Msg { return actionDone{err: e, repaired: true} })
		}
		if m.page == "cache" && v.String() == "c" {
			return m, tea.ExecProcess(exec.Command("docker", "system", "df"), func(e error) tea.Msg { return actionDone{err: e, repaired: true} })
		}
		es := m.entries()
		switch v.String() {
		case "up", "k":
			if m.selected > 0 {
				m.selected--
			}
			return m, nil
		case "down", "j":
			if m.selected+1 < len(es) {
				m.selected++
			}
			return m, nil
		case "enter":
			return m, m.accept()
		default:
			if len(v.String()) == 1 && v.String()[0] >= '1' && v.String()[0] <= '9' {
				n := int(v.String()[0] - '1')
				if n < len(es) {
					m.selected = n
					return m, m.accept()
				}
			}
		}
	}
	if m.page == "name" {
		var c tea.Cmd
		m.input, c = m.input.Update(msg)
		return m, c
	}
	return m, nil
}

var cyan = lipgloss.Color("#56DCE4")
var white = lipgloss.Color("#E4EEF5")
var grey = lipgloss.Color("#92A8B5")
var green = lipgloss.Color("#74D99A")
var red = lipgloss.Color("#F27788")
var amber = lipgloss.Color("#EBCB8B")

func styled(c lipgloss.Color, s string) string { return lipgloss.NewStyle().Foreground(c).Render(s) }
func clip(s string, w int) string {
	if w < 1 {
		return ""
	}
	if lipgloss.Width(s) <= w {
		return s
	}
	var b strings.Builder
	for _, r := range s {
		if lipgloss.Width(b.String()+string(r)+"…") > w {
			break
		}
		b.WriteRune(r)
	}
	return b.String() + "…"
}
func pad(s string, w int) string {
	s = clip(s, w)
	return s + strings.Repeat(" ", max(0, w-lipgloss.Width(s)))
}
func (m *model) sidebar(w, h int) string {
	var b []string
	b = append(b, styled(grey, "SYSTEM CHECK"))
	if !m.checked {
		b = append(b, styled(amber, "Checking host…"))
	} else {
		for _, x := range m.status.Checks {
			c := green
			if x.Status == "FAIL" {
				c = red
			} else if x.Status != "OK" {
				c = amber
			}
			b = append(b, styled(white, pad(x.Label, w-lipgloss.Width(x.Status)-1))+" "+styled(c, x.Status))
		}
		b = append(b, "", styled(grey, "Build host"), styled(white, clip(m.status.OS, w)), styled(grey, "Architecture"), styled(white, m.status.Arch), styled(grey, "Disk / RAM"), styled(white, clip(m.status.Disk, w)), styled(white, clip(m.status.RAM, w)))
	}
	if h > 0 && len(b) > h {
		b = b[:h]
	}
	return strings.Join(b, "\n")
}
func (m *model) View() string {
	w := max(24, m.width-2)
	h := max(10, m.height)
	compact := h < 27 || w < 68
	logo := []string{"███████╗███████╗", "██╔════╝██╔════╝", "█████╗  █████╗", "██╔══╝  ██╔══╝", "██║     ██║", "╚═╝     ╚═╝"}
	var header string
	if compact {
		header = styled(cyan, "██ FF") + "  " + styled(white, "FF BUILD STUDIO") + "  " + styled(grey, Version)
		header += "\n" + styled(grey, clip("7byte.dev · Independent Docker Build Engine", w))
	} else {
		copy := styled(white, "FF BUILD STUDIO") + "\n" + styled(grey, "Independent FFmpeg Docker Build Engine") + "\n" + styled(grey, "7byte.dev / interactive CLI") + "\n" + styled(grey, Version)
		header = lipgloss.JoinHorizontal(lipgloss.Top, styled(cyan, strings.Join(logo, "\n")), "   ", copy)
	}
	status := styled(amber, "● CHECKING")
	if m.checked {
		if m.status.Ready {
			status = styled(green, "● READY")
		} else {
			status = styled(red, "● CHECK REQUIRED")
		}
		status += "  " + styled(grey, clip(m.status.OS+"  /  "+m.status.Arch, w-22))
	}
	if m.languageOnly {
		status = styled(grey, "7byte.dev · setup")
	}
	rule := styled(lipgloss.Color("#30434B"), strings.Repeat("─", w))
	title := styled(cyan, clip(m.heading(), w))
	footer := styled(grey, clip(m.t("↑ ↓ Navigate · Enter Select · Esc Back · Ctrl+C Quit", "↑ ↓ Navigieren · Enter Auswahl · Esc Zurück · Ctrl+C Ende", "↑ ↓ Gezin · Enter Seç · Esc Geri · Ctrl+C Çık"), w))
	header = header + "\n" + rule + "\n" + status + "\n\n"
	available := max(3, h-lipgloss.Height(header)-5)
	side := m.page == "menu" && w >= 85 && available >= 8
	leftW := w
	if side {
		leftW = w - 32
	}
	var body string
	es := m.entries()
	if m.page == "name" {
		m.input.Width = max(10, min(45, w-5))
		body = m.input.View() + "\n" + styled(grey, m.t("Leave empty to use the standard filename.", "Leer lassen für Standarddateinamen.", "Varsayılan dosya adı için boş bırakın."))
	} else if len(es) > 0 {
		prefix := ""
		if m.page == "confirm" {
			prefix = styled(grey, clip(m.plan.Summary(), leftW)) + "\n" + styled(grey, clip("GPU: required where supported · strict audit", leftW)) + "\n" + m.t("Start build?", "Build starten?", "Derlemeyi başlat?") + "\n"
			available -= 4
		}
		rowH := 2
		if !compact && m.page == "menu" {
			rowH = 3
		}
		visible := max(1, available/rowH)
		start := 0
		if m.selected >= visible {
			start = m.selected - visible + 1
		}
		end := min(len(es), start+visible)
		var rows []string
		for i := start; i < end; i++ {
			e := es[i]
			label := fmt.Sprintf("[%d]  %s", i+1, e.title)
			color := white
			if e.disabled {
				color = grey
			}
			line := pad(label, leftW-2)
			details := pad("     "+e.detail, leftW-2)
			if i == m.selected {
				state := " ✓"
				if e.disabled {
					state = " ×"
				}
				line = pad(label, leftW-4) + state
				st := lipgloss.NewStyle().Foreground(cyan).Background(lipgloss.Color("#17343F")).Bold(true)
				sub := lipgloss.NewStyle().Foreground(grey).Background(lipgloss.Color("#17343F"))
				rows = append(rows, st.Render(line)+"\n"+sub.Render(details))
			} else {
				rows = append(rows, styled(color, line)+"\n"+styled(grey, details))
			}
			if rowH == 3 {
				rows = append(rows, "")
			}
		}
		body = prefix + strings.Join(rows, "\n")
	} else if m.page == "doctor" {
		body = m.sidebar(w, min(available-1, 18)) + "\n" + styled(grey, m.t("R Repair prerequisites · Enter Back", "R Voraussetzungen reparieren · Enter Zurück", "R Gereksinimleri onar · Enter Geri"))
	} else {
		lines := strings.Split(m.detail, "\n")
		if len(lines) > available {
			lines = lines[:available]
		}
		for i := range lines {
			lines[i] = clip(lines[i], w)
		}
		body = strings.Join(lines, "\n")
	}
	if side {
		line := styled(lipgloss.Color("#30434B"), strings.TrimSuffix(strings.Repeat("│\n", max(available, 1)), "\n"))
		body = lipgloss.JoinHorizontal(lipgloss.Top, lipgloss.NewStyle().Width(leftW).Render(body), " ", line, "  ", m.sidebar(28, available))
	}
	note := ""
	if m.note != "" {
		note = "\n" + styled(amber, clip(m.note, w))
	}
	return header + title + "\n\n" + body + note + "\n" + rule + "\n" + footer
}
