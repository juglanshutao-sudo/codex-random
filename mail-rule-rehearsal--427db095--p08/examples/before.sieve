require "fileinto";
# Weekly items previously took precedence over team routing.
if header :contains "Subject" "weekly digest" {
    fileinto "Weekly";
} elsif header :is ["X-Team", "X-Desk"] "print" {
    fileinto "Print";
} elsif header :is "X-Hold" "" {
    keep;
    stop;
} elsif header :contains "Received" "27CEAD38CC" {
    fileinto "Receipts";
}
