require "fileinto";
# All print work should reach the desk, including weekly roundups.
if header :is ["X-Team", "X-Desk"] "print" {
    fileinto "Print";
} elsif header :contains "Subject" "weekly digest" {
    fileinto "Weekly";
} elsif header :is "X-Hold" "" {
    keep;
    stop;
} elsif header :contains "Received" "27CEAD38CC" {
    fileinto "Receipts";
}
