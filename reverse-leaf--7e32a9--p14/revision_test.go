package main

import (
	"encoding/json"
	"reflect"
	"testing"
)

func TestRequiredCursorAndLegacyReplay(t *testing.T) {
	p := []Instruction{{"push", 5}, {"out", 0}}
	m, _ := New(p)
	m.version = 1
	for range p {
		if err := m.Step(nil); err != nil {
			t.Fatal(err)
		}
	}
	if err := m.Back(); err != nil {
		t.Fatal(err)
	}
	data, _ := m.MarshalLog()
	restored, err := OpenLog(data)
	if err != nil || restored.Cursor != 1 || restored.Log().Version != 1 {
		t.Fatal(err)
	}
	if err = restored.Step(nil); err != nil || !reflect.DeepEqual(restored.Out, []int64{5}) {
		t.Fatal(err)
	}
	for _, mutation := range []string{"missing", "null", "string"} {
		var doc map[string]any
		if err = json.Unmarshal(data, &doc); err != nil {
			t.Fatal(err)
		}
		switch mutation {
		case "missing":
			delete(doc, "cursor")
		case "null":
			doc["cursor"] = nil
		case "string":
			doc["cursor"] = "1"
		}
		changed, _ := json.Marshal(doc)
		if _, err = OpenLog(changed); err == nil {
			t.Fatalf("accepted %s cursor", mutation)
		}
	}
}
func TestVersionTwoDigestAfterRewind(t *testing.T) {
	p := []Instruction{{"read", 0}, {"dup", 0}, {"push", -8}, {"add", 0}, {"out", 0}, {"sub", 0}}
	p = p[:5]
	m, _ := New(p)
	if m.Log().Version != 2 {
		t.Fatal("new histories must use incremental digest")
	}
	x := int64(21)
	if err := m.Step(&x); err != nil {
		t.Fatal(err)
	}
	hashes := []string{m.Digest()}
	for i := 1; i < len(p); i++ {
		if err := m.Step(nil); err != nil {
			t.Fatal(err)
		}
		hashes = append(hashes, m.Digest())
	}
	for i := len(hashes) - 2; i >= 0; i-- {
		if err := m.Back(); err != nil || m.Digest() != hashes[i] {
			t.Fatal(i, err)
		}
	}
	y := int64(99)
	if err := m.Back(); err != nil {
		t.Fatal(err)
	}
	if err := m.Step(&y); err != nil || hashes[0] == m.Digest() {
		t.Fatal("fork digest unchanged", err)
	}
	data, _ := m.MarshalLog()
	m2, err := OpenLog(data)
	if err != nil || m2.Digest() != m.Digest() || len(m2.Branches) != 1 {
		t.Fatal(err)
	}
}
func BenchmarkGrowingStack(b *testing.B) {
	p := make([]Instruction, maxHistory)
	for i := range p {
		p[i] = Instruction{"push", int64(i)}
	}
	for _, item := range []struct {
		name    string
		version int
	}{{"legacy", 1}, {"incremental", 2}} {
		b.Run(item.name, func(b *testing.B) {
			b.ReportAllocs()
			for i := 0; i < b.N; i++ {
				m, _ := New(p)
				m.version = item.version
				for range p {
					if err := m.Step(nil); err != nil {
						b.Fatal(err)
					}
				}
			}
		})
	}
}
