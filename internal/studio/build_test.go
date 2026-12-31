package studio

import (
	"archive/tar"
	"compress/gzip"
	"encoding/json"
	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/lipgloss"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func fixture(t *testing.T) Config {
	t.Helper()
	path, e := filepath.Abs("../..")
	if e != nil {
		t.Fatal(e)
	}
	c, e := NewConfig(path, t.TempDir(), "en")
	if e != nil {
		t.Fatal(e)
	}
	return c
}
func TestPlanProfilesAndNames(t *testing.T) {
	c := fixture(t)
	p := Plan{Version: "9.1", Profile: "nonfree", Target: "linux/amd64", Linkage: "shared", Jobs: 2}
	if e := c.Validate(p); e != nil {
		t.Fatal(e)
	}
	if p.BaseName() != "ffmpeg-9.1-linux-amd64-nonfree-shared" {
		t.Fatal(p.BaseName())
	}
	p.Name = "kastix-ffmpeg"
	if p.BaseName() != "kastix-ffmpeg" {
		t.Fatal(p.BaseName())
	}
	p.Name = "../bad"
	if c.Validate(p) == nil {
		t.Fatal("path traversal")
	}
	p.Name = ""
	p.Profile = "lgpl"
	if c.Validate(p) == nil {
		t.Fatal("unrequested profile accepted")
	}
	p.Profile = "full"
	p.Version = "8.0.4"
	if c.Validate(p) == nil {
		t.Fatal("unsupported Full version accepted")
	}
	p.Version = "9.1"
	p.Target = "windows/amd64"
	if c.Validate(p) == nil {
		t.Fatal("unimplemented target accepted")
	}
}
func TestDockerArgs(t *testing.T) {
	c := fixture(t)
	p := Plan{Version: "9.1", Profile: "nonfree", Target: "linux/amd64", Linkage: "shared", Jobs: 4, Name: "kastix-ffmpeg"}
	args := strings.Join(c.DockerArgs(p, "/tmp/export"), " ")
	for _, s := range []string{"--platform linux/amd64", "PROFILE=nonfree", "FFMPEG_VERSION=9.1", "--target export", "type=local,dest=/tmp/export"} {
		if !strings.Contains(args, s) {
			t.Error(s)
		}
	}
	if strings.Contains(strings.ToLower(args), "btbn") {
		t.Fatal("unexpected upstream dependency")
	}
}
func TestArchive(t *testing.T) {
	d := t.TempDir()
	src := filepath.Join(d, "src")
	os.Mkdir(src, 0755)
	os.WriteFile(filepath.Join(src, "manifest.json"), []byte(`{"status":"PASS"}`), 0644)
	out := filepath.Join(d, "result.tar.gz")
	if e := archiveDir(src, out); e != nil {
		t.Fatal(e)
	}
	f, _ := os.Open(out)
	defer f.Close()
	gz, e := gzip.NewReader(f)
	if e != nil {
		t.Fatal(e)
	}
	defer gz.Close()
	tr := tar.NewReader(gz)
	hdr, e := tr.Next()
	if e != nil || hdr.Name != "manifest.json" {
		t.Fatal(hdr, e)
	}
	bytes, _ := io.ReadAll(tr)
	var x map[string]string
	if json.Unmarshal(bytes, &x) != nil || x["status"] != "PASS" {
		t.Fatal(string(bytes))
	}
}
func TestInteractiveWizard(t *testing.T) {
	c := fixture(t)
	c.Lang = ""
	m := NewUI(c, false)
	send := func(k tea.KeyType) { m.Update(tea.KeyMsg{Type: k}) }
	send(tea.KeyEnter)
	if m.page != "menu" || m.cfg.Lang != "en" {
		t.Fatal(m.page)
	}
	send(tea.KeyEnter)
	send(tea.KeyEnter)
	send(tea.KeyEnter)
	send(tea.KeyEnter)
	if m.page != "profile" {
		t.Fatal(m.page)
	}
	if len(m.entries()) != 3 {
		t.Fatal("profile count")
	}
	send(tea.KeyDown)
	send(tea.KeyEnter)
	if m.plan.Profile != "nonfree" {
		t.Fatal(m.plan.Profile)
	}
	send(tea.KeyEnter)
	if m.page != "name" {
		t.Fatal(m.page)
	}
	m.input.SetValue("kastix-ffmpeg")
	send(tea.KeyEnter)
	send(tea.KeyEnter)
	if m.page != "confirm" || m.plan.Name != "kastix-ffmpeg" || m.plan.Debug {
		t.Fatal(m.plan)
	}
}
func TestResponsiveView(t *testing.T) {
	m := NewUI(fixture(t), false)
	m.checked = true
	m.status = Status{Ready: true, OS: "Ubuntu 26.04 LTS", Arch: "amd64", Disk: "100 GiB free", RAM: "16 GiB", Checks: []Check{{"Docker daemon", "OK"}, {"Docker Buildx", "OK"}}}
	for _, size := range [][2]int{{100, 32}, {80, 24}, {48, 18}, {120, 40}} {
		m.width, m.height = size[0], size[1]
		view := m.View()
		if lipgloss.Height(view) > m.height {
			t.Errorf("%dx%d: height %d", m.width, m.height, lipgloss.Height(view))
		}
		if lipgloss.Width(view) > m.width {
			t.Errorf("%dx%d: width %d", m.width, m.height, lipgloss.Width(view))
		}
		if !strings.Contains(view, "FF BUILD STUDIO") {
			t.Error("missing logo")
		}
	}
}
func TestRejectIncompleteExport(t *testing.T) {
	c := fixture(t)
	if c.validateAudit("full", []byte(`{"status":"PASS","features":[{"feature":"libx264","status":"verified"}]}`)) == nil {
		t.Fatal("incomplete audit accepted")
	}
}
