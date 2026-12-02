require "fileinto";
if header :comparator "i;unicode-casemap" :is "Subject" "Weekly" {
    fileinto "Weekly";
}
