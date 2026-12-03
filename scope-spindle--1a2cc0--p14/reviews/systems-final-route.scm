(macro (f x) x
  (macro (wrap a) (f a)
    (macro (f z) z
      (let ((n 3)) (wrap n)))))
