(letrec ((tail left)
         (left (+ 1 right))
         (right left))
  tail)
