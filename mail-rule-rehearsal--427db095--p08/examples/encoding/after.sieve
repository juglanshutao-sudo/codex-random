require "fileinto";
if header :is "Subject" "Print" {fileinto "Print";}
