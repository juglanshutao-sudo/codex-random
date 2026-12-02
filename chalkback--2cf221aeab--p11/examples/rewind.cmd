# Start at the end. Three undo records cannot reach the wrong first store.
run
state
# Rebuild history at the first write with the settings still active.
watch total
break loop
seek 12
reverse-watch total
state
run
state
