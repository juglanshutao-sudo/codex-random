from severity import dashboard_label

assert dashboard_label(0) == "[NORMAL]"
assert dashboard_label(10) == "[WARNING]"
