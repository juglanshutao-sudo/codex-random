# Read Python output, rebuild binomial acceptance probabilities by summation and raw sorting.
args <- commandArgs(TRUE)
root <- if(length(args)) normalizePath(args[1]) else "."
cases <- read.csv(file.path(root,"evidence/v3/r_rank_cases.csv"),na.strings="")
for(i in seq_len(nrow(cases))) {
  k <- cases[i,]
  rows <- read.csv(file.path(root,k$filename))
  if(!is.na(k$arm)) rows <- rows[rows$limit==k$arm,]
  n <- nrow(rows)
  masses <- dbinom(0:n,n,k$p)
  lower <- sum(cumsum(masses) < .025)
  upper <- which(cumsum(masses) >= .975)[1]
  stopifnot(n==k$n,lower==k$r,upper==k$s)
  actual <- sum(masses[(0:n)>=lower & (0:n)<upper])
  stopifnot(abs(actual-k$minimum_coverage)<1e-12)
  lower.values <- ifelse(rows$status=="lt",0,rows$value)
  lo <- if(lower==0) 0 else sort(lower.values)[lower]
  hi <- if(upper==n+1) Inf else sort(rows$value)[upper]
  attained <- is.finite(hi) && sum(rows$value<hi | (rows$value==hi & rows$status=="lt")) < upper
  stopifnot(abs(lo-k$lo)<1e-12,
            if(is.na(k$hi)) !is.finite(hi) else abs(hi-k$hi)<1e-12,
            attained==as.logical(k$upper_closed))
}
cat(R.version.string,"; PASS:",nrow(cases),"population intervals (ranks, bounds, openness, binomial mass)\n")
