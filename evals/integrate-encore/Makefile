# One command per gate tier. `make` runs everything that can run without a live agent.

.PHONY: all links selftest gates clean

all: links selftest gates

## T0: every docs URL the skill points at resolves and is indexed
links:
	@python3 linkcheck.py --index

## T4: every gate fires on a record that should trip it
selftest:
	@python3 selftest.py

## T3: the gates, against the hand-authored clean records
gates:
	@python3 gates.py --scenarios scenarios.json \
		--record selftest/s1-clean.json selftest/s2-clean.json

clean:
	@rm -rf __pycache__ runs
