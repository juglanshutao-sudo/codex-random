# Run in the project directory with dplR 1.8.0.
library(dplR)
stopifnot(packageVersion("dplR") == "1.8.0")
site.rows <- list()
for (site in c("ca533", "ca635")) {
  widths <- read.rwl(file.path("data", paste0(site, ".rwl")), format = "tucson")
  rwi <- as.data.frame(sweep(as.matrix(widths), 2, colMeans(widths, na.rm = TRUE), "/"))
  full <- chron(rwi, biweight = TRUE, prewhiten = FALSE)
  if (site == "ca635") {
    reference <- data.frame(year = as.integer(rownames(full)), robust = full$std,
      arithmetic = rowMeans(rwi, na.rm = TRUE), depth = full$samp.depth)
    write.csv(reference, "evidence/ca635-reference.csv", row.names = FALSE, quote = FALSE)
  }
  for (core in names(rwi)) {
    fitted <- chron(rwi[, names(rwi) != core, drop = FALSE], biweight = TRUE, prewhiten = FALSE)
    years <- rownames(rwi)[!is.na(rwi[[core]])]
    site.rows[[paste(site,core)]] <- data.frame(site = site, year = as.integer(years), core = core,
      without = fitted[years, "std"], remaining_depth = fitted[years, "samp.depth"])
  }
}
con <- gzfile("evidence/dplr-influence-reference.csv.gz", "wt")
write.csv(do.call(rbind, site.rows), con, row.names = FALSE, quote = FALSE, na = "")
close(con)
writeLines(c(R.version.string, paste("dplR", as.character(packageVersion("dplR"))),
  capture.output(sessionInfo())), "evidence/influence-session.txt")
