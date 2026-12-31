package main

import (
	"context"
	"flag"
	"fmt"
	"os"
	"os/signal"
	"strings"
	"syscall"

	"github.com/7byteDev/ffbuild-studio/internal/studio"
	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/lipgloss"
)

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, "Error:", err)
		os.Exit(1)
	}
}
func run() error {
	global := flag.NewFlagSet("ffbuild", flag.ContinueOnError)
	root := global.String("root", "", "Project root")
	work := global.String("workspace", "", "Build workspace")
	lang := global.String("lang", "", "en | de | tr")
	langOnly := global.Bool("language-only", false, "Show only the language chooser; output selected locale")
	ver := global.Bool("version", false, "Print program version")
	global.Usage = func() {
		fmt.Println("FFBuild Studio " + studio.Version + " · 7byte.dev\nUsage: ./ffbuild [--lang en|de|tr] [--workspace PATH] [menu|doctor|versions|plan|build|history]\nBuild arguments: --version VERSION --profile essentials|full|nonfree --target linux/amd64 --linkage shared|static-libav --name NAME --debug --jobs N --yes")
	}
	if err := global.Parse(os.Args[1:]); err != nil {
		return err
	}
	if *ver {
		fmt.Println(studio.Version)
		return nil
	}
	if *lang != "" && *lang != "en" && *lang != "de" && *lang != "tr" {
		return fmt.Errorf("invalid language")
	}
	c, err := studio.NewConfig(*root, *work, *lang)
	if err != nil {
		return err
	}
	args := global.Args()
	command := "menu"
	if len(args) > 0 {
		command = args[0]
		args = args[1:]
	}
	if *langOnly || command == "menu" {
		// Use the controlling terminal so the bootstrap can capture only the locale.
		tty, e := os.OpenFile("/dev/tty", os.O_RDWR, 0)
		if e != nil {
			return fmt.Errorf("interactive terminal required: %w", e)
		}
		defer tty.Close()
		lipgloss.SetDefaultRenderer(lipgloss.NewRenderer(tty))
		model := studio.NewUI(c, *langOnly)
		_, e = tea.NewProgram(model, tea.WithAltScreen(), tea.WithInput(tty), tea.WithOutput(tty)).Run()
		if e != nil {
			return e
		}
		if *langOnly {
			if model.Language() == "" {
				return fmt.Errorf("language selection cancelled")
			}
			fmt.Println(model.Language())
		}
		return nil
	}
	switch command {
	case "help":
		global.Usage()
		return nil
	case "versions":
		for _, v := range c.Versions() {
			fmt.Println(v)
		}
		return nil
	case "history":
		fmt.Print(c.History())
		return nil
	case "doctor":
		s := studio.Doctor(c)
		fmt.Printf("%s | %s | %s | RAM %s\n", s.OS, s.Arch, s.Disk, s.RAM)
		for _, a := range s.Checks {
			fmt.Printf("%-22s %s\n", a.Label, a.Status)
		}
		if !s.Ready {
			return fmt.Errorf("requirements missing")
		}
		return nil
	case "plan", "build":
		f := flag.NewFlagSet(command, flag.ContinueOnError)
		version := f.String("version", c.Versions()[0], "FFmpeg release")
		profile := f.String("profile", "full", "Build profile")
		target := f.String("target", "linux/amd64", "Target")
		linkage := f.String("linkage", "shared", "FFmpeg library linkage")
		name := f.String("name", "", "Custom build name")
		debug := f.Bool("debug", false, "Keep debug symbols")
		jobs := f.Int("jobs", studio.DefaultJobs(), "Compiler parallelism")
		yes := f.Bool("yes", false, "Confirm build")
		if err := f.Parse(args); err != nil {
			return err
		}
		if f.NArg() != 0 {
			return fmt.Errorf("unexpected positional argument")
		}
		p := studio.Plan{Version: *version, Profile: *profile, Target: *target, Linkage: *linkage, Name: *name, Debug: *debug, Jobs: *jobs}
		if err := c.Validate(p); err != nil {
			return err
		}
		fmt.Println(p.Summary())
		if command == "plan" {
			return nil
		}
		if !*yes {
			fmt.Print("Start build? [y/N] ")
			var ans string
			fmt.Scanln(&ans)
			if !strings.EqualFold(ans, "y") && !strings.EqualFold(ans, "yes") {
				return fmt.Errorf("cancelled")
			}
		}
		ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
		defer cancel()
		return c.Build(ctx, p, os.Stdout)
	default:
		return fmt.Errorf("unknown command %q", command)
	}
}
