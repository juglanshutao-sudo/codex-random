; The template's undeclared tax is visible only to the textual control.
(macro (bill x) (+ tax x)
  (let ((tax 10)) (bill 5)))
