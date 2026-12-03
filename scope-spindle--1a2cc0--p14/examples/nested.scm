; 'post' in the wrap template is resolved where wrap was written.
(macro (post x) (+ x 1)
  (macro (wrap item)
    (let ((temp 5)) (post (+ item temp)))
    (macro (post x) (* x 10)
      (let ((temp 3))
        (+ (wrap temp) (wrap 8))))))
