package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"strconv"
	"strings"
)

const helpText = "state | step [integer] | back | branches | save PATH | branch N PATH | quit"

func readLimited(path string) ([]byte, error) {
	f, e := os.Open(path)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	data, e := io.ReadAll(io.LimitReader(f, maxLogBytes+1))
	if len(data) > maxLogBytes {
		return nil, errors.New("input file exceeds byte limit")
	}
	return data, e
}
func save(path string, l Log) (err error) {
	data, err := json.Marshal(l)
	if err != nil {
		return err
	}
	if len(data) > maxLogBytes {
		return errors.New("log exceeds byte limit")
	}
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return err
	}
	defer func() {
		if err != nil {
			_ = os.Remove(path)
		}
	}()
	_, err = f.Write(append(data, '\n'))
	if closeErr := f.Close(); err == nil {
		err = closeErr
	}
	return err
}
func show(m *Machine, w io.Writer) {
	var next *Instruction
	if !m.Halted && m.PC < len(m.Program) {
		next = &m.Program[m.PC]
	}
	json.NewEncoder(w).Encode(struct {
		Snapshot
		Cursor int          `json:"cursor"`
		Tip    int          `json:"tip"`
		Next   *Instruction `json:"next"`
	}{m.Snapshot, m.Cursor, len(m.active), next})
}
func run(m *Machine, r io.Reader, w io.Writer) error {
	scanner := bufio.NewScanner(r)
	for scanner.Scan() {
		fields := strings.Fields(scanner.Text())
		if len(fields) == 0 {
			continue
		}
		var err error
		switch fields[0] {
		case "state":
			if len(fields) != 1 {
				err = errors.New("usage: state")
			} else {
				show(m, w)
			}
		case "step":
			var input *int64
			if len(fields) > 2 {
				err = errors.New("usage: step [integer]")
				break
			}
			if len(fields) == 2 {
				v, e := strconv.ParseInt(fields[1], 10, 64)
				if e != nil {
					err = e
					break
				}
				input = &v
			}
			err = m.Step(input)
			if err == nil {
				show(m, w)
			}
		case "back":
			if len(fields) != 1 {
				err = errors.New("usage: back")
				break
			}
			err = m.Back()
			if err == nil {
				show(m, w)
			}
		case "branches":
			if len(fields) != 1 {
				err = errors.New("usage: branches")
				break
			}
			fmt.Fprintf(w, "branches: %d\n", len(m.Branches))
			for i, b := range m.Branches {
				fmt.Fprintf(w, "%d: fork at step %d, archived %d steps\n", i+1, len(b.Prefix), len(b.Future))
			}
		case "save":
			path := strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(scanner.Text()), "save"))
			if path == "" {
				err = errors.New("usage: save PATH")
				break
			}
			err = save(path, m.Log())
		case "branch":
			spec := strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(scanner.Text()), "branch"))
			n, path, ok := strings.Cut(spec, " ")
			i, e := strconv.Atoi(n)
			if !ok || e != nil || i <= 0 || i > len(m.Branches) || strings.TrimSpace(path) == "" {
				err = errors.New("usage: branch N PATH with a listed branch number")
				break
			}
			b := m.Branches[i-1]
			xs := append(cloneEntries(b.Prefix), b.Future...)
			err = save(strings.TrimSpace(path), Log{Version: m.version, Program: m.Program, Cursor: len(b.Prefix), Active: xs})
		case "help":
			fmt.Fprintln(w, helpText)
		case "quit":
			if len(fields) == 1 {
				return nil
			}
			err = errors.New("usage: quit")
		default:
			err = fmt.Errorf("unknown command: %s", fields[0])
		}
		if err != nil {
			fmt.Fprintf(w, "error: %v\n", err)
		}
	}
	return scanner.Err()
}
func launch(args []string, r io.Reader, w io.Writer) error {
	if len(args) != 2 {
		return errors.New("usage: reverse-leaf program FILE | log FILE")
	}
	data, err := readLimited(args[1])
	if err != nil {
		return err
	}
	var m *Machine
	switch args[0] {
	case "program":
		var p []Instruction
		if err = decode(data, &p); err == nil {
			m, err = New(p)
		}
	case "log":
		m, err = OpenLog(data)
	default:
		return errors.New("usage: reverse-leaf program FILE | log FILE")
	}
	if err != nil {
		return err
	}
	show(m, w)
	return run(m, r, w)
}
func main() {
	if err := launch(os.Args[1:], os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
}
