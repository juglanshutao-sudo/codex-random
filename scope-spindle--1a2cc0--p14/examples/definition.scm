(let ((fee 3))
  (macro (quote goods) (+ fee goods)
    (let ((fee 40)) (quote 12))))
