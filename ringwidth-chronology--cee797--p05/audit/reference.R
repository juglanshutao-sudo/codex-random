# Regenerate the independently calculated reference, using the official dplR package.
library(dplR)
w <- read.rwl("data/ca533.rwl", format = "tucson")
default <- detrend(w, method = "Mean", make.plot = FALSE)
official <- chron(default, biweight = TRUE, prewhiten = FALSE)
# Preserve measured zero rings throughout the divisor and numerator for the matched run.
physical <- sweep(as.matrix(w), 2, colMeans(w, na.rm = TRUE), "/")
same <- chron(as.data.frame(physical), biweight = TRUE, prewhiten = FALSE)
reference <- data.frame(year = as.integer(rownames(w)), arithmetic = rowMeans(physical, na.rm = TRUE),
  robust = same$std, depth = same$samp.depth, dplr_mean_default = official$std)
write.csv(reference, "evidence/dplr-reference.csv", row.names = FALSE, quote = FALSE)
writeLines(c(R.version.string, paste("dplR", as.character(packageVersion("dplR"))),
             capture.output(sessionInfo())), "evidence/dplr-session.txt")
