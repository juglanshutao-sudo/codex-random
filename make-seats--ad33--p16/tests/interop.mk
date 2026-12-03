.PHONY: errors nested disabled
errors nested:
	+@python3 ../src/seats.py --events $@.events $@.jsonl > $@.results
disabled:
	@python3 ../src/seats.py --events $@.events $@.jsonl > $@.results
