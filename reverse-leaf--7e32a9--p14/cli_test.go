package main

import (
	"bytes"
	"strings"
	"testing"
)

func TestShellRoundTrip(t *testing.T) {
	m, _ := New([]Instruction{{"read", 0}, {"out", 0}, {"halt", 0}})
	var out bytes.Buffer
	script := "step 7\nstep\nback\nback\nstep -9\nstep\nstate\nquit\n"
	if err := run(m, strings.NewReader(script), &out); err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(out.String(), `"output":[-9]`) || len(m.Branches) != 1 {
		t.Fatal(out.String())
	}
}
