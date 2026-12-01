package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
)

const maxProgram = 4096
const maxHistory = 4096
const maxBranches = 16
const maxLogBytes = 8 << 20

type Instruction struct {
	Op  string `json:"op"`
	Arg int64  `json:"arg,omitempty"`
}
type Snapshot struct {
	PC     int     `json:"pc"`
	Halted bool    `json:"halted"`
	Stack  []int64 `json:"stack"`
	Out    []int64 `json:"output"`
}
type Entry struct {
	Input  *int64 `json:"input,omitempty"`
	Digest string `json:"digest"`
}
type Branch struct {
	Prefix []Entry `json:"prefix"`
	Future []Entry `json:"future"`
}
type Log struct {
	Version  int           `json:"version"`
	Program  []Instruction `json:"program"`
	Cursor   int           `json:"cursor"`
	Active   []Entry       `json:"active"`
	Branches []Branch      `json:"branches"`
}
type delta struct {
	pc, stack, out int
	halted         bool
	lost           [2]int64
	count          int
}
type Machine struct {
	Snapshot
	Program                 []Instruction
	Cursor                  int
	Branches                []Branch
	active                  []Entry
	undo                    []delta
	version                 int
	stackRoots, outputRoots hashChain
}

func New(p []Instruction) (*Machine, error) {
	if len(p) == 0 || len(p) > maxProgram {
		return nil, fmt.Errorf("program must have 1–%d instructions", maxProgram)
	}
	for i, x := range p {
		switch x.Op {
		case "push":
		case "jmp", "jz":
			if x.Arg < 0 || x.Arg >= int64(len(p)) {
				return nil, fmt.Errorf("instruction %d: jump outside program", i)
			}
		case "read", "dup", "add", "sub", "out", "halt":
			if x.Arg != 0 {
				return nil, fmt.Errorf("instruction %d: unexpected argument", i)
			}
		default:
			return nil, fmt.Errorf("instruction %d: unknown opcode %q", i, x.Op)
		}
	}
	return &Machine{Program: append([]Instruction(nil), p...), version: 2}, nil
}

type hashChain [][32]byte

func (c hashChain) root() [32]byte {
	if len(c) == 0 {
		return [32]byte{}
	}
	return c[len(c)-1]
}
func (c hashChain) update(values []int64, keep int) hashChain {
	c = c[:min(keep, len(c), len(values))]
	for _, value := range values[len(c):] {
		var leaf [41]byte
		leaf[0] = 1
		prior := c.root()
		copy(leaf[1:], prior[:])
		binary.LittleEndian.PutUint64(leaf[33:], uint64(value))
		c = append(c, sha256.Sum256(leaf[:]))
	}
	return c
}
func (m *Machine) updateRoots(d delta) {
	if m.version == 2 {
		m.stackRoots = m.stackRoots.update(m.Stack, d.stack-d.count)
		m.outputRoots = m.outputRoots.update(m.Out, d.out)
	}
}
func (m *Machine) Digest() string {
	if m.version == 2 {
		var data [90]byte
		data[0] = 2
		if m.Halted {
			data[1] = 1
		}
		binary.LittleEndian.PutUint64(data[2:], uint64(m.PC))
		binary.LittleEndian.PutUint64(data[10:], uint64(len(m.Stack)))
		binary.LittleEndian.PutUint64(data[18:], uint64(len(m.Out)))
		stack, out := m.stackRoots.root(), m.outputRoots.root()
		copy(data[26:], stack[:])
		copy(data[58:], out[:])
		sum := sha256.Sum256(data[:])
		return hex.EncodeToString(sum[:])
	}
	s := m.Snapshot
	if len(s.Stack) == 0 {
		s.Stack = nil
	}
	if len(s.Out) == 0 {
		s.Out = nil
	}
	data, _ := json.Marshal(s)
	sum := sha256.Sum256(data)
	return hex.EncodeToString(sum[:])
}
func (m *Machine) execute(input *int64) (delta, error) {
	var d delta
	if m.Halted || m.PC == len(m.Program) {
		return d, errors.New("execution has ended")
	}
	x := m.Program[m.PC]
	if input != nil && x.Op != "read" {
		return d, errors.New("only read accepts input")
	}
	n := len(m.Stack)
	required := map[string]int{"dup": 1, "out": 1, "jz": 1, "add": 2, "sub": 2}[x.Op]
	if n < required {
		return d, errors.New("stack underflow")
	}
	next := m.PC + 1
	d = delta{pc: m.PC, stack: n, out: len(m.Out), halted: m.Halted}
	switch x.Op {
	case "push":
		m.Stack = append(m.Stack, x.Arg)
	case "read":
		if input == nil {
			return d, errors.New("read needs an integer input")
		}
		m.Stack = append(m.Stack, *input)
	case "dup":
		m.Stack = append(m.Stack, m.Stack[n-1])
	case "out", "jz":
		v := m.Stack[n-1]
		d.lost[0] = v
		d.count = 1
		m.Stack = m.Stack[:n-1]
		if x.Op == "out" {
			m.Out = append(m.Out, v)
		} else if v == 0 {
			next = int(x.Arg)
		}
	case "add", "sub":
		a, b := m.Stack[n-2], m.Stack[n-1]
		var v int64
		if x.Op == "add" {
			if (b > 0 && a > math.MaxInt64-b) || (b < 0 && a < math.MinInt64-b) {
				return d, errors.New("signed overflow")
			}
			v = a + b
		} else {
			if (b < 0 && a > math.MaxInt64+b) || (b > 0 && a < math.MinInt64+b) {
				return d, errors.New("signed overflow")
			}
			v = a - b
		}
		d.lost = [2]int64{a, b}
		d.count = 2
		m.Stack = append(m.Stack[:n-2], v)
	case "jmp":
		next = int(x.Arg)
	case "halt":
		m.Halted = true
	}
	m.PC = next
	return d, nil
}
func (m *Machine) rewind(d delta) {
	m.PC, m.Halted = d.pc, d.halted
	m.Out = m.Out[:d.out]
	m.Stack = append(m.Stack[:d.stack-d.count], d.lost[:d.count]...)
	m.updateRoots(d)
}
func sameInput(a, b *int64) bool { return a == nil && b == nil || a != nil && b != nil && *a == *b }
func cloneEntries(xs []Entry) []Entry {
	out := append([]Entry(nil), xs...)
	for i := range out {
		if out[i].Input != nil {
			v := *out[i].Input
			out[i].Input = &v
		}
	}
	return out
}
func (m *Machine) Step(input *int64) error {
	if m.Cursor >= maxHistory {
		return errors.New("instruction history limit reached")
	}
	hasFuture := m.Cursor < len(m.active)
	var prior Entry
	if hasFuture {
		prior = m.active[m.Cursor]
		if input == nil {
			input = prior.Input
		}
	}
	replay := hasFuture && sameInput(prior.Input, input)
	if hasFuture && !replay && len(m.Branches) >= maxBranches {
		return errors.New("branch capacity reached")
	}
	d, err := m.execute(input)
	if err != nil {
		return err
	}
	m.updateRoots(d)
	hash := m.Digest()
	if replay {
		if prior.Digest != hash {
			m.rewind(d)
			return errors.New("recorded state mismatch")
		}
	} else {
		if hasFuture {
			m.Branches = append(m.Branches, Branch{cloneEntries(m.active[:m.Cursor]), cloneEntries(m.active[m.Cursor:])})
			m.active = m.active[:m.Cursor]
		}
		m.active = append(m.active, cloneEntries([]Entry{{input, hash}})[0])
	}
	m.undo = append(m.undo, d)
	m.Cursor++
	return nil
}
func (m *Machine) Back() error {
	if m.Cursor == 0 {
		return errors.New("already at beginning")
	}
	m.Cursor--
	m.rewind(m.undo[m.Cursor])
	m.undo = m.undo[:m.Cursor]
	return nil
}
func (m *Machine) Log() Log {
	branches := make([]Branch, len(m.Branches))
	for i, b := range m.Branches {
		branches[i] = Branch{cloneEntries(b.Prefix), cloneEntries(b.Future)}
	}
	return Log{m.version, append([]Instruction(nil), m.Program...), m.Cursor, cloneEntries(m.active), branches}
}
func (m *Machine) MarshalLog() ([]byte, error) { return json.Marshal(m.Log()) }
func checkRun(p []Instruction, xs []Entry, version int) (*Machine, error) {
	if len(xs) > maxHistory {
		return nil, errors.New("instruction history exceeds limit")
	}
	m, err := New(p)
	if err != nil {
		return nil, err
	}
	m.version = version
	for i, e := range xs {
		if err = m.Step(e.Input); err != nil {
			return nil, fmt.Errorf("step %d: %w", i, err)
		}
		if m.active[i].Digest != e.Digest {
			return nil, fmt.Errorf("step %d: digest mismatch", i)
		}
	}
	return m, nil
}
func Restore(l Log) (*Machine, error) {
	if (l.Version != 1 && l.Version != 2) || l.Cursor < 0 || l.Cursor > len(l.Active) || len(l.Branches) > maxBranches {
		return nil, errors.New("unsupported log or invalid cursor/branch count")
	}
	m, err := checkRun(l.Program, l.Active, l.Version)
	if err != nil {
		return nil, err
	}
	for i, b := range l.Branches {
		if len(b.Future) == 0 || len(b.Prefix)+len(b.Future) > maxHistory {
			return nil, fmt.Errorf("branch %d: invalid length", i+1)
		}
		xs := append(cloneEntries(b.Prefix), b.Future...)
		if _, err := checkRun(l.Program, xs, l.Version); err != nil {
			return nil, fmt.Errorf("branch %d: %w", i+1, err)
		}
		m.Branches = append(m.Branches, Branch{cloneEntries(b.Prefix), cloneEntries(b.Future)})
	}
	for m.Cursor > l.Cursor {
		_ = m.Back()
	}
	return m, nil
}
func decode(data []byte, dst any) error {
	dec := json.NewDecoder(bytes.NewReader(data))
	dec.DisallowUnknownFields()
	if err := dec.Decode(dst); err != nil {
		return err
	}
	if err := dec.Decode(new(any)); err != io.EOF {
		return errors.New("unexpected JSON after document")
	}
	return nil
}
func OpenLog(data []byte) (*Machine, error) {
	if len(data) > maxLogBytes {
		return nil, errors.New("log exceeds byte limit")
	}
	var wire struct {
		Log
		Cursor *int `json:"cursor"`
	}
	if err := decode(data, &wire); err != nil {
		return nil, err
	}
	if wire.Cursor == nil {
		return nil, errors.New("log cursor must be an integer")
	}
	wire.Log.Cursor = *wire.Cursor
	return Restore(wire.Log)
}
