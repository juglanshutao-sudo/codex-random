; Share one leaf across two branches, then demand their sum twice.
(letrec ((leaf (probe leaf-work (+ 3 4)))
         (left (+ leaf 1))
         (right (* leaf 2))
         (twice (fn x (+ x x))))
  (twice (+ left right)))
