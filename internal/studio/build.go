package studio

import (
	"archive/tar"
	"compress/gzip"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"syscall"
	"time"
)

const Version = "0.2.0-alpha"

type Release struct {
	URL      string            `json:"url"`
	SHA256   string            `json:"sha256"`
	Profiles map[string]string `json:"profiles"`
}
type Plan struct {
	Version, Profile, Target, Linkage, Name string
	Debug                                   bool
	Jobs                                    int
}
type Config struct {
	Root, Workspace, Lang string
	Releases              map[string]Release
}
type Check struct{ Label, Status string }
type Status struct {
	OS, Arch, Disk, RAM string
	Checks              []Check
	Ready               bool
}

func NewConfig(root, work, lang string) (Config, error) {
	if root == "" {
		root = os.Getenv("FFBUILD_ROOT")
	}
	if root == "" {
		exe, _ := os.Executable()
		root = filepath.Dir(filepath.Dir(exe))
	}
	root, err := filepath.Abs(root)
	if err != nil {
		return Config{}, err
	}
	if work == "" {
		work = os.Getenv("FFBUILD_WORKSPACE")
	}
	if work == "" {
		home, err := os.UserHomeDir()
		if err != nil {
			return Config{}, err
		}
		work = filepath.Join(home, ".local", "share", "ffbuild-studio-independent")
	}
	work, err = filepath.Abs(work)
	if err != nil {
		return Config{}, err
	}
	c := Config{Root: root, Workspace: work, Lang: lang}
	data, err := os.ReadFile(filepath.Join(root, "config", "releases.json"))
	if err != nil {
		return c, err
	}
	if err = json.Unmarshal(data, &c.Releases); err != nil {
		return c, err
	}
	if len(c.Releases) == 0 {
		return c, errors.New("no locked releases")
	}
	return c, nil
}
func (c Config) Versions() []string {
	var versions []string
	for k := range c.Releases {
		versions = append(versions, k)
	}
	parse := func(s string) [3]int {
		var a [3]int
		for i, v := range strings.Split(s, ".") {
			if i < 3 {
				a[i], _ = strconv.Atoi(v)
			}
		}
		return a
	}
	sort.Slice(versions, func(i, j int) bool {
		a, b := parse(versions[i]), parse(versions[j])
		for k := 0; k < 3; k++ {
			if a[k] != b[k] {
				return a[k] > b[k]
			}
		}
		return false
	})
	return versions
}

var validName = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`)

func ValidName(s string) bool {
	return s == "" || (validName.MatchString(s) && !strings.Contains(s, ".."))
}
func (c Config) Validate(p Plan) error {
	release, ok := c.Releases[p.Version]
	if !ok {
		return errors.New("version is not in the SHA-256 locked release catalog")
	}
	if p.Target != "linux/amd64" {
		return errors.New("this alpha implements Linux AMD64 only; other targets are not yet qualified")
	}
	if p.Profile != "essentials" && p.Profile != "full" && p.Profile != "nonfree" {
		return errors.New("profile must be essentials, full or nonfree")
	}
	if reason := release.Profiles[p.Profile]; reason != "" && reason != "supported-flags" {
		return errors.New(reason)
	}
	if p.Linkage != "shared" && p.Linkage != "static-libav" {
		return errors.New("linkage must be shared or static-libav")
	}
	if !ValidName(p.Name) {
		return errors.New("invalid build name: ASCII letters, digits, '.', '_' or '-' only (max 64)")
	}
	if p.Jobs < 1 || p.Jobs > 128 {
		return errors.New("jobs must be between 1 and 128")
	}
	return nil
}
func DefaultJobs() int {
	n := runtime.NumCPU()
	if n > 8 {
		return 8
	}
	if n < 1 {
		return 1
	}
	return n
}
func (p Plan) BaseName() string {
	if p.Name != "" {
		return p.Name
	}
	return fmt.Sprintf("ffmpeg-%s-linux-amd64-%s-%s", p.Version, p.Profile, p.Linkage)
}
func cmdOK(args ...string) bool {
	ctx, cancel := context.WithTimeout(context.Background(), 7*time.Second)
	defer cancel()
	return exec.CommandContext(ctx, args[0], args[1:]...).Run() == nil
}
func Doctor(c Config) Status {
	s := Status{OS: runtime.GOOS, Arch: runtime.GOARCH, Disk: "unknown", RAM: "unknown", Ready: true}
	if data, err := os.ReadFile("/etc/os-release"); err == nil {
		for _, line := range strings.Split(string(data), "\n") {
			if strings.HasPrefix(line, "PRETTY_NAME=") {
				s.OS = strings.Trim(strings.TrimPrefix(line, "PRETTY_NAME="), "\"")
				break
			}
		}
	}
	if data, err := os.ReadFile("/proc/meminfo"); err == nil {
		for _, line := range strings.Split(string(data), "\n") {
			if strings.HasPrefix(line, "MemTotal:") {
				fields := strings.Fields(line)
				if len(fields) > 1 {
					n, _ := strconv.ParseFloat(fields[1], 64)
					s.RAM = fmt.Sprintf("%.1f GiB", n/1048576)
				}
				break
			}
		}
	}
	dir := c.Workspace
	for {
		if _, err := os.Stat(dir); err == nil {
			break
		}
		next := filepath.Dir(dir)
		if next == dir {
			break
		}
		dir = next
	}
	var stat syscall.Statfs_t
	if syscall.Statfs(dir, &stat) == nil {
		s.Disk = fmt.Sprintf("%.1f GiB free", float64(stat.Bavail)*float64(stat.Bsize)/(1<<30))
	}
	add := func(label string, good bool) {
		v := "OK"
		if !good {
			v = "FAIL"
			s.Ready = false
		}
		s.Checks = append(s.Checks, Check{label, v})
	}
	add("Linux host", runtime.GOOS == "linux")
	_, err := exec.LookPath("docker")
	add("Docker CLI", err == nil)
	if err == nil {
		add("Docker daemon", cmdOK("docker", "info", "--format", "{{.ServerVersion}}"))
		add("Docker Buildx", cmdOK("docker", "buildx", "version"))
	} else {
		add("Docker daemon", false)
		add("Docker Buildx", false)
	}
	add("Build context", fileExists(filepath.Join(c.Root, "Dockerfile")))
	add("Release catalog", len(c.Releases) > 0)
	s.Checks = append(s.Checks, Check{"Registry / sources", "NOT TESTED"})
	return s
}
func fileExists(p string) bool { f, e := os.Stat(p); return e == nil && !f.IsDir() }

func (c Config) DockerArgs(p Plan, dest string) []string {
	debug := "0"
	if p.Debug {
		debug = "1"
	}
	return []string{"buildx", "build", "--platform", p.Target, "--progress=plain", "--target", "export",
		"--build-arg", "FFMPEG_VERSION=" + p.Version, "--build-arg", "PROFILE=" + p.Profile,
		"--build-arg", "BUILD_JOBS=" + strconv.Itoa(p.Jobs), "--build-arg", "DEBUG=" + debug,
		"--build-arg", "LINKAGE=" + p.Linkage, "--output", "type=local,dest=" + dest, "--file", filepath.Join(c.Root, "Dockerfile"), c.Root}
}
func (c Config) Build(ctx context.Context, p Plan, out io.Writer) error {
	if err := c.Validate(p); err != nil {
		return err
	}
	if !Doctor(c).Ready {
		return errors.New("system check failed; run ./install.sh")
	}
	if err := os.MkdirAll(filepath.Join(c.Workspace, "builds"), 0755); err != nil {
		return err
	}
	session, err := os.MkdirTemp(filepath.Join(c.Workspace, "builds"), p.BaseName()+"-"+time.Now().UTC().Format("20060102T150405Z")+"-")
	if err != nil {
		return err
	}
	log, err := os.Create(filepath.Join(session, "build.log"))
	if err != nil {
		return err
	}
	defer log.Close()
	writer := io.MultiWriter(out, log)
	fmt.Fprintf(writer, "Session: %s\n%s\n", session, p.Summary())
	record := func(status, detail string) {
		data, _ := json.MarshalIndent(map[string]any{"status": status, "detail": detail, "plan": p, "time": time.Now().UTC()}, "", "  ")
		_ = os.WriteFile(filepath.Join(session, "session.json"), data, 0644)
	}
	fail := func(e error) error {
		record("FAIL", e.Error())
		fmt.Fprintf(writer, "FAIL: %v\nLog: %s\n", e, log.Name())
		return e
	}
	record("BUILDING", "")
	dest := filepath.Join(session, "export")
	if strings.ContainsAny(dest, ",\n\r") {
		return fail(errors.New("workspace path cannot contain comma or newline (Buildx local exporter syntax)"))
	}
	cmd := exec.CommandContext(ctx, "docker", c.DockerArgs(p, dest)...)
	cmd.Stdout = writer
	cmd.Stderr = writer
	if err = cmd.Run(); err != nil {
		return fail(fmt.Errorf("Docker build did not finish: %w", err))
	}
	var manifest struct{ Status, Version, Profile, Target, Linkage string }
	data, err := os.ReadFile(filepath.Join(dest, "manifest.json"))
	if err != nil {
		return fail(err)
	}
	if err = json.Unmarshal(data, &manifest); err != nil {
		return fail(err)
	}
	if manifest.Status != "PASS" || manifest.Version != p.Version || manifest.Profile != p.Profile || manifest.Target != p.Target || manifest.Linkage != p.Linkage {
		return fail(errors.New("strict exported manifest does not match plan"))
	}
	data, err = os.ReadFile(filepath.Join(dest, "evidence", "audit.json"))
	if err != nil {
		return fail(err)
	}
	if err = c.validateAudit(p.Profile, data); err != nil {
		return fail(err)
	}
	if !fileExists(filepath.Join(dest, "bundle", "ffmpeg")) || !fileExists(filepath.Join(dest, "bundle", "ffprobe")) {
		return fail(errors.New("verified binaries missing"))
	}
	archive := filepath.Join(session, p.BaseName()+".tar.gz")
	if err = archiveDir(dest, archive); err != nil {
		return fail(err)
	}
	f, err := os.Open(archive)
	if err != nil {
		return fail(err)
	}
	h := sha256.New()
	_, err = io.Copy(h, f)
	f.Close()
	if err != nil {
		return fail(err)
	}
	if err = os.WriteFile(archive+".sha256", []byte(hex.EncodeToString(h.Sum(nil))+"  "+filepath.Base(archive)+"\n"), 0644); err != nil {
		return fail(err)
	}
	record("PASS", "Compile-time audit passed. GPU runtime not tested.")
	fmt.Fprintf(writer, "PASS: %s\nSHA256: %s.sha256\n", archive, archive)
	return nil
}

// Validate exact feature coverage independently of the container's summary.
func (c Config) validateAudit(profile string, data []byte) error {
	var policy struct {
		Essential, Full, Nonfree, Hardware []string
		NA                                 []string `json:"not_applicable_linux"`
	}
	policyBytes, err := os.ReadFile(filepath.Join(c.Root, "config", "policy.json"))
	if err != nil {
		return err
	}
	if err = json.Unmarshal(policyBytes, &policy); err != nil {
		return err
	}
	expected := map[string]string{}
	for _, n := range policy.Essential {
		expected[n] = "verified"
	}
	if profile != "essentials" {
		for _, n := range policy.Full {
			expected[n] = "verified"
		}
	}
	if profile == "nonfree" {
		for _, n := range policy.Nonfree {
			expected[n] = "verified"
		}
	}
	for _, n := range policy.Hardware {
		expected[n] = "verified"
	}
	for _, n := range policy.NA {
		expected[n] = "not-applicable"
	}
	var audit struct {
		Status   string
		Features []struct{ Feature, Status string }
	}
	if json.Unmarshal(data, &audit) != nil || audit.Status != "PASS" {
		return errors.New("missing or failed capability audit")
	}
	if len(audit.Features) != len(expected) {
		return errors.New("audit feature count does not match required policy")
	}
	seen := map[string]bool{}
	for _, r := range audit.Features {
		want, ok := expected[r.Feature]
		if !ok || seen[r.Feature] || r.Status != want {
			return fmt.Errorf("invalid capability result: %s (%s)", r.Feature, r.Status)
		}
		seen[r.Feature] = true
	}
	return nil
}
func (p Plan) Summary() string {
	return fmt.Sprintf("FFmpeg %s | %s | %s | %s | debug=%t | jobs=%d\nArchive: %s.tar.gz", p.Version, p.Profile, p.Target, p.Linkage, p.Debug, p.Jobs, p.BaseName())
}
func archiveDir(dir, dest string) (err error) {
	f, err := os.Create(dest + ".partial")
	if err != nil {
		return err
	}
	gz := gzip.NewWriter(f)
	tw := tar.NewWriter(gz)
	err = filepath.WalkDir(dir, func(path string, d fs.DirEntry, e error) error {
		if e != nil {
			return e
		}
		if path == dir {
			return nil
		}
		info, e := d.Info()
		if e != nil {
			return e
		}
		rel, e := filepath.Rel(dir, path)
		if e != nil {
			return e
		}
		link := ""
		if info.Mode()&os.ModeSymlink != 0 {
			link, e = os.Readlink(path)
			if e != nil {
				return e
			}
		}
		hdr, e := tar.FileInfoHeader(info, link)
		if e != nil {
			return e
		}
		hdr.Name = filepath.ToSlash(rel)
		if e = tw.WriteHeader(hdr); e != nil {
			return e
		}
		if info.Mode().IsRegular() {
			src, e := os.Open(path)
			if e != nil {
				return e
			}
			_, e = io.Copy(tw, src)
			src.Close()
			return e
		}
		return nil
	})
	if e := tw.Close(); err == nil {
		err = e
	}
	if e := gz.Close(); err == nil {
		err = e
	}
	if e := f.Close(); err == nil {
		err = e
	}
	if err != nil {
		os.Remove(dest + ".partial")
		return err
	}
	return os.Rename(dest+".partial", dest)
}
func (c Config) History() string {
	matches, _ := filepath.Glob(filepath.Join(c.Workspace, "builds", "*", "session.json"))
	sort.Sort(sort.Reverse(sort.StringSlice(matches)))
	if len(matches) == 0 {
		return "No builds recorded."
	}
	var b strings.Builder
	for i, path := range matches {
		if i >= 12 {
			break
		}
		var row struct {
			Status, Detail string
			Plan           Plan
		}
		data, e := os.ReadFile(path)
		if e != nil || json.Unmarshal(data, &row) != nil {
			continue
		}
		fmt.Fprintf(&b, "%s  %s  %s\n%s\n", row.Status, row.Plan.Version, row.Plan.Profile, filepath.Base(filepath.Dir(path)))
	}
	return b.String()
}
