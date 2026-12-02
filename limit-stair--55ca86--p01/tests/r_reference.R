# Independent implementation uses survival::survfit, not a copy of the risk recursion.
# Input from R and Python are the same report CSV. Outputs are read from Python's export.
library(survival)
args <- commandArgs(TRUE)
stopifnot(length(args)==1)
root <- normalizePath(args[1])
sourcefiles <- c('demo/atrazine-june.csv','evidence/study/first_sample.csv','demo/tied.csv')
checkfiles <- c('demo/groundwater','demo/synthetic','demo/tied')
probs <- c(.1,.25,1/3,.5,.75,.9)
total.steps <- total.q <- total.bands <- 0
cat(R.version.string,'; survival',as.character(packageVersion('survival')),'\n')
for (i in seq_along(sourcefiles)) {
  input <- read.csv(file.path(root,sourcefiles[i]))
  py <- read.csv(file.path(root,checkfiles[i],'steps.csv'),check.names=FALSE)
  qfile <- read.csv(file.path(root,'evidence/r_quantiles.csv'),na.strings=c('','NA'))
  qfile <- subset(qfile,filename==sourcefiles[i])
  n <- nrow(input)
  s <- survfit(Surv(-value,status=='detect')~1, input, conf.type="log-log",timefix=FALSE)
  equal <- function(a,b) isTRUE(all.equal(as.numeric(a),as.numeric(b), tolerance=1e-12))
  stopifnot(equal(-s$time,py$x),equal(s$n.risk,py$risk),equal(s$n.event,py$detected),
            equal(s$n.censor,py$nondetect),equal(s$surv,py$F_x_minus))
  interior <- s$surv > 0 & s$surv < 1
  stopifnot(equal(s$lower[interior],py$lower95_x_minus[interior]),
            equal(s$upper[interior],py$upper95_x_minus[interior]))
  # R's generic quantile.survfit averages on a flat step. Use the requested leftmost
  # generalized inverse on ORIGINAL x instead. Check every target including ties.
  xx <- rev(-s$time)
  fullcdf <- rev(c(1,head(s$surv,-1)))
  for (j in seq_along(probs)) {
    p <- probs[j]
    tol <- 8*.Machine$double.eps*p
    idx <- which(fullcdf >= p-tol)
    point <- if (tail(s$surv,1)>=p-tol) NA_real_ else min(xx[idx])
    stopifnot(equal(qfile$point[j],point))
    if (all(input$status=='detect')) stopifnot(equal(point,quantile(input$value,p,type=1)))
  }
  total.steps <- total.steps+length(s$time)
  total.q <- total.q+length(probs)
  total.bands <- total.bands+sum(interior)
  cat(sourcefiles[i],':',length(s$time),'steps,',sum(interior),'interior bands,',
      length(probs),'generalized inverses agree\n')
}
cat('PASS:',total.steps,'steps;',total.bands,'interior bands;',total.q,'quantiles\n')
