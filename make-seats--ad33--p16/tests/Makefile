.PHONY: both alpha beta
both: alpha beta
alpha beta:
	+@python3 ../src/seats.py --events $@.events $@.jsonl > $@.results
