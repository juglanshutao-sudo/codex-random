; In (add-x x), the free x in add-x is 4; the argument x is 30.
(letrec ((x 4)
         (add-x (fn y (+ x y))))
  (letrec ((x 30))
    (add-x x)))
