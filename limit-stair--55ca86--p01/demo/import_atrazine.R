# NADA2 2.0.2 original data. Keep June only to avoid treating repeated wells as iid.
args <- commandArgs(TRUE)
stopifnot(length(args)==2)
load(args[1])
stopifnot(nrow(atrazine)==24, max(abs(atrazine$June-round(atrazine$June,2))) < 1e-8)
june <- round(atrazine$June,2)
stopifnot(all(june[atrazine$JuneCen]==.01))
out <- data.frame(id=sprintf("well-%02d",seq_len(nrow(atrazine))),batch="June",
                  value=june,limit=.01,status=ifelse(atrazine$JuneCen,"lt","detect"))
write.csv(out,args[2],row.names=FALSE,quote=FALSE)
