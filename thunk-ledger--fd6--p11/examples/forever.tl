; Repeated calls allocate fresh arguments. No active cell forces itself.
(letrec ((again (fn n (again n))))
  (again 0))
