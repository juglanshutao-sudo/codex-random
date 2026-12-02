import test from 'node:test';
import assert from 'node:assert/strict';
import {problem, residual, solve} from './solver.mjs';

// Assemble by edge adjacency, eliminate unknowns in a dense matrix, no eigenmode formula.
function denseSolution(p) {
  const coords = [];
  for (let y=1; y<p.ny; y++) for (let x=1; x<p.nx; x++) coords.push([x,y]);
  const size = coords.length;
  const matrix = coords.map(([x,y], i) => {
    const row = coords.map(([xx,yy], j) => {
      if (i===j) return 2*((p.nx/1.5)**2 + p.ny**2);
      if (y===yy && Math.abs(x-xx)===1) return -((p.nx/1.5)**2);
      if (x===xx && Math.abs(y-yy)===1) return -(p.ny**2);
      return 0;
    });
    return [...row,p.rhs[y*(p.nx+1)+x]];
  });
  for (let k=0;k<size;k++) {
    for (let i=k+1;i<size;i++) {
      const factor=matrix[i][k]/matrix[k][k];
      for (let j=k;j<=size;j++) matrix[i][j]-=factor*matrix[k][j];
    }
  }
  const solution=new Array(size);
  for (let i=size-1;i>=0;i--) {
    let rhs=matrix[i][size];
    for (let j=i+1;j<size;j++) rhs-=matrix[i][j]*solution[j];
    solution[i]=rhs/matrix[i][i];
  }
  return coords.map(([x,y], i) => ({k:y*(p.nx+1)+x,value:solution[i]}));
}

test('unequal spacing: mode oracle and both converged solvers agree with dense elimination', () => {
  const p=problem(7,5), dense=denseSolution(p);
  const fields=[p.discrete,solve(p,{method:'jacobi',tol:1e-12}).u,solve(p,{tol:1e-12}).u];
  for(const field of fields) for(const {k,value} of dense) assert.ok(Math.abs(field[k]-value)<3e-12);
  assert.ok(residual(p,p.discrete)<1e-13);
});
test('first SOR sweep uses the new west neighbor; Jacobi uses zero initial neighbors',() => {
  const p=problem(7,5), first=p.stride+1, next=first+1;
  const {u:gs}=solve(p,{omega:1,cap:1});
  const {u:j}=solve(p,{method:'jacobi',cap:1});
  assert.equal(j[next],p.rhs[next]/p.diag);
  assert.equal(gs[next],(p.rhs[next]+p.ax*p.rhs[first]/p.diag)/p.diag);
  assert.equal(gs[0],0);
});
test('relative residual stops at its first crossing; final trace agrees with the field',() => {
  const p=problem(12,8);
  for(const method of ['jacobi','sor']) {
    const s=solve(p,{method,tol:1e-6});
    assert.equal(s.result.residual,residual(p,s.u));
    assert.ok(s.result.residual<=1e-6);
    const before=solve(p,{method,tol:1e-6,cap:s.result.sweeps-1});
    assert.ok(before.result.residual>1e-6);
    assert.equal(s.trace.at(-1).sweeps,s.result.sweeps);
  }
});
