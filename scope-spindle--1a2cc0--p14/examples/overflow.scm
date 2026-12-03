; The overflow occurs in amplify, which is invoked inside report.
(macro (amplify x) (* x x)
  (macro (report n) (amplify n)
    (report 10000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000)))
