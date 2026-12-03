; One invoice uses a local allowance, a fixed fee, and the caller's goods.
(let ((fee 3))
  (macro (invoice goods)
    (let ((tmp 7))
      (+ goods (+ tmp fee)))
    (let ((fee 40) (tmp 12))
      (invoice tmp))))
