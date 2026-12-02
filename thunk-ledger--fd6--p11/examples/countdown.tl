(letrec ((sum (fn n (if0 n 0 (+ n (sum (- n 1)))))))
  (sum 8))
