# P11 independent ordinary release review

Reviewed by release_b from a private git archive of bab0dd95c8352c6e79703f3f67947645b3d53fc8.

Verdict: **ACCEPT**.

I read DESIGN, README, compiler, VM, debugger and certificate verifier. The comparisons with Thonny, pdb and rr explain the narrower educational use and the design acknowledges the limits of an unsigned replay.

./verify.sh passed six tests and reproduced the shipped 61-step transcript/certificate. My CLI program push -11, push 3, div, store x, load x, print, halt stopped before line 3 with stack [-11,3]. A watch observed x=-4. Reversing two instructions restored the stack and removed the binding. Reversing print/halt cleared output and resumed to the identical final state. Independent replay verified seven steps with digest 4eb3aa4676b2fce094e0efc43b065e1305c6b8c11672cbc0a5c617190cec86cf. Editing output to -3 was rejected. A self-jump exhausted a 17-step budget; history 2 permitted a two-step reverse and rejected a three-step reverse. Signed 64-bit overflow failed cleanly.

The demonstration is portable and reproducible. The claims of classroom effectiveness are appropriately limited.
