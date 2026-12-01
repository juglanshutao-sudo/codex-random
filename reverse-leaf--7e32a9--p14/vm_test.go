package main

import (
	"math"
	"math/rand"
	"reflect"
	"testing"
)

func TestGeneratedArithmeticAndInversion(t *testing.T) {
	r := rand.New(rand.NewSource(77))
	for trial := 0; trial < 80; trial++ {
		p := []Instruction{}
		expect := []int64{}
		for i := 0; i < 20; i++ {
			a, b := r.Int63n(99), r.Int63n(99)
			p = append(p, Instruction{"push", a}, Instruction{"push", b}, Instruction{"sub", 0}, Instruction{"out", 0})
			expect = append(expect, a-b)
		}
		p = append(p, Instruction{"halt", 0})
		m, err := New(p)
		if err != nil {
			t.Fatal(err)
		}
		states := []string{m.Digest()}
		for range p {
			if err = m.Step(nil); err != nil {
				t.Fatal(err)
			}
			states = append(states, m.Digest())
		}
		if !reflect.DeepEqual(m.Out, expect) {
			t.Fatal(m.Out, expect)
		}
		for i := len(states) - 2; i >= 0; i-- {
			if err = m.Back(); err != nil || m.Digest() != states[i] {
				t.Fatal(i, err)
			}
		}
		for i := 1; i < len(states); i++ {
			if err = m.Step(nil); err != nil || m.Digest() != states[i] {
				t.Fatal(i, err)
			}
		}
	}
}
func TestForkAndLog(t *testing.T) {
	m, _ := New([]Instruction{{"read", 0}, {"out", 0}, {"halt", 0}})
	a, b := int64(7), int64(22)
	if err := m.Step(&a); err != nil {
		t.Fatal(err)
	}
	if err := m.Step(nil); err != nil {
		t.Fatal(err)
	}
	if err := m.Back(); err != nil {
		t.Fatal(err)
	}
	if err := m.Back(); err != nil {
		t.Fatal(err)
	}
	if err := m.Step(&b); err != nil {
		t.Fatal(err)
	}
	if err := m.Step(nil); err != nil {
		t.Fatal(err)
	}
	if len(m.Branches) != 1 || m.Out[0] != 22 {
		t.Fatal(m.Branches, m.Out)
	}
	data, err := m.MarshalLog()
	if err != nil {
		t.Fatal(err)
	}
	other, err := OpenLog(data)
	if err != nil || other.Digest() != m.Digest() {
		t.Fatal(err)
	}
	log := m.Log()
	log.Active[0].Digest = "bad"
	if _, err := Restore(log); err == nil {
		t.Fatal("accepted changed hash")
	}
	log = m.Log()
	log.Branches[0].Future[0].Digest = "bad"
	if _, err := Restore(log); err == nil {
		t.Fatal("accepted changed branch")
	}
}
func TestFailuresAreAtomic(t *testing.T) {
	for _, p := range [][]Instruction{
		{{"add", 0}, {"halt", 0}}, {{"read", 0}, {"halt", 0}}, {{"push", math.MaxInt64}, {"push", 1}, {"add", 0}, {"halt", 0}},
	} {
		m, _ := New(p)
		for m.Program[m.PC].Op == "push" {
			if err := m.Step(nil); err != nil {
				t.Fatal(err)
			}
		}
		state, pos := m.Digest(), m.Cursor
		if err := m.Step(nil); err == nil || state != m.Digest() || pos != m.Cursor {
			t.Fatal(p, err)
		}
	}
}
